#!/usr/bin/env python3
"""Shared stdlib helpers for Antigravity-Foundry cross-OS scripts."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

MAX_RULE_BYTES = 24000
ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "description",
    "version",
    "author",
    "homepage",
    "repository",
    "logo",
    "suggestedPrompts",
    "disabled",
}
DEFAULT_IGNORED_DIRS = ["Foundry", "Clones", "Exports", "_Legacy"]
BUNDLE_SCHEMA = 2
SYNC_SCHEMA = 2
AGENT_SCHEMA = 2
DESK_SCHEMA = 2
UNIVERSAL_VSCODE_EXTENSIONS = [
    "editorconfig.editorconfig",
    "pkief.material-icon-theme",
    "usernamehw.errorlens",
    "bierner.markdown-preview-github-styles",
]
PROMOTED_SKILLS = [
    "approve",
    "build-install",
    "meta",
    "new-feature",
    "triage",
    "verify",
    "wrapup",
]
GLOBAL_HOOKS = [
    "dangerous-git.py",
    "scan-secrets-edit.py",
    "autoformat.py",
    "session-start.py",
]
CANONICAL_VERBATIM_HOOKS = ("dangerous-git.py", "scan-secrets-edit.py")
OPTIONAL_REFERENCE_TEMPLATES = [
    "01-References/Decisions.md",
    "01-References/Visual-Brand.md",
    "01-References/QA-Playbook.md",
]
STACK_VSCODE_MAP = {
    "stack-rust-gtk4": "rust-gtk4",
    "stack-rust-core": "rust-core",
    "stack-gnome-gjs": "gnome-gjs",
    "stack-web-ts": "web-ts",
    "stack-python": "python",
    "stack-go": "go",
    "stack-kotlin-android": "kotlin-android",
    "stack-flutter": "flutter",
    "stack-godot": "godot",
    "stack-lua-addon-mod": "lua-addon-mod",
    "stack-csharp-dotnet": "csharp-dotnet",
    "stack-cpp-native": "cpp-native",
    "stack-java-mod-jvm": "java-mod-jvm",
    "stack-infra-iac": "infra-iac",
}


def canonical_sha256_bytes(data: bytes) -> str:
    """Return SHA-256 hex after normalizing CRLF -> LF on text files."""
    if b"\x00" not in data[:4096]:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _discover_stack_skills(skills_root: Path) -> list[str]:
    if not skills_root.is_dir():
        return []
    return sorted(
        entry.name
        for entry in skills_root.iterdir()
        if entry.is_dir() and entry.name.startswith("stack-") and (
            (entry / "SKILL.md").is_file() or (entry / "SKILL.md.tmpl").is_file()
        )
    )


def _collect_canonical_hook_hashes(foundry_root: Path, plugin_dir: Path) -> dict[str, list[str]]:
    hashes: dict[str, set[str]] = {}
    for hook_name in CANONICAL_VERBATIM_HOOKS:
        found: set[str] = set()
        for root in (plugin_dir / "hooks", foundry_root / "templates" / "common" / "hooks"):
            candidate = root / hook_name
            if candidate.is_file():
                found.add(canonical_sha256_bytes(candidate.read_bytes()))
        if found:
            hashes[hook_name] = found
    return {k: sorted(v) for k, v in sorted(hashes.items())}


def _collect_stack_vscode_profiles(baselines_src: Path) -> dict[str, list[str]]:
    profiles: dict[str, list[str]] = {}
    vscode_dir = baselines_src / "vscode"
    if not vscode_dir.is_dir():
        return profiles
    for profile_dir in sorted(p for p in vscode_dir.iterdir() if p.is_dir()):
        ext_file = profile_dir / "extensions.json"
        if not ext_file.is_file():
            continue
        try:
            loaded = json.loads(ext_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        recs = loaded.get("recommendations") if isinstance(loaded, dict) else None
        if isinstance(recs, list):
            profiles[profile_dir.name] = [str(item) for item in recs if isinstance(item, str)]
    return profiles


def build_upgrade_bundle(
    foundry_root: Path,
    plugin_dir: Path,
    private_projects: list[str] | set[str] | None = None,
    standards_scope: str = "global",
) -> dict[str, Any] | None:
    """Build skills/upgrade-project/bundle/ atomically from templates/common, baselines, and handoffs."""
    skill_dir = plugin_dir / "skills" / "upgrade-project"
    if not skill_dir.is_dir():
        return None

    plugin_json_path = plugin_dir / "plugin.json"
    plugin_data: dict[str, Any] = {}
    if plugin_json_path.is_file():
        try:
            loaded = json.loads(plugin_json_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                plugin_data = loaded
        except (OSError, json.JSONDecodeError):
            plugin_data = {}
    plugin_name = str(plugin_data.get("name") or plugin_dir.name)
    plugin_version = str(plugin_data.get("version") or "1.0.0")

    staging = skill_dir / ".bundle.staging"
    backup = skill_dir / ".bundle.old"
    target = skill_dir / "bundle"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True, exist_ok=True)

    templates_manifest: dict[str, str] = {}
    tmpl_src = foundry_root / "templates" / "common"
    if tmpl_src.is_dir():
        for src_file in sorted(p for p in tmpl_src.rglob("*") if p.is_file()):
            rel = src_file.relative_to(tmpl_src)
            if "__pycache__" in rel.parts or src_file.suffix == ".pyc":
                continue
            rel_posix = rel.as_posix()
            if rel.parts[0] == "skills" and src_file.name == "SKILL.md":
                dst_rel = f"{rel_posix}.tmpl"
            elif rel.parts[0] == "development" and src_file.suffix == ".md":
                dst_rel = f"{rel_posix}.tmpl"
            else:
                dst_rel = rel_posix
            dst_file = staging / "templates" / dst_rel
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            data = src_file.read_bytes()
            dst_file.write_bytes(data)
            if dst_file.suffix == ".py" and os.name != "nt":
                os.chmod(dst_file, 0o755)
            templates_manifest[dst_rel] = canonical_sha256_bytes(data)

    baselines_manifest: dict[str, str] = {}
    baselines_src = foundry_root / "templates" / "baselines"
    if baselines_src.is_dir():
        for src_file in sorted(p for p in baselines_src.rglob("*") if p.is_file()):
            rel = src_file.relative_to(baselines_src)
            if "__pycache__" in rel.parts or src_file.suffix == ".pyc":
                continue
            rel_posix = rel.as_posix()
            dst_file = staging / "baselines" / rel_posix
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            data = src_file.read_bytes()
            dst_file.write_bytes(data)
            baselines_manifest[rel_posix] = canonical_sha256_bytes(data)

    handoffs_list: list[str] = []
    handoffs_src = foundry_root / ".Development" / "handoffs"
    if handoffs_src.is_dir():
        for hfile in sorted(handoffs_src.glob("*.md")):
            if hfile.name.lower() == "readme.md":
                continue
            dst_h = staging / "handoffs" / hfile.name
            dst_h.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(hfile, dst_h)
            handoffs_list.append(hfile.name)

    vscode_profiles = _collect_stack_vscode_profiles(baselines_src)
    dynamic_stack_map = dict(STACK_VSCODE_MAP)
    for profile_name in vscode_profiles:
        if profile_name != "default":
            dynamic_stack_map.setdefault(f"stack-{profile_name}", profile_name)

    manifest: dict[str, Any] = {
        "schema": BUNDLE_SCHEMA,
        "sync_schema": SYNC_SCHEMA,
        "agent_schema": AGENT_SCHEMA,
        "standards_plugin": plugin_name,
        "standards_version": plugin_version,
        "standards_scope": standards_scope,
        "desk_schema": DESK_SCHEMA,
        "universal_vscode_extensions": list(UNIVERSAL_VSCODE_EXTENSIONS),
        "private_projects": sorted(set(private_projects or [])),
        "global_promoted_skills": list(PROMOTED_SKILLS),
        "global_hooks": list(GLOBAL_HOOKS),
        "canonical_hook_hashes": _collect_canonical_hook_hashes(foundry_root, plugin_dir),
        "available_stack_skills": _discover_stack_skills(plugin_dir / "skills"),
        "dormant_stack_skills": _discover_stack_skills(foundry_root / "templates" / "stacks"),
        "stack_vscode_map": dynamic_stack_map,
        "stack_vscode_profiles": vscode_profiles,
        "shared_dependencies": [],
        "optional_reference_templates": [
            rel for rel in OPTIONAL_REFERENCE_TEMPLATES if f"development/{rel}.tmpl" in templates_manifest
        ],
        "templates": templates_manifest,
        "baselines": baselines_manifest,
        "handoffs": handoffs_list,
    }
    atomic_write_text(staging / "manifest.json", json.dumps(manifest, indent=2) + "\n")

    if backup.exists():
        shutil.rmtree(backup)
    had_target = target.exists()
    if had_target:
        target.rename(backup)
    try:
        staging.rename(target)
    except Exception:
        if had_target and backup.exists() and not target.exists():
            backup.rename(target)
        raise
    if backup.exists():
        shutil.rmtree(backup)

    return manifest


def get_foundry_root(override: str | Path | None = None) -> Path:
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def expand_path(raw: str, base: Path | None = None) -> Path:
    p = Path(os.path.expandvars(raw)).expanduser()
    if not p.is_absolute() and base is not None:
        return (base / p).resolve()
    return p.resolve()


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "my-studio"


_STRIP_STUDIO_SUFFIXES: tuple[str, ...] = (
    "standards",
    "foundry",
    "studio",
    "labs",
    "software",
    "works",
    "interactive",
)
_GENERIC_POSSESSIVES: frozenset[str] = frozenset({"my", "your", "our", "the", "studio", "default"})


def derive_studio_short(raw_name: str) -> str:
    """Derive `<StudioShort>` cleanly from a Studio Name or Plugin Display Name."""
    cleaned = " ".join(raw_name.replace("_", " ").replace("-", " ").split()).strip()
    if not cleaned:
        return "Studio"
    words = cleaned.split()
    while len(words) > 1 and words[-1].lower() in _STRIP_STUDIO_SUFFIXES:
        words.pop()
    candidate = " ".join(words).strip()
    if not candidate or candidate.lower() in _GENERIC_POSSESSIVES or candidate.lower() in _STRIP_STUDIO_SUFFIXES:
        return "Studio"
    return candidate


def derive_default_hub_title(studio_name: str) -> str:
    """Return the default Side-Pane Hub tab title (`<StudioShort> Hub`)."""
    return f"{derive_studio_short(studio_name)} Hub"


def atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def run_cmd(cmd: list[str], cwd: Path | None = None, timeout: int = 10) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        return 127, "", str(exc)


def load_config(foundry_root: Path, config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (foundry_root / "foundry.config.json")
    if not path.is_file():
        raise FileNotFoundError(
            f"Foundry isn't initialized yet ({path} not found). Run /init first to generate foundry.config.json."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid config JSON in {path}: expected an object.")
    return data


def detect_python_cmd() -> tuple[str, str]:
    candidates = (
        [["py", "-3"], ["python"], ["python3"]]
        if os.name == "nt"
        else [["python3"], ["python"]]
    )
    probe = "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}'); raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
    for parts in candidates:
        exe = parts[0]
        if shutil.which(exe) is None:
            continue
        rc, out, _ = run_cmd([*parts, "-c", probe], timeout=5)
        if rc == 0 and out:
            return " ".join(parts), out.splitlines()[0].strip()
    return ("python" if os.name == "nt" else "python3"), platform.python_version()


def detect_shell() -> str:
    if os.name == "nt":
        if os.environ.get("PSModulePath") and shutil.which("pwsh"):
            return "pwsh"
        if os.environ.get("PSModulePath"):
            return "powershell"
        return "cmd"
    shell_env = os.environ.get("SHELL", "")
    name = Path(shell_env).name.lower() if shell_env else ""
    if name in ("fish", "zsh", "bash", "nu", "sh"):
        return name
    return "bash"


def detect_os_info() -> tuple[str, str]:
    sys_name = platform.system().lower()
    if sys_name == "darwin":
        ver = platform.mac_ver()[0]
        return "macos", f"macOS {ver}".strip()
    if sys_name == "windows":
        return "windows", f"Windows {platform.release()}".strip()
    pretty = ""
    os_release = Path("/etc/os-release")
    if os_release.is_file():
        for line in os_release.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("PRETTY_NAME="):
                pretty = line.split("=", 1)[1].strip().strip('"')
                break
    label = pretty or f"Linux {platform.release()}"
    return "linux", f"{label} ({platform.machine()})"


def detect_toolchains() -> dict[str, str]:
    probes: list[tuple[str, list[str], str]] = [
        ("git", ["git", "--version"], r"(\d+\.\d+\.\d+)"),
        ("gh", ["gh", "--version"], r"(\d+\.\d+\.\d+)"),
        ("rustc", ["rustc", "--version"], r"(\d+\.\d+\.\d+)"),
        ("node", ["node", "--version"], r"(v\d+\.\d+\.\d+)"),
        ("pnpm", ["pnpm", "--version"], r"(\d+\.\d+\.\d+)"),
        ("bun", ["bun", "--version"], r"(\d+\.\d+\.\d+)"),
        ("go", ["go", "version"], r"go(\d+\.\d+(?:\.\d+)?)"),
        ("uv", ["uv", "--version"], r"(\d+\.\d+\.\d+)"),
        ("flutter", ["flutter", "--version"], r"Flutter\s+(\d+\.\d+\.\d+)"),
        ("godot", ["godot", "--version"], r"(\d+\.\d+(?:\.\d+)?)"),
        ("podman", ["podman", "--version"], r"(\d+\.\d+\.\d+)"),
        ("docker", ["docker", "--version"], r"(\d+\.\d+\.\d+)"),
    ]
    found: dict[str, str] = {}
    for label, cmd, pattern in probes:
        if shutil.which(cmd[0]) is None:
            continue
        rc, out, _ = run_cmd(cmd, timeout=5)
        if rc != 0 or not out:
            continue
        first_line = out.splitlines()[0]
        match = re.search(pattern, first_line)
        found[label] = match.group(1) if match else first_line
    return found


def detect_default_projects_root(foundry_root: Path) -> str:
    parent = foundry_root.parent
    if parent.name.lower() in ("projects", "repos", "code", "dev", "src"):
        return str(parent)
    return str(Path.home() / "Projects")


def detect_host_environment(foundry_root: Path, home_dir: Path | None = None) -> dict[str, Any]:
    os_key, os_display = detect_os_info()
    python_cmd, python_version = detect_python_cmd()
    shell = detect_shell()
    toolchains = detect_toolchains()
    container_engine = "podman" if "podman" in toolchains else ("docker" if "docker" in toolchains else "none")
    home = home_dir.expanduser().resolve() if home_dir else Path.home()
    plugins_dir = home / ".gemini" / "config" / "plugins"
    existing_plugins: list[str] = []
    if plugins_dir.is_dir():
        existing_plugins = sorted(p.name for p in plugins_dir.iterdir() if p.is_dir() and not p.name.startswith("."))

    global_gemini_md_exists = (home / ".gemini" / "GEMINI.md").is_file()
    global_rules_dir = home / ".gemini" / "antigravity" / "rules"
    global_rules_files = (
        sorted(p.name for p in global_rules_dir.iterdir() if p.is_file() and not p.name.startswith("."))
        if global_rules_dir.is_dir()
        else []
    )
    global_skills_dir = home / ".gemini" / "antigravity" / "skills"
    global_skills = (
        sorted(p.name for p in global_skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
        if global_skills_dir.is_dir()
        else []
    )

    config_path = foundry_root / "foundry.config.json"
    existing_config: dict[str, Any] | None = None
    config_error: str | None = None
    if config_path.is_file():
        try:
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing_config = loaded
            else:
                config_error = "expected top-level JSON object"
        except (json.JSONDecodeError, OSError) as exc:
            config_error = str(exc)

    own_plugin = str(existing_config.get("standards_plugin_name") or "").strip() if existing_config else ""
    other_existing_plugins = [p for p in existing_plugins if p != own_plugin]
    has_existing_agy_setup = bool(
        global_gemini_md_exists or other_existing_plugins or global_rules_files or global_skills
    )
    recommended_standards_scope = "projects-only" if has_existing_agy_setup else "global"

    return {
        "os": os_key,
        "os_display": os_display,
        "shell": shell,
        "python_cmd": python_cmd,
        "python_version": python_version,
        "git": toolchains.get("git"),
        "gh": toolchains.get("gh"),
        "container_engine": container_engine,
        "toolchains": toolchains,
        "plugins_dir": str(plugins_dir),
        "plugins_dir_exists": plugins_dir.is_dir(),
        "existing_plugins": existing_plugins,
        "other_existing_plugins": other_existing_plugins,
        "global_gemini_md_exists": global_gemini_md_exists,
        "global_rules_files": global_rules_files,
        "global_skills": global_skills,
        "has_existing_agy_setup": has_existing_agy_setup,
        "recommended_standards_scope": recommended_standards_scope,
        "default_projects_root": detect_default_projects_root(foundry_root),
        "foundry_path": str(foundry_root),
        "already_initialized": existing_config is not None,
        "existing_config": existing_config,
        "config_error": config_error,
    }


def _rewrite_hook_command(command: str, python_cmd: str) -> str:
    match = re.match(
        r"^(?:python3|python|py\s+-3|\{\{PYTHON_CMD\}\})\s+((?:-B\s+)?\.?[/\\]?hooks[/\\][^\s]+.*)$",
        command.strip(),
    )
    if match:
        return f"{python_cmd} {match.group(1)}"
    return command


def stamp_mcp_python_cmd(mcp_path: Path, python_cmd: str) -> bool:
    """Stamp cross-OS python_cmd (including multi-token 'py -3') into mcp_config.json."""
    if not mcp_path.is_file():
        return False
    data = json.loads(mcp_path.read_text(encoding="utf-8"))
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict):
        return False
    parts = [tok for tok in python_cmd.strip().split() if tok] or ["python3"]
    exe, prefix_args = parts[0], parts[1:]
    changed = False
    for srv in servers.values():
        if not isinstance(srv, dict):
            continue
        raw_args = srv.get("args")
        if not isinstance(raw_args, list) or not any("mission_control_server.py" in str(a) for a in raw_args):
            continue
        script_tail = [str(a) for a in raw_args if str(a) != "-3"]
        new_args = [*prefix_args, *script_tail]
        if srv.get("command") != exe or srv.get("args") != new_args:
            srv["command"] = exe
            srv["args"] = new_args
            changed = True
    if changed:
        atomic_write_text(mcp_path, json.dumps(data, indent=2) + "\n")
    return changed


def _stamp_obj(obj: Any, python_cmd: str) -> bool:
    changed = False
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "command" and isinstance(value, str):
                new_val = _rewrite_hook_command(value, python_cmd)
                if new_val != value:
                    obj[key] = new_val
                    changed = True
            else:
                if _stamp_obj(value, python_cmd):
                    changed = True
    elif isinstance(obj, list):
        for item in obj:
            if _stamp_obj(item, python_cmd):
                changed = True
    return changed


def stamp_hooks_python_cmd(hooks_path: Path, python_cmd: str) -> bool:
    if not hooks_path.is_file():
        return False
    data = json.loads(hooks_path.read_text(encoding="utf-8"))
    changed = _stamp_obj(data, python_cmd)
    if changed:
        atomic_write_text(hooks_path, json.dumps(data, indent=2) + "\n")
    return changed


def parse_registry_projects(registry_path: Path) -> list[dict[str, str]]:
    if not registry_path.is_file():
        return []
    rows: list[dict[str, str]] = []
    in_active = False
    for line in registry_path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            in_active = "Active Projects" in stripped
            continue
        if in_active and stripped.startswith("| **`"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            name_match = re.match(r"^\*\*`([^`]+)`\*\*", cells[0]) if cells else None
            if not name_match:
                continue
            rows.append(
                {
                    "name": name_match.group(1),
                    "stack": cells[1] if len(cells) > 1 else "",
                    "license": cells[2] if len(cells) > 2 else "",
                    "platforms": cells[3] if len(cells) > 3 else "",
                    "distribution": cells[4] if len(cells) > 4 else "",
                    "role": cells[5] if len(cells) > 5 else "",
                }
            )
    return rows


def format_ecosystem_matrix(registry_path: Path, private_projects: list[str]) -> str:
    rows = parse_registry_projects(registry_path)
    if not rows:
        return (
            "| Project | Role | License | Shared Touchpoints |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "| *(none yet)* | Run `/newproject` or import via `/mission-control` | — | — |"
        )
    priv = set(private_projects)
    lines = [
        "| Project | Role | License | Shared Touchpoints |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for row in rows:
        lic = "**Private**" if row["name"] in priv else row["license"].replace("**", "")
        lines.append(f"| **`{row['name']}`** | {row['stack']} | {lic} | {row['role']} |")
    return "\n".join(lines)
