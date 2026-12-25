"""Shared constants and pure helpers for cross-OS Antigravity-Foundry portfolio auditing."""

from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import tempfile
from pathlib import Path
from typing import Any

CANONICAL_SKILLS = ("approve", "build-install", "meta", "new-feature", "triage", "verify", "wrapup")
DEV_LEDGERS = ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md")
DEV_SUBDIRS = ("01-References", "02-Assets", "03-Planning", "04-QA-Triage", "05-Archive")
SCAN_SKIP_DIRS = {".git", "target", "node_modules", ".venv", "__pycache__", ".gradle", "build", "dist", ".svelte-kit"}
HEADROOM_WARN_BYTES = 1000
GENERIC_HOSTNAMES = {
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
    "macos",
    "darwin",
    "windows",
    "desktop",
    "laptop",
    "workstation",
    "server",
    "host",
    "machine",
    "sandbox",
    "container",
}


def detect_personal_hostname() -> str:
    """Return the local short hostname when non-generic and at least 3 characters."""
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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_cmd_strings(obj: Any) -> list[str]:
    cmds: list[str] = []
    if isinstance(obj, dict):
        if "command" in obj and isinstance(obj["command"], str):
            cmds.append(obj["command"])
        for val in obj.values():
            cmds.extend(extract_cmd_strings(val))
    elif isinstance(obj, list):
        for val in obj:
            cmds.extend(extract_cmd_strings(val))
    return cmds


def is_ultra_thin_global_sync(project_dir: Path) -> bool:
    sync_path = project_dir / ".agents" / ".foundry-sync.json"
    if not sync_path.is_file():
        return False
    try:
        data = json.loads(sync_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    if (project_dir / ".agents" / "rules" / "studio-standards.md").is_file():
        return False
    if str(data.get("standards_scope") or "global").strip().lower() == "projects-only":
        return False
    return isinstance(data.get("sync_schema"), int) and int(data["sync_schema"]) >= 2


def count_unchecked(path: Path) -> tuple[int | None, list[str], list[str]]:
    if not path.is_file():
        return None, [], []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    items = [line.strip() for line in lines if re.match(r"^\s*-\s*\[\s\]", line)]
    dups: list[str] = []
    if path.name == "TODO.md":
        seen: set[str] = set()
        for item in items:
            m = re.search(r"\*\*([^*]+)\*\*", item)
            key = m.group(1).strip().lower() if m else item[:40].lower()
            if key in seen:
                dups.append(key)
            seen.add(key)
    return len(items), items, dups


def count_unfolded_done_items(text: str) -> int:
    stripped = re.sub(r"<details\b.*?</details>", "", text, flags=re.I | re.S)
    m = re.search(r"(?m)^##\s+.*?Done\b.*$", stripped)
    if not m:
        return 0
    rest = stripped[m.end() :]
    next_sec = re.search(r"(?m)^##\s+", rest)
    section = rest[: next_sec.start()] if next_sec else rest
    return sum(1 for ln in section.splitlines() if re.match(r"^\s*-\s*\[[xX]\]", ln))


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
