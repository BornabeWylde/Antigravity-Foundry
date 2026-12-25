#!/usr/bin/env python3
"""Read-only Dual-Identity Studio Hub MCP App server (100% Python 3 stdlib).

Thin JSON-RPC stdio entrypoint backed by `mc_core/` serving:
  - `ui://studio-mission-control/app.html` single-pane 5-tab cockpit
  - `<= 2` tiny read-only MCP tools (`< 300` always-on tokens total):
    1. `studio_dashboard` (model + app; `aux_pane` default, opt-in `global`)
    2. `studio_pulse` (app-only in-place refresh, scope & transcript inspector)

Enforces zero-prompt local `brain/<id>/.system_generated/logs/transcript.jsonl`
inspection and a strict closed-source privacy airlock (counts and status only
for private repositories — zero proprietary schemas, paths, titles, or snippets).
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO

_MCP_DIR = Path(__file__).resolve().parent
if str(_MCP_DIR) not in sys.path:
    sys.path.insert(0, str(_MCP_DIR))

from mc_core import (  # noqa: E402
    ACTIVE_MTIME_WINDOW_SECS,
    APP_MIME_TYPE,
    APP_RESOURCE_URI,
    DEFAULT_DASHBOARD_TITLE,
    DEFAULT_MCP_PROTOCOL_VERSION,
    DEV_LEDGERS,
    DONE_PREFIX,
    HOST_TOOLS,
    IGNORED_PROJECT_DIRS,
    LEDGER_CHAR_CAP,
    LEDGER_READ_CAP_BYTES,
    LICENSE_LINE_RE,
    MAX_ARCHIVED_CONVERSATIONS,
    MAX_BRAIN_CONVERSATIONS,
    MAX_BRAIN_SCAN_CANDIDATES,
    MAX_PLAN_HISTORY,
    MAX_RULE_BYTES,
    NEEDS_ALLOW_IDLE_SECS,
    PERMANENT_HUB_PREFIXES,
    PHASE_HOLD_RULE_BYTES,
    PLAN_FULL_CHAR_CAP,
    PLAN_PREVIEW_CHAR_CAP,
    PLAN_READ_CAP_BYTES,
    SCHEMA_TOKEN_BUDGET_CAP,
    SUPPORTED_MCP_VERSIONS,
    TRANSCRIPT_READ_CAP_BYTES,
    UUID_DIR_RE,
    VALID_TABS,
    WAITING_STATUSES,
    derive_studio_short,
    discover_private_projects,
    infer_project_emoji,
    is_private_agent_charter,
    is_sidebar_shortcut_enabled,
    read_json_dict,
    resolve_brain_root,
    resolve_hub_identity,
    resolve_plugin_root,
    resolve_studio_roots,
    resolve_workspace_scope,
)
from mc_core.health import discover_installed_skills, scan_plugin_and_host_health  # noqa: E402
from mc_core.inbox import collect_studio_inbox  # noqa: E402
from mc_core.ledgers import (  # noqa: E402
    compute_touchpoint_delta,
    load_touchpoints_map,
    parse_todo_roadmap,
    read_bounded_ledger_markdown,
    read_handoff_summary,
    scan_projects_desk,
)
from mc_core.plans import (  # noqa: E402
    collect_non_private_plans,
    extract_plan_preview,
    find_latest_plan_artifact,
    read_full_plan_markdown,
)
from mc_core.radar import (  # noqa: E402
    resolve_radar_cache_path,
    scan_brain_conversations,
    select_active_banner,
    try_list_ls_conversations,
)
from mc_core.scrub import GENERIC_HOSTNAMES, SECRET_SCRUB_PATTERNS, scrub_sensitive_text  # noqa: E402

# Backwards-compatible module aliases for existing callers & test suites
DASHBOARD_TITLE = resolve_hub_identity()["hub_title"]
_is_private_agent_charter = is_private_agent_charter
_select_active_banner = select_active_banner


# --- Public API ---


def build_tool_definitions(
    *,
    include_global_sidebar: bool = False,
    hub_title: str | None = None,
) -> list[dict[str, Any]]:
    """Build the `<= 2` read-only MCP tool schemas (`aux_pane` default; opt-in `global`)."""
    resolved_title = (hub_title or "").strip() or resolve_hub_identity()["hub_title"] or DEFAULT_DASHBOARD_TITLE
    entrypoints: list[dict[str, Any]] = [
        {"type": "aux_pane", "title": resolved_title},
    ]
    if include_global_sidebar:
        entrypoints.append({"type": "global", "title": resolved_title})

    return [
        {
            "name": "studio_dashboard",
            "title": resolved_title,
            "description": "Open read-only Studio Hub & Mission Control dashboard.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "tab": {"type": "string", "enum": ["overview", "plans", "radar", "health", "guide"]},
                },
            },
            "annotations": {"readOnlyHint": True},
            "_meta": {
                "ui": {
                    "resourceUri": APP_RESOURCE_URI,
                    "visibility": ["model", "app"],
                },
                "com.google.antigravity/ui": {
                    "entrypoints": entrypoints,
                },
            },
        },
        {
            "name": "studio_pulse",
            "title": f"{resolved_title} Pulse",
            "description": "Refresh read-only Studio Hub & Mission Control data.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "mode": {"type": "string", "enum": ["foundry", "project"]},
                    "workspace_hint": {"type": "string"},
                    "host_conversation_id": {"type": "string"},
                    "surface": {"type": "string"},
                    "conversation_id": {"type": "string"},
                    "plan_id": {"type": "string"},
                },
            },
            "annotations": {"readOnlyHint": True},
            "_meta": {
                "ui": {
                    "visibility": ["app"],
                }
            },
        },
    ]


TOOL_DEFINITIONS: list[dict[str, Any]] = build_tool_definitions(include_global_sidebar=False)


def estimate_tool_schema_tokens(
    tools: list[dict[str, Any]] | None = None,
    *,
    model_only: bool = False,
) -> int:
    """Estimate token footprint (~4 UTF-8 bytes per token) for registered MCP tool schemas."""
    items = tools if tools is not None else TOOL_DEFINITIONS
    projected: list[dict[str, Any]] = []
    for tool in items:
        vis = ((tool.get("_meta") or {}).get("ui") or {}).get("visibility")
        if model_only and isinstance(vis, list) and "model" not in vis:
            continue
        if model_only:
            projected.append(
                {
                    "name": tool.get("name"),
                    "description": tool.get("description"),
                    "inputSchema": tool.get("inputSchema"),
                }
            )
        else:
            projected.append(tool)
    if not projected:
        return 0
    serialized = json.dumps(projected, separators=(",", ":"))
    return int(math.ceil(len(serialized.encode("utf-8")) / 4.0))


def load_app_html(plugin_root: Path | None = None, html_path: Path | None = None) -> str:
    """Load the self-contained MCP App HTML document from override env, explicit path, or bundle."""
    env_override = os.environ.get("STUDIO_MISSION_CONTROL_HTML", "").strip()
    target = (
        html_path
        if html_path is not None
        else (
            Path(env_override).expanduser()
            if env_override
            else (resolve_plugin_root(plugin_root) / "mcp" / "mission_control_app.html")
        )
    )
    return target.read_text(encoding="utf-8")


def collect_dashboard_snapshot(
    *,
    plugin_root: Path | None = None,
    foundry_root: Path | None = None,
    projects_root: Path | None = None,
    brain_root: Path | None = None,
    radar_cache_path: Path | None = None,
    project_filter: str | None = None,
    requested_mode: str | None = None,
    workspace_hint: str | None = None,
    host_conversation_id: str | None = None,
    surface: str | None = None,
    active_tab: str | None = None,
    conversation_id: str | None = None,
    plan_id: str | None = None,
    ls_conversations: list[dict[str, Any]] | None = None,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """Collect a strictly read-only Studio Hub / Mission Control snapshot with private-repo redaction."""
    resolved_plugin = resolve_plugin_root(plugin_root)
    resolved_foundry, resolved_projects = resolve_studio_roots(
        resolved_plugin,
        foundry_root=foundry_root,
        projects_root=projects_root,
    )
    resolved_brain = resolve_brain_root(brain_root)
    resolved_cache = resolve_radar_cache_path(radar_cache_path)
    ref_now = time.time() if now_ts is None else float(now_ts)

    hub_id = resolve_hub_identity(resolved_plugin, resolved_foundry)
    private_names = discover_private_projects(resolved_plugin, resolved_foundry, resolved_projects)
    all_projects = scan_projects_desk(
        resolved_foundry,
        resolved_projects,
        private_names=private_names,
    )
    known_project_names = sorted((p["name"] for p in all_projects), key=lambda s: s.lower())

    live_ls = ls_conversations if ls_conversations is not None else try_list_ls_conversations()
    all_conversations, ls_connected, cache_loaded = scan_brain_conversations(
        resolved_brain,
        known_projects=known_project_names,
        private_names=private_names,
        ls_conversations=live_ls,
        radar_cache_path=resolved_cache,
        detail_conversation_id=(conversation_id or "").strip() or None,
        now_ts=ref_now,
    )

    mode, norm_filter, locked_project = resolve_workspace_scope(
        project_filter=project_filter,
        requested_mode=requested_mode,
        workspace_hint=workspace_hint,
        host_conversation_id=host_conversation_id,
        surface=surface,
        foundry_root=resolved_foundry,
        projects_root=resolved_projects,
        known_projects=known_project_names,
        conversations=all_conversations,
        use_env_hints=(foundry_root is None and projects_root is None),
    )

    if mode == "project" and locked_project:
        # Strict Project Hub Isolation: zero sibling-project cards, names, plans, or conversations
        filtered_projects = [p for p in all_projects if p["name"].lower() == locked_project.lower()]
        filtered_convs = [c for c in all_conversations if c["project"].lower() == locked_project.lower()]
        available_projects = [p["name"] for p in filtered_projects] or [locked_project]
        proj_emoji = filtered_projects[0]["emoji"] if filtered_projects else "📦"
        header_title = f"{proj_emoji} {available_projects[0]} Hub"
        foundry_desk: dict[str, Any] | None = None
        fleet_rollup: list[dict[str, Any]] = []
        studio_inbox: list[dict[str, Any]] = []
    else:
        available_projects = known_project_names
        proj_emoji = "🛰️"
        header_title = hub_id["foundry_header_title"]
        foundry_desk = next((p for p in all_projects if p.get("is_foundry")), None)
        fleet_rollup = [p for p in all_projects if not p.get("is_foundry")]
        studio_inbox = collect_studio_inbox(
            plugin_root=resolved_plugin,
            foundry_root=resolved_foundry,
            projects_root=resolved_projects,
            projects=all_projects,
            private_names=private_names,
        )
        if norm_filter and norm_filter.upper() != "ALL":
            filtered_convs = [c for c in all_conversations if c["project"].lower() == norm_filter.lower()]
            filtered_projects = [p for p in all_projects if p["name"].lower() == norm_filter.lower()]
        else:
            norm_filter = "ALL"
            filtered_convs = all_conversations
            filtered_projects = all_projects

    active_convs = [c for c in filtered_convs if not c.get("archived")]
    banner = select_active_banner(active_convs, hub_title=hub_id["hub_title"])

    sidebar_on, _ = is_sidebar_shortcut_enabled(resolved_plugin, resolved_foundry)
    active_tools = build_tool_definitions(include_global_sidebar=sidebar_on, hub_title=hub_id["hub_title"])
    model_tokens = estimate_tool_schema_tokens(active_tools, model_only=True)
    total_tokens = estimate_tool_schema_tokens(active_tools, model_only=False)

    health = scan_plugin_and_host_health(
        resolved_plugin,
        resolved_foundry,
        projects_root=resolved_projects,
        locked_project=locked_project if mode == "project" else "",
        active_tools=active_tools,
        model_tokens=model_tokens,
        total_tokens=total_tokens,
        ls_connected=ls_connected,
        cache_loaded=cache_loaded,
        brain_root=resolved_brain,
    )

    shipped_ms = sum(p["milestones"]["shipped"] for p in filtered_projects)
    total_ms = sum(p["milestones"]["total"] for p in filtered_projects)
    milestone_pct = round((shipped_ms / total_ms) * 100.0, 1) if total_ms > 0 else 0.0

    totals = {
        "project_count": len(filtered_projects),
        "private_count": sum(1 for p in filtered_projects if p["is_private"]),
        "clean_count": sum(1 for p in filtered_projects if p["clean_tree"]),
        "handoff_count": sum(1 for p in filtered_projects if p["handoff_active"]),
        "todo": sum(p["counts"]["todo"] for p in filtered_projects),
        "bugs": sum(p["counts"]["bugs"] for p in filtered_projects),
        "friction": sum(p["counts"]["friction"] for p in filtered_projects),
        "debt": sum(p["counts"]["debt"] for p in filtered_projects),
        "shipped_milestones": shipped_ms,
        "total_milestones": total_ms,
        "milestone_pct": milestone_pct,
        "running_chats": sum(1 for c in active_convs if c["pulse"] == "RUNNING"),
        "needs_allow_chats": sum(1 for c in active_convs if c["pulse"] == "NEEDS_ALLOW"),
        "idle_chats": sum(1 for c in active_convs if c["pulse"] == "IDLE"),
        "archived_chats": sum(1 for c in filtered_convs if c.get("archived")),
        "inbox_count": len(studio_inbox),
    }

    selected_detail = None
    if conversation_id:
        cid = conversation_id.strip()
        selected_detail = next((c for c in filtered_convs if c["conversation_id"] == cid), None)

    plans, active_plan = collect_non_private_plans(
        resolved_brain,
        filtered_convs,
        selected_plan_id=(plan_id or "").strip() or None,
    )
    totals["plan_count"] = len(plans)

    raw_tab = (active_tab or "").strip().lower()
    if raw_tab == "desk":
        raw_tab = "overview"
    tab_choice = raw_tab if raw_tab in VALID_TABS else "overview"
    generated_iso = datetime.fromtimestamp(ref_now, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return {
        "generated_at": generated_iso,
        "identity": {
            "mode": mode,
            "studio_short": hub_id["studio_short"],
            "hub_title": hub_id["hub_title"],
            "foundry_header_title": hub_id["foundry_header_title"],
            "header_title": header_title,
            "locked_project": locked_project if mode == "project" else "",
            "project_emoji": proj_emoji,
        },
        "selected_project": norm_filter,
        "active_tab": tab_choice,
        "available_projects": available_projects,
        "banner": banner,
        "totals": totals,
        "studio_inbox": studio_inbox,
        "foundry_desk": foundry_desk,
        "fleet_rollup": fleet_rollup,
        "conversations": filtered_convs,
        "selected_conversation": selected_detail,
        "plans": plans,
        "active_plan": active_plan,
        "projects": filtered_projects,
        "health": health,
    }


def handle_jsonrpc_message(
    message: dict[str, Any],
    *,
    plugin_root: Path | None = None,
    foundry_root: Path | None = None,
    projects_root: Path | None = None,
    brain_root: Path | None = None,
    radar_cache_path: Path | None = None,
    html_path: Path | None = None,
    workspace_hint: str | None = None,
    session_state: dict[str, str] | None = None,
    now_ts: float | None = None,
) -> dict[str, Any] | None:
    """Process one MCP JSON-RPC 2.0 request or notification and return an optional response."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        msg_id = message.get("id") if isinstance(message, dict) else None
        return _rpc_error(msg_id, -32600, "Invalid JSON-RPC 2.0 message")

    method = message.get("method")
    has_id = "id" in message
    req_id = message.get("id")
    params = message.get("params") if isinstance(message.get("params"), dict) else {}

    if not isinstance(method, str) or not method:
        return _rpc_error(req_id, -32600, "Missing JSON-RPC method") if has_id else None

    if not has_id:
        return None

    resolved_plugin = resolve_plugin_root(plugin_root)
    resolved_foundry, _ = resolve_studio_roots(
        resolved_plugin,
        foundry_root=foundry_root,
        projects_root=projects_root,
    )
    plugin_meta = read_json_dict(resolved_plugin / "plugin.json")
    server_version = str(plugin_meta.get("version") or "1.0.0")
    hub_id = resolve_hub_identity(resolved_plugin, resolved_foundry)

    if method == "initialize":
        requested = str(params.get("protocolVersion") or "").strip()
        negotiated = requested if requested in SUPPORTED_MCP_VERSIONS else DEFAULT_MCP_PROTOCOL_VERSION
        init_root_hint = _extract_initialize_root_hint(params)
        if init_root_hint and session_state is not None:
            session_state["workspace_hint"] = init_root_hint
        return _rpc_result(
            req_id,
            {
                "protocolVersion": negotiated,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"listChanged": False, "subscribe": False},
                },
                "serverInfo": {
                    "name": "studio-mission-control",
                    "version": server_version,
                },
            },
        )

    if method == "ping":
        return _rpc_result(req_id, {})

    if method == "resources/list":
        return _rpc_result(
            req_id,
            {
                "resources": [
                    {
                        "uri": APP_RESOURCE_URI,
                        "name": hub_id["hub_title"],
                        "description": f"Single-pane live {hub_id['hub_title']} cockpit.",
                        "mimeType": APP_MIME_TYPE,
                        "_meta": {"ui": {"prefersBorder": False}},
                    }
                ]
            },
        )

    if method == "resources/read":
        uri = str(params.get("uri") or "").strip()
        if uri != APP_RESOURCE_URI:
            return _rpc_error(req_id, -32602, f"Unknown resource URI: {uri}")
        try:
            html_doc = load_app_html(resolved_plugin, html_path=html_path)
        except OSError as exc:
            return _rpc_error(req_id, -32603, f"Unable to read UI resource: {exc}")
        return _rpc_result(
            req_id,
            {
                "contents": [
                    {
                        "uri": APP_RESOURCE_URI,
                        "mimeType": APP_MIME_TYPE,
                        "text": html_doc,
                        "_meta": {"ui": {"prefersBorder": False}},
                    }
                ]
            },
        )

    if method == "tools/list":
        sidebar_on, _ = is_sidebar_shortcut_enabled(resolved_plugin, resolved_foundry)
        return _rpc_result(
            req_id,
            {"tools": build_tool_definitions(include_global_sidebar=sidebar_on, hub_title=hub_id["hub_title"])},
        )

    if method == "tools/call":
        tool_name = str(params.get("name") or "").strip()
        raw_args = params.get("arguments")
        args = raw_args if isinstance(raw_args, dict) else {}
        if tool_name not in {"studio_dashboard", "studio_pulse"}:
            return _rpc_error(req_id, -32602, f"Unknown tool: {tool_name}")

        effective_hint = (
            str(args.get("workspace_hint") or "").strip()
            or (workspace_hint or "").strip()
            or ((session_state.get("workspace_hint") or "").strip() if session_state else "")
            or None
        )
        snapshot = collect_dashboard_snapshot(
            plugin_root=resolved_plugin,
            foundry_root=foundry_root,
            projects_root=projects_root,
            brain_root=brain_root,
            radar_cache_path=radar_cache_path,
            project_filter=str(args.get("project") or "") or None,
            requested_mode=str(args.get("mode") or "") or None,
            workspace_hint=effective_hint,
            host_conversation_id=str(args.get("host_conversation_id") or "") or None,
            surface=str(args.get("surface") or "") or None,
            active_tab=str(args.get("tab") or "") or None,
            conversation_id=str(args.get("conversation_id") or "") or None,
            plan_id=str(args.get("plan_id") or "") or None,
            now_ts=now_ts,
        )
        t = snapshot["totals"]
        ident = snapshot["identity"]
        summary = (
            f"{ident['hub_title']} [{ident['header_title']}] ({snapshot['selected_project']}): "
            f"{t['project_count']} repos (T:{t['todo']} B:{t['bugs']} F:{t['friction']} D:{t['debt']}), "
            f"{t['needs_allow_chats']} Needs Allow, {t['running_chats']} Running, {t['idle_chats']} Idle."
        )
        return _rpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": summary}],
                "structuredContent": snapshot,
            },
        )

    return _rpc_error(req_id, -32601, f"Method not found: {method}")


def serve_stdio(
    stdin: BinaryIO | None = None,
    stdout: BinaryIO | None = None,
) -> int:
    """Run the MCP stdio loop supporting newline-delimited JSON-RPC and Content-Length framing."""
    reader = stdin if stdin is not None else sys.stdin.buffer
    writer = stdout if stdout is not None else sys.stdout.buffer
    resolved_plugin = resolve_plugin_root()
    initial_cwd = Path.cwd().resolve()
    cwd_hint = ""
    if initial_cwd != resolved_plugin and resolved_plugin not in initial_cwd.parents:
        cwd_hint = str(initial_cwd)
    session_state: dict[str, str] = {"workspace_hint": cwd_hint} if cwd_hint else {}

    while True:
        first_line = reader.readline()
        if not first_line:
            return 0
        stripped = first_line.strip()
        if not stripped:
            continue

        use_headers = False
        if stripped.lower().startswith(b"content-length:"):
            use_headers = True
            try:
                length = int(stripped.split(b":", 1)[1].strip())
            except ValueError:
                continue
            while True:
                hdr = reader.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            raw_payload = reader.read(length)
            if not raw_payload:
                return 0
        else:
            raw_payload = stripped

        try:
            parsed = json.loads(raw_payload.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            resp = _rpc_error(None, -32700, "Parse error")
            _write_frame(writer, resp, use_headers=use_headers)
            continue

        if isinstance(parsed, list):
            batch_out = [
                r
                for item in parsed
                if (
                    r := handle_jsonrpc_message(
                        item if isinstance(item, dict) else {},
                        session_state=session_state,
                    )
                )
                is not None
            ]
            if batch_out:
                _write_frame(writer, batch_out, use_headers=use_headers)
            continue

        response = handle_jsonrpc_message(
            parsed if isinstance(parsed, dict) else {},
            session_state=session_state,
        )
        if response is not None:
            _write_frame(writer, response, use_headers=use_headers)


# --- Helpers ---


def _extract_initialize_root_hint(params: dict[str, Any]) -> str:
    for key in ("rootUri", "rootPath"):
        val = str(params.get(key) or "").strip()
        if val:
            return val
    folders = params.get("workspaceFolders")
    if isinstance(folders, list) and folders:
        first = folders[0]
        if isinstance(first, dict):
            return str(first.get("uri") or first.get("path") or first.get("name") or "").strip()
        if isinstance(first, str):
            return first.strip()
    return ""


def _rpc_result(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _rpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _write_frame(writer: BinaryIO, payload: Any, *, use_headers: bool) -> None:
    encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if use_headers:
        writer.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded)
    else:
        writer.write(encoded + b"\n")
    writer.flush()


if __name__ == "__main__":
    sys.exit(serve_stdio())
