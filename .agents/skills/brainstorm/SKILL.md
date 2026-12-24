---
name: brainstorm
description: >-
  Foundry 💡 Brainstorming: Idea Vault, duplicate checks, Smart-Defaults intake,
  Unknown-Stack research, and progressive 📐 Forge auto-spawn. Use on
  /brainstorm.
---

# 💡 Workflow: Foundry Ideas & Brainstorming (`/brainstorm`)

## Step 0 — Initialization Guardrail
Check whether `foundry.config.json` exists at the repository root. If **missing**, **STOP** and say: `"Foundry isn't initialized yet (foundry.config.json not found). Run /init first to configure your Foundry and auto-spawn 💡 Brainstorming."`

## Purpose
Run System 1 (**💡 Ideation & Intake**) inside Foundry with full awareness of `registry/ecosystem.md`—preventing duplicates, spotting when an idea belongs inside an existing repo, capturing sparks in `.Development/01-References/Ideas.md`, researching unlisted stacks, and driving the **Progressive Auto-Spawn Lifecycle** into `📐 Forge: <ProjectName>`.

## Strict Airlocks
- **NO In-Place Scaffolding or Sibling Edits:** NEVER run `/newproject` in-place, NEVER create folders under `<projects_root>`, and NEVER edit existing sibling repositories.
- **Hard `/meta` Airlock:** `/meta` is **NEVER** executed inside `💡 Brainstorming`. If `/meta` is invoked here, politely decline in-place governance edits and offer to spawn a fresh disposable **`🛠️ Meta — <Topic>`** worker chat (with `/meta` alone on the **very last line** of its starter prompt).
- **Strict Spawn Boundary (`📐 Forge` Only):** For project work, `💡 Brainstorming` spawns **ONLY** **`📐 Forge: <ProjectName>`** (`/newproject`). Ideas extending existing projects are parked in `.Development/01-References/Ideas.md` or routed to `🛰️ Mission Control` / that project's `🎛️ Hub`.

## Execution Steps

### 1. Stage Declaration & Context Load
- State `[Stage: Discover | Mode: brainstorm]`.
- Read immediately on entry: `foundry.config.json`, `registry/ecosystem.md`, `archetypes/README.md` (`17` archetypes + Unknown-Stack synthesis), `profiles/ide-profiles.md`, and `.Development/01-References/Ideas.md` (if present).
- Resolve helper path: `<ctl>` = `<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py` (works in both `global` and `projects-only` modes!). If this chat isn't titled/pinned yet, offer `<ctl> update --current --title "💡 Brainstorming" --pin`.

### 2. Smart-Defaults Co-Pilot & Ecosystem Reality-Checking
- **Smart-Defaults Ethos:** Auto-infer 80% standard plumbing (OS paths, Pillar F lints, scrubbed diagnostics, `default_license` vs. private, pure-core/adapter split). Ask **only** real UX, scope, or architectural forks with **plain-English Pros / Cons + `(Recommended)` pick + 1-line "Why"** (plus 1-line analogies when `experience_level == "guided"`).
- **Duplicate, Extension & Clean-Room Re-Forge Fit Check:** Compare against `registry/ecosystem.md`; recommend extending an existing project when smarter, or **Clean-Room Re-Forge Mode** (reading `<projects_root>/_Legacy/<App>` read-only → `01-References/Legacy-Lessons.md`) when rebuilding an early prototype.
- **Universal Unknown-Stack Research (`search_web` + `context7`):** For unlisted stacks (Zig, Elixir, Blender Python, Ruby, Swift, Bevy, etc.), query `search_web` + `context7` MCP to verify today's build tool, formatter, strict linter/typechecker, test runner, and VS Code extension IDs.
- **`"Promote to Studio Standard?"` Reflex:** When locking a reusable cross-project decision, ask in 1 sentence: *"Keep this just for `<App>`, or log it as a Studio Standard candidate for Foundry?"* Save studio picks to `.Development/01-References/Standard-Candidates.md` for `/mission-control`.
- **Shared-Kit Rule-of-Two (`<studio_slug>-kit-<lang>`):** On your **1st** public app in a language, keep diagnostics/scrubber/chrome modules local (zero premature extraction); on your **2nd** public app in that same language (excluding `private_projects`), suggest extracting shared plumbing into `<studio_slug>-kit-<lang>` and **also offer to queue a clean App #1 migration handoff** (via `🛰️ Mission Control` / `agent.md` `Shared Dependencies` + `/upgrade-project`) so **App #1** replaces its old local diagnostics/scrubber/chrome copy cleanly under `/approve` (respecting sibling-repo airlocks and never touching `private_projects`).

### 3. Progressive Auto-Spawn Lifecycle (`📐 Forge` → Watch/Recover → `🛰️ Mission Control` → Self-Rotate)
- **Park Only:** Save deferred ideas in `.Development/01-References/Ideas.md`.
- **Ready to Forge (`📐 Forge: <ProjectName>`):**
  1. Build the self-contained Forge starter prompt locking Mode (`Greenfield` or `Clean-Room Re-Forge` from `<projects_root>/_Legacy/<App>`), Name, Archetype / `stack-<slug>`, IDE Profile, Target OSes/Hosts, License, Locked Smart Defaults, Compatibility Touchpoints, `<clones_root>`, and Phase 1 Vertical Slice (`Layer 1 → N`), placing **`/newproject` alone on the very last line** (Trailing Slash-Command Rule).
  2. Spawn **`📐 Forge: <ProjectName>`** (`BypassSandbox: true`; fallback to fenced copy-paste prompt if LS HTTP is unavailable):
     ```bash
     <ctl> create --current-project --title "📐 Forge: <ProjectName>" --model auto --tag forge --prompt "<spec>"
     ```
     Return clickable **`[📐 Forge: <ProjectName>](conversation://<forge-id>)`**.
  3. **Zero-Waste On-Demand Inspection, Opt-In Auto-Watch & Recovery:**
     - **Default = zero polling and zero unsolicited glances:** Antigravity's native sidebar + completion notifications + the 0-token right-pane **Foundry Mission Control** 10s radar handle passive monitoring — do **not** start timers or auto-poll after spawning `📐 Forge`.
     - **Explicit check:** When the user asks to check or review a Forge chat, use **native `read_file(..., StartLine=N)`** on compact `<appDataDir>/brain/<forge-id>/.system_generated/logs/transcript.jsonl` + plan artifacts (zero prompts, ~300–900 tokens; note that the shell sandbox isolates sibling brain folders with `exists=False`, so `<ctl> inspect <forge-id>` requires `BypassSandbox: true`).
     - **Opt-in `schedule` Auto-Watch & recovery:** Only schedule native `schedule` (`DurationSeconds: 180`–`300`, `IsDaemon: false` — never shell `sleep`, never 30/60s spam) when the user explicitly requests hands-off watching, notifying them when Beat 3 pauses for `/approve`. If a Forge chat breaks fatally before scaffolding, **archive** it by default (`<ctl> archive <forge-id>`) before respawning — **confirm explicitly before ever calling irreversible `<ctl> delete <forge-id> --yes`**.
  4. **Post-Scaffold Handoff & Self-Rotation (Once `<projects_root>/<ProjectName>` Scaffolds):**
     - Cancel remaining schedules via `manage_task` and archive the completed Forge chat (`<ctl> complete <forge-id> --archive` once startup prompt is handed off).
     - Check `<ctl> list --current-project --all-pages --json` for a non-archived **`🛰️ Mission Control`**; if missing (after Project #1 scaffolds!), **auto-spawn & pin `🛰️ Mission Control`** (`<ctl> create --current-project --title "🛰️ Mission Control" --model auto --pin --tag hub --prompt "...\n/mission-control"`).
     - Flush any other un-forged ideas discussed in this session into **`.Development/01-References/Ideas.md`**.
     - Auto-spawn & pin a fresh **`💡 Brainstorming`** chat (`<ctl> create --current-project --title "💡 Brainstorming" --model auto --pin --tag hub --prompt "...\n/brainstorm"`).
     - Direct the user to **`[🛰️ Mission Control](conversation://<mc-id>)`** for studio-wide management, to **open `<projects_root>/<ProjectName>` and type `/hub`**, and to **`[💡 Brainstorming](conversation://<fresh-id>)`** for future sparks.
     - Atomically unpin, rename itself **`✅ Brainstorm — <ProjectName>`**, and archive itself (`<ctl> update --current --unpin --title "✅ Brainstorm — <ProjectName>" --archive`).
