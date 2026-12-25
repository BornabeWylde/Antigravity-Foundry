"""Core constants, identity resolution, and workspace auto-scope logic for Studio Hub MCP."""

from __future__ import annotations

import json
import os
import re
import urllib.parse
from pathlib import Path
from typing import Any

# --- Constants ---

APP_RESOURCE_URI = "ui://studio-mission-control/app.html"
APP_MIME_TYPE = "text/html;profile=mcp-app"
DEFAULT_DASHBOARD_TITLE = "Studio Hub"
DEFAULT_MCP_PROTOCOL_VERSION = "2025-03-26"
SUPPORTED_MCP_VERSIONS = frozenset({"2024-11-05", "2025-03-26", "2025-06-18", "2026-01-26"})
VALID_TABS = frozenset({"overview", "plans", "radar", "health", "guide"})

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
LEDGER_READ_CAP_BYTES = 65536
LEDGER_CHAR_CAP = 24000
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
EMOJI_LINE_RE = re.compile(
    r"(?m)^\s*-\s*\*\*(?:Project\s+)?Emoji:?\*\*:?\s*([^\s`*]+)",
)
ARCHETYPE_LINE_RE = re.compile(
    r"(?m)^\s*-\s*\*\*Archetype:?\*\*:?\s*`?([a-z0-9-]+)`?",
    re.I,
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
HOST_TOOLS: tuple[str, ...] = ("python3", "git", "jq", "rustc", "node", "podman", "fish")

ARCHETYPE_EMOJI_MAP: dict[str, str] = {
    "rust-gtk4": "🖥️",
    "rust-cli-daemon": "🦀",
    "gnome-shell-gjs": "🧩",
    "web-ts": "🌐",
    "browser-extension": "🧭",
    "python-app": "🐍",
    "go-app": "🐹",
    "cross-platform-desktop": "🪟",
    "android-kotlin": "🤖",
    "mobile-cross-platform": "📱",
    "godot-game": "🎮",
    "lua-addon-mod": "🌙",
    "csharp-dotnet": "💠",
    "cpp-native": "⚙️",
    "java-mod-jvm": "☕",
    "infra-iac": "🏗️",
    "agy-plugin-mcp": "🔌",
}

STACK_EMOJI_MAP: dict[str, str] = {
    "stack-rust-gtk4": "🖥️",
    "stack-rust-core": "🦀",
    "stack-gnome-gjs": "🧩",
    "stack-web-ts": "🌐",
    "stack-python": "🐍",
    "stack-go": "🐹",
    "stack-kotlin-android": "🤖",
    "stack-flutter": "📱",
    "stack-godot": "🎮",
    "stack-lua-addon-mod": "🌙",
    "stack-csharp-dotnet": "💠",
    "stack-cpp-native": "⚙️",
    "stack-java-mod-jvm": "☕",
    "stack-infra-iac": "🏗️",
}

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


# --- Public API ---


def read_json_dict(path: Path) -> dict[str, Any]:
    """Read a JSON object from disk, returning `{}` on missing or corrupt files."""
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def resolve_plugin_root(plugin_root: Path | None = None) -> Path:
    """Resolve the active standards plugin directory."""
    if plugin_root is not None:
        return plugin_root.expanduser().resolve()
    env_root = os.environ.get("PLUGIN_ROOT", "").strip()
    if env_root:
        return Path(env_root).expanduser().resolve()
    return Path(__file__).resolve().parent.parent.parent


def resolve_brain_root(brain_root: Path | None = None) -> Path:
    """Resolve Antigravity's local `brain/` conversation directory."""
    if brain_root is not None:
        return brain_root.expanduser().resolve()
    env_brain = os.environ.get("ANTIGRAVITY_BRAIN_ROOT", "").strip()
    if env_brain:
        return Path(env_brain).expanduser().resolve()
    app_data = os.environ.get("ANTIGRAVITY_APP_DATA_DIR", "").strip()
    if app_data:
        return Path(app_data).expanduser().resolve() / "brain"
    return Path.home() / ".gemini" / "antigravity" / "brain"


def resolve_studio_roots(
    plugin_root: Path,
    *,
    foundry_root: Path | None = None,
    projects_root: Path | None = None,
) -> tuple[Path | None, Path | None]:
    """Resolve `(foundry_root, projects_root)` from overrides, env, config, or `AGENTS.md`."""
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
        cfg = read_json_dict(res_foundry / "foundry.config.json")
        cfg_proj = str(cfg.get("projects_root") or "").strip()
        if cfg_proj:
            cand_proj = Path(os.path.expandvars(cfg_proj)).expanduser()
            res_projects = cand_proj.resolve() if cand_proj.exists() else res_foundry.parent
        else:
            res_projects = res_foundry.parent
    if res_foundry is None and res_projects is not None and (res_projects / "Foundry").is_dir():
        res_foundry = (res_projects / "Foundry").resolve()
    return res_foundry, res_projects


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


def resolve_hub_identity(
    plugin_root: Path | None = None,
    foundry_root: Path | None = None,
) -> dict[str, str]:
    """Resolve customizable MCP Hub tab title and Foundry HQ header title without private literals."""
    resolved_plugin = resolve_plugin_root(plugin_root)
    resolved_foundry, _ = resolve_studio_roots(resolved_plugin, foundry_root=foundry_root)

    cfg: dict[str, Any] = {}
    for cand in (
        (resolved_foundry / "foundry.config.json") if resolved_foundry is not None else None,
        resolved_plugin / "foundry.config.json",
    ):
        if cand is not None and cand.is_file():
            cfg = read_json_dict(cand)
            if cfg:
                break

    pjson = read_json_dict(resolved_plugin / "plugin.json")
    raw_studio = str(cfg.get("studio_name") or "").strip()
    if not raw_studio:
        raw_display = str(pjson.get("displayName") or "").strip()
        if raw_display:
            raw_studio = raw_display
        else:
            raw_pname = str(pjson.get("name") or resolved_plugin.name).strip()
            raw_studio = raw_pname.replace("-", " ").title()

    studio_short = derive_studio_short(raw_studio)
    custom_hub_title = str(cfg.get("hub_title") or "").strip()
    hub_title = custom_hub_title if custom_hub_title else f"{studio_short} Hub"
    foundry_header_title = f"🛰️ {studio_short} Mission Control"

    return {
        "studio_short": studio_short,
        "hub_title": hub_title,
        "foundry_header_title": foundry_header_title,
    }


def is_sidebar_shortcut_enabled(plugin_root: Path, foundry_root: Path | None) -> tuple[bool, str]:
    """Return `(enabled, source)` for the optional Left Sidebar global entrypoint."""
    env_val = os.environ.get("STUDIO_DASHBOARD_SIDEBAR", "").strip().lower()
    if env_val in {"1", "true", "yes", "on"}:
        return True, "env:STUDIO_DASHBOARD_SIDEBAR"
    candidates: list[Path] = []
    if foundry_root is not None:
        candidates.append(foundry_root / "foundry.config.json")
    candidates.append(plugin_root / "foundry.config.json")
    for cfg_path in candidates:
        cfg = read_json_dict(cfg_path)
        if cfg.get("sidebar_dashboard_shortcut") is True:
            return True, "foundry.config.json"
    return False, "off"


def is_auto_open_side_pane_enabled(plugin_root: Path, foundry_root: Path | None) -> tuple[bool, str]:
    """Return `(enabled, source)` for automatic right Side Panel opening (Universal On-Demand Only default: False)."""
    candidates: list[Path] = []
    if foundry_root is not None:
        candidates.append(foundry_root / "foundry.config.json")
    candidates.append(plugin_root / "foundry.config.json")
    for cfg_path in candidates:
        cfg = read_json_dict(cfg_path)
        if cfg.get("auto_open_side_pane") is False:
            return False, "foundry.config.json"
        if cfg.get("auto_open_side_pane") is True:
            return True, "foundry.config.json"
    return False, "default"


def is_private_agent_charter(agent_txt: str) -> bool:
    """Return True strictly when the License / License Policy bullet declares a private/proprietary repo."""
    match = LICENSE_LINE_RE.search(agent_txt)
    if not match:
        return False
    lic_val = match.group(1).strip()
    if re.search(r"\binternal\b", lic_val, re.I):
        return False
    return bool(re.search(r"\b(?:proprietary|private)\b|closed-source", lic_val, re.I))


def discover_private_projects(
    plugin_root: Path,
    foundry_root: Path | None,
    projects_root: Path | None,
) -> set[str]:
    """Discover strictly closed-source project names across manifest, config, registry, and `agent.md`."""
    private_set: set[str] = set()
    for manifest_path in (
        plugin_root / "skills" / "upgrade-project" / "bundle" / "manifest.json",
        (foundry_root / "foundry.config.json") if foundry_root is not None else None,
    ):
        if manifest_path is None:
            continue
        manifest_data = read_json_dict(manifest_path)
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
                if is_private_agent_charter(atxt):
                    private_set.add(pdir.name)

    if foundry_root is not None:
        private_set.discard(foundry_root.name)
    private_set.discard("Foundry")
    return private_set


def infer_project_emoji(project_dir: Path, agent_txt: str = "", *, is_foundry: bool = False) -> str:
    """Resolve `<Project>` signature emoji from `agent.md` `Emoji:` field, archetype, or stack files."""
    if is_foundry or project_dir.name.lower() == "foundry":
        return "🛰️"
    if agent_txt:
        em = EMOJI_LINE_RE.search(agent_txt)
        if em:
            token = em.group(1).strip()
            if token and not token.startswith("{{"):
                return token
        am = ARCHETYPE_LINE_RE.search(agent_txt)
        if am:
            arch = am.group(1).strip().lower()
            if arch in ARCHETYPE_EMOJI_MAP:
                return ARCHETYPE_EMOJI_MAP[arch]
        for stack_key, emoji in STACK_EMOJI_MAP.items():
            if stack_key in agent_txt:
                return emoji

    if (project_dir / "Cargo.toml").is_file():
        try:
            ctxt = (project_dir / "Cargo.toml").read_text(encoding="utf-8", errors="replace")
        except OSError:
            ctxt = ""
        return "🖥️" if ("gtk4" in ctxt or "libadwaita" in ctxt) else "🦀"
    if (project_dir / "extension" / "metadata.json").is_file():
        return "🧩"
    if (project_dir / "project.godot").is_file():
        return "🎮"
    if (project_dir / "pubspec.yaml").is_file():
        return "📱"
    if (project_dir / "build.gradle.kts").is_file():
        return "🤖"
    if (project_dir / "pyproject.toml").is_file():
        return "🐍"
    if (project_dir / "go.mod").is_file():
        return "🐹"
    if (project_dir / "package.json").is_file():
        return "🌐"
    if (project_dir / "plugin.json").is_file():
        return "🔌"
    return "📦"


def resolve_workspace_scope(
    *,
    project_filter: str | None,
    requested_mode: str | None = None,
    workspace_hint: str | None = None,
    host_conversation_id: str | None = None,
    surface: str | None = None,
    foundry_root: Path | None = None,
    projects_root: Path | None = None,
    known_projects: list[str],
    conversations: list[dict[str, Any]],
    use_env_hints: bool = True,
) -> tuple[str, str, str]:
    """Resolve `(mode, selected_project, locked_project)` for Dual-Identity Studio Hub vs Project Hub."""
    foundry_name = foundry_root.name if foundry_root is not None else "Foundry"
    known_lookup = {name.lower(): name for name in known_projects}

    def _match_hint(raw_val: str | None) -> str:
        if not raw_val or not raw_val.strip():
            return ""
        cleaned = raw_val.strip()
        if cleaned.startswith("file://"):
            parsed = urllib.parse.urlparse(cleaned)
            cleaned = urllib.parse.unquote(parsed.path)
            if os.name == "nt" and re.match(r"^/[A-Za-z]:", cleaned):
                cleaned = cleaned[1:]
        cleaned = cleaned.rstrip("/\\")
        if not cleaned:
            return ""
        low = cleaned.lower()
        if low == foundry_name.lower():
            return "__FOUNDRY__"
        if low in known_lookup:
            matched = known_lookup[low]
            return "__FOUNDRY__" if matched.lower() == foundry_name.lower() else matched

        cand_path = Path(cleaned)
        if foundry_root is not None:
            try:
                resolved_cand = cand_path.resolve()
                if resolved_cand == foundry_root or foundry_root in resolved_cand.parents:
                    return "__FOUNDRY__"
            except OSError:
                pass
        if projects_root is not None:
            try:
                resolved_cand = cand_path.resolve()
                for pname in known_projects:
                    if pname.lower() == foundry_name.lower():
                        continue
                    pdir = (projects_root / pname).resolve()
                    if resolved_cand == pdir or pdir in resolved_cand.parents:
                        return pname
            except OSError:
                pass

        parts = [seg for seg in re.split(r"[/\\]", cleaned) if seg]
        for seg in reversed(parts):
            slow = seg.lower()
            if slow == foundry_name.lower():
                return "__FOUNDRY__"
            if slow in known_lookup:
                matched = known_lookup[slow]
                if matched.lower() != foundry_name.lower():
                    return matched
        return ""

    norm_surface = (surface or "").strip().lower()
    norm_mode = (requested_mode or "").strip().lower()
    norm_pf = (project_filter or "").strip()

    # 1. Global Left Sidebar or explicit Foundry HQ mode (keeps #projectSelect unlocked inside Foundry)
    if norm_surface == "global" or norm_mode == "foundry":
        if norm_pf and norm_pf.upper() != "ALL":
            return "foundry", known_lookup.get(norm_pf.lower(), norm_pf), ""
        return "foundry", "ALL", ""

    # 2. Explicit Project Hub mode
    if norm_mode == "project":
        if norm_pf and norm_pf.upper() != "ALL" and norm_pf.lower() != foundry_name.lower():
            target = known_lookup.get(norm_pf.lower(), norm_pf)
            return "project", target, target
        hinted = _match_hint(workspace_hint)
        if hinted and hinted != "__FOUNDRY__":
            return "project", hinted, hinted

    # 3. Explicit project argument on studio_dashboard / collect_dashboard_snapshot
    if norm_pf:
        if norm_pf.upper() == "ALL":
            return "foundry", "ALL", ""
        if norm_pf.lower() == foundry_name.lower():
            return "foundry", known_lookup.get(norm_pf.lower(), foundry_name), ""
        target = known_lookup.get(norm_pf.lower(), norm_pf)
        return "project", target, target

    # 4. Workspace hint (hostContext, MCP initialize roots, env, or live stdio server cwd)
    env_hints: tuple[str, ...] = (
        (
            os.environ.get("STUDIO_ACTIVE_PROJECT", ""),
            os.environ.get("ANTIGRAVITY_PROJECT_ID", ""),
            os.environ.get("WORKSPACE_FOLDER_PATHS", "").split(os.pathsep)[0],
        )
        if use_env_hints
        else (os.environ.get("STUDIO_ACTIVE_PROJECT", ""),)
    )
    for raw_hint in (workspace_hint, *env_hints):
        matched_hint = _match_hint(raw_hint)
        if matched_hint == "__FOUNDRY__":
            return "foundry", "ALL", ""
        if matched_hint:
            return "project", matched_hint, matched_hint

    # 5. Host conversation ID -> detected project
    fallback_env_cid = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "") if use_env_hints else ""
    cid = (host_conversation_id or fallback_env_cid).strip()
    if cid:
        conv = next((c for c in conversations if c.get("conversation_id") == cid), None)
        if conv is not None:
            cproj = str(conv.get("project") or "").strip()
            if cproj and cproj.lower() not in {"studio", foundry_name.lower()} and cproj.lower() in known_lookup:
                canonical = known_lookup[cproj.lower()]
                return "project", canonical, canonical
            if cproj.lower() == foundry_name.lower():
                return "foundry", "ALL", ""

    return "foundry", "ALL", ""
