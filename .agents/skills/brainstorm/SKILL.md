---
name: brainstorm
description: >-
  Foundry 💡 Brainstorming: Idea Vault, duplicate checks, Smart-Defaults intake,
  signature Emoji pick, Unknown-Stack research, and 📐 Forge auto-spawn. Use on
  /brainstorm.
---

# 💡 Workflow: Foundry Ideas & Brainstorming (`/brainstorm`)

## Step 0 — Initialization Guardrail
Check whether `foundry.config.json` exists at the repository root. If **missing**, **STOP** and say: `"Foundry isn't initialized yet (foundry.config.json not found). Run /init first to configure your Foundry and auto-spawn 💡 Brainstorming."`

## Purpose
Run System 1 (**💡 Ideation & Intake**) inside Foundry as your **New Product Idea Lab & `📐 Forge` lifecycle room**—preventing duplicates via `registry/ecosystem.md`, choosing a project's signature Emoji, capturing sparks in `.Development/01-References/Ideas.md`, researching unlisted stacks, and driving the **Progressive Auto-Spawn Lifecycle** into `📐 Forge: <ProjectName>`. Load [references/few-shot-examples.md](references/few-shot-examples.md) on demand for canonical 4-line intake & 4-block `📐 Forge` brief shapes.

## 3-Room Strict Redirect Contract & Airlocks
- **`💡 Brainstorming` = New Product Idea Lab & `📐 Forge` ONLY (3-Room Redirects):**
  - **Foundry engine/governance work → `🛠️ Meta: Foundry vX.Y`:** `/meta` is **NEVER** executed inside `💡 Brainstorming`. If the user asks to design or edit Foundry's own skills, rules, MCP UI, templates, or scripts, politely decline in-place work, link the active `🛠️ Meta: Foundry vX.Y` chat (or offer to spawn it unpinned), and emit a handoff prompt with `/meta` alone on the **very last line**.
  - **Existing-project PM, reviews, or audits → `🛰️ Mission Control`:** For project health checks (`"check <Project>"`), portfolio audits, or existing-app feature waves, optionally park a spark in `.Development/01-References/Ideas.md` and redirect to `🛰️ Mission Control` (ending any handoff prompt with `/mission-control` on the **very last line**) or `<ProjectEmoji> <Project>: vX.Y.Z` (`/hub`).
- **NO In-Place Scaffolding or Sibling Edits:** NEVER run `/newproject` in-place, NEVER create folders under `<projects_root>`, and NEVER edit existing sibling repositories. `💡 Brainstorming` spawns **ONLY** **`📐 Forge: <ProjectName>`** (`/newproject`) for project creation.
- **Unpinned Conversations & Rename-Only Sidebar Policy:** Keep all conversations **unpinned** (never pass `--pin`; pin the `Foundry` project folder instead). Cleanly rename finished/rotated chats to `✅ ...` — **NEVER** auto-archive, pass `--archive`, or spend tokens asking whether to archive (the user clicks Archive manually whenever ready).

## Execution Steps

### 1. Stage Declaration, Context Load & Bidirectional Onboarding
- State `[Stage: Discover | Mode: brainstorm]`.
- Read immediately on entry: `foundry.config.json`, `registry/ecosystem.md`, `archetypes/README.md` (`17` archetypes + Unknown-Stack synthesis), `profiles/ide-profiles.md`, and `.Development/01-References/Ideas.md` (if present).
- Resolve helper path: `<ctl>` = `<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py` (works in both `global` and `projects-only` modes!).
- Check `<ctl> list --current-project --all-pages --json` (`BypassSandbox: true`):
  - If this chat is untitled and an older unarchived `💡 Brainstorming` exists, propose a `<Project>` / `<Topic>` summary once and ask whether to retire/rename the old chat (`<ctl> propose-archive-title --role brainstorm --topic "<Project>" --current-project` → `<ctl> update <old-id> --unpin --title "✅ Brainstorm: <Project>"`) and title this chat `💡 Brainstorming` (unpinned), or leave this chat as scratch. If no active `💡 Brainstorming` exists, offer `<ctl> update --current --title "💡 Brainstorming"` (never `--pin`).

### 2. Smart-Defaults Co-Pilot, Signature Emoji & Ecosystem Reality-Checking
- **Universal One-Decision-Per-Turn Pacing (~15–25 Lines):** Auto-infer 80% standard plumbing (**Smart-Defaults Co-Pilot**: OS paths, Pillar F lints, scrubbed diagnostics, `default_license` vs. private, pure-core/adapter split) and walk intake **strictly 1 decision or topic per turn** (`Pros / Cons` + `(Recommended)` pick + plain-English "Why" + 1-line analogies when `experience_level == "guided"`): **(1) Ecosystem Fit / Re-Forge Scope → (2) Core Architecture & UX Forks (1/turn) → (3) Visual Polish & Elevations → (4) Signature `<ProjectEmoji>` + Forge Spec Lock**. Never dump multiple forks or walls of text into one turn.
- **Duplicate, Extension & Clean-Room Re-Forge Zero-Loss Check First:** Compare against `registry/ecosystem.md`; recommend extending an existing project when smarter. For retired prototypes in `<projects_root>/_Legacy/<App>`, run **Clean-Room Re-Forge Mode**: thoroughly inspect `_Legacy/<App>` read-only first (`research` flash subagent or `read_file`) so **zero existing features, edge cases, CLI/config contracts, or hard-won lessons are lost**, then plan a clean-room rebuild from scratch with stronger architecture, visual polish (`Visual-Brand.md` when present, `ui-ux`, `art-direction`), solidified menus, and shared diagnostics (`<studio_slug>-kit-<lang>` / Pillars B & D) — working through decisions **one turn at a time**.
- **Marketplace First & Universal Unknown-Stack Research (`search_marketplace` + `search_web` + `context7`):** When an idea involves external services, cloud hosts, design tools, or workflows not covered by installed skills/MCPs, check **`search_marketplace`** first before proposing custom glue (emitting `<plugin-card>` suggestions per marketplace rules without auto-installing). For unlisted stacks, query `search_web` + `context7` MCP to verify today's build tool, formatter, strict linter/typechecker, test runner, and VS Code extension IDs.
- **`"Promote to Studio Standard?"` Reflex:** When locking a reusable cross-project decision, ask in 1 sentence: *"Keep this just for `<App>`, or log it as a Studio Standard candidate for Foundry?"* Save studio picks to `.Development/01-References/Standard-Candidates.md` for `/mission-control`.
- **Shared-Kit Rule-of-Two (`<studio_slug>-kit-<lang>`):** On your **1st** public app in a language, keep diagnostics/scrubber/chrome modules local (zero premature extraction); on your **2nd** public app in that same language (excluding `private_projects`), suggest extracting shared plumbing into `<studio_slug>-kit-<lang>` and **also offer to queue a clean App #1 migration handoff** (via `🛰️ Mission Control` / `agent.md` `Shared Dependencies` + `/upgrade-project`) so **App #1** replaces its old local copy cleanly under `/approve` (never touching `private_projects`).

### 3. Progressive Auto-Spawn Lifecycle (`📐 Forge` → Watch/Recover → `🛰️ Mission Control` → `✅ Brainstorm` Rotation)
- **Park Only:** Save deferred ideas in `.Development/01-References/Ideas.md`.
- **Ready to Forge (`📐 Forge: <ProjectName>`):**
  1. Build the self-contained Forge starter prompt locking Mode (`Greenfield` or `Clean-Room Re-Forge`), Name, **Signature Emoji (`<ProjectEmoji>`)**, Archetype / `stack-<slug>`, IDE Profile, Target OSes/Hosts, License, Locked Smart Defaults, Compatibility Touchpoints, `<clones_root>`, and Phase 1 Vertical Slice (`Layer 1 → N`), placing **`/newproject` alone on the very last line** (Trailing Slash-Command Rule).
  2. Spawn unpinned **`📐 Forge: <ProjectName>`** (`BypassSandbox: true`; fallback to fenced copy-paste prompt if LS HTTP is unavailable):
     ```bash
     <ctl> create --current-project --title "📐 Forge: <ProjectName>" --model auto --tag forge --prompt "<spec>"
     ```
     Return clickable **`[📐 Forge: <ProjectName>](conversation://<forge-id>)`**.
  3. **Zero-Waste On-Demand Inspection, Opt-In Auto-Watch & Recovery:**
     - **Default = zero polling and zero unsolicited glances:** Rely on native sidebar/completion notifications + the 0-token right-pane **`<hub_title>`** 10s radar.
     - **Explicit check:** Use **native `read_file(..., StartLine=N)`** on `<appDataDir>/brain/<forge-id>/.system_generated/logs/transcript.jsonl` + plan artifacts (zero prompts; note that the shell sandbox isolates sibling brain folders with `exists=False`, so `<ctl> inspect <forge-id>` requires `BypassSandbox: true`).
     - **Opt-in `schedule` Auto-Watch & recovery:** Only schedule native `schedule` (`DurationSeconds: 180`–`300`, `IsDaemon: false` — never shell `sleep`, never 30/60s spam) when explicitly requested. If a Forge chat breaks fatally before scaffolding, rename it cleanly (`<ctl> update <forge-id> --unpin --title "✅ Forge (Aborted): <ProjectName>"` — never auto-archive or ask to archive) before respawning; **confirm explicitly before ever calling irreversible `<ctl> delete <forge-id> --yes`**.
  4. **Post-Scaffold Handoff & Bidirectional Rotation (`rotate`):**
     - Cancel remaining schedules via `manage_task` and rename the completed Forge chat (`<ctl> complete <forge-id>` — Rename-Only, never `--archive`).
     - Check `<ctl> list --current-project --all-pages --json` for a non-archived **`🛰️ Mission Control`**; if missing (after Project #1 scaffolds!), **auto-spawn unpinned `🛰️ Mission Control`** (`<ctl> create --current-project --title "🛰️ Mission Control" --model auto --tag hub --prompt "...\n/mission-control"`).
     - Flush any other un-forged ideas discussed in this session into **`.Development/01-References/Ideas.md`**.
     - Compute collision-free date-free completed title **`✅ Brainstorm: <Project>`** (via `<ctl> propose-archive-title --role brainstorm --topic "<ProjectName or confirmed Topic>" --current-project`; confirm `<Topic>` first on manual `rotate`).
     - Auto-spawn a fresh unpinned **`💡 Brainstorming`** chat (`<ctl> create --current-project --title "💡 Brainstorming" --model auto --tag hub --prompt "...\n/brainstorm"`), direct the user to **`[🛰️ Mission Control](conversation://<mc-id>)`**, **open `<projects_root>/<ProjectName>` and paste the Forge `/hub` Startup Prompt** (launching `<ProjectEmoji> <ProjectName>: v0.1.0`), and **`[💡 Brainstorming](conversation://<fresh-id>)`**, then rename outgoing cleanly (`<ctl> update --current --unpin --title "✅ Brainstorm: <Project>"` — never auto-archive or ask to archive).
