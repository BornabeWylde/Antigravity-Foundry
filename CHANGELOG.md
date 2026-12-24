# Changelog

All notable changes to **Antigravity-Foundry** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.2] - 2026-12-24

### Added
- **Shared-Kit App #1 Migration Handoff Loop:** When App #2 in the same language triggers `<studio_slug>-kit-<lang>` extraction, `/brainstorm`, `/newproject`, and `/hub` now also offer to queue a clean App #1 migration handoff (via `🛰️ Mission Control` / `agent.md` `Shared Dependencies` + `/upgrade-project`) so App #1 replaces its old local diagnostics/scrubber/chrome copy cleanly under `/approve` while respecting sibling-repo airlocks and never touching `private_projects`.
- **Instant MCP Cockpit Refresh & `QUICKSTART.md` 4-Tab Callout:** Added a fail-open `RefreshMcpServers` LS RPC step (with **MCP Servers → Refresh** fallback) right after `sync-global-standards.py` in `/init` and `/upgrade` so the 4-tab `Foundry Mission Control` MCP UI activates immediately without restarting Antigravity, plus a concise 1-line 4-tab cockpit intro (`🏠 Overview`, `📄 Plans`, `📡 Live Radar`, `🏥 Host & Standards`) in generated `QUICKSTART.md`.

### Changed
- **Zero-Waste On-Demand Inspection & Strictly Opt-In Auto-Watch Default:** Replaced `DurationSeconds: 30`/`60` polling guidance across `/brainstorm`, `/mission-control`, and `/hub` with zero-polling default monitoring (native sidebar + completion notifications + 0-token right-pane 10s radar), explicit on-demand inspection via native `read_file(..., StartLine=N)` on compact `transcript.jsonl`, and strictly opt-in quiet `schedule` Auto-Watch (`DurationSeconds: 180`–`300` / `*/5 * * * *`) only when requested.

### Fixed
- **Dark-Mode `<select>` Dropdown Readability (`mission_control_app.html`):** Set explicit `color-scheme: dark` / `color-scheme: light` theme scopes, `select { color-scheme: inherit; }`, and `select option, select optgroup` surface/foreground tokens so `#projectSelect` and `#planSelect` native dropdown menus stay crisp and readable in Linux dark mode.
- **Sandbox `conversations_ctl.py inspect` Doc Trap:** Clarified across `/brainstorm`, `/mission-control`, and `/hub` that the shell sandbox isolates sibling brain folders (`exists=False` inside sandboxed `run_command`), making native `read_file(..., StartLine=N)` the zero-prompt sandboxed path while `conversations_ctl.py inspect <other-id>` requires `BypassSandbox: true`.
- **Stale Pre-`v1.0.1` Strings & `init-render.py` Version Parity:** Fixed idle banner guidance in `mission_control_server.py`, updated `README.md` plan cockpit copy (`full in-pane rendered plans + Plan History`), removed hardcoded `v1.0.0` from `init/SKILL.md` and `init-render.py` (now preserving `plugin.json.tmpl`'s version), and unified `# 🛰️ Workflow: Foundry Mission Control` headings.

## [1.0.1] - 2026-12-24

### Added
- **4-Tab All-in-One `Foundry Mission Control` Cockpit (`🏠 Overview` · `📄 Plans` · `📡 Live Radar` · `🏥 Host & Standards`):**
  - **`🏠 Overview`:** Project filter (`All Projects` or single repo), live `TODO.md` `Shipped / Total` milestone progress bar (including archived `<details>` rows, excluding `🅿️ Parked`), titled project cards (`📋 TODO — <Project>`), and an interactive **4-Ledger Switcher** (`📋 TODO` · `🐛 Bugs` · `💢 Friction` · `🔧 Debt` + active `HANDOFF.md`) reading bounded, scrubbed sections right inside the Side Panel (strictly numeric counts only for 🔒 private repos).
  - **`📄 Plans`:** Automatically renders the full most-recent non-private `implementation_plan_*.md` via safely escaped DOM rendering (headings, tables, checklists, code blocks, GitHub alerts — zero `innerHTML` injection), paired with a **Plan History dropdown**, inline `/approve` in chat cue, and 1-click `Open Raw File` (`toggle-aux-pane` `fileView`), with strict 🔒 private-project exclusion and redaction.
  - **`📡 Live Radar`:** `conversations_ctl.py` atomically maintains `~/.cache/foundry-radar-titles.json` (`FOUNDRY_RADAR_CACHE_PATH` override) across `create`, `update`, `complete`, `archive`, `delete`, `get`, and `list` (recording secret-free `{title, archived, pinned, project_id, updated_at}`). `mission_control_server.py` merges real sidebar titles, sorts active chats first, excludes archived chats from active pulse banners/totals, and hides archived chats behind a 1-click **`Show archived`** toggle chip + in-place `Details` inspector.
  - **`🏥 Host & Standards`:** Preserves `<= 2` read-only MCP tools (`< 100` model-visible tokens, `< 300` total), `default-src 'none'` CSP, `AGENTS.md` byte budgets, plugin sync parity, and host toolchains.
- **Beginner & AI-Vibe-Coder GitHub Front Door + Storefront Audit Polish:**
  - Redesigned `README.md` with a centered Quick-Jump anchor bar, bright `> [!TIP]` beginner/vibe-coder callout, 60-second Quick Start promoted above disclaimers, native Mermaid lifecycle diagram, side-by-side **Fast / Vibe Mode vs. Structured Mode** & coaching tables, collapsed `<details>` stack/budget tables, and a refreshed `< 400 KB` `assets/foundry-tour.gif`.
  - Upgraded `templates/common/README.md.tmpl` with centered Quick-Jump nav + `> [!TIP]` alert, updated `/audit` Pass 7 storefront criteria, and added non-breaking `--governance` README polish hints (`GitHub Alert` + `<details>`) to `scripts/audit-portfolio.py`.

### Changed
- **License Switched to GNU GPLv3 + Scaffold Output Exception:** Replaced `LICENSE` with standard **GNU General Public License v3.0** and added an explicit **Scaffold Output Exception** confirming that projects scaffolded with Foundry (plus `foundry.config.json`, `registry/ecosystem.md`, and `.Development/`) belong 100% to the user under any license (MIT, GPLv3, Apache-2.0, or closed-source Proprietary).

### Fixed
- **Smarter 🔒 Private Lock (`mission_control_server.py`):** Conversations are now marked private strictly when their *own* detected workspace/project is a private repository or their sidebar title explicitly targets a private project—preventing false-positive locks on Foundry or Mission Control chats that incidentally mention a private repo path during portfolio scans or rule reads while keeping actual private-project sessions 100% redacted.

## [1.0.0] - 2026-12-24

### Added
- **Unified 6-System Studio OS & Progressive Auto-Spawn Lifecycle (`/init` → `💡 Brainstorming` → `📐 Forge` → `🛰️ Mission Control` → `/hub`):**
  - `/init` auto-spawns & pins **`💡 Brainstorming`** only (no empty management chat on Day 1) while preserving full **`projects-only`** (`0` global footprint) and **`global`** plugin modes.
  - `💡 Brainstorming` checks `registry/ecosystem.md` and the persistent **Idea Vault** (`.Development/01-References/Ideas.md`), researches unlisted stacks via `search_web` + `context7`, spawns **`📐 Forge: <ProjectName>`** (`/newproject`), watches/recovers it via zero-prompt sandboxed `read_file` Auto-Watch (archiving broken Forge chats by default), auto-spawns **`🛰️ Mission Control`** right after Project #1 scaffolds, flushes remaining sparks to `Ideas.md`, renames/archives itself (`✅ Brainstorm — <ProjectName>`), and spawns a fresh pinned `💡 Brainstorming`.
  - Unified **`🛰️ Mission Control` (`/mission-control`)** & per-project **`🎛️ Hub` (`/hub`)** powered by zero-dependency `conversations_ctl.py` (plan-agnostic `--model auto` chat spawning with `FOUNDRY_DEFAULT_MODEL` / caller `transcript.jsonl` inheritance + automatic `["pro", "flash", default]` fallback across Free/Plus/Pro/Ultra/BYOK plans, Guided One-Step-at-a-Time Layer Gate, `<studio_slug>-kit-<lang>` Shared-Kit Rule-of-Two, Advance & Archive Rhythm, zero-prompt `read_file` Auto-Watch, `audit-portfolio.py`, `--check-host`, `--release`, `--queue-handoffs`, Cross-Project Lessons Loop via `Standard-Candidates.md`, and disabled-by-default Weekly Studio Pulse sidecar blueprint).
- **Hard `/meta` Airlock Across All Permanent Hubs:** `/meta` never executes inside `💡 Brainstorming`, `🛰️ Mission Control`, or `🎛️ Hub`—invoking `/meta` in any permanent hub declines in-place edits and offers a disposable **`🛠️ Meta`** worker chat.
- **Native Side-Pane `Foundry Mission Control` MCP App (`ui://studio-mission-control/app.html`):** 100% Python 3 stdlib, CSP-clean (`default-src 'none'`), `< 100` model-visible schema tokens, `aux_pane`-first default (`"sidebar_dashboard_shortcut": false` in `foundry.config.example.json`), live `NEEDS_ALLOW` / `RUNNING` / `IDLE` transcript radar, Desk v2 fleet table, host/budget health meter, and strict closed-source privacy airlock for `private_projects`.
- **17 Built-In Archetypes, 14 Layer 2 Stack Blueprints, Clean-Room Re-Forge & Unknown-Stack Synthesis:** Added `lua-addon-mod`, `csharp-dotnet`, `cpp-native`, `java-mod-jvm`, and `infra-iac` alongside 15 `.vscode/` & Rust/TS compiler baselines, 10 dormant `templates/stacks/` blueprints, 4 live `stack-*` skills, read-only Clean-Room Re-Forge (`_Legacy/<App>` → `Legacy-Lessons.md`), and on-demand `stack-<slug>` synthesis.
- **4 Global Root Lifecycle Hooks & Parallel `run_workflow` Audits:** Added cross-OS `<python_cmd>`-stamped `dangerous-git.py`, `scan-secrets-edit.py`, polyglot project-local `autoformat.py`, and zero-overhead `session-start.py`, plus `run_workflow` parallel 4-lens `/audit` & `/review` (with single-agent fallback), Schema v2 `/upgrade-project` (`inspect-project.py`), optional `01-References/{Decisions,Visual-Brand,QA-Playbook}.md` templates, and manifest-protected `/upgrade` + `/uninstall`.
- **CI-Enforced Always-On Token Budgets & Honest Disclaimers:** Locked automated unit test assertions (`AGENTS.md <= 16,000 B`, Foundry `agent.md <= 3,500 B`, every skill YAML `description: <= 200 B`, on-demand `references/` splits) while preserving visual formatting, `generative_ui` mockups, Co-Designer Elevation, and beginner-to-senior coaching modes.
