"""Cross-OS global plugin sync parity, project `.foundry-sync.json`, and PM handoff queueing."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from foundry_lib import MAX_RULE_BYTES

from . import HEADROOM_WARN_BYTES, atomic_write_text, sha256_file


def check_plugin_sync(
    src_agents_md: Path,
    installed_agents_md: Path,
    standards_scope: str = "global",
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "source_path": str(src_agents_md),
        "installed_path": str(installed_agents_md),
        "max_bytes": MAX_RULE_BYTES,
        "headroom_bytes": None,
        "low_headroom": False,
        "skill_count": 0,
        "mismatches": [],
        "skipped": False,
        "ok": False,
    }
    if not src_agents_md.is_file():
        result["error"] = "missing source AGENTS.md"
        return result
    src_bytes = src_agents_md.read_bytes()
    src_sha = hashlib.sha256(src_bytes).hexdigest()[:12]
    headroom_bytes = MAX_RULE_BYTES - len(src_bytes)
    result["source_bytes"] = len(src_bytes)
    result["source_sha256"] = src_sha
    result["within_cap"] = len(src_bytes) <= MAX_RULE_BYTES
    result["headroom_bytes"] = headroom_bytes
    result["low_headroom"] = headroom_bytes < HEADROOM_WARN_BYTES

    if standards_scope.strip().lower() == "projects-only":
        result["skipped"] = True
        result["reason"] = "standards_scope is 'projects-only'"
        result["installed_bytes"] = 0
        result["installed_sha256"] = "SKIPPED"
        result["match"] = True
        result["ok"] = result["within_cap"]
        return result

    if not installed_agents_md.is_file():
        result["installed_bytes"] = 0
        result["installed_sha256"] = "MISSING"
        result["match"] = False
        result["mismatches"] = ["rules/AGENTS.md"]
        return result
    dst_bytes = installed_agents_md.read_bytes()
    dst_sha = hashlib.sha256(dst_bytes).hexdigest()[:12]
    result["installed_bytes"] = len(dst_bytes)
    result["installed_sha256"] = dst_sha

    mismatches: list[str] = []
    skill_count = 0
    if src_sha != dst_sha:
        mismatches.append("rules/AGENTS.md")

    if src_agents_md.parent.name == "rules":
        src_plugin_dir = src_agents_md.parent.parent
        dst_plugin_dir = installed_agents_md.parent.parent
        src_plugin_json = src_plugin_dir / "plugin.json"
        if src_plugin_json.is_file():
            dst_plugin_json = dst_plugin_dir / "plugin.json"
            if not dst_plugin_json.is_file() or sha256_file(src_plugin_json) != sha256_file(dst_plugin_json):
                mismatches.append("plugin.json")

        src_skills = src_plugin_dir / "skills"
        dst_skills = dst_plugin_dir / "skills"
        if src_skills.is_dir():
            for s_file in sorted(p for p in src_skills.rglob("*") if p.is_file()):
                rel = s_file.relative_to(src_skills)
                if "__pycache__" in rel.parts or s_file.suffix == ".pyc":
                    continue
                if s_file.name == "SKILL.md":
                    skill_count += 1
                d_file = dst_skills / rel
                if not d_file.is_file() or sha256_file(s_file) != sha256_file(d_file):
                    mismatches.append(f"skills/{rel.as_posix()}")
        if dst_skills.is_dir():
            for d_file in sorted(p for p in dst_skills.rglob("*") if p.is_file()):
                rel = d_file.relative_to(dst_skills)
                if "__pycache__" in rel.parts or d_file.suffix == ".pyc":
                    continue
                if not src_skills.is_dir() or not (src_skills / rel).is_file():
                    mismatches.append(f"extra:skills/{rel.as_posix()}")

        for opt_json in ("hooks.json", "mcp_config.json"):
            s_opt = src_plugin_dir / opt_json
            d_opt = dst_plugin_dir / opt_json
            if s_opt.is_file():
                if not d_opt.is_file() or sha256_file(s_opt) != sha256_file(d_opt):
                    mismatches.append(opt_json)
            elif d_opt.is_file():
                mismatches.append(f"extra:{opt_json}")

        for sub_label in ("hooks", "mcp"):
            s_sub = src_plugin_dir / sub_label
            d_sub = dst_plugin_dir / sub_label
            if s_sub.is_dir():
                for sf in sorted(p for p in s_sub.rglob("*") if p.is_file()):
                    rel = sf.relative_to(s_sub)
                    if "__pycache__" in rel.parts or sf.suffix == ".pyc":
                        continue
                    df = d_sub / rel
                    if not df.is_file() or sha256_file(sf) != sha256_file(df):
                        mismatches.append(f"{sub_label}/{rel.as_posix()}")
            if d_sub.is_dir():
                for df in sorted(p for p in d_sub.rglob("*") if p.is_file()):
                    rel = df.relative_to(d_sub)
                    if "__pycache__" in rel.parts or df.suffix == ".pyc":
                        continue
                    if not s_sub.is_dir() or not (s_sub / rel).is_file():
                        mismatches.append(f"extra:{sub_label}/{rel.as_posix()}")

    result["skill_count"] = skill_count
    result["mismatches"] = mismatches
    result["match"] = (src_sha == dst_sha) and not mismatches
    result["ok"] = result["within_cap"] and result["match"]
    return result


def target_standards_version(foundry_root: Path, plugin_name: str) -> str:
    pjson = foundry_root / "standards" / plugin_name / "plugin.json"
    if pjson.is_file():
        try:
            data = json.loads(pjson.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("version"):
                return str(data["version"]).strip()
        except (OSError, json.JSONDecodeError):
            pass
    return "0.0.0"


def check_project_sync_state(
    project_name: str,
    project_dir: Path,
    foundry_root: Path,
    target_version: str,
) -> dict[str, Any]:
    sync_path = project_dir / ".agents" / ".foundry-sync.json"
    sync_data: dict[str, Any] = {}
    if sync_path.is_file():
        try:
            loaded = json.loads(sync_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                sync_data = loaded
        except (OSError, json.JSONDecodeError):
            sync_data = {}
    cur_ver = str(sync_data.get("standards_version") or "unversioned")
    desk_schema = int(sync_data.get("desk_schema") or 0) if isinstance(sync_data.get("desk_schema"), int) else 0
    applied = [str(x) for x in (sync_data.get("applied_handoffs") or [])]
    applied_set = set(applied)

    pending: list[str] = []
    handoffs_dir = foundry_root / ".Development" / "handoffs"
    if handoffs_dir.is_dir():
        proj_low = project_name.lower()
        for hfile in sorted(handoffs_dir.glob("*.md")):
            if hfile.name.lower() == "readme.md":
                continue
            raw = hfile.read_bytes()
            fm = _parse_handoff_frontmatter(raw.decode("utf-8", errors="replace"))
            fname_low = hfile.name.lower()
            target_attr = fm.get("project", "").lower()
            matched = (
                fname_low == "_all.md"
                or fname_low == f"{proj_low}.md"
                or fname_low == f"auto-audit-{proj_low}.md"
                or target_attr in ("all", "*", proj_low)
            )
            if not matched:
                continue
            hid = fm.get("id") or f"{hfile.stem}-{hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()[:8]}"
            if hid not in applied_set:
                pending.append(hid)

    return {
        "standards_version": cur_ver,
        "target_version": target_version,
        "desk_schema": desk_schema,
        "applied_handoffs": applied,
        "pending_handoffs": pending,
        "up_to_date": cur_ver == target_version and desk_schema >= 2 and not pending,
    }


def queue_audit_handoffs(
    foundry_root: Path,
    results: list[dict[str, Any]],
) -> dict[str, list[str]]:
    handoffs_dir = foundry_root / ".Development" / "handoffs"
    today = date.today().isoformat()
    written: list[str] = []
    cleared: list[str] = []
    skipped_applied: list[str] = []

    for r in results:
        name = str(r.get("name") or "")
        if not name:
            continue
        actionable = list(r.get("issues") or []) + [
            w for w in (r.get("warnings") or []) if not w.endswith("uncommitted file(s)")
        ]
        auto_file = handoffs_dir / f"auto-audit-{name}.md"
        if not actionable:
            if auto_file.is_file():
                auto_file.unlink()
                cleared.append(name)
            continue

        digest = hashlib.sha256("\n".join(sorted(actionable)).encode("utf-8")).hexdigest()[:8]
        hid = f"audit-{name.lower()}-{digest}"
        applied = set((r.get("sync") or {}).get("applied_handoffs") or [])
        if hid in applied:
            skipped_applied.append(name)
            continue

        bullets = "\n".join(f"- {item}" for item in actionable)
        body = (
            f"---\n"
            f"id: {hid}\n"
            f"project: {name}\n"
            f'title: "Foundry Portfolio Audit Alignment ({today})"\n'
            f"created: {today}\n"
            f"---\n\n"
            f"# Foundry Portfolio Audit Alignment — {name}\n\n"
            f"Generated automatically by Foundry's `audit-portfolio.py --queue-handoffs`.\n\n"
            f"## Items to Resolve\n\n"
            f"{bullets}\n"
        )
        atomic_write_text(auto_file, body)
        written.append(name)

    return {"written": written, "cleared": cleared, "skipped_applied": skipped_applied}


def _parse_handoff_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", text, re.S)
    if not match:
        return {}
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        if k.strip():
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta
