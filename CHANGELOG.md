# Changelog

All notable changes to **Antigravity-Foundry** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.6] - 2026-12-25

### Added
- **Locked 7 Studio Engineering Principles (`AGENTS.md.tmpl`, `agent.md`, `archetype-standards.md`, `templates/common/rules/`):** Anchored every forged workspace and Foundry itself around the 7 canonical principles — (1) Modularity (Thin Core, Swappable Adapters), (2) Optimized, Efficient, Organized Code, (3) Fail-Safe by Default, (4) Verifiable Before Live, (5) Zero-Leak Privacy & Honest Diagnostics, (6) Native Craft & Portability, and (7) Single Source of Truth (Zero Drift) — at negative net token growth.
- **Hardware / Input Daemon Safety-Rail Standard (`stack-rust-core`, `/build-install`, `/verify`, `archetypes/rust-*`):** Requires any daemon grabbing OS input (`EVIOCGRAB`), HID, or display state to ship an independent-thread deadman/autorelease watchdog (never inside a potentially blocking event loop), pass a bounded foreground test (`env <APP>_AUTORELEASE_SECS=10 <bin> ...`) before enabling persistent services (`systemctl --user enable --now`), and print a 1-line keyboard Recovery Command directly above the test command.
- **Mandatory Pre-Install Adversarial Gate (`/hub`, `/build-install`, `/verify`):** Requires a read-only adversarial Pass 4 + Pass 5 `/audit` on a higher-reasoning model tier (checking blocking I/O, fd flags, grab/ungrab lifecycle, error paths, and resource teardown) before the first live host install of any daemon, input/hardware tool, shell extension, or DB/auth boundary layer rather than relying solely on `hub_layer_builder`'s self-run tests.
- **OS-Boundary & Behavioral Contract Tests (`/verify`, `stack-rust-core`, `stack-gnome-gjs`, `stack-web-ts`):** Upgraded Tier 1 verification and stack standards to require behavioral contract tests over real state transitions and I/O contracts (non-blocking `O_NONBLOCK` drain loops, arm/disarm grab release, device-capability filtering, protocol framing, teardown symmetry, schema/auth/storage recovery) beyond isolated pure helpers.
- **Clean-Room Re-Forge OS/Protocol Parity Diff (`/newproject`, `reforge-and-unknown-stacks.md`, `/hub`, `/verify`):** Requires a read-only parity diff comparing critical OS/kernel/protocol invariants (`O_NONBLOCK`, device capability filters, IPC/audio/compositor contracts, teardown) against `_Legacy/<App>` before live testing any Re-Forge OS/protocol layer.

### Changed
- **Tier 2 Real Logger Wiring Check (`/verify`):** Inspects modified runtime modules for raw `eprintln!`/`println!`/`console.log` bypassing the rotating logger on lifecycle events (`start`, `grab`, `error`, `shutdown`) so diagnostic logs never go silently blank.
- **Project-Scoped Meta Upgrade Chat Naming (`/hub`, `/upgrade-project`, `/meta`, `/mission-control`, `worker-brief-and-examples.md`):** Standardized disposable project-local Meta worker titles to **`🛠️ Meta (<Project>): <Scope>`** (e.g., `🛠️ Meta (<Project>): vX.Y.Z Upgrade`, completing to `✅ Meta (<Project>): vX.Y.Z Upgrade`) so project-local upgrades are never confused with Foundry's `🛠️ Meta: Foundry vX.Y` Hub.
- **Zero-Net-Token-Growth Full-Foundry Tightening:** Reclaimed dead prose and cross-skill duplication across `AGENTS.md.tmpl`, `init-render.py`, Foundry `agent.md` (restoring Windows CRLF headroom under `3,500 B`), `archetype-standards.md`, and near-cap skills (`hub`, `brainstorm`, `mission-control`, `ui-ux`) at strictly negative net byte growth with zero loss of features, safety, or visual warmth.

### Fixed
- **Stale Topology Labels & Hash-Safe Legacy Pruning:** Updated stale `*(pinned)*` / `*(disposable)*` HQ labels in `registry/ecosystem.md`, updated `conversations_ctl.py` `--force` help text, appended the prior `templates/common/skills/meta/SKILL.md` SHA-256 to `LEGACY_CANONICAL_SKILL_HASHES` in `inspect-project.py` so older repos still prune cleanly, and tightened `mc_core/ledgers.py` `<details>` tag parsing.

## [1.1.5] - 2026-12-25

### Added
- **Focus Anchor / Anti-Drift Brake (Agent + User) & Full Zero-Skips (`AGENTS.md.tmpl`):** Upgraded `Zero Skips` to consider and acknowledge every question, constraint, observation, and nuance in user prompts, and added an explicit **Focus Anchor & Anti-Drift Brake** so neither agent nor user silently drifts past an open step or decision.
- **UI Copy & Casing Standard (`ui-ux`):** Codified Title Case (app names, window/dialog headers, button labels, menu items, section headers, and crisp 2–4 word row subtitles) vs. Sentence case (full sentences, descriptions, banners, toasts, tooltips, empty states, and Legal paragraphs) plus a Pre-Ship Visual Audit checkbox.

### Changed
- **Universal On-Demand Only Side Panel (`AGENTS.md.tmpl`, `/hub`, `/mission-control`, `ui-ux`, `foundry.config.example.json`, `init-render.py`, `mc_core`):** Locked `"auto_open_side_pane": false` as the On-Demand Only default and removed automatic `studio_dashboard` calls on entry or close-out in `/hub` and `/mission-control`. Compact `generative_ui` mockups (`<= 450px`) render inline (`<agent-embed>`) while richer/multi-tab mockups write reusable click-to-open standalone `.html` artifact cards updated in place via `edit_file` (close with `Ctrl+Shift+B`).
- **Unified Forge Day-1 `/hub` Startup Prompt & Crisp 1-Line Single-Chat Layer Transitions (`/newproject`, `/hub`):** Beat 4's Startup Kick-Off Prompt now ends with `/hub` alone on the very last line so freshly forged projects immediately adopt `<ProjectEmoji> <Name>: v0.1.0` + `hub_layer_builder` on Day 1, and verified single-chat Hub layers close with a crisp 1-line check-in (zero self-copy-paste prompts or stale standalone-chat rename notices).
- **Date-Free Sidebar Rotation Titles (`conversations_ctl.py`, `/mission-control`, `/brainstorm`, `mission_control_app.html`, `README.md`, `QUICKSTART.md`):** Replaced date-stamped `✅ MC YYYY-MM-DD: <Topic>` and `✅ Ideas YYYY-MM-DD: <Topic>` with clean date-free **`✅ MC #01: <Topic>`** (`max_existing + 1`, resetting to `#01` on full wipe) and **`✅ Brainstorm: <Project>`** (with `#2` collision dedup).

### Fixed
- **Hook-Safe Privacy-Scrubber Test Vectors (`stack-rust-core`):** Instructed unit tests to assemble synthetic secret fixtures via compile-time or runtime concatenation (`concat!("ghp_", ...)` / `["sk-", ...].concat()`) so `scan-secrets-edit.py` stays 100% strict without stalling background `hub_layer_builder` subagents on `force_ask`.
- **Warning-Free Layer 1–2 `rust-gtk4` Workspaces (`archetypes/rust-gtk4.md`):** Deferred GUI crates (`gtk4`, `libadwaita`, and shared GTK4/Adw chrome crates) to Layer 3 when `*-gui` is created to eliminate `unused_workspace_dependencies` warnings in Layers 1–2.

## [1.1.4] - 2026-12-25

### Added
- **Universal One-Step & One-Decision-Per-Turn Pacing (`AGENTS.md.tmpl`, `/brainstorm`, `/newproject`, `/new-feature`, `/hub`, `/mission-control`, `/meta`):** Codified an explicit one-decision/one-topic-per-turn conversational pacing rule (`~15–25` lines per turn) across global standards and every discovery, planning, and Hub skill so agents never dump multiple design forks, elevations, or walls of text into a single turn.
- **Clean-Room Re-Forge Zero-Feature-Loss Intake Contract (`/brainstorm`, `/newproject`, `reforge-and-unknown-stacks.md`):** Requires a thorough read-only `_Legacy/<App>` inventory first (cataloging every existing feature, workflow, CLI flag, config schema, edge case, and hardware/OS lesson so zero functionality is lost) before rebuilding cleanly from scratch with stronger architecture, visual polish (`Visual-Brand.md`, `ui-ux`, `art-direction`), solidified menus, and shared diagnostics — walked one decision per turn.

### Changed
- **Rename-Only No-Archive Sidebar Policy (`/mission-control`, `/hub`, `/meta`, `/brainstorm`, `/newproject`, `/wrapup`, `mission_control_app.html`, `QUICKSTART.md`):** Switched from `Advance & Archive Rhythm` to **`Advance & Rename Rhythm`** — agents cleanly rename completed or rotated chats to `✅ ...` (`complete` / `update --unpin --title "✅ ..."`) and never auto-archive, pass `--archive`, or spend tokens asking whether to archive, leaving manual archiving to the user.

## [1.1.3] - 2026-12-24

### Added
- **Side-Pane Auto-Open Opt-Out (`"auto_open_side_pane"`, default `true`):** Added `"auto_open_side_pane"` to `foundry.config.example.json`, `init-render.py` (preserving `false` across `/init` re-runs), `/mission-control` (skipping automatic `studio_dashboard` calls when set to `false`, opening only on explicit request), and the `🏥 Host & Standards` tab in the Studio Hub MCP App so users with `"sidebar_dashboard_shortcut": true` avoid unrequested right Side Panel pop-ups.

### Fixed
- **Dark-Theme Markdown Previews (Removed `bierner.markdown-preview-github-styles`):** Removed `bierner.markdown-preview-github-styles` (whose `v0.1.6-universal` injects static light-only CSS with no dark-mode support) from `UNIVERSAL_VSCODE_EXTENSIONS`, all 15 `templates/baselines/vscode/*/extensions.json` profiles, `profiles/ide-profiles.md`, and unknown-stack references (`Universal base (3)` remains) so `.md` previews cleanly inherit the active IDE light/dark theme.
- **Invocation-Only Trailing Slash-Command Clarification (`AGENTS.md`, `mission_control_app.html`, `worker-brief-and-examples.md`):** Clarified that copy-paste prompts should only end with a trailing `/command` on the very last line when intending to invoke that skill in the target chat—otherwise use plain English (for example, `"hold for approval"`) so pasting never auto-triggers a skill pill.

## [1.1.2] - 2026-12-24

### Fixed
- **Beginner-Safe Conversational Slash-Command Guardrail (`AGENTS.md`, `init-render.py`, `mission_control_app.html`):** Clarified across private `AGENTS.md`, public `STRUCTURED_GUARDRAILS`, and the `🧭 Guide & Commands` reference card that slash commands (`/approve`, `/meta`, `/wrapup`, etc.) ONLY execute when triggered via Antigravity's slash-command pill (`<SKILL>`), clicked via **Proceed**, or placed alone on their own standalone line with clear execution intent — never when casually mentioned inside a sentence or question.

## [1.1.1] - 2026-12-24

### Fixed
- **Crisp Checkbox Pills & Task Readability (`mission_control_app.html`):** Replaced raw `[ ]` / `[✓]` brackets on checklist rows with non-wrapping `15×15px` rounded checkbox pills (`flex-shrink: 0; white-space: nowrap; align-items: flex-start; gap: 8px`), flush `.md-task-list` spacing with row dividers, bright-title / calm-summary splitting on the first ` — `, subtle `.md-task-done` dimming (`opacity: 0.78`), and `white-space: nowrap; font-variant-numeric: tabular-nums` on `YYYY-MM-DD` table cells.
- **Redundant Desk v2 Nav Bar & Safe Inline Link Parsing (`mission_control_app.html`):** Omitted the duplicate standalone Desk v2 cross-ledger nav bar inside the ledger viewer (since clickable ledger tabs already sit above it) and updated `appendInlineNodes()` to safely parse `[label](href)` — rendering `http(s)://` links with `target="_blank" rel="noopener noreferrer"`, relative `.md`/non-http links as styled `<span class="md-link-label">` without raw paths, and rejecting `javascript:`/`data:`/`vbscript:` schemes as plain text.
- **Sibling-Write-Free Harvested Candidate Filter (`mc_core/inbox.py`):** Updated `_scan_unharvested_candidates()` / `collect_studio_inbox()` to treat a `Standard-Candidates.md` entry as harvested when its normalized core title (stripping leading `YYYY-MM-DD — `, backticks, and punctuation) appears in Foundry's `.Development/TODO.md` under `## ✅ Done` or an optional `.Development/01-References/Harvested-Candidates.md`, eliminating false positives with zero sibling-repo writes.

## [1.1.0] - 2026-12-24

### Added
- **5-Tab Dual-Identity `<StudioShort> Hub` Side-Pane Cockpit (`🏠 Overview` · `📄 Plans` · `📡 Live Radar` · `🏥 Host & Standards` · `🧭 Guide & Commands`):**
  - **Customizable `hub_title` & Workspace Auto-Scope:** Configure your right-pane MCP tab title during `/init` (`"hub_title"` in `foundry.config.json`, defaulting cleanly to `<StudioShort> Hub` with full backwards-compatibility for `v1.0.x` configs). Opening inside any project auto-scopes to `<Emoji> <Project> Hub` with zero sibling-repo leakage; opening inside Foundry renders `🛰️ <StudioShort> Mission Control` with Foundry's own live `📋 TODO`, **`📥 Studio Inbox`** (unharvested `Standard-Candidates.md`, shared-kit git tag drift, `agent.md` vs. `registry/ecosystem.md` drift, and fleet `HANDOFF.md` / `🔴 Crit`+`🟠 High` bugs — strictly count-only for `private_projects`), and an `A → Z` **Fleet Rollup** with `"Last reviewed · +N commits since"` deltas.
  - **Full-Viewport Ledger Viewer (`LEDGER_CHAR_CAP = 24000` + `<details>`) & `🧭 Guide & Commands` Tab:** Raised `LEDGER_CHAR_CAP` from `2,600` → `24,000` chars with native collapsible `<details>` DOM rendering (`0` `innerHTML`), full-height flex layout (zero double-scrolling), `A → Z` dropdown/plan `<optgroup>` sorting, and a `0`-LLM-token 5th tab (`🧭 Guide & Commands`, `Shortcut: 5`) with searchable Foundry + built-in Antigravity slash commands, 1-click Copy, and 6 collapsible workflow cards.
- **Single-Chat Versioned `<Emoji> <Project>: vX.Y.Z` Hubs & Scoped Builder Subagent (`/hub`):**
  - Keeps planning, Co-Designer Elevations, `generative_ui` mockups, `/approve`, and manual QA inside **one active versioned Hub chat** per project while delegating post-`/approve` multi-file builds and Tier 1/2 verification to an airlocked `hub_layer_builder` subagent (`define_subagent` / `invoke_subagent` + `send_message`, strictly blocked pre-`/approve`, zero `.agents/` / cross-repo / Foundry access).
  - Added optional `- **Emoji:** <Emoji>` to `agent.md` Schema v2 (`inspect-project.py` + `mc_core` fall back gracefully by archetype), **dynamic SemVer self-retitle** on mid-cycle scope shifts, **smart manual-chat onboarding** in `/hub` & `/kickoff`, and approval-gated **`rotate`** (`✅ <Project>: vX.Y.Z`).
- **3-Room Strict Redirect Contract, Bidirectional HQ Rotation & Executive PM Delta Touchpoints (`touchpoints_ctl.py`):**
  - Enforced strict role boundaries across **`🛰️ Mission Control`** (Fleet VP only → redirects Foundry work to `🛠️ Meta: Foundry vX.Y` and new apps to `💡 Brainstorming`), **`💡 Brainstorming`** (New Product Lab & `📐 Forge` only), and **`🛠️ Meta: Foundry vX.Y`** (double-locked Foundry engineering Hub), with collision-free **`✅ MC YYYY-MM-DD: <Topic>`** / **`✅ Ideas YYYY-MM-DD: <Topic>`** (`#2`/`#3` same-day dedup) bidirectional rotation.
  - Added 100% stdlib `touchpoints_ctl.py` (`delta` + atomic 10-event privacy-airlocked `record`) powering `"check <Project>"` executive delta reviews (`read_file(..., StartLine=last_line+1)` + `git log <last_sha>..HEAD --stat`, auto-resetting on rotated chats or rebased SHAs).
- **Explicit Read-Only Cross-Project Reference Policy, 4 Native-First Upgrades, `load_or_recover` Standard & 0-Token Few-Shots:**
  - Codified read-only `Public ↔ Public` & `Foundry → Siblings` cross-project inspection (`read_file` / `research` flash subagents, `0` cross-repo writes, preserving hard `private_projects` and `Foundry`-from-siblings airlocks).
  - Wired `invoke_subagent(TypeName="research", Model="flash")` in `/newproject` & `/kickoff`, `invoke_subagent(TypeName="browser", Model="flash")` + Chrome DevTools MCP skills (`a11y-debugging`, `debug-optimize-lcp`) in `stack-web-ts` & `/verify` Tier 2, `search_marketplace` discovery in `/brainstorm` & `/newproject`, and `ui-plugin-navigation` (`sidecar://`) pills in `/mission-control` & `/hub`.
  - Promoted the format-agnostic `load_or_recover` (`<file>.corrupt` single-slot atomic backup) persistence contract in `stack-rust-core` and added on-demand `references/` few-shot output examples + canonical 4-block worker brief (`0` always-on tokens).

### Changed
- **Modular Stdlib Architecture (`mc_core/` & `audit_checks/`) & Positive-Rule `AGENTS.md` Diet:** Split `mission_control_server.py` into `mcp/mc_core/{__init__,radar,ledgers,plans,health,inbox,scrub}.py` + thin entrypoint and `audit-portfolio.py` into `scripts/audit_checks/{__init__,git_privacy,desk_gov,standards_sync,release_host}.py` with 100% CLI/JSON compatibility across Linux, macOS, and Windows; converted dense `NEVER` chains in `AGENTS.md.tmpl` into positive-action rules (`< 16,000 B` across all coaching/guardrail combinations).
- **Unpinned Conversations + 3-Click Sidebar Setup & Reopened-Chat Guard:** Removed `--pin` defaults across `/init`, `/brainstorm`, `/mission-control`, `/meta`, and `/hub` (guiding users to pin the `Foundry` project folder with `Auto Pin: Off` and `A → Z` flat view), and added a hard rule never to auto-re-archive reopened or `✅` chats without asking first.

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
