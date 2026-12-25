#!/usr/bin/env python3
"""Cross-OS, idempotent onboarding renderer for Antigravity-Foundry (/init)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from foundry_lib import (
    DEFAULT_IGNORED_DIRS,
    MAX_RULE_BYTES,
    atomic_write_bytes,
    atomic_write_text,
    build_upgrade_bundle,
    derive_default_hub_title,
    detect_host_environment,
    expand_path,
    format_ecosystem_matrix,
    get_foundry_root,
    parse_registry_projects,
    run_cmd,
    slugify,
    stamp_hooks_python_cmd,
    stamp_mcp_python_cmd,
)

STRUCTURED_GUARDRAILS = (
    "- **Strict `/approve` Stop-Gate & Standalone Slash-Command Rule:** Do NOT create, edit, or delete product code "
    "or governance files from plain-text replies (\"yes\", \"looks good\", questions). Slash commands (`/approve`, "
    "`/meta`, `/wrapup`, etc.) ONLY execute when triggered via Antigravity's slash-command pill (`<SKILL>`), clicked "
    "via **Proceed** on a Plan Artifact, or placed **alone on their own standalone line** with clear execution intent—"
    "never when mentioned inside a conversational sentence or question. *(Pre-`/approve` turns run read-only checks, "
    "update `.Development/`, or write `implementation_plan_{slug}.md` and **STOP**.)*\n"
    "- **Governance Lock (`/meta`):** Workspace governance files (`.agents/`, `.vscode/`, root configs) "
    "stay locked during normal feature work. `/meta` enters review/proposal mode only; edits still require "
    "`/approve` or **Proceed**.\n"
    "- **Scale Gate:** For changes touching ≥ 3 files or new systems, write a uniquely named "
    "`implementation_plan_{slug}.md` artifact with `RequestFeedback: true` (never overwrite an approved plan URI).\n"
    "- **Agent-Managed Desk Exception (`.Development/`):** Ledger status, bug, debt, friction, and archive "
    "maintenance is automatic without `/approve`; net-new brainstorm or `/review` ideas are parked in "
    "`TODO.md` only when chosen by the user."
)

VIBE_GUARDRAILS = (
    "- **Fast / Vibe Mode:** Safety hooks (`dangerous-git.py`, `scan-secrets-edit.py`) stay active at all "
    "times, and large or multi-file changes (≥ 3 files / new systems) still get a Plan Artifact "
    "(`implementation_plan_{slug}.md`). Small, clear tweaks may proceed without requiring `/approve`.\n"
    "- **Desk Exception (`.Development/`):** Agent-managed ledgers and subfolders stay up to date "
    "automatically."
)

EXPERIENCE_LEVEL_LABELS: dict[str, str] = {
    "guided": "New to Coding / Guided",
    "intermediate": "Intermediate Builder",
    "senior": "Senior / Experienced",
}

EXPERIENCE_MODE_BLOCKS: dict[str, str] = {
    "guided": (
        "- **Coaching Style (`New to Coding / Guided`):** Explain technical terms, flags, and commands in plain "
        "English without jargon walls. Recommend beginner-friendly stacks and simple defaults, walk one small "
        "step at a time, and treat advanced extras (like property testing or formal verification) as optional "
        "until the user asks."
    ),
    "intermediate": (
        "- **Coaching Style (`Intermediate Builder`):** Give clear, concise *why* notes for key commands, "
        "architecture boundaries, and tradeoffs without over-explaining everyday basics."
    ),
    "senior": (
        "- **Coaching Style (`Senior / Experienced`):** Keep explanations terse and high-density. Skip "
        "beginner walkthroughs unless asked and lead directly with diffs, invariants, and verification output."
    ),
}

VISUAL_STYLE_LABELS: dict[str, str] = {
    "native-clean": "Clean & Native",
    "per-project": "Decide Per Project",
    "tactile-craft": "Tactile & Crafted",
    "bold-expressive": "Bold & Expressive",
}

VISUAL_STYLE_BLOCKS: dict[str, str] = {
    "native-clean": (
        "Prioritize **native OS controls**, calm neutral surfaces, live OS light/dark + accent colors, "
        "crisp vector icons, and **optical centering** over naive mathematical centering. Maintain a "
        "consistent light direction within each individual asset, and ban visual clutter, muddy shadows, "
        "or generic purple-cyan gradients."
    ),
    "per-project": (
        "No single house aesthetic is locked globally. At the start of each project, confirm the desired "
        "visual mood, palette, and lighting fresh with the user—then stay internally consistent in "
        "contrast, optical centering, and light direction across that project's assets."
    ),
    "tactile-craft": (
        "Aim for **subtle physical materiality** (soft bevels, honest surface textures, crisp edges), a "
        "unified directional top-left key light (`~315°`) with subtle top-edge catch-lights, grounded soft "
        "ambient shadows, curated accents (avoiding generic purple-cyan gradients), and optional subtle "
        "micro-audio for games with an always-visible 1-click **Mute** toggle."
    ),
    "bold-expressive": (
        "Use **confident typography**, purposeful vibrant accents, expressive shapes, and crisp **WCAG AA** "
        "contrast in both Light and Dark modes. Keep visual hierarchy unmistakable and pair energetic "
        "transitions with clean reduced-motion fallbacks."
    ),
}


def _detect_project_stack(project_dir: Path) -> tuple[str, str]:
    if (project_dir / "Cargo.toml").is_file():
        cargo_txt = (project_dir / "Cargo.toml").read_text(encoding="utf-8", errors="replace")
        if "gtk4" in cargo_txt or "libadwaita" in cargo_txt:
            return "rust-gtk4", "Rust + GTK4/Libadwaita"
        return "rust-cli-daemon", "Rust"
    if (project_dir / "go.mod").is_file():
        return "go-app", "Go"
    if (project_dir / "pyproject.toml").is_file() or (project_dir / "requirements.txt").is_file():
        return "python-app", "Python"
    if (project_dir / "project.godot").is_file():
        return "godot-game", "Godot 4"
    if (project_dir / "pubspec.yaml").is_file():
        return "mobile-cross-platform", "Flutter (Dart)"
    if (project_dir / "build.gradle.kts").is_file() or (project_dir / "app" / "build.gradle.kts").is_file():
        return "android-kotlin", "Kotlin + Jetpack Compose"
    if (project_dir / "plugin.json").is_file():
        return "agy-plugin-mcp", "Antigravity Plugin / MCP"
    if (project_dir / "wxt.config.ts").is_file() or (project_dir / "manifest.json").is_file():
        return "browser-extension", "TypeScript + MV3 Extension"
    if (project_dir / "package.json").is_file():
        return "web-ts", "TypeScript / Node"
    if (project_dir / "extension" / "metadata.json").is_file():
        return "gnome-shell-gjs", "GNOME Shell Extension (GJS)"
    return "unknown", "Custom / Unknown"


def _detect_project_license(project_dir: Path) -> str:
    for candidate in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        path = project_dir / candidate
        if path.is_file():
            head = path.read_text(encoding="utf-8", errors="replace")[:400].lower()
            if "mit license" in head:
                return "MIT"
            if "gnu general public license" in head and "version 3" in head:
                return "GPLv3"
            if "apache license" in head:
                return "Apache-2.0"
            return "Custom LICENSE"
    return "None"


def scan_projects(projects_root: Path, foundry_root: Path) -> list[dict[str, Any]]:
    if not projects_root.is_dir():
        return []
    ignored = {d.lower() for d in DEFAULT_IGNORED_DIRS}
    ignored.add(foundry_root.name.lower())
    results: list[dict[str, Any]] = []
    for entry in sorted(projects_root.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        if entry.name.lower() in ignored or entry.resolve() == foundry_root.resolve():
            continue
        archetype, stack = _detect_project_stack(entry)
        has_git = (entry / ".git").exists()
        rc, branch, _ = run_cmd(["git", "-C", str(entry), "branch", "--show-current"]) if has_git else (1, "", "")
        results.append(
            {
                "name": entry.name,
                "path": str(entry),
                "archetype": archetype,
                "stack": stack,
                "license": _detect_project_license(entry),
                "has_git": has_git,
                "branch": branch if rc == 0 else "",
                "has_agents": (entry / ".agents").is_dir(),
                "has_development": (entry / ".Development").is_dir(),
            }
        )
    return results


def _merge_registry(registry_path: Path, imported: list[dict[str, Any]], private_set: set[str]) -> None:
    if not imported:
        return
    existing = parse_registry_projects(registry_path)
    existing_names = {row["name"].lower() for row in existing}
    new_rows: list[str] = []
    for proj in imported:
        name = str(proj.get("name", "")).strip()
        if not name or name.lower() in existing_names:
            continue
        arch = str(proj.get("archetype") or "custom")
        stack = str(proj.get("stack") or arch)
        is_priv = name in private_set or bool(proj.get("private"))
        lic = "**Proprietary / Private**" if is_priv else f"**{proj.get('license') or 'TBD'}**"
        new_rows.append(
            f"| **`{name}`** | `{arch}` ({stack}) | {lic} | Cross-OS / TBD | GitHub Releases | Imported via `/init` scan |"
        )
    if not new_rows:
        return

    text = registry_path.read_text(encoding="utf-8") if registry_path.is_file() else ""
    text = re.sub(
        r"\*\(No projects registered yet — run `/init` to scan your Projects root, or add entries via `/[a-z-]+` after forging your first project with `/newproject`\.\)\*",
        "",
        text,
    )
    header = "| Project | Archetype & Stack | License | Target Platforms (Now → Later) | Distribution Path | Primary Role & Shared OS Touchpoints |\n| :--- | :--- | :--- | :--- | :--- | :--- |"
    if header in text:
        parts = text.split(header, 1)
        tail = parts[1]
        lines = tail.splitlines()
        insert_at = 0
        for idx, ln in enumerate(lines):
            if ln.strip().startswith("|") or ln.strip() == "":
                insert_at = idx + 1
            else:
                break
        prefix = "\n".join(lines[:insert_at]).rstrip("\n")
        suffix = "\n".join(lines[insert_at:])
        rebuilt = parts[0] + header + (prefix + "\n" if prefix else "\n") + "\n".join(new_rows) + "\n\n" + suffix.lstrip("\n")
        atomic_write_text(registry_path, rebuilt)
    else:
        atomic_write_text(registry_path, text.rstrip() + "\n\n" + "\n".join(new_rows) + "\n")


def _render_template(template: str, mapping: dict[str, str]) -> str:
    rendered = template
    for key, val in mapping.items():
        rendered = rendered.replace("{{" + key + "}}", val)
    return rendered


FOUNDRY_DEV_SUBDIRS = (
    "01-References",
    "02-Assets",
    "03-Planning",
    "04-QA-Triage",
    "05-Archive",
)


def _bootstrap_foundry_development(foundry_root: Path, studio_name: str) -> list[str]:
    """Non-destructively create Foundry's local gitignored .Development/ desk if missing."""
    today = date.today().isoformat()
    dev_dir = foundry_root / ".Development"
    created: list[str] = []

    for sub in FOUNDRY_DEV_SUBDIRS:
        sub_dir = dev_dir / sub
        sub_dir.mkdir(parents=True, exist_ok=True)
        gitkeep = sub_dir / ".gitkeep"
        if not gitkeep.exists():
            atomic_write_text(gitkeep, "")
            created.append(f".Development/{sub}/.gitkeep")

    ledgers: dict[str, str] = {
        "TODO.md": (
            f"# 📋 TODO — {studio_name} Foundry\n\n"
            f"**📋 TODO** · [🐛 Bugs](./Bug-Ledger.md) · [🔧 Debt](./Technical-Debt.md) · [💢 Friction](./Friction-Log.md)\n\n"
            f"| Updated | 🚀 Now | 📅 Later | ✅ Shipped | 🎯 Current Focus |\n"
            f"| :--- | :---: | :---: | :---: | :--- |\n"
            f"| {today} | **0** | **0** | **1** | Ready for first `/brainstorm` |\n\n"
            f"<!-- Signal-only GitHub Alert: insert > [!IMPORTANT] above when 03-Planning/HANDOFF.md is active; omit when clear. -->\n\n"
            f"---\n\n"
            f"## 🚀 Now\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## 📅 Later\n\n"
            f"### 💡 Parked Ideas *(top-to-bottom = priority)*\n\n"
            f"*(empty)*\n\n"
            f"### 🛠️ Studio Improvements\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## ✅ Done *(Recent — keep latest 3–5 visible; fold older into `<details>` table)*\n\n"
            f"- [x] **Foundry Initialized** — Configured {studio_name} Foundry via `/init` (`{today}`)\n\n"
            f"---\n\n"
            f"## 🅿️ Parked\n\n"
            f"### Parked-Cut\n\n"
            f"*(empty)*\n\n"
            f"### Parked-Future\n\n"
            f"*(empty)*\n"
        ),
        "Bug-Ledger.md": (
            f"# 🐛 Bug-Ledger — {studio_name} Foundry\n\n"
            f"[📋 TODO](./TODO.md) · **🐛 Bugs** · [🔧 Debt](./Technical-Debt.md) · [💢 Friction](./Friction-Log.md)\n\n"
            f"| Updated | 🔴 Crit | 🟠 High | 🟡 Med | ⚪ Low | ✅ Fixed |\n"
            f"| :--- | :---: | :---: | :---: | :---: | :---: |\n"
            f"| {today} | **0** | **0** | **0** | **0** | **0** |\n\n"
            f"*Scope: Confirmed bugs in Foundry scripts or templates only · Severity: `🔴 [Critical]` `🟠 [High]` `🟡 [Med]` `⚪ [Low]` · Include indented `Where:` + `Logged:` sub-bullet.*\n\n"
            f"<!-- Signal-only GitHub Alert: insert > [!CAUTION] above when a Critical or High bug is open; omit when clear. -->\n\n"
            f"---\n\n"
            f"## 🚀 Now\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## 📅 Later\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## ✅ Done *(Recent — keep latest 3–5 visible; fold older into `<details>` table)*\n\n"
            f"*(empty)*\n"
        ),
        "Friction-Log.md": (
            f"# 💢 Friction-Log — {studio_name} Foundry\n\n"
            f"[📋 TODO](./TODO.md) · [🐛 Bugs](./Bug-Ledger.md) · [🔧 Debt](./Technical-Debt.md) · **💢 Friction**\n\n"
            f"| Updated | 🛑 Blocks Work | 🟠 Blocks Trust | 🟡 Annoying | ⚪ Niggle | ✅ Resolved |\n"
            f"| :--- | :---: | :---: | :---: | :---: | :---: |\n"
            f"| {today} | **0** | **0** | **0** | **0** | **0** |\n\n"
            f"*Scope: Workflow, skill, or Antigravity friction in Foundry (`/meta` resolves and checks off `[x]`) · Severity: `🛑 [Blocks work]` `🟠 [Blocks trust]` `🟡 [Annoying]` `⚪ [Niggle]`.*\n\n"
            f"<!-- Signal-only GitHub Alert: insert > [!WARNING] above when a Blocks work item is open; omit when clear. -->\n\n"
            f"---\n\n"
            f"## 🚀 Now\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## 📅 Later\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## ✅ Done *(Recent — keep latest 3–5 visible; fold older into `<details>` table)*\n\n"
            f"*(empty)*\n"
        ),
        "Technical-Debt.md": (
            f"# 🔧 Technical-Debt — {studio_name} Foundry\n\n"
            f"[📋 TODO](./TODO.md) · [🐛 Bugs](./Bug-Ledger.md) · **🔧 Debt** · [💢 Friction](./Friction-Log.md)\n\n"
            f"| Updated | 🚀 Now | 📅 Later | ✅ Resolved | Top Risk |\n"
            f"| :--- | :---: | :---: | :---: | :--- |\n"
            f"| {today} | **0** | **0** | **0** | None |\n\n"
            f"*Scope: Deferred refactors & hygiene for Foundry scripts or templates · Severity: `🔴 [Critical]` `🟠 [High]` `🟡 [Med]` `⚪ [Low]` · Include indented `Where:` + `Payoff:` sub-bullet.*\n\n"
            f"<!-- Signal-only GitHub Alert: insert > [!WARNING] above when Critical or High debt is open; omit when clear. -->\n\n"
            f"---\n\n"
            f"## 🚀 Now\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## 📅 Later\n\n"
            f"*(empty)*\n\n"
            f"---\n\n"
            f"## ✅ Done *(Recent — keep latest 3–5 visible; fold older into `<details>` table)*\n\n"
            f"*(empty)*\n"
        ),
    }

    for fname, content in ledgers.items():
        target = dev_dir / fname
        if not target.exists():
            atomic_write_text(target, content)
            created.append(f".Development/{fname}")

    return created


def _render_quickstart(config: dict[str, Any], foundry_root: Path) -> str:
    surfaces = [s.lower() for s in config.get("antigravity_surfaces", ["app", "ide"])]
    python_cmd = config["host"]["python_cmd"]
    plugin_name = config["standards_plugin_name"]
    standards_scope = str(config.get("standards_scope") or "global").strip().lower()
    experience_level = str(config.get("experience_level") or "intermediate").strip().lower()
    experience_label = EXPERIENCE_LEVEL_LABELS.get(experience_level, experience_level)
    visual_style = str(config.get("visual_style") or "native-clean").strip().lower()
    visual_label = VISUAL_STYLE_LABELS.get(visual_style, visual_style)
    hub_title = (
        str(config.get("hub_title") or "").strip()
        or derive_default_hub_title(str(config.get("studio_name") or "Studio"))
    )
    guardrail_desc = (
        "**Structured** (strict `/approve` or Plan **Proceed** stop-gate, `/meta` lock, agent-managed `.Development/`)"
        if config["guardrail_style"] == "structured"
        else "**Fast / Vibe Mode** (safety hooks + large-change plan artifacts; small tweaks proceed freely)"
    )

    guided_section = ""
    if experience_level == "guided":
        guided_section = (
            "\n## 🌱 Your First 2 Minutes\n\n"
            "You don't need to know Git, terminals, or coding jargon yet—just open a chat in this folder:\n"
            "- Type **`/brainstorm`** to talk through an idea in plain English (no code or files created).\n"
            "- Type **`/newproject`** when you're ready to build something simple, step by step.\n"
            "- If you ever get stuck or see an unfamiliar term, just ask—Foundry is configured to explain things simply.\n"
        )

    if standards_scope == "projects-only":
        intro_line = (
            f"Your Foundry is initialized in **Foundry-forged projects only** mode — nothing was installed into "
            f"`{config['plugins_dir']}/`, so your existing Antigravity setup and older repos remain untouched.\n\n"
        )
        scope_desc = (
            "**Foundry-forged projects only** (zero global footprint — copied into each new project's `.agents/` "
            "by `/newproject`; existing repos untouched)"
        )
        plugin_link_line = ""
        verify_test_text = (
            "Create a test project with **`/newproject`** (or switch to global mode via **`/init`**) and run "
            "**`/kickoff`** inside that project chat. You should see a read-only 5-lens kickoff brief loaded from "
            "the project's local `.agents/` folder."
        )
    else:
        intro_line = (
            f"Your Foundry is initialized and synced to **`{config['plugins_dir']}/{plugin_name}/`**.\n\n"
        )
        scope_desc = (
            f"**Global plugin** (synced to `{config['plugins_dir']}/{plugin_name}/` — applies to all Antigravity workspaces)"
        )
        plugin_link_line = f"- **Manage Global Plugin:** [{plugin_name}](customization://{plugin_name})\n"
        verify_test_text = (
            "Open a new chat in this workspace (or any project folder) and run **`/kickoff`**. You should see a "
            "read-only 5-lens kickoff brief loaded directly from your global standards plugin."
        )

    ide_section = ""
    if "ide" in surfaces:
        ide_section = (
            "\n## 🖥️ IDE Profile Tips\n\n"
            "Because you use **Antigravity IDE**, check [`profiles/ide-profiles.md`](./profiles/ide-profiles.md) when starting a new stack:\n"
            "1. `Ctrl+Shift+P` (`Cmd+Shift+P` on macOS) → **Profiles: New Profile**\n"
            "2. Set `Settings`, `Keyboard Shortcuts`, `Tasks`, `MCP Servers`, and `Snippets` to **`Default`** so only **`Extensions`** stays profile-specific.\n"
            "3. Assign project workspaces under **Add Folder**.\n"
        )

    return (
        f"# ⚡ QUICKSTART — {config['studio_name']} Foundry\n\n"
        f"{intro_line}"
        f"- **Guardrail Style:** {guardrail_desc}\n"
        f"- **Standards Scope:** {scope_desc}\n"
        f"- **Experience Level:** {experience_label} (`{experience_level}`)\n"
        f"- **Visual Style:** {visual_label} (`{visual_style}`)\n"
        f"- **Default License:** `{config['default_license']}`\n"
        f"- **Python Command:** `{python_cmd}`\n"
        f"- **Projects Root:** `{config['projects_root']}`\n"
        f"- **Local Desk:** `.Development/` (gitignored, agent-managed — ready for `/brainstorm` parked ideas, `/meta` friction items, and `/wrapup pause` handoffs)\n"
        f"{plugin_link_line}"
        f"{guided_section}\n"
        "## 🗂️ 3-Click Sidebar Setup (Recommended)\n\n"
        "1. **Pin the `Foundry` project folder** in the Antigravity sidebar *(keep individual conversations unpinned so they stay grouped inside their own project folder)*.\n"
        "2. **Set `Auto Pin: Off`** in sidebar settings.\n"
        "3. **Choose Conversations (Flat) view + Alphabetical (`A → Z`) sort** — active Hubs stay on top while completed chats rename cleanly to `✅ ...` for you to archive manually whenever ready.\n\n"
        "## 🏛️ Progressive Chat Operating Model\n\n"
        "| Chat Role | Slash Command | Habit |\n"
        "| :--- | :--- | :--- |\n"
        "| 💡 Brainstorming | `/brainstorm` | Auto-spawned unpinned on `/init`; New App Idea Lab -> spawns `📐 Forge` & rotates as `✅ Brainstorm: <Project>`. |\n"
        "| 📐 Project Forge | `/newproject` | Disposable 1-per-project chat; stamps `Emoji:` & scaffolds `<projects_root>/<Name>` -> renames `✅ Forge: <Name>`. |\n"
        "| 🛰️ Mission Control | `/mission-control` | Unlocked after Project #1; Fleet VP, `\"check <Project>\"` delta reviews, on-demand MCP App & audits -> rotates `✅ MC #01: <Topic>`. |\n"
        "| 🛠️ Meta: Foundry vX.Y | `/meta` | Double-locked Foundry engineering Hub (free design; edits gated; rotates `✅ Meta: Foundry vX.Y`). |\n"
        "| `<Emoji> <Project>: vX.Y.Z` | `/hub` | Open inside each project for single-chat planning, `/approve`, builder subagents & version `rotate`. |\n\n"
        f"- **Side-Pane Cockpit (`{hub_title}`):** 5-tab right-pane MCP UI — **`🏠 Overview`** (full-height live ledgers, Studio Inbox & Fleet Rollup), **`📄 Plans`** (rendered plans & history), **`📡 Live Radar`** (real sidebar titles & status), **`🏥 Host & Standards`** (token budgets & sync health), and **`🧭 Guide & Commands`** (searchable command & workflow reference).\n\n"
        "## 🔁 Everyday Project Loop\n\n"
        "1. **Start fresh** in any project chat with `/kickoff` (read-only 5-lens pulse).\n"
        "2. **Plan** features with `/new-feature` or diagnose bugs with `/triage`.\n"
        "3. **Build & Verify** via `/approve` (in Structured mode) and `/verify`.\n"
        "4. **Close cleanly** with `/wrapup`.\n"
        "5. **Periodically:** Run `/audit` (7-pass codebase hardening ladder) or `/review` (read-only competitive product & UX review). Agents also load **`ui-ux`** and **`art-direction`** automatically when designing interfaces, SVG icons/artwork, or motion.\n"
        f"{ide_section}\n"
        "## 🧠 Model Pacing Habit\n\n"
        "- Stay on your preferred default model for daily coding and routine edits.\n"
        "- Step up to a high-reasoning model (only if not already on one) for greenfield architecture, security audits, flagship SVG/art direction, gnarly multi-file bugs, or `/audit` Passes 3–5—then step back down.\n\n"
        "## ✅ 10-Second Verification Test\n\n"
        f"{verify_test_text}\n\n"
        "## 🧹 Switching Scope or Uninstalling\n\n"
        "- Re-run **`/init`** anytime to switch between **Global plugin** and **Foundry-forged projects only**.\n"
        f"- Run **`/uninstall`** (or `{python_cmd} scripts/sync-global-standards.py --uninstall`) to cleanly remove only the global plugin with zero residue, then delete the Foundry folder if desired.\n\n"
        f"*(Re-run `/init` or `{python_cmd} scripts/init-render.py --apply` anytime to refresh your host tools and regenerate this guide while preserving your saved settings. Foundry root: `{foundry_root}`.)*\n"
    )


def apply_init(foundry_root: Path, answers: dict[str, Any], do_install: bool = True) -> dict[str, Any]:
    host = detect_host_environment(foundry_root)
    if host.get("config_error"):
        raise ValueError(
            f"Corrupt foundry.config.json ({host['config_error']}). "
            "Fix or back up and remove foundry.config.json before re-running /init."
        )
    existing: dict[str, Any] = host.get("existing_config") or {}

    def _pick(key: str, default: Any) -> Any:
        val = answers.get(key)
        if val is not None:
            return val
        if key in existing and existing[key] is not None:
            return existing[key]
        return default

    studio_name = str(_pick("studio_name", "My Studio")).strip() or "My Studio"
    if answers.get("studio_slug") is not None:
        studio_slug = slugify(str(answers["studio_slug"]))
    elif answers.get("studio_name") is not None:
        studio_slug = slugify(studio_name)
    else:
        studio_slug = slugify(str(existing.get("studio_slug") or studio_name))
    author_name = str(_pick("author_name", studio_name)).strip() or studio_name
    github_handle = str(_pick("github_handle", "")).strip().lstrip("@")
    projects_root = str(_pick("projects_root", host["default_projects_root"])).strip() or host["default_projects_root"]
    if answers.get("clones_root") is not None:
        clones_root = str(answers["clones_root"]).strip()
    elif answers.get("projects_root") is not None:
        clones_root = str(expand_path(projects_root) / "Clones")
    else:
        clones_root = str(existing.get("clones_root") or (expand_path(projects_root) / "Clones")).strip()
    default_license = str(_pick("default_license", "MIT")).strip() or "MIT"
    guardrail_style = str(_pick("guardrail_style", "structured")).strip().lower()
    if guardrail_style not in ("structured", "vibe"):
        raise ValueError(f"Unsupported guardrail_style: {guardrail_style!r} (expected 'structured' or 'vibe').")
    standards_scope = str(_pick("standards_scope", "global")).strip().lower()
    if standards_scope not in ("global", "projects-only"):
        raise ValueError(f"Unsupported standards_scope: {standards_scope!r} (expected 'global' or 'projects-only').")
    experience_level = str(_pick("experience_level", "intermediate")).strip().lower()
    if experience_level not in EXPERIENCE_MODE_BLOCKS:
        raise ValueError(
            f"Unsupported experience_level: {experience_level!r} "
            "(expected 'guided', 'intermediate', or 'senior')."
        )
    visual_style = str(_pick("visual_style", "native-clean")).strip().lower()
    if visual_style not in VISUAL_STYLE_BLOCKS:
        raise ValueError(
            f"Unsupported visual_style: {visual_style!r} "
            "(expected 'native-clean', 'per-project', 'tactile-craft', or 'bold-expressive')."
        )
    if answers.get("hub_title") is not None:
        raw_hub_title = str(answers["hub_title"]).strip()
        hub_title = raw_hub_title if raw_hub_title else derive_default_hub_title(studio_name)
    else:
        old_hub_title = str(existing.get("hub_title") or "").strip()
        old_studio_name = str(existing.get("studio_name") or "").strip()
        if (
            old_hub_title
            and not (
                answers.get("studio_name") is not None
                and old_studio_name
                and old_hub_title == derive_default_hub_title(old_studio_name)
            )
        ):
            hub_title = old_hub_title
        else:
            hub_title = derive_default_hub_title(studio_name)
    sidebar_shortcut = bool(_pick("sidebar_dashboard_shortcut", False))
    auto_open_side_pane = bool(_pick("auto_open_side_pane", False))
    surfaces_raw = _pick("antigravity_surfaces", ["app", "ide"])
    surfaces = [str(s).strip().lower() for s in surfaces_raw if str(s).strip()] or ["app", "ide"]
    python_cmd = str(_pick("python_cmd", host["python_cmd"])).strip() or host["python_cmd"]
    plugins_dir = str(_pick("plugins_dir", host["plugins_dir"])).strip() or host["plugins_dir"]
    private_raw = _pick("private_projects", [])
    private_projects = [str(p).strip() for p in private_raw if str(p).strip()]
    plugin_name = f"{studio_slug}-standards"

    config: dict[str, Any] = {
        "schema_version": 1,
        "studio_name": studio_name,
        "studio_slug": studio_slug,
        "author_name": author_name,
        "github_handle": github_handle,
        "projects_root": projects_root,
        "clones_root": clones_root,
        "foundry_path": str(foundry_root),
        "default_license": default_license,
        "guardrail_style": guardrail_style,
        "standards_scope": standards_scope,
        "experience_level": experience_level,
        "visual_style": visual_style,
        "hub_title": hub_title,
        "sidebar_dashboard_shortcut": sidebar_shortcut,
        "auto_open_side_pane": auto_open_side_pane,
        "antigravity_surfaces": surfaces,
        "host": {
            "os": host["os"],
            "os_display": host["os_display"],
            "shell": host["shell"],
            "python_cmd": python_cmd,
            "python_version": host["python_version"],
            "container_engine": host["container_engine"],
            "toolchains": host["toolchains"],
        },
        "plugins_dir": plugins_dir,
        "standards_plugin_name": plugin_name,
        "private_projects": private_projects,
        "ignored_project_dirs": list(DEFAULT_IGNORED_DIRS),
    }

    config_path = foundry_root / "foundry.config.json"
    atomic_write_text(config_path, json.dumps(config, indent=2) + "\n")

    stamped_files: list[str] = []
    for rel in (".agents/hooks.json", "templates/common/hooks/hooks.json.tmpl"):
        target = foundry_root / rel
        if stamp_hooks_python_cmd(target, python_cmd):
            stamped_files.append(rel)

    registry_path = foundry_root / "registry" / "ecosystem.md"
    imported = answers.get("import_projects") or []
    if isinstance(imported, list) and imported:
        _merge_registry(registry_path, imported, set(private_projects))

    tmpl_dir = foundry_root / "standards" / "template"
    out_plugin_dir = foundry_root / "standards" / plugin_name
    out_plugin_dir.mkdir(parents=True, exist_ok=True)

    plugin_tmpl = json.loads((tmpl_dir / "plugin.json.tmpl").read_text(encoding="utf-8"))
    plugin_tmpl["name"] = plugin_name
    plugin_tmpl["displayName"] = f"{studio_name} Standards"
    plugin_tmpl["version"] = str(plugin_tmpl.get("version") or "1.1.5")
    plugin_tmpl["description"] = (
        f"Global operating rules, host truth, craftsmanship pillars, ecosystem matrix, 4 root lifecycle hooks, 5-tab {hub_title} MCP App, and studio/workflow/stack skills for {studio_name}."
    )
    author_obj: dict[str, str] = {"name": author_name}
    if github_handle:
        author_obj["url"] = f"https://github.com/{github_handle}"
    plugin_tmpl["author"] = author_obj
    atomic_write_text(out_plugin_dir / "plugin.json", json.dumps(plugin_tmpl, indent=2) + "\n")

    toolchains_str = (
        ", ".join(f"`{k} {v}`" for k, v in sorted(host["toolchains"].items()))
        if host["toolchains"]
        else "None detected yet"
    )
    github_line = f" · GitHub `@{github_handle}`" if github_handle else ""
    mapping = {
        "STUDIO_NAME": studio_name,
        "AUTHOR_NAME": author_name,
        "GITHUB_LINE": github_line,
        "FOUNDRY_PATH": str(foundry_root),
        "PLUGINS_DIR": plugins_dir,
        "STANDARDS_PLUGIN_NAME": plugin_name,
        "OS_DISPLAY": host["os_display"],
        "SHELL": host["shell"],
        "PYTHON_CMD": python_cmd,
        "PYTHON_VERSION": host["python_version"],
        "CONTAINER_ENGINE": host["container_engine"],
        "TOOLCHAINS": toolchains_str,
        "PROJECTS_ROOT": projects_root,
        "CLONES_ROOT": clones_root,
        "DEFAULT_LICENSE": default_license,
        "GUARDRAIL_STYLE": "Structured" if guardrail_style == "structured" else "Fast / Vibe Mode",
        "GUARDRAIL_MODE_BLOCK": STRUCTURED_GUARDRAILS if guardrail_style == "structured" else VIBE_GUARDRAILS,
        "EXPERIENCE_LEVEL": EXPERIENCE_LEVEL_LABELS[experience_level],
        "EXPERIENCE_MODE_BLOCK": EXPERIENCE_MODE_BLOCKS[experience_level],
        "VISUAL_STYLE": VISUAL_STYLE_LABELS[visual_style],
        "VISUAL_STYLE_BLOCK": VISUAL_STYLE_BLOCKS[visual_style],
        "ECOSYSTEM_MATRIX": format_ecosystem_matrix(registry_path, private_projects),
    }

    agents_tmpl = (tmpl_dir / "rules" / "AGENTS.md.tmpl").read_text(encoding="utf-8")
    agents_rendered = _render_template(agents_tmpl, mapping)
    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", agents_rendered)
    if leftover:
        raise ValueError(f"Unreplaced placeholders in rendered AGENTS.md: {leftover}")
    agents_bytes = len(agents_rendered.encode("utf-8"))
    if agents_bytes > MAX_RULE_BYTES:
        raise ValueError(
            f"Rendered AGENTS.md is {agents_bytes} bytes (exceeds Antigravity {MAX_RULE_BYTES}-byte per-file cap)."
        )
    atomic_write_text(out_plugin_dir / "rules" / "AGENTS.md", agents_rendered)

    skills_tmpl_dir = tmpl_dir / "skills"
    if skills_tmpl_dir.is_dir():
        for src_file in sorted(p for p in skills_tmpl_dir.rglob("*") if p.is_file()):
            rel = src_file.relative_to(skills_tmpl_dir)
            if "__pycache__" in rel.parts or src_file.suffix == ".pyc":
                continue
            if src_file.name.endswith(".tmpl"):
                dst_rel = rel.with_name(src_file.name[: -len(".tmpl")])
                rendered_skill = _render_template(src_file.read_text(encoding="utf-8"), mapping)
                skill_leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", rendered_skill)
                if skill_leftover:
                    raise ValueError(
                        f"Unreplaced placeholders in rendered skill file '{dst_rel.as_posix()}': {skill_leftover}"
                    )
                dst_path = out_plugin_dir / "skills" / dst_rel
                atomic_write_text(dst_path, rendered_skill)
            else:
                dst_path = out_plugin_dir / "skills" / rel
                atomic_write_bytes(dst_path, src_file.read_bytes())
            if dst_path.suffix == ".py" and os.name != "nt":
                os.chmod(dst_path, 0o755)

    hooks_tmpl_json = tmpl_dir / "hooks.json.tmpl"
    if hooks_tmpl_json.is_file():
        out_hooks_json = out_plugin_dir / "hooks.json"
        atomic_write_text(out_hooks_json, hooks_tmpl_json.read_text(encoding="utf-8"))
        stamp_hooks_python_cmd(out_hooks_json, python_cmd)
    hooks_tmpl_dir = tmpl_dir / "hooks"
    if hooks_tmpl_dir.is_dir():
        for src_hook in sorted(p for p in hooks_tmpl_dir.rglob("*") if p.is_file()):
            if "__pycache__" in src_hook.parts or src_hook.suffix == ".pyc":
                continue
            dst_hook = out_plugin_dir / "hooks" / src_hook.relative_to(hooks_tmpl_dir)
            atomic_write_bytes(dst_hook, src_hook.read_bytes())
            if dst_hook.suffix == ".py" and os.name != "nt":
                os.chmod(dst_hook, 0o755)

    mcp_tmpl_json = tmpl_dir / "mcp_config.json.tmpl"
    if mcp_tmpl_json.is_file():
        out_mcp_json = out_plugin_dir / "mcp_config.json"
        atomic_write_text(out_mcp_json, mcp_tmpl_json.read_text(encoding="utf-8"))
        stamp_mcp_python_cmd(out_mcp_json, python_cmd)
    mcp_tmpl_dir = tmpl_dir / "mcp"
    if mcp_tmpl_dir.is_dir():
        for src_mcp in sorted(p for p in mcp_tmpl_dir.rglob("*") if p.is_file()):
            if "__pycache__" in src_mcp.parts or src_mcp.suffix == ".pyc":
                continue
            dst_mcp = out_plugin_dir / "mcp" / src_mcp.relative_to(mcp_tmpl_dir)
            atomic_write_bytes(dst_mcp, src_mcp.read_bytes())
            if dst_mcp.name == "mission_control_server.py" and os.name != "nt":
                os.chmod(dst_mcp, 0o755)

    build_upgrade_bundle(foundry_root, out_plugin_dir, private_projects, standards_scope=standards_scope)

    dev_created = _bootstrap_foundry_development(foundry_root, studio_name)

    quickstart_path = foundry_root / "QUICKSTART.md"
    atomic_write_text(quickstart_path, _render_quickstart(config, foundry_root))

    sync_result: dict[str, Any] | None = None
    if do_install and standards_scope == "global":
        import importlib.util

        sync_script = SCRIPT_DIR / "sync-global-standards.py"
        spec = importlib.util.spec_from_file_location("sync_global_standards", sync_script)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            sync_result = mod.sync_global_standards(foundry_root=foundry_root, config_path=config_path)

    return {
        "ok": True,
        "config_path": str(config_path),
        "plugin_name": plugin_name,
        "standards_scope": standards_scope,
        "experience_level": experience_level,
        "visual_style": visual_style,
        "hub_title": hub_title,
        "plugin_source_dir": str(out_plugin_dir),
        "agents_bytes": agents_bytes,
        "max_rule_bytes": MAX_RULE_BYTES,
        "stamped_hooks": stamped_files,
        "development_created": dev_created,
        "quickstart_path": str(quickstart_path),
        "installed": sync_result is not None and not sync_result.get("skipped", False),
        "sync_result": sync_result,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Antigravity-Foundry onboarding & renderer.")
    parser.add_argument("--foundry-root", help="Override Foundry root directory")
    parser.add_argument("--detect", action="store_true", help="Detect host OS, shell, Python, and toolchains")
    parser.add_argument("--scan-projects", help="Read-only scan of an existing projects directory")
    parser.add_argument("--apply", action="store_true", help="Render config, hooks, standards plugin, and QUICKSTART.md")
    parser.add_argument("--answers-json", help="Path to JSON file with /init answers")
    parser.add_argument("--studio-name")
    parser.add_argument("--author-name")
    parser.add_argument("--github-handle", default=None)
    parser.add_argument("--projects-root")
    parser.add_argument("--clones-root")
    parser.add_argument("--default-license")
    parser.add_argument("--guardrail-style", choices=["structured", "vibe"])
    parser.add_argument("--standards-scope", choices=["global", "projects-only"])
    parser.add_argument("--experience-level", choices=["guided", "intermediate", "senior"])
    parser.add_argument(
        "--visual-style",
        choices=["native-clean", "per-project", "tactile-craft", "bold-expressive"],
    )
    parser.add_argument("--hub-title", help="Custom Side-Pane Hub tab title (defaults to '<StudioShort> Hub')")
    parser.add_argument("--surfaces", help="Comma-separated Antigravity surfaces (app,ide,cli)")
    parser.add_argument("--python-cmd")
    parser.add_argument("--plugins-dir")
    parser.add_argument("--import-projects-json", help="JSON array of projects from --scan-projects")
    parser.add_argument("--private-projects", help="Comma-separated private project names")
    parser.add_argument("--no-install", action="store_true", help="Skip syncing plugin to global plugins_dir")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    foundry_root = get_foundry_root(args.foundry_root)

    if args.detect:
        info = detect_host_environment(foundry_root)
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print(f"OS: {info['os_display']} | Shell: {info['shell']} | Python: {info['python_cmd']} ({info['python_version']})")
            print(f"Container: {info['container_engine']} | Plugins Dir: {info['plugins_dir']}")
            print(f"Default Projects Root: {info['default_projects_root']} | Initialized: {info['already_initialized']}")
            print(
                f"Existing AGY Setup: {info['has_existing_agy_setup']} "
                f"(recommended standards_scope={info['recommended_standards_scope']})"
            )
        return 0

    if args.scan_projects:
        found = scan_projects(expand_path(args.scan_projects), foundry_root)
        if args.json:
            print(json.dumps(found, indent=2))
        else:
            for item in found:
                print(f"- {item['name']} ({item['stack']}, license={item['license']}, git={item['has_git']})")
        return 0

    if args.apply:
        answers: dict[str, Any] = {}
        if args.answers_json:
            answers = json.loads(Path(args.answers_json).read_text(encoding="utf-8"))
        for key, val in (
            ("studio_name", args.studio_name),
            ("author_name", args.author_name),
            ("github_handle", args.github_handle),
            ("projects_root", args.projects_root),
            ("clones_root", args.clones_root),
            ("default_license", args.default_license),
            ("guardrail_style", args.guardrail_style),
            ("standards_scope", args.standards_scope),
            ("experience_level", args.experience_level),
            ("visual_style", args.visual_style),
            ("hub_title", args.hub_title),
            ("python_cmd", args.python_cmd),
            ("plugins_dir", args.plugins_dir),
        ):
            if val is not None:
                answers[key] = val
        if args.surfaces:
            answers["antigravity_surfaces"] = [s.strip() for s in args.surfaces.split(",") if s.strip()]
        if args.import_projects_json:
            answers["import_projects"] = json.loads(Path(args.import_projects_json).read_text(encoding="utf-8"))
        if args.private_projects:
            answers["private_projects"] = [p.strip() for p in args.private_projects.split(",") if p.strip()]

        try:
            result = apply_init(foundry_root, answers, do_install=not args.no_install)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(
                f"OK: Initialized {result['plugin_name']} "
                f"(AGENTS.md: {result['agents_bytes']} / {result['max_rule_bytes']} bytes, installed={result['installed']})"
            )
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
