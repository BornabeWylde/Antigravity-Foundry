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
Run System 1 (**💡 Ideation & Intake**) inside Foundry as your **New Product Idea Lab & `📐 Forge` lifecycle room** — preventing duplicates via `registry/ecosystem.md`, picking signature Emojis, capturing sparks in `.Development/01-References/Ideas.md`, researching unlisted stacks, and driving the **Progressive Auto-Spawn Lifecycle** into `📐 Forge: <ProjectName>`. Load [references/few-shot-examples.md](references/few-shot-examples.md) on demand for canonical 4-line intake & 4-block `📐 Forge` brief shapes.

## 3-Room Strict Redirect Contract & Airlocks
- **`💡 Brainstorming` = New Product Idea Lab & `📐 Forge` ONLY (3-Room Redirects):**
  - **Foundry engine/governance work → `🛠️ Meta: Foundry vX.Y`:** `/meta` is **NEVER** executed inside `💡 Brainstorming`. Decline in-place Foundry edits, link active `🛠️ Meta: Foundry vX.Y` (or spawn unpinned), and emit a handoff prompt with `/meta` alone on the **very last line**.
  - **Existing-project PM, reviews, or audits → `🛰️ Mission Control`:** Park sparks in `.Development/01-References/Ideas.md` if useful and redirect to `🛰️ Mission Control` (`/mission-control` on the **very last line**) or `<ProjectEmoji> <Project>: vX.Y.Z` (`/hub`).
- **NO In-Place Scaffolding or Sibling Edits:** NEVER run `/newproject` in-place, create folders under `<projects_root>`, or edit sibling repos. Spawn **ONLY** **`📐 Forge: <ProjectName>`** (`/newproject`) for creation.
- **Unpinned Chats & Rename-Only Sidebar Policy:** Never pass `--pin` (pin `Foundry` folder). Rename finished/rotated chats to `✅ ...` — **NEVER** auto-archive, pass `--archive`, or ask to archive (users archive manually).

## Execution Steps

### 1. Stage Declaration, Context Load & Bidirectional Onboarding
- State `[Stage: Discover | Mode: brainstorm]`.
- Read on entry: `foundry.config.json`, `registry/ecosystem.md`, `archetypes/README.md` (`17` archetypes + Unknown-Stack), `profiles/ide-profiles.md`, and `.Development/01-References/Ideas.md` (if present).
- Resolve `<ctl>` = `<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py` (works in `global` and `projects-only`).
- Check `<ctl> list --current-project --all-pages --json` (`BypassSandbox: true`): if untitled and an older unarchived `💡 Brainstorming` exists, propose `<Project>` once and offer to rename it (`<ctl> propose-archive-title --role brainstorm --topic "<Project>" --current-project` → `<ctl> update <old-id> --unpin --title "✅ Brainstorm: <Project>"`) and title this chat `💡 Brainstorming`, or leave as scratch. If none exists, offer `<ctl> update --current --title "💡 Brainstorming"`.

### 2. Smart-Defaults Co-Pilot, Signature Emoji & Ecosystem Reality-Checking
- **Universal One-Decision-Per-Turn Pacing (~15–25 Lines):** Auto-infer 80% boilerplate (**Smart-Defaults Co-Pilot**) and walk intake **strictly 1 decision/topic per turn** (`Pros/Cons` + `(Recommended)` + plain-English "Why" + 1-line analogies when `guided`): **(1) Ecosystem Fit / Re-Forge Scope → (2) Core Architecture & UX Forks (1/turn) → (3) Visual Polish & Elevations → (4) Signature `<ProjectEmoji>` + Forge Spec Lock**.
- **Duplicate, Extension & Clean-Room Re-Forge Zero-Loss Check:** Check `registry/ecosystem.md` for duplicates/touchpoints. For `<projects_root>/_Legacy/<App>` prototypes, run **Clean-Room Re-Forge Mode**: inspect `_Legacy/<App>` read-only first (`research` flash subagent or `read_file`) so **zero existing features**, edge cases, or CLI/config/OS lessons are lost, then plan a clean rebuild (`Visual-Brand.md`, `ui-ux`, `art-direction`, solidified menus, `<studio_slug>-kit-<lang>`/Pillars B & D) **one decision per turn**.
- **Marketplace First & Unknown-Stack Research (`search_marketplace` + `search_web` + `context7`):** Check **`search_marketplace`** first for external services/workflows (`<plugin-card>`, never auto-install). For unlisted stacks, query `search_web` + `context7` MCP for build tool, formatter, strict linter/typechecker, test runner, and VS Code extension IDs.
- **`"Promote to Studio Standard?"` & Shared-Kit Rule-of-Two (`<studio_slug>-kit-<lang>`):** On reusable choices, ask in 1 sentence to log into `.Development/01-References/Standard-Candidates.md`. Keep diagnostics/scrubber/chrome local on the **1st** public app in a language; on the **2nd** public app (excluding `private_projects`), suggest extracting `<studio_slug>-kit-<lang>` **plus offering an App #1 migration handoff** via `🛰️ Mission Control` / `agent.md` `Shared Dependencies` + `/upgrade-project`.

### 3. Progressive Auto-Spawn Lifecycle (`📐 Forge` → Watch/Recover → `🛰️ Mission Control` → `✅ Brainstorm` Rotation)
- **Park Only:** Save deferred ideas in `.Development/01-References/Ideas.md`.
- **Ready to Forge (`📐 Forge: <ProjectName>`):**
  1. Build the self-contained Forge starter prompt locking Mode, Name, **Signature Emoji (`<ProjectEmoji>`)**, Archetype/`stack-<slug>`, IDE Profile, Target OSes/Hosts, License, Locked Smart Defaults, Touchpoints, `<clones_root>`, and Phase 1 Vertical Slice (`Layer 1 → N`), placing **`/newproject` alone on the very last line**.
  2. Spawn unpinned **`📐 Forge: <ProjectName>`** (`BypassSandbox: true`; fallback to fenced copy-paste prompt if LS HTTP unavailable):
     ```bash
     <ctl> create --current-project --title "📐 Forge: <ProjectName>" --model auto --tag forge --prompt "<spec>"
     ```
     Return clickable **`[📐 Forge: <ProjectName>](conversation://<forge-id>)`**.
  3. **Zero-Waste Inspection, Opt-In Auto-Watch & Recovery:**
     - **Default = zero polling:** Rely on native notifications + 0-token **`<hub_title>`** 10s radar.
     - **Explicit check:** Use **native `read_file(..., StartLine=N)`** on `<appDataDir>/brain/<forge-id>/.system_generated/logs/transcript.jsonl` + plan artifacts (`<ctl> inspect <forge-id>` needs `BypassSandbox: true` due to `exists=False`).
     - **Opt-in `schedule` & recovery:** Schedule `schedule` (`DurationSeconds: 180`–`300`, `IsDaemon: false`) only when requested. Rename fatally broken Forge chats to `✅ Forge (Aborted): <ProjectName>` before respawning; **confirm before ever calling irreversible `<ctl> delete <forge-id> --yes`**.
  4. **Post-Scaffold Handoff & Bidirectional Rotation (`rotate`):**
     - Cancel schedules (`manage_task`) and rename finished Forge (`<ctl> complete <forge-id>`).
     - Check `<ctl> list --current-project --all-pages --json` for active **`🛰️ Mission Control`**; if missing, auto-spawn unpinned `🛰️ Mission Control` (`--model auto`, `/mission-control` on last line).
     - Flush un-forged ideas into **`.Development/01-References/Ideas.md`**, compute date-free **`✅ Brainstorm: <Project>`** (`<ctl> propose-archive-title --role brainstorm --topic "<Project>" --current-project`; confirm `<Topic>` on manual `rotate`), spawn fresh unpinned **`💡 Brainstorming`** (`--model auto`, `/brainstorm`), point user to **`[🛰️ Mission Control]`**, **open `<projects_root>/<ProjectName>` + paste Forge `/hub` Startup Prompt** (`<ProjectEmoji> <ProjectName>: v0.1.0`), and **`[💡 Brainstorming]`**, then rename outgoing (`<ctl> update --current --unpin --title "✅ Brainstorm: <Project>"`).
