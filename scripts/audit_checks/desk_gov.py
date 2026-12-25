"""Cross-OS Desk v2 hygiene, `.agents/` governance, hooks, compiler lints, and storefront checks."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from . import (
    CANONICAL_SKILLS,
    DEV_LEDGERS,
    DEV_SUBDIRS,
    count_unfolded_done_items,
    extract_cmd_strings,
    is_ultra_thin_global_sync,
)


def check_hooks_json(project_dir: Path) -> dict[str, Any]:
    agents_dir = project_dir / ".agents"
    hooks_path = agents_dir / "hooks.json"
    if not hooks_path.is_file():
        if is_ultra_thin_global_sync(project_dir):
            return {"present": False, "global": True, "ok": True, "hook_count": 0, "issues": []}
        return {"present": False, "ok": False, "issues": ["missing .agents/hooks.json"]}
    issues: list[str] = []
    try:
        data = json.loads(hooks_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"present": True, "ok": False, "issues": [f"invalid JSON: {exc}"]}

    if not isinstance(data, dict):
        return {"present": True, "ok": False, "issues": ["root JSON value is not an object"]}
    if "hooks" in data:
        issues.append("legacy/invalid top-level 'hooks' wrapper key")

    for cmd in extract_cmd_strings(data):
        if ".agents/hooks/" in cmd.replace("\\", "/"):
            issues.append(f"broken relative path '.agents/hooks/' in command: {cmd}")
        m = re.search(r"(?:^|\s)(?:\./|\.\\)?(hooks[/\\][^\s\"']+)", cmd)
        if m:
            rel = m.group(1).replace("\\", "/")
            if not (agents_dir / rel).is_file():
                issues.append(f"missing referenced hook script: ./{rel}")
    return {"present": True, "ok": not issues, "hook_count": len(data), "issues": issues}


def check_compiler_lints(project_dir: Path) -> dict[str, Any]:
    checked: list[str] = []
    warnings: list[str] = []

    for rel in ("Cargo.toml", "daemon/Cargo.toml"):
        cargo = project_dir / rel
        if not cargo.is_file():
            continue
        checked.append(rel)
        txt = cargo.read_text(encoding="utf-8", errors="replace")
        missing: list[str] = []
        if "[workspace.lints.clippy]" not in txt and "[lints.clippy]" not in txt:
            missing.append("[workspace.lints.clippy]")
        if not re.search(r"(?m)^\s*unwrap_used\s*=", txt):
            missing.append("unwrap_used")
        if missing:
            warnings.append(f"{rel} missing compiler lint(s): {', '.join(missing)}")

    tsconfig = project_dir / "tsconfig.json"
    if tsconfig.is_file():
        checked.append("tsconfig.json")
        raw = tsconfig.read_text(encoding="utf-8", errors="replace")
        stripped = re.sub(r"(?m)//.*$", "", raw)
        missing_ts: list[str] = []
        if not re.search(r'"strict"\s*:\s*true\b', stripped):
            missing_ts.append("strict")
        if not re.search(r'"noUncheckedIndexedAccess"\s*:\s*true\b', stripped):
            missing_ts.append("noUncheckedIndexedAccess")
        if missing_ts:
            warnings.append(f"tsconfig.json missing compiler flag(s): {', '.join(missing_ts)}")

    return {
        "ok": not warnings,
        "checked": checked,
        "warnings": warnings,
    }


def check_governance_and_storefront(project_dir: Path, is_private: bool) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    agents_dir = project_dir / ".agents"

    has_arch = (agents_dir / "rules" / "architecture.md").is_file()
    if not has_arch:
        warnings.append("missing .agents/rules/architecture.md")

    placeholders: list[str] = []
    if agents_dir.is_dir():
        for root, _, files in os.walk(agents_dir):
            for fname in sorted(files):
                if not fname.endswith((".md", ".json")):
                    continue
                fpath = Path(root) / fname
                txt = fpath.read_text(encoding="utf-8", errors="replace")
                matches = re.findall(r"\{\{[A-Z0-9_]+\}\}", txt)
                if matches:
                    rel = fpath.relative_to(project_dir).as_posix()
                    placeholders.append(f"{rel}:{matches[0]}")
    if placeholders:
        issues.append(f"unreplaced placeholders in .agents/: {placeholders[:4]}")

    if is_ultra_thin_global_sync(project_dir):
        missing_skills: list[str] = []
    else:
        missing_skills = [
            s for s in CANONICAL_SKILLS if not (agents_dir / "skills" / s / "SKILL.md").is_file()
        ]
    if missing_skills:
        warnings.append(f"missing base skill(s): {', '.join(missing_skills)}")

    verify_skill = agents_dir / "skills" / "verify" / "SKILL.md"
    if verify_skill.is_file():
        vtxt = verify_skill.read_text(encoding="utf-8", errors="replace").lower()
        if "pillar f" not in vtxt:
            warnings.append("verify/SKILL.md missing Pillar F hygiene check")
        if "zero-leak" not in vtxt and "scrub_sensitive_text" not in vtxt:
            warnings.append("verify/SKILL.md missing Zero-Leak / scrub_sensitive_text check")

    triage_skill = agents_dir / "skills" / "triage" / "SKILL.md"
    if triage_skill.is_file():
        ttxt = triage_skill.read_text(encoding="utf-8", errors="replace").lower()
        if "--diagnostics" not in ttxt and "last-crash.log" not in ttxt:
            warnings.append("triage/SKILL.md missing Full-Loop diagnostics/logs-first check")

    wrapup_skill = agents_dir / "skills" / "wrapup" / "SKILL.md"
    if not is_private and wrapup_skill.is_file():
        wtxt = wrapup_skill.read_text(encoding="utf-8", errors="replace").lower()
        if "storefront" not in wtxt and "5-tab" not in wtxt:
            warnings.append("wrapup/SKILL.md missing Public Storefront / 5-Tab check")

    dev_dir = project_dir / ".Development"
    missing_ledgers = [f for f in DEV_LEDGERS if not (dev_dir / f).is_file()]
    missing_subdirs = [s for s in DEV_SUBDIRS if not (dev_dir / s).is_dir()]
    if missing_ledgers:
        warnings.append(f"missing .Development ledger(s): {', '.join(missing_ledgers)}")
    if missing_subdirs:
        warnings.append(f"missing .Development subfolder(s): {', '.join(missing_subdirs)}")

    for ledger in DEV_LEDGERS:
        lpath = dev_dir / ledger
        if not lpath.is_file():
            continue
        unfolded = count_unfolded_done_items(lpath.read_text(encoding="utf-8", errors="replace"))
        if unfolded > 8:
            warnings.append(f"{ledger} has {unfolded} unfolded Done items (>8; fold older entries into <details>)")

    triage_dir = dev_dir / "04-QA-Triage"
    if triage_dir.is_dir():
        lingering = sorted(p.name for p in triage_dir.iterdir() if p.is_file() and p.name != ".gitkeep")
        if lingering:
            warnings.append(f"04-QA-Triage/ has {len(lingering)} unarchived file(s): {', '.join(lingering[:3])}")

    missing_readme_bits: list[str] = []
    readme_polish_hints: list[str] = []
    if not is_private:
        readme = project_dir / "README.md"
        if not readme.is_file():
            warnings.append("missing README.md")
            missing_readme_bits.append("README.md")
        else:
            rtxt = readme.read_text(encoding="utf-8", errors="replace")
            if "flat-square" not in rtxt:
                missing_readme_bits.append("flat-square badges")
            if "diagnostics" not in rtxt.lower():
                missing_readme_bits.append("Diagnostics section")
            if missing_readme_bits:
                warnings.append(f"README.md storefront missing: {', '.join(missing_readme_bits)}")
            if not re.search(r"(?m)^\s*>\s*\[!(?:TIP|NOTE|IMPORTANT)\]", rtxt):
                readme_polish_hints.append("GitHub Alert (> [!TIP] / > [!NOTE])")
            if "<details>" not in rtxt.lower():
                readme_polish_hints.append("collapsed <details> section")

    return {
        "ok": not issues and not warnings,
        "has_architecture_md": has_arch,
        "unreplaced_placeholders": placeholders,
        "missing_skills": missing_skills,
        "missing_ledgers": missing_ledgers,
        "missing_subdirs": missing_subdirs,
        "missing_readme_bits": missing_readme_bits,
        "readme_polish_hints": readme_polish_hints,
        "issues": issues,
        "warnings": warnings,
    }
