---
name: wrapup
description: >-
  End or pause a {{PROJECT_NAME}} session: run /verify checks, sync
  .Development/ ledgers and architecture.md, and stage, commit, and push
  tracked files cleanly. Use when invoking /wrapup.
---

# 📦 Workflow: Session Wrapup (`/wrapup`)

## Purpose
Orderly closure (`done`) or checkpoint (`pause`) of the current {{PROJECT_NAME}} session with verification, `.Development/` desk synchronization, architecture map check, and clean Git commit/push.

## Execution Steps
1. **Stage Declaration & Mode:**
   - State `[Stage: Wrapup | Mode: pause]` or `[Stage: Wrapup | Mode: done]`.
   - Confirm whether the active task/epic is **paused** or **done**.
2. **Pre-Flight Verification (Sandboxed):**
   - Read `.agents/rules/agent.md` if needed. Run project verification checks: {{VERIFY_COMMANDS}} (in `Mode: pause`, still run checks to record exact pass/fail state — never hide failures).
   - Verify `.agents/rules/architecture.md` reflects any canonical modules or hubs changed during the session.
   - **Public Storefront & 5-Tab Freshness Check *(public repos only; skip for strictly private repos)*:** Review whether this session changed user-facing features, install steps, screenshots, compatibility, or security/contribution practices. Update `README.md` (preserving the canonical studio spine, `flat-square` badges, and Discord link `<community-url>`), `CHANGELOG.md`, `LICENSE`, and any local `SECURITY.md`, `CONTRIBUTING.md`, or `CODE_OF_CONDUCT.md` override *(studio-wide defaults live in `<github-handle>/.github`)* so all 5 GitHub overview tabs stay current.
3. **Desk Tracker Synchronization & Pause Checkpoint (`.Development/` Desk v2):**
   - Refresh each touched ledger's top Status Table (`Updated`, counts, focus/risk); keep active items crisp (`- [ ] **Title** — Summary`) with indented metadata sub-bullets; keep the latest 3–5 `✅ Done` items visible (with `YYYY-MM-DD`) and fold older entries into a collapsed `<details>` GFM archive table; preserve `*(empty)*` in empty sections.
   - **In `Mode: pause`:** Write/overwrite `.Development/03-Planning/HANDOFF.md` (10–20 lines max: **Active Task & Date**, **Completed Steps / Layers**, **Ruled-Out Dead Ends & Key Decisions**, **Git / Working Tree State**, and **Exact Next Action** at `file:line`), AND add/update the `> [!IMPORTANT]` resume banner at the top of `.Development/TODO.md` linking to `[HANDOFF.md](./03-Planning/HANDOFF.md)`.
   - **In `Mode: done`:** Archive finished planning docs from `03-Planning/` (including any active `HANDOFF.md` → `05-Archive/HANDOFF-YYYY-MM-DD.md`) and triaged captures from `04-QA-Triage/` into `05-Archive/`, and remove any stale `HANDOFF.md` alert banner from `.Development/TODO.md`.
   - Confirm discovered bugs or deferred refactors are captured in `Bug-Ledger.md` or `Technical-Debt.md`.
4. **Git Stage, Commit & Push:**
   - Confirm `.Development/`, `.agents/`, `.vscode/`, `.cargo/config.toml`, `.local-storage/`, build outputs, and `.env` are **not** staged.
   - **In `Mode: done`:** Stage tracked changes, commit cleanly (`feat/fix/chore: <summary>`), and push to `origin main` if a remote exists (elevate ONLY `git push` to `BypassSandbox: true` if network requires it). Rename-Only Sidebar Policy: cleanly rename completed worker chats to `✅ ...`, and **never** auto-archive or spend tokens asking whether to archive (users archive manually).
   - **In `Mode: pause`:** Commit and push **only** if verification checks are green (a clean partial layer). If mid-layer WIP is half-written or failing checks, **do NOT commit or push broken code to `main`** — leave tracked WIP uncommitted (or on a WIP branch if requested) and record the exact dirty state in `.Development/03-Planning/HANDOFF.md`.
   - Report the commit hash (or uncommitted WIP checkpoint state) and the top unchecked priority queued in `.Development/TODO.md`.
