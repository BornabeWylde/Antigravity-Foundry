---
name: approve
description: >-
  Execute the pending Foundry proposal or plan artifact strictly within scope.
  Use when the user invokes /approve.
---

# ⚡ Workflow: Approve Proposal (`/approve`)

## Purpose
Unlock Foundry edits to execute the exact pending proposal or `implementation_plan_{slug}.md` presented in the immediately preceding turn.

## Execution Rules
1. **Verify Pending Proposal:**
   - If there is NO pending proposal or plan artifact from the immediately prior turn, **HALT** and state: `"No pending proposal found to approve."`
   - If the user added new conditions or scope riders alongside `/approve`, confirm the adjusted scope before editing files.
2. **Execute Strictly Within Scope:**
   - State `[Stage: Meta | Mode: approved]`.
   - Edit strictly the files named in the approved proposal (never modify sibling projects under `<projects_root>`).
3. **Close-of-Batch Verification & Sync:**
   - Run sandboxed checks using `<python_cmd>` from `foundry.config.json`:
     - `<python_cmd> scripts/check-sanitized.py --user-mode`
     - `<python_cmd> -B -m unittest discover -s tests`
   - If `standards/<standards_plugin_name>/` changed, run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`).
   - Report modified files, verification status, and next step concisely.
