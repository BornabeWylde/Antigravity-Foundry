"""Global plugin SSoT, host toolchain, per-project health, and installed skill discovery."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from . import (
    HOST_TOOLS,
    MAX_RULE_BYTES,
    PHASE_HOLD_RULE_BYTES,
    SCHEMA_TOKEN_BUDGET_CAP,
    is_auto_open_side_pane_enabled,
    is_sidebar_shortcut_enabled,
    read_json_dict,
)
from .ledgers import quick_git_clean

AGENT_V2_REQUIRED_FIELDS: tuple[tuple[str, str], ...] = (
    ("Stack Standard", r"(?m)^\s*-\s*\*\*Stack Standard:?\*\*:?\s*(.+)$"),
    ("Build", r"(?m)^\s*-\s*\*\*Build:?\*\*:?\s*(.+)$"),
    ("Verify", r"(?m)^\s*-\s*\*\*Verify:?\*\*:?\s*(.+)$"),
    ("Install", r"(?m)^\s*-\s*\*\*Install:?\*\*:?\s*(.+)$"),
    ("Diagnostics", r"(?m)^\s*-\s*\*\*Diagnostics:?\*\*:?\s*(.+)$"),
    ("License", r"(?m)^\s*-\s*\*\*License(?:\s+Policy)?:?\*\*:?\s*(.+)$"),
)


def scan_plugin_and_host_health(
    plugin_root: Path,
    foundry_root: Path | None,
    *,
    projects_root: Path | None = None,
    locked_project: str = "",
    active_tools: list[dict[str, Any]],
    model_tokens: int,
    total_tokens: int,
    ls_connected: bool,
    cache_loaded: bool = False,
    brain_root: Path,
) -> dict[str, Any]:
    """Collect global plugin SSoT byte/token budgets, host toolchains, installed skills, and project health."""
    pjson = read_json_dict(plugin_root / "plugin.json")
    pname = str(pjson.get("name") or plugin_root.name)
    pdisplay = str(pjson.get("displayName") or pname)
    pver = str(pjson.get("version") or "1.0.0")

    agents_md = plugin_root / "rules" / "AGENTS.md"
    agents_bytes = len(agents_md.read_bytes()) if agents_md.is_file() else 0
    headroom_bytes = MAX_RULE_BYTES - agents_bytes

    skills_dir = plugin_root / "skills"
    global_skills = sorted(p.parent.name for p in skills_dir.glob("*/SKILL.md")) if skills_dir.is_dir() else []
    skill_count = len(global_skills)
    hooks_data = read_json_dict(plugin_root / "hooks.json")
    hook_count = len(hooks_data)
    mcp_data = read_json_dict(plugin_root / "mcp_config.json")
    mcp_servers = mcp_data.get("mcpServers") if isinstance(mcp_data.get("mcpServers"), dict) else {}
    mcp_count = len(mcp_servers)

    in_sync = True
    if foundry_root is not None:
        cfg = read_json_dict(foundry_root / "foundry.config.json")
        if str(cfg.get("standards_scope") or "global").strip().lower() != "projects-only":
            plugins_base = Path(
                os.path.expandvars(str(cfg.get("plugins_dir") or "~/.gemini/config/plugins"))
            ).expanduser()
            src_agents = foundry_root / "standards" / pname / "rules" / "AGENTS.md"
            dst_agents = plugins_base / pname / "rules" / "AGENTS.md"
            if src_agents.is_file() and dst_agents.is_file():
                in_sync = _sha256_bytes(src_agents) == _sha256_bytes(dst_agents)

    sidebar_enabled, sidebar_source = is_sidebar_shortcut_enabled(plugin_root, foundry_root)
    auto_open_enabled, auto_open_source = is_auto_open_side_pane_enabled(plugin_root, foundry_root)
    tools_present = {tool: (shutil.which(tool) is not None) for tool in HOST_TOOLS}

    project_dir = (
        (projects_root / locked_project)
        if (locked_project and projects_root is not None and (projects_root / locked_project).is_dir())
        else None
    )
    installed_skills = discover_installed_skills(
        plugin_root=plugin_root,
        foundry_root=foundry_root,
        project_dir=project_dir,
    )
    project_health = (
        scan_single_project_health(project_dir, installed_plugin_version=pver, global_skills=set(global_skills))
        if project_dir is not None
        else None
    )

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
        "auto_open_side_pane": auto_open_enabled,
        "auto_open_side_pane_source": auto_open_source,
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
        "installed_skills": installed_skills,
        "project_health": project_health,
    }


def discover_installed_skills(
    *,
    plugin_root: Path,
    foundry_root: Path | None,
    project_dir: Path | None = None,
) -> list[str]:
    """Return sorted deduplicated skill names installed across global plugin, Foundry, and active workspace."""
    found: set[str] = set()
    roots = [
        plugin_root / "skills",
        (foundry_root / ".agents" / "skills") if foundry_root is not None else None,
        (foundry_root / "agents" / "skills") if foundry_root is not None else None,
        (project_dir / ".agents" / "skills") if project_dir is not None else None,
    ]
    for sroot in roots:
        if sroot is None or not sroot.is_dir():
            continue
        try:
            for sfile in sroot.glob("*/SKILL.md"):
                found.add(sfile.parent.name)
        except OSError:
            continue
    return sorted(found)


def scan_single_project_health(
    project_dir: Path,
    *,
    installed_plugin_version: str,
    global_skills: set[str],
) -> dict[str, Any]:
    """Collect `<Project>`-scoped health (`.foundry-sync.json`, `agent.md` Schema v2, `stack-*` skills, git)."""
    sync_data = read_json_dict(project_dir / ".agents" / ".foundry-sync.json")
    proj_ver = str(sync_data.get("standards_version") or "unversioned")
    sync_schema = int(sync_data.get("sync_schema") or 0) if isinstance(sync_data.get("sync_schema"), int) else 0
    desk_schema = int(sync_data.get("desk_schema") or 0) if isinstance(sync_data.get("desk_schema"), int) else 0
    version_aligned = proj_ver == installed_plugin_version

    agent_path = project_dir / ".agents" / "rules" / "agent.md"
    agent_bytes = len(agent_path.read_bytes()) if agent_path.is_file() else 0
    agent_txt = agent_path.read_text(encoding="utf-8", errors="replace") if agent_path.is_file() else ""
    missing_v2: list[str] = []
    declared_stacks: list[str] = []
    for label, pat in AGENT_V2_REQUIRED_FIELDS:
        m = re.search(pat, agent_txt)
        if not m or not m.group(1).strip() or "{{" in m.group(1):
            missing_v2.append(label)
        elif label == "Stack Standard":
            for tok in re.findall(r"\bstack-[a-z0-9-]+\b", m.group(1)):
                if tok not in declared_stacks:
                    declared_stacks.append(tok)

    if not declared_stacks and isinstance(sync_data.get("stack_standards"), list):
        for tok in sync_data["stack_standards"]:
            if isinstance(tok, str) and tok.strip() and tok.strip() not in declared_stacks:
                declared_stacks.append(tok.strip())

    stack_status = [
        {"name": st, "active": (st in global_skills) or (project_dir / ".agents" / "skills" / st / "SKILL.md").is_file()}
        for st in declared_stacks
    ]

    clean_tree, dirty_count = quick_git_clean(project_dir)
    branch, latest_tag = _quick_git_branch_and_tag(project_dir)

    return {
        "project": project_dir.name,
        "standards_version": proj_ver,
        "target_version": installed_plugin_version,
        "version_aligned": version_aligned,
        "sync_schema": sync_schema,
        "desk_schema": desk_schema,
        "agent_md_present": agent_path.is_file(),
        "agent_md_bytes": agent_bytes,
        "agent_md_budget": 3500,
        "agent_schema": 2 if (agent_path.is_file() and not missing_v2) else 1,
        "missing_v2_fields": missing_v2,
        "stack_skills": stack_status,
        "clean_tree": clean_tree,
        "dirty_count": dirty_count,
        "git_branch": branch,
        "latest_tag": latest_tag,
    }


# --- Helpers ---


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _quick_git_branch_and_tag(project_dir: Path) -> tuple[str, str]:
    if not (project_dir / ".git").exists():
        return "(no git)", ""
    branch = ""
    tag = ""
    try:
        bproc = subprocess.run(
            ["git", "-C", str(project_dir), "branch", "--show-current"],
            capture_output=True,
            text=True,
            timeout=2,
            encoding="utf-8",
            errors="replace",
        )
        if bproc.returncode == 0:
            branch = bproc.stdout.strip()
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        branch = ""
    try:
        tproc = subprocess.run(
            ["git", "-C", str(project_dir), "describe", "--tags", "--abbrev=0"],
            capture_output=True,
            text=True,
            timeout=2,
            encoding="utf-8",
            errors="replace",
        )
        if tproc.returncode == 0:
            tag = tproc.stdout.strip().splitlines()[0] if tproc.stdout.strip() else ""
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        tag = ""
    return branch or "HEAD", tag
