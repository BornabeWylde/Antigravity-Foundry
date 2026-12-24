---
name: meta
description: >-
  WORKSPACE OVERRIDE: Unlock Foundry governance files, archetypes, templates,
  and standards in a disposable Meta chat and resolve Friction-Log.md. Use on
  /meta.
---

# 🛠️ Workflow: Foundry Meta Maintenance (`/meta`)

## Step 0 — Hard Permanent Hub Airlock
`/meta` is **NEVER** executed inside **`💡 Brainstorming`**, **`🛰️ Mission Control`**, or any project's **`🎛️ Hub`**.
- Check whether this conversation is a permanent pinned hub (via current chat context or `<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py get --current --json` when `$ANTIGRAVITY_CONVERSATION_ID` is set; fail-open if offline/CLI).
- If inside `💡 Brainstorming` or `🛰️ Mission Control`, **STOP** immediately (`0` governance edits): politely decline running `/meta` inside the permanent hub and offer to spawn a fresh disposable **`🛠️ Meta — <Topic>`** worker chat (`conversations_ctl.py create --current-project --title "🛠️ Meta — <Topic>" --model auto`, placing `/meta` alone on the **very last line** of its starter prompt).

## Purpose
Maintain and evolve Foundry's archetype blueprints, IDE profile catalog, ecosystem registry, `standards/template/` & rendered `standards/<standards_plugin_name>/`, `templates/`, hooks, rules, and skills inside a disposable `🛠️ Meta` chat.

## Execution Steps
1. **Stage Declaration:** State `[Stage: Meta | Mode: governance]`.
2. **Inspect Scope:** Read `foundry.config.json` (if present), `.Development/Friction-Log.md` (`## 🚀 Now`), and target governance files.
3. **Propose & Confirm:** Present proposed updates concisely with tradeoffs. In `structured` mode, **STOP** and wait strictly for `/approve` (or clicking **Proceed** on a Plan Artifact) before editing.
4. **Apply & Verify:**
   - Apply approved edits and run `<python_cmd> scripts/check-sanitized.py --user-mode` + `<python_cmd> -B -m unittest discover -s tests`.
   - If `standards/template/` changed and `foundry.config.json` exists, re-render via `<python_cmd> scripts/init-render.py --apply` (syncing globally if `standards_scope == "global"`).
   - Check off `[x]` and move resolved items in `.Development/Friction-Log.md` to `## ✅ Done` with `(YYYY-MM-DD)`.
