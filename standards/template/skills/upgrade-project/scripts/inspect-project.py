#!/usr/bin/env python3
"""Read-only project governance, hash-safe pruning, baseline drift, and PM handoff inspector.

Pure Python 3 stdlib (zero external dependencies, zero studio-specific terms).
Supports both Schema v1 bundles (local hooks/skills model) and Schema v2 bundles
(global-plugin 3-Layer SSoT with hash-safe pruning, Schema v2 agent.md migration,
per-stack baselines, and data-driven shared-dependency drift checks).
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

# --- Constants ---

BASE_SKILLS = ("approve", "build-install", "meta", "new-feature", "triage", "verify", "wrapup")
LEGACY_CANONICAL_SKILL_HASHES: dict[str, frozenset[str]] = {
    "meta": frozenset(
        {
            "4019d8a8c3a5aaa9ff5441463fe874c3ca7898472f41d4346fba33121b2769e8",
            "702aa3d4e89a5d0f535b81698aaf3defb3521fa401554fa3eb8119e1f26768d4",
            "2f5a629cbd2a529f7f8cff2d0798d669c66f212f679eaeaa9ea1ccfd28438286",
        }
    ),
}
DEV_LEDGERS = ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md")
DEV_SUBDIRS = ("01-References", "02-Assets", "03-Planning", "04-QA-Triage", "05-Archive")
VERBATIM_HOOKS = ("dangerous-git.py", "scan-secrets-edit.py")
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n(.*))?\Z", re.S)

LEGACY_AUTOFORMAT_NAMES = {
    "autoformat.sh",
    "autoformat.py",
    "rust-autoformat.sh",
    "ts-autoformat.sh",
    "go-autoformat.sh",
    "py-autoformat.sh",
    "python-autoformat.sh",
    "gjs-autoformat.sh",
    "kotlin-autoformat.sh",
    "dart-autoformat.sh",
    "gd-autoformat.sh",
    "lua-autoformat.sh",
    "cpp-autoformat.sh",
    "csharp-autoformat.sh",
    "java-autoformat.sh",
    "iac-autoformat.sh",
}
STANDARD_FORMATTER_RE = re.compile(
    r"\b(rustfmt|cargo\s+fmt|prettier|biome|eslint|ruff|gofmt|ktlint|dart\s+format|gdformat|stylua|clang-format|csharpier|dotnet\s+format|tofu\s+fmt|terraform\s+fmt)\b",
    re.I,
)
CUSTOM_HOOK_SIDE_EFFECT_RE = re.compile(
    r"\b(curl|wget|rm|git|sudo|systemctl|chmod|chown|podman|docker|gh|ssh|scp|sqlite3?|psql)\b",
    re.I,
)
GENERIC_STACK_RULE_FILES = {
    "rust.md",
    "rust-core.md",
    "rust-gtk4.md",
    "rust-cli-daemon.md",
    "gnome-shell.md",
    "gnome-shell-gjs.md",
    "gnome-gjs.md",
    "web-ts.md",
    "typescript.md",
    "python.md",
    "python-app.md",
    "go.md",
    "go-app.md",
    "flutter.md",
    "godot.md",
    "kotlin-android.md",
    "lua.md",
    "lua-addon-mod.md",
    "csharp.md",
    "csharp-dotnet.md",
    "cpp.md",
    "cpp-native.md",
    "java.md",
    "java-mod-jvm.md",
    "infra-iac.md",
}
AGENT_V2_FIELD_PATTERNS: tuple[tuple[str, str], ...] = (
    ("Stack Standard", r"(?m)^\s*-\s*\*\*Stack Standard:?\*\*:?\s*(.+)$"),
    ("Build", r"(?m)^\s*-\s*\*\*Build:?\*\*:?\s*(.+)$"),
    ("Verify", r"(?m)^\s*-\s*\*\*Verify:?\*\*:?\s*(.+)$"),
    ("Install", r"(?m)^\s*-\s*\*\*Install:?\*\*:?\s*(.+)$"),
    ("Diagnostics", r"(?m)^\s*-\s*\*\*Diagnostics:?\*\*:?\s*(.+)$"),
    ("License", r"(?m)^\s*-\s*\*\*License:?\*\*:?\s*(.+)$"),
)
EMOJI_LINE_RE = re.compile(r"(?m)^\s*-\s*\*\*(?:Project\s+)?Emoji:?\*\*:?\s*([^\s`*]+)")
ARCHETYPE_LINE_RE = re.compile(r"(?m)^\s*-\s*\*\*Archetype:?\*\*:?\s*`?([a-z0-9-]+)`?", re.I)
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
RUST_REQUIRED_CLIPPY_KEYS = ("unwrap_used", "dbg_macro", "todo", "undocumented_unsafe_blocks")


# --- Helpers ---


def _canonical_sha256(data: bytes) -> str:
    """Return SHA-256 hex after normalizing CRLF -> LF on text files."""
    if b"\x00" not in data[:4096]:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _load_json_dict(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _strip_jsonc_comments(text: str) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    in_str = False
    escaped = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _extract_cmd_strings(obj: Any) -> list[str]:
    cmds: list[str] = []
    if isinstance(obj, dict):
        if "command" in obj and isinstance(obj["command"], str):
            cmds.append(obj["command"])
        for val in obj.values():
            cmds.extend(_extract_cmd_strings(val))
    elif isinstance(obj, list):
        for val in obj:
            cmds.extend(_extract_cmd_strings(val))
    return cmds


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    meta: dict[str, str] = {}
    lines = match.group(1).splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if ":" not in line or line.startswith((" ", "\t")):
            idx += 1
            continue
        key, val = line.split(":", 1)
        cleaned = val.strip()
        if cleaned in (">-", ">", "|-", "|"):
            folded: list[str] = []
            idx += 1
            while idx < len(lines) and (lines[idx].startswith((" ", "\t")) or not lines[idx].strip()):
                if lines[idx].strip():
                    folded.append(lines[idx].strip())
                idx += 1
            cleaned = " ".join(folded)
        else:
            cleaned = cleaned.strip('"').strip("'")
            idx += 1
        if key.strip():
            meta[key.strip().lower()] = cleaned
    body = match.group(2) or ""
    return meta, body


def _count_unfolded_done_items(text: str) -> int:
    stripped = re.sub(r"<details\b.*?</details>", "", text, flags=re.I | re.S)
    m = re.search(r"(?m)^##\s+.*?Done\b.*$", stripped)
    if not m:
        return 0
    rest = stripped[m.end() :]
    next_sec = re.search(r"(?m)^##\s+", rest)
    section = rest[: next_sec.start()] if next_sec else rest
    return sum(1 for ln in section.splitlines() if re.match(r"^\s*-\s*\[[xX]\]", ln))


def _extract_placeholders(project_dir: Path, agent_txt: str) -> dict[str, str]:
    extracted: dict[str, str] = {
        "PROJECT_NAME": project_dir.name,
        "PROJECT_PATH": str(project_dir),
    }
    patterns = (
        ("STACK_STANDARDS", r"(?m)^\s*-\s*\*\*Stack Standard[^*]*\*\*\s*:?\s*(.+)$"),
        ("BUILD_COMMANDS", r"(?m)^\s*-\s*\*\*Build(?:\s+Commands)?[^*]*\*\*\s*:?\s*(.+)$"),
        ("VERIFY_COMMANDS", r"(?m)^\s*-\s*\*\*(?:Verify|Verification Commands)[^*]*\*\*\s*:?\s*(.+)$"),
        ("DIAGNOSTICS_SOURCES", r"(?m)^\s*-\s*\*\*Diagnostics[^*]*\*\*\s*:?\s*(.+)$"),
        ("INSTALL_TARGETS", r"(?m)^\s*-\s*\*\*Install(?:\s+Targets)?[^*]*\*\*\s*:?\s*(.+)$"),
        ("LICENSE_POLICY", r"(?m)^\s*-\s*\*\*License(?:\s+Policy)?[^*]*\*\*\s*:?\s*(.+)$"),
    )
    for key, pat in patterns:
        match = re.search(pat, agent_txt)
        if match:
            extracted[key] = match.group(1).strip()
    emoji_m = EMOJI_LINE_RE.search(agent_txt)
    if emoji_m and not emoji_m.group(1).strip().startswith("{{"):
        extracted["PROJECT_EMOJI"] = emoji_m.group(1).strip()
    return extracted


def _infer_project_emoji(project_dir: Path, agent_txt: str, active_stacks: list[str]) -> tuple[str, str]:
    """Return `(declared_emoji, effective_emoji)` using optional `Emoji:` or archetype/stack fallback."""
    em = EMOJI_LINE_RE.search(agent_txt) if agent_txt else None
    if em:
        tok = em.group(1).strip()
        if tok and not tok.startswith("{{"):
            return tok, tok
    am = ARCHETYPE_LINE_RE.search(agent_txt) if agent_txt else None
    if am:
        arch = am.group(1).strip().lower()
        if arch in ARCHETYPE_EMOJI_MAP:
            return "", ARCHETYPE_EMOJI_MAP[arch]
    for st in active_stacks:
        if st in STACK_EMOJI_MAP:
            return "", STACK_EMOJI_MAP[st]
    if (project_dir / "Cargo.toml").is_file():
        ctxt = (project_dir / "Cargo.toml").read_text(encoding="utf-8", errors="replace")
        return "", ("🖥️" if ("gtk4" in ctxt or "libadwaita" in ctxt) else "🦀")
    if (project_dir / "extension" / "metadata.json").is_file():
        return "", "🧩"
    if (project_dir / "project.godot").is_file():
        return "", "🎮"
    if (project_dir / "pubspec.yaml").is_file():
        return "", "📱"
    if (project_dir / "build.gradle.kts").is_file():
        return "", "🤖"
    if (project_dir / "pyproject.toml").is_file():
        return "", "🐍"
    if (project_dir / "go.mod").is_file():
        return "", "🐹"
    if (project_dir / "package.json").is_file():
        return "", "🌐"
    if (project_dir / "plugin.json").is_file():
        return "", "🔌"
    return "", "📦"


def _escape_template_literal(chunk: str) -> str:
    lines = chunk.split("\n")
    escaped_lines = [re.escape(line.rstrip(" \t")) for line in lines]
    return r"[ \t]*\n".join(escaped_lines)


def _match_canonical_skill_template(tmpl_text: str, local_text: str) -> tuple[bool, dict[str, str]]:
    """Return (True, captured_placeholders) iff local_text matches tmpl_text outside {{...}} slots."""
    norm_tmpl = tmpl_text.replace("\r\n", "\n").strip()
    norm_local = local_text.replace("\r\n", "\n").strip()
    parts = re.split(r"(\{\{[A-Z0-9_]+\}\})", norm_tmpl)
    regex_parts: list[str] = [r"\A"]
    slot_names: list[tuple[str, str]] = []
    for idx, part in enumerate(parts):
        if idx % 2 == 0:
            regex_parts.append(_escape_template_literal(part))
            continue
        key = part[2:-2]
        group_name = f"slot_{idx}"
        slot_names.append((group_name, key))
        prev_lit = parts[idx - 1]
        is_bullet_slot = bool(re.search(r"(?:^|\n)[ \t]*-[ \t]+$", prev_lit))
        if is_bullet_slot:
            regex_parts.append(rf"(?P<{group_name}>[^\n]+(?:\n[ \t]*-[ \t]+[^\n]+)*)")
        else:
            regex_parts.append(rf"(?P<{group_name}>[^\n]+?)")
    regex_parts.append(r"[ \t]*\Z")
    match = re.match("".join(regex_parts), norm_local, re.S)
    if not match:
        return False, {}
    captured: dict[str, str] = {}
    for group_name, key in slot_names:
        val = match.group(group_name).strip()
        if val and key not in captured:
            captured[key] = val
    return True, captured


def _diff_summary(tmpl_text: str, local_text: str) -> str:
    tmpl_lines = tmpl_text.replace("\r\n", "\n").splitlines()
    local_lines = local_text.replace("\r\n", "\n").splitlines()
    diff_lines = list(difflib.unified_diff(tmpl_lines, local_lines, lineterm="", n=0))
    added = [ln[1:].strip() for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++")]
    removed = [ln[1:].strip() for ln in diff_lines if ln.startswith("-") and not ln.startswith("---")]
    sample = next((ln for ln in added if ln and "{{" not in ln), "")
    preview = f"; e.g. +{sample[:72]}" if sample else ""
    return f"+{len(added)}/-{len(removed)} lines vs canonical template{preview}"


def _is_pure_legacy_autoformat(path: Path) -> bool:
    if path.name.lower() not in LEGACY_AUTOFORMAT_NAMES:
        return False
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    if len(raw) > 4096 or b"\x00" in raw[:4096]:
        return False
    text = raw.decode("utf-8", errors="replace")
    code_lines = [
        ln.strip()
        for ln in text.splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    joined = "\n".join(code_lines)
    if not STANDARD_FORMATTER_RE.search(joined):
        return False
    if CUSTOM_HOOK_SIDE_EFFECT_RE.search(joined):
        return False
    return True


def _check_agent_schema_v2(agent_txt: str) -> dict[str, Any]:
    missing: list[str] = []
    values: dict[str, str] = {}
    for label, pattern in AGENT_V2_FIELD_PATTERNS:
        m = re.search(pattern, agent_txt)
        if not m or not m.group(1).strip() or re.search(r"\{\{[A-Z0-9_]+\}\}", m.group(1)):
            missing.append(label)
        else:
            values[label] = m.group(1).strip()
    declared_stacks: list[str] = []
    if "Stack Standard" in values:
        for tok in re.findall(r"\bstack-[a-z0-9-]+\b", values["Stack Standard"]):
            if tok not in declared_stacks:
                declared_stacks.append(tok)
    return {
        "agent_schema": 2 if not missing else 1,
        "missing_fields": missing,
        "declared_stacks": declared_stacks,
        "fields": values,
    }


def _infer_stacks(project_dir: Path) -> list[str]:
    inferred: list[str] = []

    def add(stack: str) -> None:
        if stack not in inferred:
            inferred.append(stack)

    cargo_files: list[Path] = []
    for rel in ("Cargo.toml", "daemon/Cargo.toml"):
        p = project_dir / rel
        if p.is_file():
            cargo_files.append(p)
    crates_dir = project_dir / "crates"
    if crates_dir.is_dir():
        cargo_files.extend(sorted(crates_dir.glob("*/Cargo.toml")))

    if cargo_files:
        add("stack-rust-core")
        for cf in cargo_files:
            txt = cf.read_text(encoding="utf-8", errors="replace")
            if re.search(r"(?m)^\s*(?:gtk4|libadwaita|adw)\s*[=.]", txt) or re.search(
                r'package\s*=\s*"(?:gtk4|libadwaita)"', txt
            ):
                add("stack-rust-gtk4")
                break

    for rel in ("extension/metadata.json", "metadata.json"):
        meta = _load_json_dict(project_dir / rel)
        if "shell-version" in meta:
            add("stack-gnome-gjs")
            break

    if (project_dir / "package.json").is_file() or (project_dir / "tsconfig.json").is_file():
        add("stack-web-ts")
    if (project_dir / "pyproject.toml").is_file():
        add("stack-python")
    if (project_dir / "go.mod").is_file():
        add("stack-go")
    if (project_dir / "project.godot").is_file():
        add("stack-godot")
    if (project_dir / "pubspec.yaml").is_file():
        add("stack-flutter")

    has_android_manifest = (
        (project_dir / "app" / "src" / "main" / "AndroidManifest.xml").is_file()
        or (project_dir / "src" / "main" / "AndroidManifest.xml").is_file()
    )
    has_java_mod_or_maven = (
        (project_dir / "pom.xml").is_file()
        or (project_dir / "fabric.mod.json").is_file()
        or (project_dir / "src" / "main" / "resources" / "fabric.mod.json").is_file()
        or (project_dir / "src" / "main" / "resources" / "META-INF" / "neoforge.mods.toml").is_file()
        or (project_dir / "common" / "src" / "main" / "java").is_dir()
        or ((project_dir / "src" / "main" / "java").is_dir() and not has_android_manifest)
    )
    if has_java_mod_or_maven:
        add("stack-java-mod-jvm")
    elif has_android_manifest or (project_dir / "build.gradle.kts").is_file() or (project_dir / "settings.gradle.kts").is_file():
        add("stack-kotlin-android")

    if (
        any(project_dir.glob("*.toc"))
        or (project_dir / ".luarc.json").is_file()
        or (project_dir / "stylua.toml").is_file()
        or (project_dir / ".stylua.toml").is_file()
        or (project_dir / ".luacheckrc").is_file()
        or (project_dir / "selene.toml").is_file()
        or (project_dir / "default.project.json").is_file()
        or (project_dir / "conf.lua").is_file()
    ):
        add("stack-lua-addon-mod")

    if (
        any(project_dir.glob("*.sln"))
        or any(project_dir.glob("*.slnx"))
        or any(project_dir.glob("*.csproj"))
        or (project_dir / "Directory.Build.props").is_file()
    ):
        add("stack-csharp-dotnet")

    if (
        (project_dir / "CMakeLists.txt").is_file()
        or any(project_dir.glob("*.uplugin"))
        or (project_dir / ".clang-tidy").is_file()
        or ((project_dir / ".clang-format").is_file() and not cargo_files)
    ):
        add("stack-cpp-native")

    has_primary_app_manifest = bool(
        cargo_files
        or (project_dir / "package.json").is_file()
        or (project_dir / "pyproject.toml").is_file()
        or (project_dir / "go.mod").is_file()
        or has_java_mod_or_maven
    )
    if (
        any(project_dir.glob("*.tf"))
        or (project_dir / "ansible.cfg").is_file()
        or (project_dir / "quadlets").is_dir()
        or any(project_dir.glob("*.container"))
        or (
            not has_primary_app_manifest
            and ((project_dir / "compose.yaml").is_file() or (project_dir / "podman-compose.yml").is_file())
        )
    ):
        add("stack-infra-iac")

    return inferred


# --- Schema v1 Checks (Backwards Compatibility) ---


def _check_hooks_v1(project_dir: Path, bundle_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    drift: list[dict[str, Any]] = []
    issues: list[str] = []
    agents_dir = project_dir / ".agents"

    for hname in VERBATIM_HOOKS:
        tmpl_h = bundle_dir / "templates" / "hooks" / hname
        local_h = agents_dir / "hooks" / hname
        if not tmpl_h.is_file():
            continue
        if not local_h.is_file():
            drift.append(
                {
                    "kind": "hook_verbatim",
                    "target": f".agents/hooks/{hname}",
                    "source": str(tmpl_h),
                    "reason": "missing",
                }
            )
        elif _canonical_sha256(local_h.read_bytes()) != _canonical_sha256(tmpl_h.read_bytes()):
            drift.append(
                {
                    "kind": "hook_verbatim",
                    "target": f".agents/hooks/{hname}",
                    "source": str(tmpl_h),
                    "reason": "sha256_drift",
                }
            )

    hooks_json = agents_dir / "hooks.json"
    if not hooks_json.is_file():
        issues.append("missing .agents/hooks.json")
        return drift, issues
    try:
        data = json.loads(hooks_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        issues.append(f"invalid .agents/hooks.json: {exc}")
        return drift, issues
    if not isinstance(data, dict):
        issues.append(".agents/hooks.json root must be a JSON object")
        return drift, issues
    if "hooks" in data:
        issues.append(".agents/hooks.json contains legacy top-level 'hooks' wrapper")
    for cmd in _extract_cmd_strings(data):
        if ".agents/hooks/" in cmd.replace("\\", "/"):
            issues.append(f"broken relative path '.agents/hooks/' in hooks.json: {cmd}")
        m = re.search(r"(?:^|\s)(?:\./|\.\\)?(hooks[/\\][^\s\"']+)", cmd)
        if m:
            rel = m.group(1).replace("\\", "/")
            if not (agents_dir / rel).is_file():
                issues.append(f"missing referenced hook script in hooks.json: ./{rel}")
    return drift, issues


def _check_skills_v1(project_dir: Path, bundle_dir: Path, is_private: bool) -> list[dict[str, Any]]:
    drift: list[dict[str, Any]] = []
    agents_dir = project_dir / ".agents"
    for skill in BASE_SKILLS:
        tmpl_s = bundle_dir / "templates" / "skills" / skill / "SKILL.md.tmpl"
        local_s = agents_dir / "skills" / skill / "SKILL.md"
        reasons: list[str] = []
        if not local_s.is_file():
            reasons.append("missing")
        else:
            raw = local_s.read_bytes()
            stxt = raw.decode("utf-8", errors="replace")
            low = stxt.lower()
            if re.search(r"\{\{[A-Z0-9_]+\}\}", stxt):
                reasons.append("unreplaced_placeholders")
            if skill == "meta" and tmpl_s.is_file():
                if _canonical_sha256(raw) != _canonical_sha256(tmpl_s.read_bytes()):
                    reasons.append("sha256_drift")
            elif skill == "wrapup":
                if "desk v2" not in low or "handoff.md" not in low:
                    reasons.append("missing_desk_v2_or_handoff")
                if not is_private and "storefront" not in low and "5-tab" not in low:
                    reasons.append("missing_public_storefront_step")
            elif skill == "verify":
                if "pillar f" not in low or ("zero-leak" not in low and "scrub_sensitive_text" not in low):
                    reasons.append("missing_pillar_f_or_zero_leak")
            elif skill == "triage":
                if "--diagnostics" not in low and "last-crash.log" not in low:
                    reasons.append("missing_diagnostics_first")
            elif skill == "new-feature":
                if "co-designer elevation" not in low or "ui-ux" not in low:
                    reasons.append("missing_codesigner_or_ui_ux")
            elif skill == "approve":
                if "pillar f" not in low or "scrub_sensitive_text" not in low:
                    reasons.append("missing_pillar_f_or_zero_leak")
        if reasons:
            drift.append(
                {
                    "kind": "skill_template",
                    "skill": skill,
                    "target": f".agents/skills/{skill}/SKILL.md",
                    "source": str(tmpl_s) if tmpl_s.is_file() else None,
                    "reasons": reasons,
                }
            )
    return drift


# --- Schema v2 Hash-Safe Pruning & Drift Checks ---


def _analyze_pruning_v2(
    project_dir: Path,
    bundle_dir: Path,
    manifest: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], list[str], dict[str, str]]:
    """Classify local .agents/ skills, hooks, and rules without mutating any files."""
    agents_dir = project_dir / ".agents"
    safe_prune: list[dict[str, Any]] = []
    review_custom: list[dict[str, Any]] = []
    preserved: list[dict[str, Any]] = []
    review_rules: list[dict[str, Any]] = []
    rule_issues: list[str] = []
    skill_extracted: dict[str, str] = {}

    promoted_skills = set(str(s) for s in (manifest.get("global_promoted_skills") or BASE_SKILLS))
    canonical_hook_hashes: dict[str, set[str]] = {}
    raw_hashes = manifest.get("canonical_hook_hashes") or {}
    if isinstance(raw_hashes, dict):
        for hname, hlist in raw_hashes.items():
            if isinstance(hlist, list):
                canonical_hook_hashes[str(hname)] = {str(h) for h in hlist}
    for hname in VERBATIM_HOOKS:
        tmpl_h = bundle_dir / "templates" / "hooks" / hname
        if tmpl_h.is_file():
            canonical_hook_hashes.setdefault(hname, set()).add(_canonical_sha256(tmpl_h.read_bytes()))

    # 1. Local skills
    skills_dir = agents_dir / "skills"
    if skills_dir.is_dir():
        for sdir in sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
            sname = sdir.name
            skill_md = sdir / "SKILL.md"
            rel_dir = f".agents/skills/{sname}"
            if sname not in promoted_skills:
                preserved.append({"kind": "custom_skill", "target": rel_dir, "reason": "workspace_specific_skill"})
                continue
            if not skill_md.is_file():
                review_custom.append({"kind": "skill_dir", "target": rel_dir, "reason": "missing_skill_md"})
                continue

            raw = skill_md.read_bytes()
            text = raw.decode("utf-8", errors="replace")
            fm, _ = _parse_frontmatter(text)
            if "workspace override" in fm.get("description", "").lower():
                preserved.append(
                    {
                        "kind": "workspace_override_skill",
                        "target": f"{rel_dir}/SKILL.md",
                        "reason": "explicit_workspace_override",
                    }
                )
                continue

            extra_files = sorted(
                p.relative_to(sdir).as_posix()
                for p in sdir.rglob("*")
                if p.is_file() and p.name != "SKILL.md" and "__pycache__" not in p.parts and p.suffix != ".pyc"
            )
            if extra_files:
                review_custom.append(
                    {
                        "kind": "custom_skill",
                        "target": rel_dir,
                        "reason": "extra_files_in_skill_dir",
                        "detail": f"contains extra file(s): {', '.join(extra_files[:4])}",
                    }
                )
                continue

            tmpl_s = bundle_dir / "templates" / "skills" / sname / "SKILL.md.tmpl"
            if not tmpl_s.is_file():
                review_custom.append(
                    {
                        "kind": "custom_skill",
                        "target": f"{rel_dir}/SKILL.md",
                        "reason": "no_canonical_template_in_bundle",
                    }
                )
                continue

            tmpl_raw = tmpl_s.read_bytes()
            tmpl_text = tmpl_raw.decode("utf-8", errors="replace")
            raw_sha = _canonical_sha256(raw)
            if raw_sha == _canonical_sha256(tmpl_raw) or raw_sha in LEGACY_CANONICAL_SKILL_HASHES.get(sname, frozenset()):
                safe_prune.append(
                    {
                        "kind": "skill_duplicate",
                        "skill": sname,
                        "target": rel_dir,
                        "reason": "canonical_sha256_match",
                    }
                )
                continue

            matched, captured = _match_canonical_skill_template(tmpl_text, text)
            if matched:
                for ck, cv in captured.items():
                    norm_key = "INSTALL_TARGETS" if ck == "INSTALL_COMMANDS" else ck
                    if norm_key not in skill_extracted:
                        skill_extracted[norm_key] = cv
                safe_prune.append(
                    {
                        "kind": "skill_duplicate",
                        "skill": sname,
                        "target": rel_dir,
                        "reason": "canonical_template_match",
                    }
                )
            else:
                review_custom.append(
                    {
                        "kind": "custom_skill",
                        "skill": sname,
                        "target": f"{rel_dir}/SKILL.md",
                        "reason": "customized_without_override_prefix",
                        "detail": _diff_summary(tmpl_text, text),
                    }
                )

    # 2. Local hooks & hooks.json
    hooks_dir = agents_dir / "hooks"
    safe_hook_names: set[str] = set()
    kept_hook_names: set[str] = set()
    if hooks_dir.is_dir():
        for hfile in sorted(p for p in hooks_dir.iterdir() if p.is_file() and not p.name.startswith(".")):
            if hfile.suffix == ".pyc":
                continue
            hname = hfile.name
            rel_h = f".agents/hooks/{hname}"
            if hname in canonical_hook_hashes:
                digest = _canonical_sha256(hfile.read_bytes())
                if digest in canonical_hook_hashes[hname]:
                    safe_hook_names.add(hname)
                    safe_prune.append(
                        {
                            "kind": "hook_duplicate",
                            "target": rel_h,
                            "reason": "canonical_sha256_match",
                        }
                    )
                else:
                    kept_hook_names.add(hname)
                    review_custom.append(
                        {
                            "kind": "custom_hook",
                            "target": rel_h,
                            "reason": "modified_from_canonical_hook",
                            "detail": "SHA-256 differs from canonical global hook; review before removing",
                        }
                    )
            elif hname.lower() in LEGACY_AUTOFORMAT_NAMES:
                if _is_pure_legacy_autoformat(hfile):
                    safe_hook_names.add(hname)
                    safe_prune.append(
                        {
                            "kind": "hook_legacy_autoformat",
                            "target": rel_h,
                            "reason": "superseded_by_global_autoformat",
                        }
                    )
                else:
                    kept_hook_names.add(hname)
                    review_custom.append(
                        {
                            "kind": "custom_hook",
                            "target": rel_h,
                            "reason": "custom_autoformat_hook",
                            "detail": "contains non-standard or custom logic; review before removing",
                        }
                    )
            else:
                kept_hook_names.add(hname)
                preserved.append(
                    {
                        "kind": "additive_hook",
                        "target": rel_h,
                        "reason": "workspace_specific_hook",
                    }
                )

    hooks_json = agents_dir / "hooks.json"
    if hooks_json.is_file():
        try:
            hdata = json.loads(hooks_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            rule_issues.append(f"invalid .agents/hooks.json: {exc}")
            hdata = None
        if hdata is not None:
            if not isinstance(hdata, dict):
                rule_issues.append(".agents/hooks.json root must be a JSON object")
            else:
                if "hooks" in hdata:
                    rule_issues.append(".agents/hooks.json contains legacy top-level 'hooks' wrapper")
                for cmd in _extract_cmd_strings(hdata):
                    if ".agents/hooks/" in cmd.replace("\\", "/"):
                        rule_issues.append(f"broken relative path '.agents/hooks/' in hooks.json: {cmd}")
                    m_ref = re.search(r"(?:^|\s)(?:\./|\.\\)?(hooks[/\\][^\s\"']+)", cmd)
                    if m_ref:
                        rel_ref = m_ref.group(1).replace("\\", "/")
                        if not (agents_dir / rel_ref).is_file():
                            rule_issues.append(f"missing referenced hook script in hooks.json: ./{rel_ref}")

                superseded_keys: list[str] = []
                custom_keys: list[str] = []
                for key, val in hdata.items():
                    if key == "hooks":
                        custom_keys.append(key)
                        continue
                    cmds = _extract_cmd_strings(val)
                    if not cmds:
                        custom_keys.append(key)
                        continue
                    all_superseded = True
                    for cmd in cmds:
                        m_ref = re.search(r"(?:^|\s)(?:\./|\.\\)?hooks[/\\]([^\s\"']+)", cmd)
                        if m_ref:
                            if m_ref.group(1) not in safe_hook_names:
                                all_superseded = False
                                break
                        else:
                            if not (
                                STANDARD_FORMATTER_RE.search(cmd) and not CUSTOM_HOOK_SIDE_EFFECT_RE.search(cmd)
                            ):
                                all_superseded = False
                                break
                    if all_superseded:
                        superseded_keys.append(key)
                    else:
                        custom_keys.append(key)

                if superseded_keys and not custom_keys and not kept_hook_names:
                    safe_prune.append(
                        {
                            "kind": "hooks_json_duplicate",
                            "target": ".agents/hooks.json",
                            "reason": "all_entries_superseded_by_global_hooks",
                            "entries": superseded_keys,
                        }
                    )
                elif superseded_keys:
                    review_custom.append(
                        {
                            "kind": "partial_prune_review",
                            "target": ".agents/hooks.json",
                            "reason": "mixed_superseded_and_custom_hooks",
                            "superseded_keys": superseded_keys,
                            "kept_keys": custom_keys,
                        }
                    )
                else:
                    preserved.append(
                        {
                            "kind": "additive_hooks_json",
                            "target": ".agents/hooks.json",
                            "reason": "workspace_specific_hooks",
                        }
                    )

    # 3. Domain rules in .agents/rules/ (never auto-pruned)
    rules_dir = agents_dir / "rules"
    if rules_dir.is_dir():
        for rfile in sorted(p for p in rules_dir.glob("*.md") if p.is_file()):
            if rfile.name in ("agent.md", "architecture.md"):
                continue
            rel_r = f".agents/rules/{rfile.name}"
            if rfile.name.lower() in GENERIC_STACK_RULE_FILES:
                review_rules.append(
                    {
                        "kind": "possible_generic_stack_rule",
                        "target": rel_r,
                        "reason": "review_against_global_stack_skill",
                    }
                )
            else:
                preserved.append(
                    {
                        "kind": "domain_rule",
                        "target": rel_r,
                        "reason": "unique_project_domain_rule",
                    }
                )

    pruning = {
        "safe_prune": safe_prune,
        "review_custom": review_custom,
        "preserved": preserved,
        "review_rules": review_rules,
    }
    return pruning, rule_issues, skill_extracted


def _check_desk(project_dir: Path) -> tuple[list[str], list[str]]:
    desk_drift: list[str] = []
    warnings: list[str] = []
    dev_dir = project_dir / ".Development"

    for sub in DEV_SUBDIRS:
        if not (dev_dir / sub).is_dir():
            desk_drift.append(f"missing .Development/{sub}/")

    for fname in DEV_LEDGERS:
        fpath = dev_dir / fname
        if not fpath.is_file():
            desk_drift.append(f"missing .Development/{fname}")
            continue
        ltxt = fpath.read_text(encoding="utf-8", errors="replace")
        if "| Updated |" not in ltxt:
            desk_drift.append(f"{fname}: missing Desk v2 Status Table")
        expected_nav = "./Bug-Ledger.md" if fname == "TODO.md" else "./TODO.md"
        if expected_nav not in ltxt:
            desk_drift.append(f"{fname}: missing Desk v2 cross-ledger nav bar")
        if fname == "TODO.md" and "## 🅿️ Parked-Cut" in ltxt:
            desk_drift.append("TODO.md: ungrouped Desk v1 Parked-Cut heading")
        if fname in ("Bug-Ledger.md", "Technical-Debt.md") and "🔴 [Critical]" not in ltxt:
            desk_drift.append(f"{fname}: missing Desk v2 severity emojis")
        if fname == "Friction-Log.md" and "🛑 [Blocks work]" not in ltxt:
            desk_drift.append("Friction-Log.md: missing Desk v2 severity emojis")
        if re.search(r"user\s+ticks\s+`?\[x\]`?", ltxt, re.I):
            desk_drift.append(f"{fname}: contains legacy user-tick wording")
        unfolded = _count_unfolded_done_items(ltxt)
        if unfolded > 8:
            desk_drift.append(f"{fname}: {unfolded} unfolded Done items (>8)")

    triage_dir = dev_dir / "04-QA-Triage"
    if triage_dir.is_dir():
        lingering = sorted(p.name for p in triage_dir.iterdir() if p.is_file() and p.name != ".gitkeep")
        if lingering:
            warnings.append(f"04-QA-Triage/ has {len(lingering)} unarchived file(s): {', '.join(lingering[:3])}")

    return desk_drift, warnings


def _load_tsconfig_compiler_options(tsconfig_path: Path, depth: int = 0) -> dict[str, Any]:
    if depth > 4 or not tsconfig_path.is_file():
        return {}
    raw = tsconfig_path.read_text(encoding="utf-8", errors="replace")
    stripped = _strip_jsonc_comments(raw)
    cleaned = re.sub(r",(\s*[}\]])", r"\1", stripped)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    merged: dict[str, Any] = {}
    extends = data.get("extends")
    if isinstance(extends, str) and extends.startswith("."):
        parent_path = (tsconfig_path.parent / extends).resolve()
        if not parent_path.is_file() and not parent_path.suffix:
            parent_path = parent_path.with_suffix(".json")
        merged.update(_load_tsconfig_compiler_options(parent_path, depth + 1))
    opts = data.get("compilerOptions")
    if isinstance(opts, dict):
        merged.update(opts)
    return merged


def _check_compiler_baselines(project_dir: Path, strict_v2: bool) -> list[str]:
    drift: list[str] = []
    for rel in ("Cargo.toml", "daemon/Cargo.toml"):
        cargo = project_dir / rel
        if not cargo.is_file():
            continue
        txt = cargo.read_text(encoding="utf-8", errors="replace")
        missing: list[str] = []
        if "[workspace.lints.clippy]" not in txt and "[lints.clippy]" not in txt:
            missing.append("[workspace.lints.clippy]")
        keys_to_check = RUST_REQUIRED_CLIPPY_KEYS if strict_v2 else ("unwrap_used",)
        for key in keys_to_check:
            if not re.search(rf"(?m)^\s*{re.escape(key)}\s*=", txt):
                missing.append(key)
        if missing:
            drift.append(f"{rel} missing compiler lint(s): {', '.join(missing)}")

        if strict_v2:
            clippy_toml = cargo.parent / "clippy.toml"
            rel_clippy = "clippy.toml" if cargo.parent == project_dir else f"{cargo.parent.name}/clippy.toml"
            if not clippy_toml.is_file():
                drift.append(f"missing {rel_clippy} (test unwrap/expect allowances)")
            else:
                ctxt = clippy_toml.read_text(encoding="utf-8", errors="replace")
                missing_clippy: list[str] = []
                if not re.search(r"(?m)^\s*allow-unwrap-in-tests\s*=\s*true\b", ctxt):
                    missing_clippy.append("allow-unwrap-in-tests = true")
                if not re.search(r"(?m)^\s*allow-expect-in-tests\s*=\s*true\b", ctxt):
                    missing_clippy.append("allow-expect-in-tests = true")
                if missing_clippy:
                    drift.append(f"{rel_clippy} missing: {', '.join(missing_clippy)}")

    tsconfig = project_dir / "tsconfig.json"
    if tsconfig.is_file():
        opts = _load_tsconfig_compiler_options(tsconfig)
        if opts:
            missing_ts = [k for k in ("strict", "noUncheckedIndexedAccess") if opts.get(k) is not True]
        else:
            stripped = _strip_jsonc_comments(tsconfig.read_text(encoding="utf-8", errors="replace"))
            missing_ts = []
            if not re.search(r'"strict"\s*:\s*true\b', stripped):
                missing_ts.append("strict")
            if not re.search(r'"noUncheckedIndexedAccess"\s*:\s*true\b', stripped):
                missing_ts.append("noUncheckedIndexedAccess")
        if missing_ts:
            drift.append(f"tsconfig.json missing compiler flag(s): {', '.join(missing_ts)}")

    return drift


def _check_storefront(project_dir: Path, is_private: bool) -> list[str]:
    warnings: list[str] = []
    if not is_private:
        readme = project_dir / "README.md"
        if not readme.is_file():
            warnings.append("missing README.md")
        else:
            rtxt = readme.read_text(encoding="utf-8", errors="replace")
            bits: list[str] = []
            if "flat-square" not in rtxt:
                bits.append("flat-square badges")
            if "diagnostics" not in rtxt.lower():
                bits.append("Diagnostics section")
            if bits:
                warnings.append(f"README.md storefront missing: {', '.join(bits)}")
    return warnings


def _compute_required_vscode_extensions(
    project_dir: Path,
    manifest: dict[str, Any],
    active_stacks: list[str],
    bundle_schema: int,
) -> list[str]:
    required: list[str] = []

    def add_ext(ext: str) -> None:
        if ext and ext not in required:
            required.append(ext)

    for ext in manifest.get("universal_vscode_extensions") or []:
        add_ext(str(ext))

    if bundle_schema < 2:
        return required

    stack_map = manifest.get("stack_vscode_map") or {}
    profiles = manifest.get("stack_vscode_profiles") or {}
    if not isinstance(stack_map, dict) or not isinstance(profiles, dict):
        return required

    pkg_data = _load_json_dict(project_dir / "package.json")
    pkg_deps: set[str] = set()
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        sec_val = pkg_data.get(section)
        if isinstance(sec_val, dict):
            pkg_deps.update(str(k).lower() for k in sec_val.keys())
    uses_svelte = any(project_dir.glob("svelte.config.*")) or any("svelte" in d for d in pkg_deps)
    uses_tailwind = any("tailwind" in d for d in pkg_deps)
    has_rust_daemon = (project_dir / "daemon" / "Cargo.toml").is_file() or ("stack-rust-core" in active_stacks)

    for stack in active_stacks:
        profile = stack_map.get(stack)
        if not isinstance(profile, str):
            continue
        exts = profiles.get(profile)
        if not isinstance(exts, list):
            continue
        for ext in exts:
            ext_str = str(ext)
            if stack == "stack-web-ts":
                if ext_str == "svelte.svelte-vscode" and not uses_svelte:
                    continue
                if ext_str == "bradlc.vscode-tailwindcss" and not uses_tailwind:
                    continue
            if stack == "stack-gnome-gjs" and not has_rust_daemon:
                if ext_str in ("rust-lang.rust-analyzer", "tamasfe.even-better-toml"):
                    continue
            add_ext(ext_str)
    return required


def _check_shared_dependencies(
    project_dir: Path,
    project_name: str,
    is_private: bool,
    manifest: dict[str, Any],
) -> list[str]:
    drift: list[str] = []
    specs = manifest.get("shared_dependencies") or []
    if not isinstance(specs, list):
        return drift

    cargo_files: list[Path] = []
    for rel in ("Cargo.toml", "daemon/Cargo.toml"):
        p = project_dir / rel
        if p.is_file():
            cargo_files.append(p)
    crates_dir = project_dir / "crates"
    if crates_dir.is_dir():
        cargo_files.extend(sorted(crates_dir.glob("*/Cargo.toml")))

    lock_versions: dict[str, str] = {}
    for lock_rel in ("Cargo.lock", "daemon/Cargo.lock"):
        lock_path = project_dir / lock_rel
        if not lock_path.is_file():
            continue
        lock_txt = lock_path.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(
            r'\[\[package\]\]\s+name\s*=\s*"([^"]+)"\s+version\s*=\s*"([^"]+)"',
            lock_txt,
        ):
            lock_versions[m.group(1)] = m.group(2)

    for spec in specs:
        if not isinstance(spec, dict):
            continue
        excluded = {str(x) for x in (spec.get("excluded_projects") or [])}
        if is_private or project_name in excluded:
            continue
        if spec.get("ecosystem") != "rust" or not cargo_files:
            continue
        crates = [str(c) for c in (spec.get("crates") or [])]
        dep_label = str(spec.get("name") or "shared-dependency")
        latest_ver = str(spec.get("latest_version") or "").strip() or None
        latest_tag = str(spec.get("latest_tag") or "").strip() or None

        for cf in cargo_files:
            rel_cf = cf.relative_to(project_dir).as_posix()
            txt = cf.read_text(encoding="utf-8", errors="replace")
            for crate in crates:
                line_m = re.search(rf"(?m)^\s*{re.escape(crate)}\s*=\s*(.+)$", txt)
                if not line_m:
                    continue
                rhs = line_m.group(1).strip()
                if "workspace = true" in rhs or "workspace=true" in rhs:
                    continue
                path_m = re.search(r'path\s*=\s*"([^"]+)"', rhs)
                if path_m and path_m.group(1).startswith(".."):
                    drift.append(f"{rel_cf}: {crate} uses external local path ({path_m.group(1)}) instead of pinned git tag")
                    continue
                tag_m = re.search(r'tag\s*=\s*"([^"]+)"', rhs)
                branch_m = re.search(r'branch\s*=\s*"([^"]+)"', rhs)
                rev_m = re.search(r'rev\s*=\s*"([^"]+)"', rhs)
                ver_m = re.search(r'version\s*=\s*"([^"]+)"', rhs) or re.match(r'^"([^"]+)"$', rhs)
                if branch_m and not tag_m and not rev_m:
                    drift.append(f"{rel_cf}: {crate} ({dep_label}) tracks unpinned branch '{branch_m.group(1)}'")
                if tag_m and latest_tag and tag_m.group(1) != latest_tag:
                    drift.append(f"{rel_cf}: {crate} pinned to {tag_m.group(1)} (latest {dep_label} tag: {latest_tag})")
                elif ver_m and latest_ver and ver_m.group(1).lstrip("^~=") != latest_ver:
                    drift.append(f"{rel_cf}: {crate} version {ver_m.group(1)} (latest {dep_label}: {latest_ver})")
                elif crate in lock_versions and latest_ver and lock_versions[crate] != latest_ver:
                    drift.append(f"Cargo.lock: {crate} locked at {lock_versions[crate]} (latest {dep_label}: {latest_ver})")
    return drift


def _find_pending_handoffs(
    bundle_dir: Path,
    project_name: str,
    applied_handoffs: set[str],
) -> list[dict[str, str]]:
    handoffs_dir = bundle_dir / "handoffs"
    if not handoffs_dir.is_dir():
        return []
    pending: list[dict[str, str]] = []
    proj_low = project_name.lower()
    for fpath in sorted(handoffs_dir.glob("*.md")):
        if fpath.name.lower() == "readme.md":
            continue
        raw = fpath.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        fm, body = _parse_frontmatter(text)
        target_name = fm.get("project", "").lower()
        fname_low = fpath.name.lower()
        matched = (
            fname_low == "_all.md"
            or fname_low == f"{proj_low}.md"
            or fname_low == f"auto-audit-{proj_low}.md"
            or target_name in ("all", "*", proj_low)
        )
        if not matched:
            continue
        hid = fm.get("id") or f"{fpath.stem}-{_canonical_sha256(raw)[:8]}"
        if hid in applied_handoffs:
            continue
        pending.append(
            {
                "id": hid,
                "file": fpath.name,
                "path": str(fpath),
                "title": fm.get("title") or fpath.stem,
                "created": fm.get("created") or "",
                "body": body.strip(),
            }
        )
    return pending


# --- Public API ---


def inspect_project(project_dir: Path, bundle_dir: Path) -> dict[str, Any]:
    """Inspect a project workspace against the packaged standards bundle."""
    resolved = project_dir.expanduser().resolve()
    project_name = resolved.name
    bundle_present = (bundle_dir / "manifest.json").is_file()
    manifest = _load_json_dict(bundle_dir / "manifest.json")
    sync = _load_json_dict(resolved / ".agents" / ".foundry-sync.json")

    bundle_schema = int(manifest.get("schema") or 1) if isinstance(manifest.get("schema"), int) else 1
    current_version = str(sync.get("standards_version") or "unversioned")
    current_desk_schema = int(sync.get("desk_schema") or 0) if isinstance(sync.get("desk_schema"), int) else 0
    current_sync_schema = (
        int(sync.get("sync_schema") or (1 if sync else 0))
        if isinstance(sync.get("sync_schema"), int) or not sync.get("sync_schema")
        else 1
    )
    applied_handoffs = [str(x) for x in (sync.get("applied_handoffs") or [])]
    sync_stacks = [str(x) for x in (sync.get("stack_standards") or [])] if isinstance(sync.get("stack_standards"), list) else []

    target_version = str(manifest.get("standards_version") or "unknown")
    target_desk_schema = int(manifest.get("desk_schema") or 2) if isinstance(manifest.get("desk_schema"), int) else 2
    target_sync_schema = int(manifest.get("sync_schema") or bundle_schema) if isinstance(manifest.get("sync_schema"), int) else bundle_schema
    target_agent_schema = int(manifest.get("agent_schema") or bundle_schema) if isinstance(manifest.get("agent_schema"), int) else bundle_schema
    standards_plugin = str(manifest.get("standards_plugin") or "studio-standards")
    standards_scope = str(
        manifest.get("standards_scope")
        or sync.get("standards_scope")
        or ("projects-only" if (resolved / ".agents" / "rules" / "studio-standards.md").is_file() else "global")
    ).strip().lower()

    agent_md = resolved / ".agents" / "rules" / "agent.md"
    agent_txt = agent_md.read_text(encoding="utf-8", errors="replace") if agent_md.is_file() else ""
    private_set = {str(p) for p in (manifest.get("private_projects") or [])}
    is_private = (project_name in private_set) or bool(
        re.search(r"strictly\s+(?:proprietary|private)|closed-source\s+forever", agent_txt, re.I)
    )

    rule_issues: list[str] = []
    if not agent_md.is_file():
        rule_issues.append("missing .agents/rules/agent.md")
    else:
        if not re.match(r"\A---\r?\n.*?\btrigger:\s*always_on\b.*?\r?\n---(?:\r?\n|$)", agent_txt, re.S):
            rule_issues.append("missing 'trigger: always_on' frontmatter in .agents/rules/agent.md")
        if not re.search(r"portability", agent_txt, re.I):
            rule_issues.append("missing Portability declaration in .agents/rules/agent.md")

    if not (resolved / ".agents" / "rules" / "architecture.md").is_file():
        rule_issues.append("missing .agents/rules/architecture.md")

    if is_private and resolved.is_dir():
        oss_lic = [p.name for p in resolved.iterdir() if p.is_file() and p.name.upper().startswith(("LICENSE", "COPYING"))]
        if oss_lic:
            rule_issues.append(f"private project has OSS license file(s): {oss_lic}")

    extracted = _extract_placeholders(resolved, agent_txt)
    schema_v2_info = _check_agent_schema_v2(agent_txt)
    inferred_stacks = _infer_stacks(resolved)

    template_drift: list[dict[str, Any]] = []
    pruning: dict[str, list[dict[str, Any]]] = {
        "safe_prune": [],
        "review_custom": [],
        "preserved": [],
        "review_rules": [],
    }
    stack_drift: list[str] = []
    baseline_drift: list[str] = []
    shared_dependency_drift: list[str] = []

    if bundle_schema >= 2:
        if standards_scope == "projects-only":
            hook_drift, hook_issues = _check_hooks_v1(resolved, bundle_dir)
            rule_issues.extend(hook_issues)
            template_drift = hook_drift + _check_skills_v1(resolved, bundle_dir, is_private)
        else:
            pruning, hook_issues, skill_extracted = _analyze_pruning_v2(resolved, bundle_dir, manifest)
            rule_issues.extend(hook_issues)
            for k, v in skill_extracted.items():
                if k not in extracted:
                    extracted[k] = v

        local_stack_skills = {
            p.parent.name
            for p in (resolved / ".agents" / "skills").glob("stack-*/SKILL.md")
            if p.is_file()
        }
        available_stacks = set(str(s) for s in (manifest.get("available_stack_skills") or [])) | local_stack_skills
        dormant_stacks = set(str(s) for s in (manifest.get("dormant_stack_skills") or []))
        declared_stacks = list(schema_v2_info["declared_stacks"])
        active_stacks = declared_stacks or [s for s in inferred_stacks if s in available_stacks]

        for st in declared_stacks:
            if available_stacks and st not in available_stacks:
                if st in dormant_stacks:
                    stack_drift.append(f"declared stack '{st}' is dormant and needs promotion to global plugin")
                else:
                    stack_drift.append(f"declared stack '{st}' not found in global plugin")
        if declared_stacks:
            for inf in inferred_stacks:
                if inf in available_stacks and inf not in declared_stacks:
                    stack_drift.append(f"inferred stack '{inf}' missing from agent.md Stack Standard")
            if current_sync_schema >= 2 and sorted(sync_stacks) != sorted(declared_stacks):
                stack_drift.append(
                    f".foundry-sync.json stack_standards {sync_stacks} != agent.md {declared_stacks}"
                )

        baseline_drift = _check_compiler_baselines(resolved, strict_v2=True)
        shared_dependency_drift = _check_shared_dependencies(resolved, project_name, is_private, manifest)
    else:
        hook_drift, hook_issues = _check_hooks_v1(resolved, bundle_dir)
        rule_issues.extend(hook_issues)
        skill_drift = _check_skills_v1(resolved, bundle_dir, is_private)
        template_drift = hook_drift + skill_drift
        active_stacks = []

    req_exts = _compute_required_vscode_extensions(resolved, manifest, active_stacks, bundle_schema)
    ext_data = _load_json_dict(resolved / ".vscode" / "extensions.json")
    recs = {str(x) for x in (ext_data.get("recommendations") or [])} if isinstance(ext_data.get("recommendations"), list) else set()
    missing_vscode_extensions = [e for e in req_exts if e not in recs]

    desk_drift, hygiene_warnings = _check_desk(resolved)
    gitignore = resolved / ".gitignore"
    if gitignore.is_file():
        gtxt = gitignore.read_text(encoding="utf-8", errors="replace")
        missing_gi = [tok for tok in (".agents", ".Development", ".vscode") if tok not in gtxt]
        if missing_gi:
            hygiene_warnings.append(f".gitignore missing entries: {', '.join(missing_gi)}")
    else:
        hygiene_warnings.append("missing .gitignore")

    if bundle_schema < 2:
        hygiene_warnings.extend(_check_compiler_baselines(resolved, strict_v2=False))
    hygiene_warnings.extend(_check_storefront(resolved, is_private))
    pending_handoffs = _find_pending_handoffs(bundle_dir, project_name, set(applied_handoffs))

    declared_emoji, effective_emoji = _infer_project_emoji(resolved, agent_txt, active_stacks)
    agent_migration = {
        "current_agent_schema": schema_v2_info["agent_schema"],
        "target_agent_schema": target_agent_schema,
        "missing_fields": schema_v2_info["missing_fields"],
        "declared_stacks": schema_v2_info["declared_stacks"],
        "inferred_stacks": inferred_stacks,
        "declared_emoji": declared_emoji,
        "project_emoji": effective_emoji,
    }

    if bundle_schema >= 2:
        up_to_date = bool(
            bundle_present
            and current_version == target_version
            and current_desk_schema >= target_desk_schema
            and current_sync_schema >= target_sync_schema
            and schema_v2_info["agent_schema"] >= target_agent_schema
            and not pruning["safe_prune"]
            and not template_drift
            and not stack_drift
            and not baseline_drift
            and not shared_dependency_drift
            and not desk_drift
            and not missing_vscode_extensions
            and not pending_handoffs
            and not rule_issues
        )
    else:
        up_to_date = bool(
            bundle_present
            and current_version == target_version
            and current_desk_schema >= target_desk_schema
            and not template_drift
            and not desk_drift
            and not missing_vscode_extensions
            and not pending_handoffs
            and not rule_issues
        )

    return {
        "bundle_schema": bundle_schema,
        "project_name": project_name,
        "project_dir": str(resolved),
        "bundle_dir": str(bundle_dir),
        "bundle_present": bundle_present,
        "standards_plugin": standards_plugin,
        "is_private": is_private,
        "current_version": current_version,
        "target_version": target_version,
        "current_sync_schema": current_sync_schema,
        "target_sync_schema": target_sync_schema,
        "current_desk_schema": current_desk_schema,
        "target_desk_schema": target_desk_schema,
        "applied_handoffs": applied_handoffs,
        "extracted_placeholders": extracted,
        "agent_migration": agent_migration,
        "pruning": pruning,
        "stack_drift": stack_drift,
        "baseline_drift": baseline_drift,
        "shared_dependency_drift": shared_dependency_drift,
        "template_drift": template_drift,
        "rule_issues": rule_issues,
        "missing_vscode_extensions": missing_vscode_extensions,
        "desk_drift": desk_drift,
        "hygiene_warnings": hygiene_warnings,
        "pending_handoffs": pending_handoffs,
        "up_to_date": up_to_date,
    }


def _print_summary(report: dict[str, Any]) -> None:
    status = "UP TO DATE" if report["up_to_date"] else "UPGRADE AVAILABLE"
    agent_mig = report.get("agent_migration") or {}
    print(
        f"[{status}] {report['project_name']}: "
        f"{report['current_version']} -> {report['target_version']} "
        f"(sync v{report.get('current_sync_schema', 0)} -> v{report.get('target_sync_schema', 1)}, "
        f"agent v{agent_mig.get('current_agent_schema', 1)} -> v{agent_mig.get('target_agent_schema', 1)}, "
        f"desk v{report['current_desk_schema']} -> v{report['target_desk_schema']})"
    )
    pruning = report.get("pruning") or {}
    if pruning.get("safe_prune"):
        print(f"  Safe prune duplicates: {[d['target'] for d in pruning['safe_prune']]}")
    if pruning.get("review_custom"):
        print(f"  Custom files to review (NOT auto-pruned): {[d['target'] for d in pruning['review_custom']]}")
    if pruning.get("preserved"):
        print(f"  Preserved custom/domain files: {[d['target'] for d in pruning['preserved']]}")
    if pruning.get("review_rules"):
        print(f"  Rules to review vs global stack skills: {[d['target'] for d in pruning['review_rules']]}")
    if agent_mig.get("missing_fields"):
        print(f"  agent.md Schema v2 missing fields: {agent_mig['missing_fields']}")
    if report.get("stack_drift"):
        print(f"  Stack Standard drift: {report['stack_drift']}")
    if report.get("baseline_drift"):
        print(f"  Compiler baseline drift: {report['baseline_drift']}")
    if report.get("shared_dependency_drift"):
        print(f"  Shared dependency drift: {report['shared_dependency_drift']}")
    if report["template_drift"]:
        print(f"  Templates drifted: {[d['target'] for d in report['template_drift']]}")
    if report["rule_issues"]:
        print(f"  Rule/hook issues: {report['rule_issues']}")
    if report["missing_vscode_extensions"]:
        print(f"  Missing VS Code extensions: {report['missing_vscode_extensions']}")
    if report["desk_drift"]:
        print(f"  Desk v2 drift: {report['desk_drift']}")
    if report["pending_handoffs"]:
        print(f"  Pending PM handoffs: {[h['id'] for h in report['pending_handoffs']]}")
    if report["hygiene_warnings"]:
        print(f"  Hygiene warnings: {report['hygiene_warnings']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only project drift and PM handoff inspector.")
    parser.add_argument("--project-dir", "--project-root", dest="project_dir", default=".", help="Project workspace root")
    parser.add_argument(
        "--bundle",
        "--bundle-dir",
        dest="bundle_dir",
        default=str(Path(__file__).resolve().parent.parent / "bundle"),
        help="Path to upgrade-project bundle directory",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    report = inspect_project(Path(args.project_dir), Path(args.bundle_dir))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        _print_summary(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
