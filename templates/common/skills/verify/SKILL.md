---
name: verify
description: >-
  Run the full {{PROJECT_NAME}} quality gate (formatting, linting, typechecks,
  tests, and asset validation) inside the sandbox. Use before commits, releases,
  or when invoking /verify.
---

# ✅ Workflow: Verify Workspace (`/verify`)

Runs all local static checks, tests, and asset validators inside the default sandbox (`BypassSandbox: false`).

## Steps
1. State `[Stage: Verify | Mode: check]`.
2. Run each project quality gate cleanly (prefix-matchable single commands) — including **OS-boundary & behavioral contract tests** (non-blocking `O_NONBLOCK` drain loops, arm/disarm grab release, device-capability filtering, protocol framing) beyond isolated pure helpers:
   - {{VERIFY_COMMANDS}}
3. Run applicable asset/config validators for any touched `.ui`, `.desktop`, `.metainfo.xml`, `.gschema.xml`, or JSON files.
4. **Pre-Public Privacy & Portability Check:** Confirm tracked source/tests contain no personal usernames, personal hostnames, local host paths (`/home/<user>`, `/Users/<user>`, `C:\Users\<user>`), or single-distro install hints without cross-platform equivalents.
5. **Pillar F Diff Hygiene Check:** Inspect `git diff` for AI narration/filler prose, missing boundary contracts, uncleaned teardown on signals/timers/listeners, non-test `.unwrap()`/`.expect()`, empty `catch {}` or untyped `any`, unjustified warning suppressions, and dead code. Report `Clean` without inventing churn.
6. **Pillar B & D Logger Wiring, Zero-Leak & Pre-Live Safety Gates:** Inspect modified runtime modules for raw `eprintln!`/`println!`/`console.log` bypassing the rotating logger on lifecycle events (`start`, `grab`, `error`, `shutdown`), confirm `scrub_sensitive_text()` tests cover Pillar D categories (`journalctl --no-hostname`), and before first live host install of daemons/input/shell extensions/DB-auth require a read-only Pass 4 + Pass 5 `/audit` (plus read-only Re-Forge parity diff vs. `_Legacy/<App>` when `Legacy-Lessons.md` exists, and independent-thread deadman watchdog + `env <APP>_AUTORELEASE_SECS=10 <bin> ...` + 1-line keyboard Recovery Command for input/HID/display daemons). For running local web/PWA servers, delegate UI smoke checks to `invoke_subagent(TypeName="browser", Model="flash")` (plus `a11y-debugging` / `debug-optimize-lcp` when installed).
7. **Report:** Summarize pass/fail status concisely. If any check fails, cite exact `file:line` diagnostics and propose the fix (do not auto-apply without `/approve`).
