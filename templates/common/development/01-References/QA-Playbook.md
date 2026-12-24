# 🧪 QA & Verification Playbook

*On-demand reference (`0` always-on tokens). Used by `/verify` and `/triage` to keep headless checks deterministic and Tier 3 manual QA strictly one-case-per-turn.*

## 1. Tier 1 & Tier 2 Headless Gates *(Sandboxed First)*
- **Tier 1 — Format, Lints, Typecheck & Unit Tests:** *(See `.agents/rules/agent.md` `Verify` target + Zero-Leak scrubber unit tests)*
- **Tier 2 — Read-Only Diagnostics & Smoke Proof:** *(Verify `--diagnostics` / `/diag` outputs valid scrubbed report without rotating logs or clearing `last-crash.log`, even on corrupt config)*

## 2. Tier 3 Manual QA Matrix *(Run Strictly 1 Case Per Turn)*

| Case ID | Surface / Scenario | Prerequisites | Trigger | PASS Criteria | FAIL Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `QA-01` | Cold launch & theme switch | Clean build installed locally | Launch app and toggle OS Light/Dark theme | Renders cleanly in both themes with zero console/log panics | Clipped layout, hardcoded light/dark colors, or uncaught error |
| `QA-02` | In-app Diagnostics (`Ctrl+Shift+L`) | App running | Open Logs & Diagnostics → click `Copy Report` | Clipboard contains `SUPPORT REPORT` with zero raw hostnames, paths, emails, or tokens | Unredacted personal identifier or UI freeze |
