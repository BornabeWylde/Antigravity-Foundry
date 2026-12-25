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
2. Run each project quality gate cleanly (prefix-matchable single commands):
   - {{VERIFY_COMMANDS}}
3. Run applicable asset/config validators for any touched `.ui`, `.desktop`, `.metainfo.xml`, `.gschema.xml`, or JSON files.
4. **Pre-Public Privacy & Portability Check:** Confirm tracked source/tests contain no personal usernames, personal hostnames, local host paths (`/home/<user>`, `/Users/<user>`, `C:\Users\<user>`), or single-distro install hints without cross-platform equivalents.
5. **Pillar F Diff Hygiene Check:** Inspect `git diff` (or modified files) for AI narration comments, filler doc prose (`@param id The id`), missing machine-readable boundary contracts (EmmyLua/JSDoc/PEP 484/rustdoc/strict TS), uncleaned teardown on new signals/timers/listeners, non-test `.unwrap()`/`.expect()`, empty `catch {}` or untyped `any`, unjustified `#[allow(...)]`/`@ts-ignore`/`eslint-disable`/`//nolint`, and commented-out dead code. If clean, report `Clean` without inventing churn.
6. **Pillar B & D Zero-Leak Logging & Web Smoke Check:** Confirm every newly added or modified subsystem emits lifecycle `INFO`/`WARN`/`ERROR` entries on start, error, and shutdown/exit without silent failures, never gathers/logs sensitive data (`journalctl --no-hostname`, no raw user content/emails/clipboard/keystrokes/window titles/hardware/EDID/USB/machine serials), and that `scrub_sensitive_text()` tests cover hostnames (case-insensitive word-boundary, skipping `localhost`/`linux`/`< 3` chars), usernames/home paths, IPv4/IPv6/MACs, emails, serials, and secrets/tokens/cookies/keys/DB URLs. For running local web/PWA servers, delegate UI smoke checks to `invoke_subagent(TypeName="browser", Model="flash")` (plus `a11y-debugging` / `debug-optimize-lcp` when installed).
7. **Report:** Summarize pass/fail status concisely. If any check fails, cite exact `file:line` diagnostics and propose the fix (do not auto-apply without `/approve`).
