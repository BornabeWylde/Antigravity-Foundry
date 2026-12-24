#!/usr/bin/env python3
"""Read-only Foundry Mission Control MCP App server (100% Python 3 stdlib).

Serves the SEP-1865 `ui://studio-mission-control/app.html` single-pane dashboard
and at most 2 tiny read-only MCP tools (`< 300` always-on tokens total):
  1. `studio_dashboard` (model + app; `aux_pane` default, opt-in `global`)
  2. `studio_pulse` (app-only in-place refresh & worker transcript drawer)

Enforces zero-prompt local `brain/<id>/.system_generated/logs/transcript.jsonl`
inspection and a strict closed-source privacy airlock (counts and status only
for private repositories — zero proprietary schemas, paths, titles, or snippets).
"""

from __future__ import annotations

import getpass
import hashlib
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO

# --- Constants ---

APP_RESOURCE_URI = "ui://studio-mission-control/app.html"
APP_MIME_TYPE = "text/html;profile=mcp-app"
DASHBOARD_TITLE = "Foundry Mission Control"
DEFAULT_MCP_PROTOCOL_VERSION = "2025-03-26"
SUPPORTED_MCP_VERSIONS = frozenset({"2024-11-05", "2025-03-26", "2025-06-18", "2026-01-26"})
MAX_RULE_BYTES = 24000
PHASE_HOLD_RULE_BYTES = 20000
SCHEMA_TOKEN_BUDGET_CAP = 300
MAX_BRAIN_CONVERSATIONS = 25
MAX_ARCHIVED_CONVERSATIONS = 15
MAX_BRAIN_SCAN_CANDIDATES = 80
TRANSCRIPT_READ_CAP_BYTES = 262144
PLAN_READ_CAP_BYTES = 65536
PLAN_PREVIEW_CHAR_CAP = 1800
PLAN_FULL_CHAR_CAP = 24000
LEDGER_READ_CAP_BYTES = 16384
LEDGER_CHAR_CAP = 2600
MAX_PLAN_HISTORY = 25
NEEDS_ALLOW_IDLE_SECS = 4.0
ACTIVE_MTIME_WINDOW_SECS = 15.0
UUID_DIR_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.I,
)
LICENSE_LINE_RE = re.compile(
    r"(?m)^\s*-\s*\*\*License(?:\s+Policy)?:?\*\*:?\s*(.+)$",
)

DEV_LEDGERS: tuple[tuple[str, str], ...] = (
    ("todo", "TODO.md"),
    ("bugs", "Bug-Ledger.md"),
    ("friction", "Friction-Log.md"),
    ("debt", "Technical-Debt.md"),
)
IGNORED_PROJECT_DIRS = frozenset({"Exports", "_Legacy", "Clones"})
PERMANENT_HUB_PREFIXES: tuple[str, ...] = ("🛰️", "🛰", "💡", "🎛️", "🎛")
DONE_PREFIX = "✅"
WAITING_STATUSES = frozenset(
    {
        "WAITING",
        "WAITING_FOR_USER",
        "PENDING_APPROVAL",
        "APPROVAL_REQUIRED",
        "FORCE_ASK",
        "NEEDS_APPROVAL",
    }
)
GENERIC_HOSTNAMES = frozenset(
    {
        "localhost",
        "linux",
        "arch",
        "archlinux",
        "ubuntu",
        "fedora",
        "debian",
        "mint",
        "manjaro",
        "nixos",
        "desktop",
        "laptop",
        "workstation",
        "server",
        "host",
        "machine",
        "sandbox",
        "container",
    }
)
HOST_TOOLS: tuple[str, ...] = ("python3", "git", "jq", "rustc", "node", "podman", "fish")

def build_tool_definitions(*, include_global_sidebar: bool = False) -> list[dict[str, Any]]:
    """Build the <=2 read-only MCP tool schemas (`aux_pane` default; opt-in `global`)."""
    entrypoints: list[dict[str, Any]] = [
        {"type": "aux_pane", "title": DASHBOARD_TITLE},
    ]
    if include_global_sidebar:
        entrypoints.append({"type": "global", "title": DASHBOARD_TITLE})

    return [
        {
            "name": "studio_dashboard",
            "title": DASHBOARD_TITLE,
            "description": "Open read-only Foundry Mission Control dashboard.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "tab": {"type": "string", "enum": ["overview", "plans", "radar", "health"]},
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
            "title": "Foundry Pulse",
            "description": "Refresh read-only Foundry Mission Control data.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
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

SECRET_SCRUB_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:sk|rk|pk)-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[REDACTED_JWT]"),
    (re.compile(r"\b(?:postgres(?:ql)?|mysql|redis|mongodb(?:\+srv)?)://[^\s\"'`]+", re.I), "[REDACTED_DB_URL]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+"), "/home/[USER]"),
)


# --- Public API ---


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


def scrub_sensitive_text(
    text: str,
    *,
    username: str | None = None,
    hostname: str | None = None,
) -> str:
    """Redact personal usernames, non-generic hostnames, home paths, emails, and credentials."""
    if not text:
        return ""
    out = text
    for pattern, replacement in SECRET_SCRUB_PATTERNS:
        out = pattern.sub(replacement, out)

    live_user = (getpass.getuser() if username is None else username).strip()
    if len(live_user) >= 3 and live_user.lower() not in {"root", "user", "test", "demo"}:
        out = re.sub(rf"\b{re.escape(live_user)}\b", "[USER]", out, flags=re.I)

    live_host = (_detect_personal_hostname() if hostname is None else hostname).strip()
    short_host = live_host.split(".", 1)[0].strip()
    if len(short_host) >= 3 and short_host.lower() not in GENERIC_HOSTNAMES:
        out = re.sub(rf"\b{re.escape(short_host)}\b", "[HOST]", out, flags=re.I)
    return out


def load_app_html(plugin_root: Path | None = None, html_path: Path | None = None) -> str:
    """Load the self-contained MCP App HTML document from override env, explicit path, or bundle."""
    env_override = os.environ.get("STUDIO_MISSION_CONTROL_HTML", "").strip()
    target = (
        html_path
        if html_path is not None
        else (
            Path(env_override).expanduser()
            if env_override
            else (_resolve_plugin_root(plugin_root) / "mcp" / "mission_control_app.html")
        )
    )
    return target.read_text(encoding="utf-8")


def resolve_radar_cache_path(cache_path: Path | None = None) -> Path:
    """Resolve the local sidebar-title & archive cache path (overridable via FOUNDRY_RADAR_CACHE_PATH)."""
    if cache_path is not None:
        return cache_path.expanduser()
    env_override = os.environ.get("FOUNDRY_RADAR_CACHE_PATH", "").strip()
    if env_override:
        return Path(env_override).expanduser()
    return Path.home() / ".cache" / "foundry-radar-titles.json"


def collect_dashboard_snapshot(
    *,
    plugin_root: Path | None = None,
    foundry_root: Path | None = None,
    projects_root: Path | None = None,
    brain_root: Path | None = None,
    radar_cache_path: Path | None = None,
    project_filter: str | None = None,
    active_tab: str | None = None,
    conversation_id: str | None = None,
    plan_id: str | None = None,
    ls_conversations: list[dict[str, Any]] | None = None,
    now_ts: float | None = None,
) -> dict[str, Any]:
    """Collect a strictly read-only Studio Mission Control snapshot with private-repo redaction."""
    resolved_plugin = _resolve_plugin_root(plugin_root)
    resolved_foundry, resolved_projects = _resolve_studio_roots(
        resolved_plugin,
        foundry_root=foundry_root,
        projects_root=projects_root,
    )
    resolved_brain = _resolve_brain_root(brain_root)
    resolved_cache = resolve_radar_cache_path(radar_cache_path)
    ref_now = time.time() if now_ts is None else float(now_ts)

    private_names = _discover_private_projects(resolved_plugin, resolved_foundry, resolved_projects)
    projects = _scan_projects_desk(
        resolved_foundry,
        resolved_projects,
        private_names=private_names,
    )
    known_project_names = [p["name"] for p in projects]

    live_ls = ls_conversations if ls_conversations is not None else _try_list_ls_conversations()
    conversations, ls_connected, cache_loaded = _scan_brain_conversations(
        resolved_brain,
        known_projects=known_project_names,
        private_names=private_names,
        ls_conversations=live_ls,
        radar_cache_path=resolved_cache,
        detail_conversation_id=(conversation_id or "").strip() or None,
        now_ts=ref_now,
    )

    norm_filter = (project_filter or "").strip()
    if norm_filter and norm_filter.upper() != "ALL":
        filtered_convs = [c for c in conversations if c["project"].lower() == norm_filter.lower()]
        filtered_projects = [p for p in projects if p["name"].lower() == norm_filter.lower()]
    else:
        norm_filter = "ALL"
        filtered_convs = conversations
        filtered_projects = projects

    active_convs = [c for c in filtered_convs if not c.get("archived")]
    banner = _select_active_banner(active_convs)
    health = _scan_plugin_and_host_health(
        resolved_plugin,
        resolved_foundry,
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
    }

    selected_detail = None
    if conversation_id:
        cid = conversation_id.strip()
        selected_detail = next((c for c in conversations if c["conversation_id"] == cid), None)

    plans, active_plan = _collect_non_private_plans(
        resolved_brain,
        filtered_convs,
        selected_plan_id=(plan_id or "").strip() or None,
    )
    totals["plan_count"] = len(plans)

    raw_tab = (active_tab or "").strip().lower()
    if raw_tab == "desk":
        raw_tab = "overview"
    tab_choice = raw_tab if raw_tab in {"overview", "plans", "radar", "health"} else "overview"
    generated_iso = datetime.fromtimestamp(ref_now, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return {
        "generated_at": generated_iso,
        "selected_project": norm_filter,
        "active_tab": tab_choice,
        "available_projects": known_project_names,
        "banner": banner,
        "totals": totals,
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

    resolved_plugin = _resolve_plugin_root(plugin_root)
    plugin_meta = _read_json_dict(resolved_plugin / "plugin.json")
    server_version = str(plugin_meta.get("version") or "1.0.0")

    if method == "initialize":
        requested = str(params.get("protocolVersion") or "").strip()
        negotiated = requested if requested in SUPPORTED_MCP_VERSIONS else DEFAULT_MCP_PROTOCOL_VERSION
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
                        "name": DASHBOARD_TITLE,
                        "description": "Single-pane live Foundry Mission Control dashboard.",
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
        resolved_foundry, _ = _resolve_studio_roots(
            resolved_plugin,
            foundry_root=foundry_root,
            projects_root=projects_root,
        )
        sidebar_on, _ = _is_sidebar_shortcut_enabled(resolved_plugin, resolved_foundry)
        return _rpc_result(req_id, {"tools": build_tool_definitions(include_global_sidebar=sidebar_on)})

    if method == "tools/call":
        tool_name = str(params.get("name") or "").strip()
        raw_args = params.get("arguments")
        args = raw_args if isinstance(raw_args, dict) else {}
        if tool_name not in {"studio_dashboard", "studio_pulse"}:
            return _rpc_error(req_id, -32602, f"Unknown tool: {tool_name}")

        snapshot = collect_dashboard_snapshot(
            plugin_root=resolved_plugin,
            foundry_root=foundry_root,
            projects_root=projects_root,
            brain_root=brain_root,
            radar_cache_path=radar_cache_path,
            project_filter=str(args.get("project") or "") or None,
            active_tab=str(args.get("tab") or "") or None,
            conversation_id=str(args.get("conversation_id") or "") or None,
            plan_id=str(args.get("plan_id") or "") or None,
            now_ts=now_ts,
        )
        t = snapshot["totals"]
        summary = (
            f"{DASHBOARD_TITLE} ({snapshot['selected_project']}): "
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
                if (r := handle_jsonrpc_message(item if isinstance(item, dict) else {})) is not None
            ]
            if batch_out:
                _write_frame(writer, batch_out, use_headers=use_headers)
            continue

        response = handle_jsonrpc_message(parsed if isinstance(parsed, dict) else {})
        if response is not None:
            _write_frame(writer, response, use_headers=use_headers)


# --- Helpers ---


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


def _detect_personal_hostname() -> str:
    raw = socket.gethostname().strip()
    if not raw:
        try:
            raw = Path("/etc/hostname").read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return ""
    short = raw.split(".", 1)[0].strip()
    if len(short) < 3 or short.lower() in GENERIC_HOSTNAMES:
        return ""
    return short


def _read_json_dict(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _resolve_plugin_root(plugin_root: Path | None = None) -> Path:
    if plugin_root is not None:
        return plugin_root.expanduser().resolve()
    env_root = os.environ.get("PLUGIN_ROOT", "").strip()
    if env_root:
        return Path(env_root).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def _resolve_brain_root(brain_root: Path | None = None) -> Path:
    if brain_root is not None:
        return brain_root.expanduser().resolve()
    env_brain = os.environ.get("ANTIGRAVITY_BRAIN_ROOT", "").strip()
    if env_brain:
        return Path(env_brain).expanduser().resolve()
    app_data = os.environ.get("ANTIGRAVITY_APP_DATA_DIR", "").strip()
    if app_data:
        return Path(app_data).expanduser().resolve() / "brain"
    return Path.home() / ".gemini" / "antigravity" / "brain"


def _resolve_studio_roots(
    plugin_root: Path,
    *,
    foundry_root: Path | None = None,
    projects_root: Path | None = None,
) -> tuple[Path | None, Path | None]:
    res_foundry = foundry_root.expanduser().resolve() if foundry_root is not None else None
    res_projects = projects_root.expanduser().resolve() if projects_root is not None else None

    env_foundry = os.environ.get("STUDIO_FOUNDRY_ROOT", "").strip()
    if res_foundry is None and env_foundry:
        res_foundry = Path(env_foundry).expanduser().resolve()

    env_projects = os.environ.get("STUDIO_PROJECTS_ROOT", "").strip()
    if res_projects is None and env_projects:
        res_projects = Path(env_projects).expanduser().resolve()

    if res_foundry is None:
        if plugin_root.parent.name == "standards" and (plugin_root.parent.parent / "registry" / "ecosystem.md").is_file():
            res_foundry = plugin_root.parent.parent
        else:
            agents_md = plugin_root / "rules" / "AGENTS.md"
            if agents_md.is_file():
                txt = agents_md.read_text(encoding="utf-8", errors="replace")
                m = re.search(
                    r"Maintained (?:in `([^`]+)/standards/[^`/]+/?`|inside Foundry \(`([^`]+)`\))",
                    txt,
                )
                if m:
                    raw_match = m.group(1) or m.group(2) or ""
                    candidate = Path(os.path.expandvars(raw_match)).expanduser()
                    if candidate.is_dir():
                        res_foundry = candidate.resolve()

    if res_projects is None and res_foundry is not None:
        cfg = _read_json_dict(res_foundry / "foundry.config.json")
        cfg_proj = str(cfg.get("projects_root") or "").strip()
        if cfg_proj:
            cand_proj = Path(os.path.expandvars(cfg_proj)).expanduser()
            res_projects = cand_proj.resolve() if cand_proj.exists() else res_foundry.parent
        else:
            res_projects = res_foundry.parent
    if res_foundry is None and res_projects is not None and (res_projects / "Foundry").is_dir():
        res_foundry = (res_projects / "Foundry").resolve()
    return res_foundry, res_projects


def _is_sidebar_shortcut_enabled(plugin_root: Path, foundry_root: Path | None) -> tuple[bool, str]:
    env_val = os.environ.get("STUDIO_DASHBOARD_SIDEBAR", "").strip().lower()
    if env_val in {"1", "true", "yes", "on"}:
        return True, "env:STUDIO_DASHBOARD_SIDEBAR"
    candidates: list[Path] = []
    if foundry_root is not None:
        candidates.append(foundry_root / "foundry.config.json")
    candidates.append(plugin_root / "foundry.config.json")
    for cfg_path in candidates:
        cfg = _read_json_dict(cfg_path)
        if cfg.get("sidebar_dashboard_shortcut") is True:
            return True, "foundry.config.json"
    return False, "off"


def _is_private_agent_charter(agent_txt: str) -> bool:
    """Return True strictly when the License / License Policy bullet declares a private/proprietary repo."""
    match = LICENSE_LINE_RE.search(agent_txt)
    if not match:
        return False
    lic_val = match.group(1).strip()
    if re.search(r"\binternal\b", lic_val, re.I):
        return False
    return bool(re.search(r"\b(?:proprietary|private)\b|closed-source", lic_val, re.I))


def _discover_private_projects(
    plugin_root: Path,
    foundry_root: Path | None,
    projects_root: Path | None,
) -> set[str]:
    private_set: set[str] = set()
    for manifest_path in (
        plugin_root / "skills" / "upgrade-project" / "bundle" / "manifest.json",
        (foundry_root / "foundry.config.json") if foundry_root is not None else None,
    ):
        if manifest_path is None:
            continue
        manifest_data = _read_json_dict(manifest_path)
        for item in manifest_data.get("private_projects") or []:
            if isinstance(item, str) and item.strip():
                private_set.add(item.strip())

    for md_candidate in (
        (foundry_root / "registry" / "ecosystem.md") if foundry_root else None,
        plugin_root / "rules" / "AGENTS.md",
    ):
        if md_candidate is None or not md_candidate.is_file():
            continue
        for line in md_candidate.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("| **`"):
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if (
                len(cols) >= 3
                and not re.search(r"\binternal\b", cols[2], re.I)
                and re.search(r"\b(?:private|proprietary)\b|closed-source", cols[2], re.I)
            ):
                m_name = re.match(r"^\*\*`([^`]+)`\*\*", cols[0])
                if m_name:
                    private_set.add(m_name.group(1).strip())

    if projects_root is not None and projects_root.is_dir():
        try:
            entries = sorted(p for p in projects_root.iterdir() if p.is_dir() and not p.name.startswith("."))
        except OSError:
            entries = []
        for pdir in entries:
            if pdir.name in IGNORED_PROJECT_DIRS:
                continue
            agent_md = pdir / ".agents" / "rules" / "agent.md"
            if agent_md.is_file():
                try:
                    atxt = agent_md.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    atxt = ""
                if _is_private_agent_charter(atxt):
                    private_set.add(pdir.name)

    if foundry_root is not None:
        private_set.discard(foundry_root.name)
    private_set.discard("Foundry")
    return private_set


def _parse_registry_project_names(foundry_root: Path | None) -> list[str]:
    if foundry_root is None:
        return []
    reg = foundry_root / "registry" / "ecosystem.md"
    if not reg.is_file():
        return []
    names: list[str] = []
    in_active = False
    for line in reg.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip().startswith("## "):
            in_active = "Active Projects" in line
            continue
        if in_active and line.startswith("| **`"):
            m = re.match(r"^\|\s*\*\*`([^`]+)`\*\*", line)
            if m:
                name = m.group(1).strip()
                if name and name not in names:
                    names.append(name)
    return names


def _count_ledger_items(path: Path, *, max_titles: int = 2) -> tuple[int, list[str]]:
    if not path.is_file():
        return 0, []
    titles: list[str] = []
    count = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.match(r"^\s*-\s*\[\s\]", line):
            count += 1
            if len(titles) < max_titles:
                m_bold = re.search(r"\*\*([^*]+)\*\*", line)
                raw_title = m_bold.group(1).strip() if m_bold else re.sub(r"^\s*-\s*\[\s\]\s*", "", line).strip()
                if raw_title:
                    titles.append(_truncate(scrub_sensitive_text(raw_title), 90))
    return count, titles


def _extract_checkbox_title(line: str) -> str:
    m_bold = re.search(r"\*\*([^*]+)\*\*", line)
    raw = m_bold.group(1).strip() if m_bold else re.sub(r"^\s*-\s*\[[ xX]\]\s*", "", line).strip()
    return _truncate(scrub_sensitive_text(raw), 96) if raw else ""


def _parse_todo_roadmap(todo_path: Path) -> dict[str, Any]:
    """Parse TODO.md into shipped/open milestone counts and bounded Now/Epics highlights."""
    empty = {
        "shipped": 0,
        "open": 0,
        "total": 0,
        "progress_pct": 0.0,
        "now": [],
        "epics": [],
    }
    if not todo_path.is_file():
        return empty
    try:
        lines = todo_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return empty

    section = "header"
    in_done_details = False
    seen_archive_sep = False
    now_items: list[str] = []
    epic_items: list[str] = []
    open_count = 0
    shipped_count = 0

    for line in lines:
        stripped = line.strip()
        low = stripped.lower()
        if stripped.startswith("## "):
            in_done_details = False
            seen_archive_sep = False
            if "now" in low:
                section = "now"
            elif "later" in low or "epic" in low:
                section = "epics"
            elif "done" in low or "shipped" in low:
                section = "done"
            elif "parked" in low:
                section = "parked"
            else:
                section = "other"
            continue
        if stripped.startswith("### "):
            if section in {"epics", "other"} and "epic" in low:
                section = "epics"
            continue

        if section == "parked":
            continue

        if section == "done":
            if "<details" in low:
                in_done_details = True
                seen_archive_sep = False
                continue
            if "</details>" in low:
                in_done_details = False
                seen_archive_sep = False
                continue
            if re.match(r"^\s*-\s*\[[xX]\]", line):
                shipped_count += 1
                continue
            if in_done_details and stripped.startswith("|") and stripped.endswith("|"):
                if re.match(r"^\|\s*:?-{3,}", stripped):
                    seen_archive_sep = True
                elif seen_archive_sep:
                    shipped_count += 1
            continue

        if re.match(r"^\s*-\s*\[\s\]", line):
            open_count += 1
            title = _extract_checkbox_title(line)
            if title:
                if section in {"now", "header"}:
                    if len(now_items) < 6:
                        now_items.append(title)
                else:
                    if len(epic_items) < 6:
                        epic_items.append(title)
        elif re.match(r"^\s*-\s*\[[xX]\]", line):
            shipped_count += 1

    total = shipped_count + open_count
    pct = round((shipped_count / total) * 100.0, 1) if total > 0 else 0.0
    return {
        "shipped": shipped_count,
        "open": open_count,
        "total": total,
        "progress_pct": pct,
        "now": now_items,
        "epics": epic_items,
    }


def _read_handoff_summary(handoff_path: Path) -> str:
    """Return a single-line scrubbed summary from an active 03-Planning/HANDOFF.md."""
    if not handoff_path.is_file():
        return ""
    try:
        with handoff_path.open("rb") as handle:
            raw = handle.read(4096).decode("utf-8", errors="replace")
    except OSError:
        return ""
    lines = raw.splitlines()
    idx = 0
    if lines and lines[0].strip() == "---":
        idx = 1
        while idx < len(lines) and lines[idx].strip() != "---":
            idx += 1
        idx += 1
    for line in lines[idx:]:
        cleaned = line.strip().lstrip("#>-* ").strip()
        if not cleaned or cleaned.lower() in {"handoff", "session handoff", "---"}:
            continue
        return _truncate(scrub_sensitive_text(cleaned), 140)
    return "Active HANDOFF.md checkpoint"


def _read_bounded_ledger_markdown(path: Path, *, max_chars: int = LEDGER_CHAR_CAP) -> str:
    """Read a bounded, privacy-scrubbed Markdown snippet from a non-private .Development/ ledger."""
    if not path.is_file():
        return ""
    try:
        with path.open("rb") as handle:
            raw = handle.read(LEDGER_READ_CAP_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return ""

    out_lines: list[str] = []
    in_details = False
    for line in raw.splitlines():
        low = line.strip().lower()
        if low.startswith("<!--") and low.endswith("-->"):
            continue
        if "<details" in low:
            in_details = True
            continue
        if "</details>" in low:
            in_details = False
            continue
        if in_details:
            continue
        out_lines.append(scrub_sensitive_text(line))

    text = "\n".join(out_lines).strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit("\n", 1)[0].rstrip()
    return (cut or text[:max_chars].rstrip()) + "\n\n… *(truncated — open full file in Side Panel)*"


def _quick_git_clean(project_dir: Path) -> tuple[bool, int]:
    if not (project_dir / ".git").exists():
        return True, 0
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_dir), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=2,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            return True, 0
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        return len(lines) == 0, len(lines)
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        return True, 0


def _scan_projects_desk(
    foundry_root: Path | None,
    projects_root: Path | None,
    *,
    private_names: set[str],
) -> list[dict[str, Any]]:
    ordered_dirs: list[Path] = []
    seen_names: set[str] = set()

    if foundry_root is not None and foundry_root.is_dir():
        ordered_dirs.append(foundry_root)
        seen_names.add(foundry_root.name)

    reg_names = _parse_registry_project_names(foundry_root)
    if projects_root is not None and projects_root.is_dir():
        for name in reg_names:
            candidate = projects_root / name
            if candidate.is_dir() and name not in seen_names and name not in IGNORED_PROJECT_DIRS:
                ordered_dirs.append(candidate)
                seen_names.add(name)
        try:
            extra_dirs = sorted(p for p in projects_root.iterdir() if p.is_dir() and not p.name.startswith("."))
        except OSError:
            extra_dirs = []
        for pdir in extra_dirs:
            if pdir.name in seen_names or pdir.name in IGNORED_PROJECT_DIRS:
                continue
            if (pdir / ".Development").is_dir() or (pdir / ".agents").is_dir():
                ordered_dirs.append(pdir)
                seen_names.add(pdir.name)

    private_low = {n.lower() for n in private_names}
    rows: list[dict[str, Any]] = []
    for pdir in ordered_dirs:
        pname = pdir.name
        agent_md = pdir / ".agents" / "rules" / "agent.md"
        agent_txt = agent_md.read_text(encoding="utf-8", errors="replace") if agent_md.is_file() else ""
        is_private = (pname.lower() in private_low) or _is_private_agent_charter(agent_txt)
        if is_private:
            private_names.add(pname)
            private_low.add(pname.lower())

        dev_dir = pdir / ".Development"
        counts: dict[str, int] = {}
        highlights: list[str] = []
        bug_titles: list[str] = []
        for key, fname in DEV_LEDGERS:
            cnt, item_titles = _count_ledger_items(dev_dir / fname, max_titles=5 if key == "bugs" else 2)
            counts[key] = cnt
            if not is_private and key == "bugs":
                bug_titles = item_titles
            if not is_private and key in {"bugs", "todo"} and len(highlights) < 2:
                for title in item_titles:
                    if len(highlights) < 2:
                        highlights.append(title)

        todo_file = dev_dir / "TODO.md"
        todo_roadmap = _parse_todo_roadmap(todo_file)
        handoff_file = dev_dir / "03-Planning" / "HANDOFF.md"
        handoff_active = handoff_file.is_file()
        sync_data = _read_json_dict(pdir / ".agents" / ".foundry-sync.json")
        if pname == "Foundry" and not sync_data:
            standards_ver = "hq"
        else:
            standards_ver = str(sync_data.get("standards_version") or "unversioned")
        clean_tree, dirty_count = _quick_git_clean(pdir)

        if counts.get("bugs", 0) > 0:
            status = "WARN"
        elif not clean_tree:
            status = "DIRTY"
        else:
            status = "PASS"

        milestones = {
            "shipped": todo_roadmap["shipped"],
            "open": todo_roadmap["open"],
            "total": todo_roadmap["total"],
            "progress_pct": todo_roadmap["progress_pct"],
        }

        if is_private:
            top_focus = "Closed-source privacy airlock — counts & status only"
            safe_highlights: list[str] = []
            license_label = "Private"
            todo_uri: str | None = None
            safe_roadmap: dict[str, Any] = {
                "now": [],
                "epics": [],
                "bugs": [],
                "handoff_summary": "",
            }
            safe_ledgers: dict[str, str] = {
                "todo": "",
                "bugs": "",
                "friction": "",
                "debt": "",
                "handoff": "",
            }
        else:
            top_focus = highlights[0] if highlights else ("HANDOFF checkpoint active" if handoff_active else "Clean")
            safe_highlights = highlights
            if pname == "Foundry" or (foundry_root is not None and pdir == foundry_root):
                license_label = "Internal"
            else:
                lic_m = LICENSE_LINE_RE.search(agent_txt)
                raw_lic = lic_m.group(1).strip() if lic_m else ""
                short_lic = raw_lic.split("—", 1)[0].split("(", 1)[0].replace("*", "").replace("`", "").strip()
                cfg_lic = str(_read_json_dict(foundry_root / "foundry.config.json").get("default_license") or "").strip() if foundry_root else ""
                license_label = (short_lic[:20] if short_lic else cfg_lic) or "GPLv3"
            todo_uri = todo_file.resolve().as_uri() if todo_file.is_file() else None
            safe_roadmap = {
                "now": todo_roadmap["now"],
                "epics": todo_roadmap["epics"],
                "bugs": bug_titles,
                "handoff_summary": _read_handoff_summary(handoff_file) if handoff_active else "",
            }
            safe_ledgers = {
                "todo": _read_bounded_ledger_markdown(dev_dir / "TODO.md"),
                "bugs": _read_bounded_ledger_markdown(dev_dir / "Bug-Ledger.md"),
                "friction": _read_bounded_ledger_markdown(dev_dir / "Friction-Log.md"),
                "debt": _read_bounded_ledger_markdown(dev_dir / "Technical-Debt.md"),
                "handoff": _read_bounded_ledger_markdown(handoff_file) if handoff_active else "",
            }

        rows.append(
            {
                "name": pname,
                "is_private": is_private,
                "license": license_label,
                "status": status,
                "clean_tree": clean_tree,
                "dirty_count": dirty_count,
                "handoff_active": handoff_active,
                "standards_version": standards_ver,
                "counts": counts,
                "milestones": milestones,
                "roadmap": safe_roadmap,
                "ledgers": safe_ledgers,
                "top_focus": top_focus,
                "open_highlights": safe_highlights,
                "todo_uri": todo_uri,
            }
        )
    return rows


def _try_list_ls_conversations() -> list[dict[str, Any]] | None:
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    if not addr or not token:
        return None
    base = addr if addr.startswith(("http://", "https://")) else f"http://{addr}"
    url = f"{base.rstrip('/')}/product.v1.ConversationService/ListConversations"
    req = urllib.request.Request(
        url,
        data=json.dumps({"pageSize": 50, "includeArchived": False}).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": token,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
            data = json.loads(raw) if raw else {}
            convs = data.get("conversations")
            return [c for c in convs if isinstance(c, dict)] if isinstance(convs, list) else None
    except urllib.error.HTTPError as exc:
        exc.close()
        return None
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return None


def _read_bounded_jsonl_lines(path: Path, cap_bytes: int = TRANSCRIPT_READ_CAP_BYTES) -> list[str]:
    try:
        size = path.stat().st_size
        with path.open("rb") as handle:
            if size <= cap_bytes:
                raw = handle.read()
                return raw.decode("utf-8", errors="replace").splitlines()
            head = handle.read(32768).decode("utf-8", errors="replace").splitlines()
            handle.seek(max(0, size - (cap_bytes - 32768)))
            tail_raw = handle.read().decode("utf-8", errors="replace").splitlines()
            if tail_raw:
                tail_raw = tail_raw[1:]
            return head[:25] + tail_raw
    except OSError:
        return []


def _parse_iso_epoch(ts: Any) -> float | None:
    if not isinstance(ts, str) or not ts.strip():
        return None
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(cleaned).timestamp()
    except ValueError:
        return None


def _truncate(text: str, limit: int = 120) -> str:
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    return flat[: limit - 1] + "…"


def _load_radar_cache(cache_path: Path | None) -> tuple[dict[str, dict[str, Any]], bool]:
    if cache_path is None or not cache_path.is_file():
        return {}, False
    data = _read_json_dict(cache_path)
    raw_convs = data.get("conversations")
    if not isinstance(raw_convs, dict):
        return {}, False
    cleaned: dict[str, dict[str, Any]] = {}
    for cid, entry in raw_convs.items():
        if isinstance(cid, str) and isinstance(entry, dict):
            cleaned[cid] = entry
    return cleaned, True


def _find_latest_plan_artifact(conv_dir: Path | None) -> Path | None:
    if conv_dir is None or not conv_dir.is_dir():
        return None
    plans: list[tuple[float, str, Path]] = []
    try:
        for entry in conv_dir.iterdir():
            if not entry.is_file() or entry.name.startswith("."):
                continue
            if entry.name.startswith("implementation_plan") and entry.suffix.lower() == ".md":
                try:
                    mtime = entry.stat().st_mtime
                except OSError:
                    mtime = 0.0
                plans.append((mtime, entry.name, entry))
    except OSError:
        return None
    if not plans:
        return None
    plans.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return plans[0][2]


def _extract_plan_preview(plan_path: Path, *, max_chars: int = PLAN_PREVIEW_CHAR_CAP) -> dict[str, Any] | None:
    """Extract a scrubbed, bounded outline (title, headings, key bullets) from an implementation plan."""
    if not plan_path.is_file():
        return None
    try:
        with plan_path.open("rb") as handle:
            raw = handle.read(PLAN_READ_CAP_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return None

    title = ""
    outline_lines: list[str] = []
    in_fence = False
    for raw_line in raw.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue
        if stripped.startswith("# "):
            heading = scrub_sensitive_text(stripped[2:].strip())
            if not title:
                title = heading
            outline_lines.append(f"# {heading}")
        elif stripped.startswith("## ") or stripped.startswith("### "):
            outline_lines.append(scrub_sensitive_text(stripped))
        elif re.match(r"^(?:[-*+]|\d+\.)\s+", raw_line.lstrip()) and len(raw_line) - len(raw_line.lstrip()) <= 2:
            outline_lines.append(_truncate(scrub_sensitive_text(stripped), 160))

    if not outline_lines:
        fallback = scrub_sensitive_text(" ".join(raw.split()))
        if fallback:
            outline_lines.append(fallback)

    built: list[str] = []
    total_len = 0
    truncated = False
    for line in outline_lines:
        add_len = len(line) + (1 if built else 0)
        if total_len + add_len > max_chars:
            remaining = max_chars - total_len - (2 if built else 1)
            if remaining > 24:
                built.append(line[:remaining].rstrip() + "…")
            truncated = True
            break
        built.append(line)
        total_len += add_len

    safe_filename = scrub_sensitive_text(plan_path.name)
    return {
        "filename": safe_filename,
        "title": title or safe_filename,
        "outline": "\n".join(built),
        "uri": plan_path.resolve().as_uri(),
        "truncated": truncated,
    }


def _read_full_plan_markdown(plan_path: Path, *, max_chars: int = PLAN_FULL_CHAR_CAP) -> tuple[str, str, bool]:
    """Read a full scrubbed implementation plan bounded at max_chars, returning (title, content, truncated)."""
    try:
        with plan_path.open("rb") as handle:
            raw = handle.read(PLAN_READ_CAP_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return scrub_sensitive_text(plan_path.name), "", False

    title = ""
    scrubbed_lines: list[str] = []
    for line in raw.splitlines():
        clean_line = scrub_sensitive_text(line)
        if not title and clean_line.lstrip().startswith("# "):
            title = clean_line.lstrip()[2:].strip()
        scrubbed_lines.append(clean_line)

    full_text = "\n".join(scrubbed_lines).strip()
    truncated = len(full_text) > max_chars
    if truncated:
        cut = full_text[:max_chars].rsplit("\n", 1)[0].rstrip()
        full_text = (cut or full_text[:max_chars].rstrip()) + "\n\n… *(truncated — click Open Raw File for full plan)*"
    return (title or scrub_sensitive_text(plan_path.name)), full_text, truncated


def _collect_non_private_plans(
    brain_root: Path,
    conversations: list[dict[str, Any]],
    *,
    selected_plan_id: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Collect recent non-private implementation_plan_*.md history and render the selected/latest plan."""
    records: list[tuple[float, dict[str, Any], Path]] = []
    for conv in conversations:
        if conv.get("is_private"):
            continue
        cid = str(conv.get("conversation_id") or "").strip()
        if not cid or not UUID_DIR_RE.fullmatch(cid):
            continue
        conv_dir = brain_root / cid
        if not conv_dir.is_dir():
            continue
        try:
            entries = list(conv_dir.iterdir())
        except OSError:
            continue
        for entry in entries:
            if not entry.is_file() or entry.name.startswith("."):
                continue
            if not (entry.name.startswith("implementation_plan") and entry.suffix.lower() == ".md"):
                continue
            try:
                mtime = entry.stat().st_mtime
            except OSError:
                mtime = 0.0
            title = ""
            try:
                with entry.open("rb") as handle:
                    head = handle.read(2048).decode("utf-8", errors="replace")
                for ln in head.splitlines():
                    if ln.lstrip().startswith("# "):
                        title = _truncate(scrub_sensitive_text(ln.lstrip()[2:].strip()), 90)
                        break
            except OSError:
                pass
            safe_fname = scrub_sensitive_text(entry.name)
            updated_label = (
                datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
                if mtime > 0
                else ""
            )
            meta = {
                "plan_id": f"{cid}/{entry.name}",
                "conversation_id": cid,
                "conversation_title": conv["title"],
                "conversation_link": conv["link"],
                "project": conv["project"],
                "filename": safe_fname,
                "title": title or safe_fname,
                "uri": entry.resolve().as_uri(),
                "updated_at": updated_label,
                "updated_epoch": round(mtime, 3),
            }
            records.append((mtime, meta, entry))

    records.sort(key=lambda item: (item[0], item[1]["filename"]), reverse=True)
    capped = records[:MAX_PLAN_HISTORY]
    plan_list = [meta for _, meta, _ in capped]

    if not capped:
        return [], None

    chosen_meta, chosen_path = capped[0][1], capped[0][2]
    if selected_plan_id:
        for _, meta, path in capped:
            if meta["plan_id"] == selected_plan_id:
                chosen_meta, chosen_path = meta, path
                break

    full_title, full_content, truncated = _read_full_plan_markdown(chosen_path)
    active_plan = dict(chosen_meta)
    active_plan["title"] = full_title or chosen_meta["title"]
    active_plan["content"] = full_content
    active_plan["truncated"] = truncated
    return plan_list, active_plan


def _match_project_identifier(raw_id: str, known_lookup: dict[str, str], private_low: set[str]) -> str:
    cleaned = raw_id.strip().rstrip("/\\")
    if not cleaned:
        return ""
    low = cleaned.lower()
    if low in known_lookup:
        return known_lookup[low]
    if low in private_low:
        return known_lookup.get(low, cleaned)
    tail = re.split(r"[/\\]", cleaned)[-1].strip()
    if tail:
        tlow = tail.lower()
        if tlow in known_lookup:
            return known_lookup[tlow]
        if tlow in private_low:
            return known_lookup.get(tlow, tail)
    return ""


def _title_explicitly_targets_project(title: str, names_low: set[str], known_lookup: dict[str, str]) -> str:
    """Return project name only when a sidebar title explicitly belongs to that project."""
    stripped = title.strip()
    if not stripped:
        return ""
    for low_name in sorted(names_low, key=len, reverse=True):
        if not low_name:
            continue
        esc = re.escape(low_name)
        if re.search(rf"^\s*[\W_]*{esc}\b", stripped, re.I) or re.search(
            rf"(?:\bHub\b|\bForge\b|—|:|-)\s*{esc}\b",
            stripped,
            re.I,
        ):
            return known_lookup.get(low_name, low_name.capitalize())
    return ""


def _scan_brain_conversations(
    brain_root: Path,
    *,
    known_projects: list[str],
    private_names: set[str],
    ls_conversations: list[dict[str, Any]] | None,
    radar_cache_path: Path | None,
    detail_conversation_id: str | None,
    now_ts: float,
) -> tuple[list[dict[str, Any]], bool, bool]:
    ls_map: dict[str, dict[str, Any]] = {}
    ls_connected = ls_conversations is not None
    if ls_conversations:
        for item in ls_conversations:
            cid = str(item.get("id") or "").strip()
            if cid:
                ls_map[cid] = item

    radar_cache, cache_loaded = _load_radar_cache(radar_cache_path)

    candidates: list[tuple[float, str, Path | None]] = []
    seen_ids: set[str] = set()
    if brain_root.is_dir():
        try:
            subdirs = [p for p in brain_root.iterdir() if p.is_dir() and not p.name.startswith(".")]
        except OSError:
            subdirs = []
        for conv_dir in subdirs:
            if not UUID_DIR_RE.fullmatch(conv_dir.name):
                continue
            tpath = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
            if not tpath.is_file():
                continue
            try:
                mtime = tpath.stat().st_mtime
            except OSError:
                mtime = 0.0
            candidates.append((mtime, conv_dir.name, conv_dir))
            seen_ids.add(conv_dir.name)

    for cid, ls_obj in ls_map.items():
        if cid in seen_ids or not UUID_DIR_RE.fullmatch(cid):
            continue
        if brain_root.is_dir() and not (brain_root / cid / ".system_generated" / "logs" / "transcript.jsonl").is_file():
            continue
        state = ls_obj.get("state") if isinstance(ls_obj.get("state"), dict) else {}
        upd_ts = _parse_iso_epoch(state.get("updateTime")) or 0.0
        candidates.append((upd_ts, cid, None))

    candidates.sort(key=lambda item: item[0], reverse=True)
    known_lookup = {name.lower(): name for name in known_projects}
    private_low = {name.lower() for name in private_names}

    results: list[dict[str, Any]] = []
    active_added = 0
    archived_added = 0
    for mtime, cid, conv_dir in candidates[:MAX_BRAIN_SCAN_CANDIDATES]:
        ls_obj = ls_map.get(cid)
        cache_entry = radar_cache.get(cid)
        ann = (ls_obj.get("annotations") if isinstance(ls_obj, dict) else None) or {}
        if isinstance(ann, dict) and isinstance(ann.get("archived"), bool):
            is_archived = ann["archived"]
        elif isinstance(cache_entry, dict) and isinstance(cache_entry.get("archived"), bool):
            is_archived = cache_entry["archived"]
        else:
            is_archived = False

        is_target_detail = detail_conversation_id == cid
        if is_archived:
            if archived_added >= MAX_ARCHIVED_CONVERSATIONS and not is_target_detail:
                continue
        else:
            if active_added >= MAX_BRAIN_CONVERSATIONS and not is_target_detail:
                continue

        parsed = _inspect_single_conversation(
            cid,
            conv_dir=conv_dir,
            mtime=mtime,
            ls_obj=ls_obj,
            cache_entry=cache_entry,
            is_archived=is_archived,
            known_lookup=known_lookup,
            private_low=private_low,
            include_recent=is_target_detail,
            now_ts=now_ts,
        )
        results.append(parsed)
        if is_archived:
            archived_added += 1
        else:
            active_added += 1

    results.sort(
        key=lambda c: (
            1 if c["archived"] else 0,
            0 if c["pulse"] == "NEEDS_ALLOW" else (1 if c["pulse"] == "RUNNING" else 2),
            -float(c["updated_epoch"]),
        )
    )
    return results, ls_connected, cache_loaded


def _inspect_single_conversation(
    cid: str,
    *,
    conv_dir: Path | None,
    mtime: float,
    ls_obj: dict[str, Any] | None,
    cache_entry: dict[str, Any] | None,
    is_archived: bool,
    known_lookup: dict[str, str],
    private_low: set[str],
    include_recent: bool,
    now_ts: float,
) -> dict[str, Any]:
    artifact_names: list[str] = []
    if conv_dir is not None and conv_dir.is_dir():
        try:
            for entry in sorted(conv_dir.iterdir(), key=lambda p: p.name):
                if entry.is_file() and not entry.name.startswith("."):
                    artifact_names.append(entry.name)
        except OSError:
            pass

    plan_path = _find_latest_plan_artifact(conv_dir)
    tpath = (conv_dir / ".system_generated" / "logs" / "transcript.jsonl") if conv_dir is not None else None
    raw_lines = _read_bounded_jsonl_lines(tpath) if (tpath is not None and tpath.is_file()) else []

    step_count = 0
    error_steps = 0
    last_model = ""
    first_user_title = ""
    proj_scores: dict[str, int] = {}
    proj_order: dict[str, int] = {}
    has_plan_write = (plan_path is not None) or any(name.startswith("implementation_plan") for name in artifact_names)
    has_walkthrough = any(name.startswith("walkthrough") for name in artifact_names)
    has_workspace_edit = False
    post_plan_workspace_edit = False

    last_step_type = ""
    last_step_status = ""
    last_step_ts = mtime
    last_planner_tool_calls: list[dict[str, Any]] = []
    results_since_last_planner = 0
    last_planner_text = ""
    last_planner_requested_feedback = False
    recent_steps: list[dict[str, Any]] = []

    proj_path_re = re.compile(r"[/\\]Projects[/\\]([A-Za-z0-9._-]+)")
    cd_proj_re = re.compile(r"\bcd\s+['\"]?[^'\"\n]*[/\\]Projects[/\\]([A-Za-z0-9._-]+)")

    def _record_proj_signal(raw_name: str, weight: int) -> None:
        if not raw_name or raw_name in IGNORED_PROJECT_DIRS:
            return
        canonical = known_lookup.get(raw_name.lower(), raw_name)
        if canonical not in proj_order:
            proj_order[canonical] = len(proj_order)
        proj_scores[canonical] = proj_scores.get(canonical, 0) + weight

    for line in raw_lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue

        step_count += 1
        idx_val = obj.get("step_index")
        if isinstance(idx_val, int) and idx_val + 1 > step_count:
            step_count = idx_val + 1

        stype = str(obj.get("type") or "UNKNOWN")
        status = str(obj.get("status") or "DONE").upper()
        last_step_type = stype
        last_step_status = status

        parsed_ts = _parse_iso_epoch(obj.get("created_at"))
        if parsed_ts is not None:
            last_step_ts = max(last_step_ts, parsed_ts)

        model_val = obj.get("model")
        if isinstance(model_val, str) and model_val.strip():
            last_model = model_val.strip()

        exit_code = obj.get("exit_code")
        if (isinstance(exit_code, int) and exit_code != 0) or ("ERROR" in status):
            error_steps += 1

        line_weight = 5 if stype == "USER_INPUT" else 1
        for match_proj in proj_path_re.findall(line):
            _record_proj_signal(match_proj, line_weight)

        content_txt = str(obj.get("content") or obj.get("response") or obj.get("text") or "")
        if stype == "USER_INPUT" and content_txt.strip() and not first_user_title:
            cleaned_u = re.sub(r"<[^>]+>", " ", content_txt).strip()
            first_line = next((ln.strip() for ln in cleaned_u.splitlines() if ln.strip()), "")
            if first_line:
                first_user_title = _truncate(first_line, 64)

        if stype == "PLANNER_RESPONSE":
            tcalls = obj.get("tool_calls")
            last_planner_tool_calls = [tc for tc in tcalls if isinstance(tc, dict)] if isinstance(tcalls, list) else []
            results_since_last_planner = 0
            last_planner_text = content_txt
            last_planner_requested_feedback = False
            for tc in last_planner_tool_calls:
                tname = str(tc.get("name") or "")
                targs = tc.get("args") if isinstance(tc.get("args"), dict) else {}
                targs_str = json.dumps(targs)
                if tname in {"write_file", "edit_file"}:
                    target_path = str(targs.get("Path") or "")
                    for mp in proj_path_re.findall(target_path):
                        _record_proj_signal(mp, 6)
                    if "implementation_plan" in targs_str:
                        has_plan_write = True
                        if "true" in targs_str.lower():
                            last_planner_requested_feedback = True
                    elif "walkthrough" in targs_str:
                        has_walkthrough = True
                    elif "/brain/" not in targs_str:
                        has_workspace_edit = True
                        if has_plan_write:
                            post_plan_workspace_edit = True
                elif tname == "run_command":
                    cmdline = str(targs.get("CommandLine") or "")
                    for mp in cd_proj_re.findall(cmdline):
                        _record_proj_signal(mp, 5)
        elif stype != "USER_INPUT":
            results_since_last_planner += 1

        if include_recent:
            recent_steps.append(
                {
                    "step_index": idx_val if isinstance(idx_val, int) else step_count - 1,
                    "type": stype,
                    "status": status,
                    "snippet": _truncate(scrub_sensitive_text(content_txt), 110) if content_txt.strip() else "",
                }
            )
            if len(recent_steps) > 6:
                recent_steps.pop(0)

    ann = (ls_obj.get("annotations") if isinstance(ls_obj, dict) else None) or {}
    meta = (ls_obj.get("metadata") if isinstance(ls_obj, dict) else None) or {}
    state = (ls_obj.get("state") if isinstance(ls_obj, dict) else None) or {}
    raw_ls_title = str((ann.get("title") if isinstance(ann, dict) else "") or (state.get("summary") if isinstance(state, dict) else "") or "").strip()
    cached_title = str(cache_entry.get("title") or "").strip() if isinstance(cache_entry, dict) else ""
    sidebar_title = raw_ls_title or cached_title
    ls_run_state = str((state.get("runState") if isinstance(state, dict) else "") or "").strip()
    if isinstance(ann, dict) and isinstance(ann.get("pinned"), bool):
        pinned = ann["pinned"]
    elif isinstance(cache_entry, dict) and isinstance(cache_entry.get("pinned"), bool):
        pinned = cache_entry["pinned"]
    else:
        pinned = False

    explicit_pid = str(
        (meta.get("projectId") if isinstance(meta, dict) else "")
        or (cache_entry.get("project_id") if isinstance(cache_entry, dict) else "")
        or ""
    ).strip()
    detected_project = _match_project_identifier(explicit_pid, known_lookup, private_low)
    if not detected_project and proj_scores:
        detected_project = max(proj_scores, key=lambda name: (proj_scores[name], -proj_order[name]))
    if not detected_project and sidebar_title:
        detected_project = _title_explicitly_targets_project(
            sidebar_title,
            set(known_lookup.keys()) | private_low,
            known_lookup,
        )

    priv_from_title = _title_explicitly_targets_project(sidebar_title, private_low, known_lookup)
    if not priv_from_title and not detected_project:
        fallback_subject = sidebar_title or first_user_title
        for priv in private_low:
            if priv and re.search(rf"\b{re.escape(priv)}\b", fallback_subject, re.I):
                priv_from_title = known_lookup.get(priv, priv.capitalize())
                break

    if priv_from_title and not detected_project:
        detected_project = priv_from_title

    project_label = detected_project or "Studio"
    is_private = (project_label.lower() in private_low) or bool(priv_from_title)

    display_title = sidebar_title or first_user_title or f"Session {cid[:8]}"
    is_hub = any(display_title.strip().startswith(p) for p in PERMANENT_HUB_PREFIXES)
    is_done_title = display_title.strip().startswith(DONE_PREFIX)

    pulse, pulse_note = _classify_pulse(
        last_step_type=last_step_type,
        last_step_status=last_step_status,
        last_step_ts=last_step_ts,
        mtime=mtime,
        last_planner_tool_calls=last_planner_tool_calls,
        results_since_last_planner=results_since_last_planner,
        last_planner_text=last_planner_text,
        last_planner_requested_feedback=last_planner_requested_feedback,
        has_plan_write=has_plan_write,
        post_plan_workspace_edit=post_plan_workspace_edit,
        is_done_title=is_done_title,
        ls_run_state=ls_run_state,
        now_ts=now_ts,
    )

    if is_done_title or has_walkthrough:
        stage_pct, stage_label = 100, "4. Wrapup / Done"
    elif post_plan_workspace_edit or has_workspace_edit:
        stage_pct, stage_label = 75, "3. Build & Verify"
    elif has_plan_write:
        stage_pct, stage_label = 50, "2. Plan / Proceed Gate"
    else:
        stage_pct, stage_label = 25, "1. Recon / Discover"

    updated_epoch = max(mtime, last_step_ts)
    updated_str = (
        datetime.fromtimestamp(updated_epoch, tz=timezone.utc).strftime("%H:%M:%S")
        if updated_epoch > 0
        else "--:--:--"
    )

    if is_private:
        safe_title = f"{project_label} · Private Session"
        safe_artifacts: list[str] = []
        safe_note = "Closed-source privacy airlock: counts & pulse status only."
        safe_recent: list[dict[str, Any]] = []
        safe_has_plan = False
        safe_plan_filename = ""
        safe_plan_uri: str | None = None
        safe_plan_preview: dict[str, Any] | None = None
    else:
        safe_title = _truncate(scrub_sensitive_text(display_title), 72)
        safe_artifacts = [scrub_sensitive_text(a) for a in artifact_names[:6]]
        safe_note = scrub_sensitive_text(pulse_note)
        safe_recent = recent_steps if include_recent else []
        safe_has_plan = plan_path is not None
        safe_plan_filename = scrub_sensitive_text(plan_path.name) if plan_path is not None else ""
        safe_plan_uri = plan_path.resolve().as_uri() if plan_path is not None else None
        safe_plan_preview = (
            _extract_plan_preview(plan_path)
            if (include_recent and plan_path is not None)
            else None
        )

    return {
        "conversation_id": cid,
        "link": f"conversation://{cid}",
        "markdown_pill": f"[{safe_title}](conversation://{cid})",
        "project": project_label,
        "is_private": is_private,
        "archived": is_archived,
        "is_control_hub": is_hub,
        "pinned": pinned or is_hub,
        "title": safe_title,
        "pulse": pulse,
        "pulse_note": safe_note,
        "stage_pct": stage_pct,
        "stage_label": stage_label,
        "step_count": step_count,
        "error_steps": error_steps,
        "model": last_model or "default",
        "artifact_count": len(artifact_names),
        "artifacts": safe_artifacts,
        "has_plan": safe_has_plan,
        "plan_filename": safe_plan_filename,
        "plan_uri": safe_plan_uri,
        "plan_preview": safe_plan_preview,
        "recent_steps": safe_recent,
        "updated_at": updated_str,
        "updated_epoch": round(updated_epoch, 3),
    }


def _classify_pulse(
    *,
    last_step_type: str,
    last_step_status: str,
    last_step_ts: float,
    mtime: float,
    last_planner_tool_calls: list[dict[str, Any]],
    results_since_last_planner: int,
    last_planner_text: str,
    last_planner_requested_feedback: bool,
    has_plan_write: bool,
    post_plan_workspace_edit: bool,
    is_done_title: bool,
    ls_run_state: str,
    now_ts: float,
) -> tuple[str, str]:
    if last_step_status in WAITING_STATUSES:
        return "NEEDS_ALLOW", f"Step waiting on user permission ({last_step_status})"

    elapsed = max(0.0, now_ts - max(last_step_ts, mtime))
    pending_calls = len(last_planner_tool_calls) > results_since_last_planner

    if pending_calls:
        names = [str(tc.get("name") or "") for tc in last_planner_tool_calls]
        args_blob = json.dumps([tc.get("args") for tc in last_planner_tool_calls])
        needs_gate = (
            "ask_question" in names
            or bool(re.search(r'"BypassSandbox"\s*:\s*(?:true|"true")', args_blob, re.I))
        )
        if needs_gate and elapsed >= 1.0:
            return "NEEDS_ALLOW", f"Waiting on user Allow / input ({', '.join(names[:2])})"
        if elapsed >= NEEDS_ALLOW_IDLE_SECS and ls_run_state != "RUN_STATE_IDLE":
            return "NEEDS_ALLOW", f"Pending tool execution > {int(NEEDS_ALLOW_IDLE_SECS)}s ({', '.join(names[:2])})"
        return "RUNNING", f"Executing tool batch ({', '.join(names[:2])})"

    if ls_run_state == "RUN_STATE_RUNNING":
        return "RUNNING", "Active turn in progress"

    if last_step_type and last_step_type != "PLANNER_RESPONSE":
        if ls_run_state == "RUN_STATE_IDLE" and elapsed > 30.0:
            return "IDLE", "Turn idle"
        if elapsed <= 60.0:
            return "RUNNING", f"Processing {last_step_type.lower()}"

    if (
        not is_done_title
        and has_plan_write
        and not post_plan_workspace_edit
        and not last_planner_tool_calls
        and (
            last_planner_requested_feedback
            or bool(re.search(r"/approve|\bProceed\b", last_planner_text))
        )
    ):
        return "NEEDS_ALLOW", "Plan artifact ready — waiting on Proceed or /approve"

    if elapsed <= ACTIVE_MTIME_WINDOW_SECS and last_planner_tool_calls:
        return "RUNNING", "Recent transcript activity"

    return "IDLE", "Completed / idle"


def _select_active_banner(conversations: list[dict[str, Any]]) -> dict[str, Any]:
    needs_allow = [c for c in conversations if c["pulse"] == "NEEDS_ALLOW"]
    running = [c for c in conversations if c["pulse"] == "RUNNING"]
    prioritized = needs_allow + running

    if prioritized:
        top = prioritized[0]
        return {
            "active": True,
            "pulse": top["pulse"],
            "conversation_id": top["conversation_id"],
            "link": top["link"],
            "markdown_pill": top["markdown_pill"],
            "project": top["project"],
            "title": top["title"],
            "model": top["model"],
            "step_count": top["step_count"],
            "stage_pct": top["stage_pct"],
            "stage_label": top["stage_label"],
            "note": top["pulse_note"],
            "running_count": len(running),
            "needs_allow_count": len(needs_allow),
        }

    return {
        "active": False,
        "pulse": "IDLE",
        "conversation_id": "",
        "link": "",
        "markdown_pill": "",
        "project": "Studio",
        "title": "All worker lanes idle — 0 chats waiting on Allow",
        "model": "-",
        "step_count": 0,
        "stage_pct": 100,
        "stage_label": "Idle",
        "note": "Open Overview, Plans, or Live Radar in the 4-tab Foundry Mission Control cockpit.",
        "running_count": 0,
        "needs_allow_count": 0,
    }


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scan_plugin_and_host_health(
    plugin_root: Path,
    foundry_root: Path | None,
    *,
    ls_connected: bool,
    cache_loaded: bool = False,
    brain_root: Path,
) -> dict[str, Any]:
    pjson = _read_json_dict(plugin_root / "plugin.json")
    pname = str(pjson.get("name") or plugin_root.name)
    pdisplay = str(pjson.get("displayName") or pname)
    pver = str(pjson.get("version") or "1.0.0")

    agents_md = plugin_root / "rules" / "AGENTS.md"
    agents_bytes = len(agents_md.read_bytes()) if agents_md.is_file() else 0
    headroom_bytes = MAX_RULE_BYTES - agents_bytes

    skills_dir = plugin_root / "skills"
    skill_count = len(list(skills_dir.glob("*/SKILL.md"))) if skills_dir.is_dir() else 0
    hooks_data = _read_json_dict(plugin_root / "hooks.json")
    hook_count = len(hooks_data)
    mcp_data = _read_json_dict(plugin_root / "mcp_config.json")
    mcp_servers = mcp_data.get("mcpServers") if isinstance(mcp_data.get("mcpServers"), dict) else {}
    mcp_count = len(mcp_servers)

    in_sync = True
    if foundry_root is not None:
        cfg = _read_json_dict(foundry_root / "foundry.config.json")
        if str(cfg.get("standards_scope") or "global").strip().lower() != "projects-only":
            plugins_base = Path(os.path.expandvars(str(cfg.get("plugins_dir") or "~/.gemini/config/plugins"))).expanduser()
            src_agents = foundry_root / "standards" / pname / "rules" / "AGENTS.md"
            dst_agents = plugins_base / pname / "rules" / "AGENTS.md"
            if src_agents.is_file() and dst_agents.is_file():
                in_sync = _sha256_bytes(src_agents) == _sha256_bytes(dst_agents)

    sidebar_enabled, sidebar_source = _is_sidebar_shortcut_enabled(plugin_root, foundry_root)
    active_tools = build_tool_definitions(include_global_sidebar=sidebar_enabled)
    model_tokens = estimate_tool_schema_tokens(active_tools, model_only=True)
    total_tokens = estimate_tool_schema_tokens(active_tools, model_only=False)

    tools_present = {tool: (shutil.which(tool) is not None) for tool in HOST_TOOLS}

    return {
        "plugin_name": pname,
        "plugin_display_name": pdisplay,
        "plugin_version": pver,
        "customization_link": f"customization://{plugin_root.name}",
        "agents_md_bytes": agents_bytes,
        "max_rule_bytes": MAX_RULE_BYTES,
        "phase_hold_bytes": PHASE_HOLD_RULE_BYTES,
        "headroom_bytes": headroom_bytes,
        "within_phase_hold": agents_bytes <= PHASE_HOLD_RULE_BYTES,
        "skill_count": skill_count,
        "hook_count": hook_count,
        "mcp_server_count": mcp_count,
        "in_sync": in_sync,
        "mcp_tool_count": len(active_tools),
        "model_visible_tool_count": 1,
        "model_schema_tokens": model_tokens,
        "total_schema_tokens": total_tokens,
        "schema_token_cap": SCHEMA_TOKEN_BUDGET_CAP,
        "sidebar_shortcut_enabled": sidebar_enabled,
        "sidebar_shortcut_source": sidebar_source,
        "radar_mode": (
            "Live LS + Zero-Prompt Brain"
            if ls_connected
            else (
                "Zero-Prompt Brain + Title Cache"
                if cache_loaded
                else "Zero-Prompt Brain Transcript Mode"
            )
        ),
        "brain_dir_exists": brain_root.is_dir(),
        "host_tools": tools_present,
    }


if __name__ == "__main__":
    sys.exit(serve_stdio())
