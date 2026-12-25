---
name: wrapup
description: >-
  End or pause a Foundry session: validate sanitization/JSON/Python/tests, sync
  Desk v2 ledgers, and stage, commit, and push tracked files cleanly. Use on
  /wrapup.
---

# 📦 Workflow: Session Wrapup (`/wrapup`)

## Purpose
Orderly closure (`done`) or checkpoint (`pause`) of a Foundry session across Linux, macOS, and Windows.

## Execution Steps
1. **Stage Declaration & Mode:**
   - State `[Stage: Wrapup | Mode: pause]` or `[Stage: Wrapup | Mode: done]`.
2. **Pre-Flight Verification (Sandboxed):**
   - Read `host.python_cmd` from `foundry.config.json` (fallback: `python3` / `python` / `py -3`).
   - Run `<python_cmd> scripts/check-sanitized.py --user-mode`.
   - Run `<python_cmd> -B -m unittest discover -s tests`.
   - If `standards/<standards_plugin_name>/` exists and changed, run `<python_cmd> scripts/sync-global-standards.py --check` (or sync with `BypassSandbox: true`).
3. **Desk Sync & Pause Checkpoint (`.Development/` Desk v2):**
   - Refresh each touched ledger's top Status Table (`Updated`, counts, focus/risk); keep latest 3–5 `✅ Done` items visible (with `YYYY-MM-DD`) and fold older entries into `<details>`; preserve `*(empty)*`.
   - **In `Mode: pause`:** Write `.Development/03-Planning/HANDOFF.md` (10–20 lines max) and add/update the `> [!IMPORTANT]` resume banner in `.Development/TODO.md`.
   - **In `Mode: done`:** Archive finished `03-Planning/` (including `HANDOFF.md` → `05-Archive/HANDOFF-YYYY-MM-DD.md`) and `04-QA-Triage/` captures to `05-Archive/`, removing any stale resume banner.
4. **Git Commit, Push & Optional `✅` Rename:**
   - **Optional Sidebar `✅` Rename (`Mode: done` only — Rename-Only No-Archive Policy):** In a disposable worker chat (`$ANTIGRAVITY_CONVERSATION_ID` set, not an active `🛰️`, `💡`, `🎛️`, or `🛠️ Meta: Foundry vX.Y` Hub — which rotate via `rotate`) when `foundry.config.json` exists, flip title to `✅ ...` via `<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py complete --current` (`BypassSandbox: true`, fail-open — **never** auto-archive, pass `--archive`, or spend tokens asking whether to archive; users archive manually).
   - If this folder is **not** a git repository or has no `origin` remote, skip git commit/push cleanly.
   - Otherwise, confirm `.Development/`, `.vscode/`, `foundry.config.json`, `QUICKSTART.md`, and `.env` are **not** staged *(note: `.agents/` IS tracked in Antigravity-Foundry)*.
   - **In `Mode: done`:** Stage tracked changes, commit cleanly, and push to `origin main` if a remote exists.
   - **In `Mode: pause`:** Commit/push only if checks are green; otherwise leave WIP uncommitted and record dirty state in `HANDOFF.md`.
