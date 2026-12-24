---
trigger: model_decision
description: Universal software project scaffold layout, diagnostics and distribution baselines, and post-scaffold verification gate. Load when scaffolding a project (/newproject) or maintaining templates and archetypes (/meta).
---

# 🏛️ Foundry — Universal Archetype & Scaffold Standards

Every project forged by Foundry inherits this clean governance spine—either from your machine-global **`<standards_plugin_name>`** plugin (`global` mode: ultra-thin 3-file `.agents/`) or as a self-contained `.agents/` copy (`projects-only` mode: zero global footprint).

## 🏛️ 3-Layer SSoT Architecture *(Adaptive `global` vs. `projects-only`)*

- **Layer 1 — Studio OS, Workflow Skills & Root Hooks (`<standards_plugin_name>`):**
  - `plugin.json` (`1.0.0`) + `rules/AGENTS.md` (`<= 16,000 B` baseline target; `24,000 B` platform cap) + read-only Side-Pane **Foundry Mission Control** MCP App (`mcp_config.json` + `mcp/`).
  - Studio & promoted dynamic workflow skills (`kickoff`, `hub`, `audit`, `review`, `ui-ux`, `art-direction`, `upgrade-project`, `approve`, `build-install`, `meta`, `new-feature`, `triage`, `verify`, `wrapup`) + 4 root hooks (`dangerous-git.py`, `scan-secrets-edit.py`, polyglot `autoformat.py`, zero-overhead `session-start.py`).
- **Layer 2 — Progressive-Disclosure Stack SSoT Skills & Canonical Baselines:**
  - Live `stack-*` skills (`stack-rust-core`, `stack-rust-gtk4`, `stack-gnome-gjs`, `stack-web-ts`) + **10 dormant blueprints** in `templates/stacks/` promoted on first use + on-demand `stack-<slug>` synthesis via `/newproject` (`search_web` + `context7`), paired with `templates/baselines/` (`rust/`, `ts/`, and `15` `.vscode/` profiles).
- **Layer 3 — Project `.agents/` Shell & `agent.md` Schema v2:**
  - **`global` mode:** Day-1 ultra-thin 3-file `.agents/` (`rules/agent.md` Schema v2, `rules/architecture.md`, `.foundry-sync.json` v2).
  - **`projects-only` mode:** Self-contained `.agents/` carrying `rules/studio-standards.md`, local `hooks.json` + `hooks/`, and rendered `skills/*/` (including `hub/scripts/conversations_ctl.py`, `art-direction/scripts/render-contact-sheet.py`, and `upgrade-project/`).

## 📦 Standard Software Project Layout

| Path | Tracked? | Purpose |
| :--- | :--- | :--- |
| `.agents/rules/agent.md` | Gitignored | Thin **Schema v2** charter (`Stack Standard`, `Build`, `Verify`, `Install`, `Diagnostics`, `License`, `Portability Profile`, `Cross-Project Touchpoints`). |
| `.agents/rules/architecture.md` | Gitignored | Thin Core / YAGNI + Canonical Hub Map + Ground Truth Research Ladder. |
| `.agents/.foundry-sync.json` | Gitignored | **Schema v2** sync ledger (`sync_schema: 2`, `agent_schema: 2`, `standards_plugin`, `standards_version`, `standards_scope`, `desk_schema: 2`, `stack_standards`, `applied_handoffs`, `synced_at`). |
| `.Development/` | Gitignored | `01-References/`–`05-Archive/` (`.gitkeep`, optional `Decisions`/`Visual-Brand`/`QA-Playbook`/`Legacy-Lessons`/`Standard-Candidates.md`) + Desk v2 ledgers (`TODO.md`, `Bug-Ledger.md`, `Friction-Log.md`, `Technical-Debt.md`). |
| `.vscode/` | Gitignored | Copied from `templates/baselines/vscode/<profile>/` (`settings.json` + `extensions.json`). |
| Compiler / linter baselines | **Tracked** | Seeded from `templates/baselines/` (`clippy.toml`/`rustfmt.toml`, `tsconfig.json`, or stack equivalent) on Day 1. |
| `.editorconfig`, `.gitignore` | **Tracked** | Formatting + strict exclusion of build outputs, `.agents/`, `.Development/`, `.vscode/`, and secrets. |
| `README.md`, `LICENSE`, `CHANGELOG.md` | **Tracked** | `README.md` from `templates/common/README.md.tmpl`; default license from `foundry.config.json` (omit `LICENSE` for private repos). |
| Source skeleton (`src/`, `crates/`, etc.) | **Tracked** | Minimal clean `.gitkeep` folders ready for Layer 1. |

## 🌐 Portability, Full-Loop Diagnostics & Distribution Baselines
1. **Pure Core vs. Thin Adapter (Pillar A):** Isolate domain rules in an OS/host-agnostic core separate from OS/UI/game-host adapters using standard OS paths (`XDG`, Application Support, `%APPDATA%`).
2. **Scrubbed Self-Diagnostics (Pillars B & D):** Bounded rotating logs, atomic scrubbed `last-crash.log` + next-launch toast, read-only `--diagnostics` / `/diag` + in-app **Logs & Diagnostics (`Ctrl+Shift+L`)** routed through unit-tested **`scrub_sensitive_text()`**.
3. **Single-Source Distribution (Pillar E):** GitHub Releases (`vX.Y.Z` tags) as the single source of truth.

## ✅ Mandatory Cross-OS Post-Scaffold Verification Gate
Run using `<python_cmd>` from `foundry.config.json`:
1. Confirm zero unreplaced `{{` placeholders remain in `.agents/` or `.Development/`.
2. `git -C "<projects_root>/<Name>" init -b main`.
3. Validate JSON configs (`<python_cmd> -c "import json,sys; [json.load(open(p,encoding='utf-8')) for p in sys.argv[1:]]" ...`).
4. *(When local `.agents/hooks/` exist)* `<python_cmd> -B -m py_compile .agents/hooks/*.py`.
5. Run `<python_cmd> standards/<standards_plugin_name>/skills/upgrade-project/scripts/inspect-project.py --project-dir "<projects_root>/<Name>" --bundle standards/<standards_plugin_name>/skills/upgrade-project/bundle` — confirm **`UP TO DATE` (`0` drift)**.
6. `git -C "<projects_root>/<Name>" status --short` — confirm only tracked baseline files appear.
