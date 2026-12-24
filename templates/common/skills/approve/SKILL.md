---
name: approve
description: >-
  Execute the pending direct-chat proposal or approved plan artifact strictly
  within scope. Use when the user invokes /approve.
---

# ⚡ Workflow: Approve Proposal (`/approve`)

## Purpose
Unlock product code edits to execute the exact pending proposal or `implementation_plan_{slug}.md` presented in the immediately preceding turn.

## Execution Rules
1. **Verify Pending Proposal:**
   - If there is NO pending proposal or plan artifact from the immediately prior turn, **HALT** and state: `"No pending proposal found to approve."`
   - If the user added new conditions or scope riders alongside `/approve`, **HALT** and confirm the adjusted scope before editing files.
2. **Execute Strictly Within Scope:**
   - State `[Stage: Build | Mode: build]`.
   - Edit strictly the files named in the approved proposal—zero drive-by refactors or unrequested dependencies.
   - If fixing a framework/API bug, sweep the workspace for sibling occurrences of that exact bug pattern and fix them in the same pass.
   - If a canonical module or public hub was added, renamed, or retired, update `.agents/rules/architecture.md`.
3. **Close-of-Batch Verification & Handoff:**
   - Run sandboxed verification checks: {{VERIFY_COMMANDS}} and confirm modified files pass Pillar F hygiene (machine-readable boundary contracts where helpful, zero AI narration/filler prose, dead code, or unjustified warning suppressions), Pillar B/D lifecycle logging & Zero-Leak `scrub_sensitive_text()` (when new subsystems/logs are added), and `ui-ux` / `art-direction` contact-sheet checks (when UI/SVG/motion changed).
   - List modified file paths with a crisp 2–3 bullet summary.
   - When user-facing or GUI behavior changed, present **strictly one manual test case** (`Prerequisites`, `Trigger`, `PASS`, `FAIL`) and wait for the user's verdict (`Pass` / `Fail` / `Skip`); skip synthetic manual QA steps for pure backend/unit-tested refactors.
