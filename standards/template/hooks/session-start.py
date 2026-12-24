#!/usr/bin/env python3
"""Antigravity global SessionStart hook — Zero-Bloat High-Signal Workspace Pulse.

Pure Python 3 stdlib (zero external dependencies, zero studio-specific tokens).
Reads camelCase protojson on stdin, inspects only 3 high-signal local signals
(active HANDOFF.md, open Critical/High bugs in Bug-Ledger.md, and
.agents/.foundry-sync.json version drift against installed plugin.json), and
emits `{}` (zero token overhead) on clean workspaces or any error (fail-open).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

# --- Constants ---

DETAILS_RE = re.compile(r"<details\b.*?</details>", re.IGNORECASE | re.DOTALL)
DONE_HEADING_RE = re.compile(r"(?im)^##\s+.*?Done\b.*$")
UNCHECKED_RE = re.compile(r"^\s*-\s*\[\s\]")
CRIT_HIGH_RE = re.compile(r"(\[(?:Critical|High)\]|🔴|🟠)", re.IGNORECASE)
ACTIVE_TASK_RE = re.compile(r"(?im)^\s*(?:-\s*)?\*\*Active\s+Task[^*]*\*\*\s*:?\s*(.+)$")


# --- Helpers ---


def _resolve_workspace_root(payload: dict[str, Any]) -> Path | None:
    raw_cwd = str(payload.get("cwd") or "").strip()
    if not raw_cwd:
        ws_paths = payload.get("workspacePaths")
        if isinstance(ws_paths, list) and ws_paths:
            raw_cwd = str(ws_paths[0] or "").strip()
    if not raw_cwd:
        return None
    root = Path(raw_cwd).expanduser()
    return root if root.is_dir() else None


def _load_plugin_meta(plugin_dir: Path) -> tuple[str, str]:
    plugin_json = plugin_dir / "plugin.json"
    if not plugin_json.is_file():
        return ("standards", "")
    try:
        data = json.loads(plugin_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ("standards", "")
    if not isinstance(data, dict):
        return ("standards", "")
    name = str(data.get("name") or plugin_dir.name or "standards").strip()
    version = str(data.get("version") or "").strip()
    return (name, version)


def _check_handoff(workspace_root: Path) -> str | None:
    handoff_path = workspace_root / ".Development" / "03-Planning" / "HANDOFF.md"
    if not handoff_path.is_file():
        return None
    try:
        text = handoff_path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None
    if not text:
        return None
    match = ACTIVE_TASK_RE.search(text)
    if match:
        summary = " ".join(match.group(1).split())[:72]
        return f"Active HANDOFF.md ({summary}) — read .Development/03-Planning/HANDOFF.md first"
    return "Active HANDOFF.md — read .Development/03-Planning/HANDOFF.md first"


def _check_critical_high_bugs(workspace_root: Path) -> str | None:
    ledger_path = workspace_root / ".Development" / "Bug-Ledger.md"
    if not ledger_path.is_file():
        return None
    try:
        raw = ledger_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    stripped = DETAILS_RE.sub("", raw)
    done_match = DONE_HEADING_RE.search(stripped)
    active_section = stripped[: done_match.start()] if done_match else stripped
    open_crit_high = sum(
        1
        for line in active_section.splitlines()
        if UNCHECKED_RE.match(line) and CRIT_HIGH_RE.search(line)
    )
    if open_crit_high <= 0:
        return None
    noun = "bug" if open_crit_high == 1 else "bugs"
    return f"{open_crit_high} open Critical/High {noun} in .Development/Bug-Ledger.md"


def _check_sync_drift(workspace_root: Path, plugin_dir: Path) -> str | None:
    sync_path = workspace_root / ".agents" / ".foundry-sync.json"
    if not sync_path.is_file():
        return None
    plugin_name, installed_ver = _load_plugin_meta(plugin_dir)
    if not installed_ver:
        return None
    try:
        sync_data = json.loads(sync_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(sync_data, dict):
        return None
    project_ver = str(sync_data.get("standards_version") or "").strip()
    if not project_ver or project_ver == installed_ver:
        return None
    return (
        f"Standards drift: .agents/.foundry-sync.json v{project_ver} != "
        f"{plugin_name} v{installed_ver} (run /upgrade-project)"
    )


# --- Public API ---


def build_session_start_response(
    payload: dict[str, Any],
    *,
    plugin_dir: Path | None = None,
) -> dict[str, Any]:
    """Build a strict protojson SessionStart hook result from stdin payload."""
    workspace_root = _resolve_workspace_root(payload)
    if workspace_root is None:
        return {}

    resolved_plugin = plugin_dir
    if resolved_plugin is None:
        env_root = os.environ.get("PLUGIN_ROOT", "").strip()
        resolved_plugin = Path(env_root).expanduser() if env_root else Path(__file__).resolve().parent.parent

    alerts: list[str] = []
    for check in (
        _check_handoff(workspace_root),
        _check_critical_high_bugs(workspace_root),
        _check_sync_drift(workspace_root, resolved_plugin),
    ):
        if check:
            alerts.append(check)

    if not alerts:
        return {}

    message = "[Session Pulse] " + " | ".join(alerts)
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": message,
                }
            }
        ]
    }


def main() -> int:
    result: dict[str, Any] = {}
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        if isinstance(data, dict):
            result = build_session_start_response(data)
    except Exception:
        # Fail-open: SessionStart must never block conversation startup.
        result = {}
    sys.stdout.write(json.dumps(result) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
