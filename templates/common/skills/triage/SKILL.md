---
name: triage
description: >-
  Inspect {{PROJECT_NAME}} self-diagnostics bundles, crash reports, and logs,
  trace root causes, sweep for sibling occurrences, and propose a minimal fix
  (DIAGNOSIS ONLY). Use when invoking /triage.
---

# 🩺 Workflow: Self-Diagnostics Triage (`/triage`)

## Purpose
Investigate bugs, runtime errors, or user-submitted diagnostics bundles cleanly without prematurely modifying code.

## Execution Steps
1. **Stage Declaration & Airlock:**
   - State `[Stage: Plan | Mode: Triage]`.
   - **DIAGNOSIS ONLY:** Do NOT edit product files during `/triage` until the user explicitly approves the proposed fix (`/approve` or **Proceed**).
2. **Auto-Inspect Diagnostics & Logs First:**
   - Before proposing any fix, automatically inspect `--diagnostics` (read-only) and/or local rotating logs (`session.log`, `daemon.log`, `gui.log`, `*.prev.log`, `last-crash.log`) alongside any user-pasted bundle: {{DIAGNOSTICS_SOURCES}}.
   - When reading host XDG log paths outside the workspace sandbox, run a single targeted read-only `BypassSandbox: true` command (never chained with other steps).
   - Confirm no unredacted tokens, passwords, or PII are echoed back into tracked files.
3. **Root-Cause Trace & Repo-Wide Pattern Sweep:**
   - Trace the exact `file:line` in source code from stack traces or error codes.
   - Label unverified deductions as `Hypothesis`.
   - Grep the workspace for every sibling occurrence of the same API/framework bug pattern so the proposed fix resolves all of them in one pass.
4. **Log Confirmed Bugs (Fast-Capture Exception):**
   - When a product bug is confirmed, append it to `.Development/Bug-Ledger.md` under `## 🚀 Now` using `- [ ] **Title** — Description`.
5. **Propose Minimal Fix & Wait:**
   - Present a concise summary covering: **Root Cause** (`file:line`), **Sibling Matches**, and **Minimal Fix Proposal**.
   - Stop and wait for `/approve` (or an approved plan artifact if ≥ 3 files) before editing code.
