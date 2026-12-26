# 🔬 Forge Reference — Clean-Room Re-Forge, Unknown-Stack Synthesis & Toolchain Concierge

Reference sub-guide for [newproject](../SKILL.md) (Beats 2 & 4). Load when running Clean-Room Re-Forge Mode, synthesizing an unlisted `stack-<slug>`, or guiding missing toolchain setup.

## 1. Clean-Room Re-Forge Mode (`<projects_root>/_Legacy/<App>`)
- **Strict Location Airlock:** Retired prototypes live at `<projects_root>/_Legacy/<App>` — **NEVER inside Foundry**, and are **NEVER modified**. If `<projects_root>/<App>` still occupies the active target path, **STOP** and provide 1 shell-safe move step (`Action` + `Verification` + `Rollback`) before proceeding.
- **Thorough Read-Only Legacy Inventory (Zero Feature Loss — `research` Subagent + `read_file`):** Delegate broad multi-file `_Legacy/<App>` surveys to **`invoke_subagent(TypeName="research", Model="flash")`** to preserve main-chat context (or inspect `<projects_root>/_Legacy/<App>` read-only via `read_file` / `BypassSandbox: true` when outside the workspace sandbox), then walk decisions with the user **one turn at a time (~15–25 lines)**:
  1. **Complete Feature & Workflow Parity Map:** Catalog every user-facing feature, menu/setting, hotkey, CLI flag, and edge case so **zero functionality is accidentally dropped**.
  2. **Hard-Won OS/Hardware/Protocol Truths:** Extract OS, driver, protocol, and config/CLI schemas worth preserving.
  3. **Clean-Room Elevation Plan:** Rebuild from scratch (zero spaghetti copy-paste) with stronger pure-core/adapter architecture, visual polish (`Visual-Brand.md` when present, `ui-ux`, `art-direction`), solidified menus/UX hierarchy, reusable pure assets (verified provenance), and shared diagnostics (`<studio_slug>-kit-<lang>` / Pillars B & D).
  4. **Explicitly Retired Debt:** Document anti-patterns to **retire** rather than repeat.
  5. **Mandatory Pre-Live OS/Protocol Parity Diff:** Before live testing any Re-Forge OS/protocol layer, require a read-only parity diff comparing critical OS/kernel/protocol invariants (`O_NONBLOCK`, device capability filters, IPC/D-Bus/audio/compositor/driver contracts, and teardown) against `<projects_root>/_Legacy/<App>` (or legacy source dir) so working host truths are never silently dropped.
- **Beat 4 Output:** Write `.Development/01-References/Legacy-Lessons.md` inside `<projects_root>/<Name>` (including the Feature Parity Checklist, Keep vs. Retire table, and the Pre-Live OS/Protocol Parity Diff gate) and instruct the Layer 1 Startup Prompt to read `Legacy-Lessons.md` FIRST.

## 2. Dormant Stack Promotion vs. Unknown-Stack Synthesis
- **Dormant Stack Promotion (`10` blueprints in `templates/stacks/`):**
  - Copy `templates/stacks/stack-<name>/` → `standards/<standards_plugin_name>/skills/stack-<name>/` (verifying YAML `description: <= 200 B`), and if `standards_scope == "global"`, run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`).
- **Universal Unknown-Stack Protocol (`search_marketplace` + `search_web` + `context7`):**
  1. Check **`search_marketplace`** first for official Antigravity plugins/skills covering the target service or platform, then query **`search_web` + `context7` MCP** (`resolve-library-id` → `query-docs`) to verify today's canonical build tool, formatter, strict compiler/linter/typechecker flags, test runner, pure-core vs. adapter layout, and official VS Code / OpenVSX extension IDs.
  2. In Beat 4 (after approval), write `standards/<standards_plugin_name>/skills/stack-<slug>/SKILL.md` (`~35–45` lines, YAML `description: <= 200 B`) + `templates/baselines/vscode/<slug>/{settings,extensions}.json` (3 universal + verified stack extensions), register `<slug>` in `profiles/ide-profiles.md`, and re-build/sync via `<python_cmd> scripts/sync-global-standards.py` (when `standards_scope == "global"`).

## 3. Cross-OS Toolchain Concierge Recipe
- Probe only tools relevant to the chosen stack (`--version`).
- If required tools/SDKs are missing, guide **1 step at a time**: 1 plain-English phrase explaining what the tool does + exact install command for the user's detected OS/shell (`brew`, `winget`, `apt`/`dnf`/`pacman`, `rustup`, `uv`) + `--version` verification check. Never install system packages silently.
