---
name: meta
description: >-
  WORKSPACE OVERRIDE: Foundry versioned 🛠️ Meta: Foundry vX.Y engineering Hub
  for archetypes, templates, standards, and Friction-Log.md. Use on /meta.
---

# 🛠️ Workflow: Foundry Engineering Hub (`🛠️ Meta: Foundry vX.Y` · `/meta`)

## Step 0 — 3-Room Strict Redirect Contract & Permanent Hub Airlock
- **Never Run Inside `💡`, `🛰️`, or Project Hubs:** `/meta` is **NEVER** executed inside **`💡 Brainstorming`**, **`🛰️ Mission Control`**, or any project's **`<Emoji> <Project>: vX.Y.Z` / `🎛️ Hub`**.
  - Check current chat context (or `<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py get --current --json` when `$ANTIGRAVITY_CONVERSATION_ID` is set; fail-open if offline/CLI).
  - If inside `💡 Brainstorming` or `🛰️ Mission Control`, **STOP** immediately (`0` governance edits): politely decline in-place work, link the active **`🛠️ Meta: Foundry vX.Y`** chat (or offer to spawn it unpinned via `conversations_ctl.py create --current-project --title "🛠️ Meta: Foundry vX.Y" --model auto`), and emit a handoff prompt placing `/meta` alone on the **very last line**.
- **Sibling-Project Redirect:** `🛠️ Meta: Foundry vX.Y` NEVER edits `<projects_root>/<Other>`. Redirect sibling-project feature/bug/PM work back to **`🛰️ Mission Control`** (`/mission-control`) or that project's **`<Emoji> <Project>: vX.Y.Z`** Hub (`/hub`).
- **Unpinned Conversations & Rename-Only Sidebar Policy:** Keep conversations **unpinned** (never pass `--pin`). Cleanly rename finished/rotated chats to `✅ ...` — **NEVER** auto-archive, pass `--archive`, or spend tokens asking whether to archive (users click Archive manually whenever ready).

## Purpose & Double-Locked Stance
Serve as Foundry's own **versioned engineering Hub** (`🛠️ Meta: Foundry vX.Y`, or disposable `🛠️ Meta: <Scope>` for one-off chores):
1. **Lock 1 (Free Read-Only Engineering & Design):** Unrestricted read-only inspection, architecture/standards discussion, `implementation_plan_{slug}.md` drafting (`RequestFeedback: true`), and `.Development/` ledger maintenance.
2. **Lock 2 (Guardrail Execution Gate):** In `structured` mode (`foundry.config.json`), all edits to tracked Foundry/governance files stay **LOCKED** until explicit `/approve` or clicking **Proceed** on a Plan Artifact.

## Execution Steps
1. **Stage Declaration & Smart Onboarding:**
   - State `[Stage: Meta | Mode: governance]`.
   - Read `foundry.config.json` (if present). If this chat is untitled, infer Foundry's active target `vX.Y` (from `CHANGELOG.md` / `TODO.md`), check `<ctl> list --current-project --all-pages --json` (`BypassSandbox: true`), and offer **once** to adopt & title this chat `🛠️ Meta: Foundry vX.Y` (optionally retiring an older unarchived `🛠️ Meta: Foundry ...` as `✅ Meta: Foundry v<old>` if confirmed) or leave it as `🛠️ Meta: <Scope>`.
2. **Inspect Scope:** Read `.Development/Friction-Log.md` (`## 🚀 Now`) and target governance files read-only.
3. **Propose & Confirm (One Decision Per Turn, ~15–25 Lines):** Practice **One-Decision-Per-Turn** pacing during design/scoping forks; present proposed updates concisely (or write `implementation_plan_{slug}.md` for `>= 3` files). In `structured` mode, **STOP** strictly for `/approve` or **Proceed**.
4. **Apply, Verify & Per-Release `rotate`:**
   - Apply approved edits and run `<python_cmd> scripts/check-sanitized.py --user-mode` + `<python_cmd> -B -m unittest discover -s tests`.
   - If `standards/template/` changed and `foundry.config.json` exists, re-render via `<python_cmd> scripts/init-render.py --apply` (syncing globally + fail-open `RefreshMcpServers` if `standards_scope == "global"`).
   - Check off `[x]` resolved items in `.Development/Friction-Log.md` (`YYYY-MM-DD`).
   - **Per-Release Rotation (`rotate` — Rename-Only):** On Foundry release completion or `rotate`, ask confirmation → sync `.Development/` → spawn unpinned `🛠️ Meta: Foundry vX.(Y+1)` (`--model auto`) → rename outgoing cleanly (`<ctl> update --current --unpin --title "✅ Meta: Foundry vX.Y"` — never `--archive` or ask to archive).
