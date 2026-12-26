---
trigger: model_decision
description: Universal software project scaffold layout, diagnostics and distribution baselines, and post-scaffold verification gate. Load when scaffolding a project (/newproject) or maintaining templates and archetypes (/meta).
---

# 🏛️ Foundry — Universal Archetype & Scaffold Standards

Every project forged by Foundry aligns with the **7 Studio Engineering Principles** (especially **Fail-Safe by Default** — atomic writes, safe defaults, compiler lints from Day 1 — and **Verifiable Before Live** — sandboxed Post-Scaffold Verification Gate before handoff) via **`<standards_plugin_name>`** (`global` mode: ultra-thin 3-file `.agents/`) or self-contained `.agents/` (`projects-only` mode).

## 🏛️ 3-Layer SSoT Architecture *(Adaptive `global` vs. `projects-only`)*

- **Layer 1 — Studio OS, Workflow Skills & Root Hooks (`<standards_plugin_name>`):**
  - `plugin.json` + `rules/AGENTS.md` (`<= 16,000 B` baseline target; `24,000 B` platform cap) + read-only Side-Pane **Foundry Mission Control** MCP App (`mcp_config.json` + `mcp/`).
  - Studio & promoted workflow skills (`kickoff`, `hub`, `audit`, `review`, `ui-ux`, `art-direction`, `upgrade-project`, `approve`, `build-install`, `meta`, `new-feature`, `triage`, `verify`, `wrapup`) + 4 root hooks (`dangerous-git.py`, `scan-secrets-edit.py`, polyglot `autoformat.py`, `session-start.py`).
- **Layer 2 — Stack SSoT Skills & Canonical Baselines:**
  - Live `stack-*` skills (`stack-rust-core`, `stack-rust-gtk4`, `stack-gnome-gjs`, `stack-web-ts`) + **10 dormant blueprints** in `templates/stacks/` promoted on first use + on-demand `stack-<slug>` synthesis via `/newproject` (`search_web` + `context7`), paired with `templates/baselines/` (`rust/`, `ts/`, `15` `.vscode/` profiles).
- **Layer 3 — Project `.agents/` Shell & `agent.md` Schema v2:**
  - **`global`:** Day-1 3-file `.agents/` (`rules/agent.md` Schema v2, `rules/architecture.md`, `.foundry-sync.json` v2).
  - **`projects-only`:** Self-contained `.agents/` with `rules/studio-standards.md`, local `hooks.json` + `hooks/`, and rendered `skills/*/` (`conversations_ctl.py`, `render-contact-sheet.py`, `upgrade-project/`).

## 📦 Standard Software Project Layout

| Path | Tracked? | Purpose |
| :--- | :--- | :--- |
| `.agents/rules/agent.md` | Gitignored | Thin **Schema v2** charter (`Stack Standard`, `Build`, `Verify`, `Install`, `Diagnostics`, `License`, `Portability Profile`, `Cross-Project Touchpoints`). |
| `.agents/rules/architecture.md` | Gitignored | Thin Core / YAGNI, Fail-Safe & Verifiable Before Live, Canonical Hub Map, Research Ladder. |
| `.agents/.foundry-sync.json` | Gitignored | **Schema v2** ledger (`sync_schema: 2`, `agent_schema: 2`, `standards_plugin`, `standards_version`, `standards_scope`, `desk_schema: 2`, `stack_standards`, `applied_handoffs`, `synced_at`). |
| `.Development/` | Gitignored | `01-References/`–`05-Archive/` (`.gitkeep`, optional `Decisions`/`Visual-Brand`/`QA-Playbook`/`Legacy-Lessons`/`Standard-Candidates.md`) + Desk v2 ledgers (`TODO.md`, `Bug-Ledger.md`, `Friction-Log.md`, `Technical-Debt.md`). |
| `.vscode/` | Gitignored | From `templates/baselines/vscode/<profile>/` (`settings.json` + `extensions.json`). |
| Compiler / linter baselines | **Tracked** | Seeded Day 1 from `templates/baselines/` (`clippy.toml`/`rustfmt.toml`, `tsconfig.json`, or stack equivalent). |
| `.editorconfig`, `.gitignore` | **Tracked** | Formatting + strict exclusion of build outputs, `.agents/`, `.Development/`, `.vscode/`, secrets. |
| `README.md`, `LICENSE`, `CHANGELOG.md` | **Tracked** | `README.md` from `templates/common/README.md.tmpl`; default license from `foundry.config.json` (omit `LICENSE` in private repos). |
| Source skeleton (`src/`, `crates/`, etc.) | **Tracked** | Clean `.gitkeep` folders ready for Layer 1. |

## 🌐 Portability, Self-Diagnostics & Distribution Baselines
1. **Pure Core vs. Thin Adapter (Pillar A):** Isolate domain logic from OS/UI/game-host adapters using standard OS paths (`XDG`, Application Support, `%APPDATA%`).
2. **Scrubbed Self-Diagnostics (Pillars B & D):** Bounded rotating logs, atomic scrubbed `last-crash.log` + toast, read-only `--diagnostics`/`/diag` + `Ctrl+Shift+L` via unit-tested `scrub_sensitive_text()`.
3. **Single-Source Distribution (Pillar E):** GitHub Releases (`vX.Y.Z` tags) as the one source of truth.

## ✅ Mandatory Cross-OS Post-Scaffold Verification Gate
Run using `<python_cmd>` from `foundry.config.json`:
1. Confirm zero unreplaced `{{` placeholders remain in `.agents/` or `.Development/`.
2. `git -C "<projects_root>/<Name>" init -b main`.
3. Validate JSON configs (`<python_cmd> -c "import json,sys; [json.load(open(p,encoding='utf-8')) for p in sys.argv[1:]]" ...`).
4. *(When local `.agents/hooks/` exist)* `<python_cmd> -B -m py_compile .agents/hooks/*.py`.
5. Run `<python_cmd> standards/<standards_plugin_name>/skills/upgrade-project/scripts/inspect-project.py --project-dir "<projects_root>/<Name>" --bundle standards/<standards_plugin_name>/skills/upgrade-project/bundle` — confirm **`UP TO DATE` (`0` drift)**.
6. `git -C "<projects_root>/<Name>" status --short` — confirm only tracked baseline files appear.
