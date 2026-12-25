# 🔬 Forge Reference — Clean-Room Re-Forge, Unknown-Stack Synthesis & Toolchain Concierge

Reference sub-guide for [newproject](../SKILL.md) (Beats 2 & 4). Load when running Clean-Room Re-Forge Mode, synthesizing an unlisted `stack-<slug>`, or guiding missing toolchain setup.

## 1. Clean-Room Re-Forge Mode (`<projects_root>/_Legacy/<App>`)
- **Strict Location Airlock:** Retired prototypes live at `<projects_root>/_Legacy/<App>` — **NEVER inside Foundry**, and are **NEVER modified**. If `<projects_root>/<App>` still occupies the active target path, **STOP** and provide 1 shell-safe move step (`Action` + `Verification` + `Rollback`) before proceeding.
- **Read-Only Legacy Autopsy (`research` Subagent + `read_file`):** Delegate broad multi-file `_Legacy/<App>` surveys to **`invoke_subagent(TypeName="research", Model="flash")`** to preserve main-chat context (or inspect `<projects_root>/_Legacy/<App>` read-only via `read_file` / `BypassSandbox: true` when outside the workspace sandbox) to extract: (1) hard-won OS/hardware/protocol/host quirks, (2) existing config/CLI schemas worth keeping, (3) pure reference assets with clear provenance, and (4) anti-patterns to **retire** (zero verbatim spaghetti copy-paste).
- **Beat 4 Output:** Write `.Development/01-References/Legacy-Lessons.md` inside `<projects_root>/<Name>` and instruct the Layer 1 Startup Prompt to read `Legacy-Lessons.md` FIRST.

## 2. Dormant Stack Promotion vs. Unknown-Stack Synthesis
- **Dormant Stack Promotion (`10` blueprints in `templates/stacks/`):**
  - Copy `templates/stacks/stack-<name>/` → `standards/<standards_plugin_name>/skills/stack-<name>/` (verifying YAML `description: <= 200 B`), and if `standards_scope == "global"`, run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`).
- **Universal Unknown-Stack Protocol (`search_marketplace` + `search_web` + `context7`):**
  1. Check **`search_marketplace`** first for official Antigravity plugins/skills covering the target service or platform, then query **`search_web` + `context7` MCP** (`resolve-library-id` → `query-docs`) to verify today's canonical build tool, formatter, strict compiler/linter/typechecker flags, test runner, pure-core vs. adapter layout, and official VS Code / OpenVSX extension IDs.
  2. In Beat 4 (after approval), write `standards/<standards_plugin_name>/skills/stack-<slug>/SKILL.md` (`~35–45` lines, YAML `description: <= 200 B`) + `templates/baselines/vscode/<slug>/{settings,extensions}.json` (3 universal + verified stack extensions), register `<slug>` in `profiles/ide-profiles.md`, and re-build/sync via `<python_cmd> scripts/sync-global-standards.py` (when `standards_scope == "global"`).

## 3. Cross-OS Toolchain Concierge Recipe
- Probe only tools relevant to the chosen stack (`--version`).
- If required tools/SDKs are missing, guide **1 step at a time**: 1 plain-English phrase explaining what the tool does + exact install command for the user's detected OS/shell (`brew`, `winget`, `apt`/`dnf`/`pacman`, `rustup`, `uv`) + `--version` verification check. Never install system packages silently.
