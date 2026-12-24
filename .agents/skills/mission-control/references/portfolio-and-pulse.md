# 📊 Mission Control Reference — Portfolio Audits, Releases, Lessons Loop & Weekly Pulse

Reference sub-guide for [mission-control](../SKILL.md). Load when running filesystem portfolio audits, host checks, release pre-flights, Cross-Project Lessons harvests, `registry/ecosystem.md` updates, or Weekly Studio Pulse setup.

## 1. Portfolio Health Dashboard & Host Drift (`scripts/audit-portfolio.py`)
- **Portfolio & Standards Drift Scan (Read-Only):**
  - Run `<python_cmd> scripts/audit-portfolio.py` (`BypassSandbox: true`; add `--governance` for deep `.agents/`, Desk v2, and public `README.md` storefront checks) across `<projects_root>/*` (`Foundry`, `Clones`, `Exports`, and `_Legacy` automatically ignored).
  - Audits **Pillars A–F**, `agent.md` Schema v2, compiler lints, Desk v2 hygiene, and private-project license airlocks (`PASS` / `WARN` / `FAIL`).
- **Host Environment Drift Check (Sandboxed):**
  - Run `<python_cmd> scripts/audit-portfolio.py --check-host` (`BypassSandbox: false`) against Section 1 of `standards/<standards_plugin_name>/rules/AGENTS.md`.

## 2. Single-Source Release Pre-Flight & Zero-Prompt PM Dispatch
- **Release Pre-Flight:** Run `<python_cmd> scripts/audit-portfolio.py --release <Project>` (`BypassSandbox: true`) before tagging `vX.Y.Z` (blocks public release of `private_projects`).
- **Zero-Prompt PM Dispatch:** Run `<python_cmd> scripts/audit-portfolio.py --queue-handoffs` (`BypassSandbox: true`) to queue deterministic `auto-audit-<Project>.md` work orders in `.Development/handoffs/`, then run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`; or `init-render.py --apply --no-install` in `projects-only` mode) so sibling repos pick them up via `/upgrade-project`.
- **Copy-Paste Prompts:** Place any executable `/command` (`/upgrade-project`, `/triage`, `/wrapup`) alone on the **very last line**.

## 3. Ecosystem Registry & Global Plugin Sync
- When registering/retiring a project in `registry/ecosystem.md` (keeping rendered `AGENTS.md <= 16,000 B` baseline and well under `24,000 B`):
  1. In `structured` mode, present the exact diff and **STOP** for `/approve` (or **Proceed**). *(For multi-file Foundry engine/skill/template governance edits, respect the **Hard `/meta` Airlock** and spawn a disposable `🛠️ Meta` worker chat instead.)*
  2. Apply the registry edit and run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`; cleanly skipped in `projects-only` mode).

## 4. Cross-Project Lessons Loop & `Standard-Candidates.md` Harvest *(Read-Only)*
1. **Read-Only Scan:** Inspect sibling `<projects_root>/*/.Development/01-References/Standard-Candidates.md` files plus recent `## ✅ Done` entries in `Bug-Ledger.md` and `Friction-Log.md` (`BypassSandbox: true`).
2. **Private-Repo Privacy Airlock:** Skip proprietary business logic, schemas, auth flows, and internal paths from `private_projects`—keep strictly reusable framework/OS/UX lessons.
3. **Zero-Bloat Routing via `🛠️ Meta`:** Route 1–3 line additions into progressive-disclosure `stack-*`, `ui-ux`, or `art-direction` skills (rather than inflating `AGENTS.md`) via a disposable **`🛠️ Meta — Standards Harvest`** worker chat (ending with `/meta` on the very last line).

## 5. Optional `/automation` Weekly Studio Pulse *(Disabled-by-Default Sidecar)*
1. Read Antigravity's built-in `automation` skill and `templates/automations/weekly-studio-pulse.sidecar.json.tmpl` (substituting `<foundry_path>`, `<projects_root>`, `<python_cmd>`, and detected host IANA timezone).
2. After `/approve`, write `~/.gemini/config/sidecars/weekly-studio-pulse/sidecar.json` using snake_case `"builtin": "schedule"`, `"restart_policy": "always"`, and explicit non-wildcard `agent_permissions`.
3. **NEVER auto-enable:** Never write `"enabled": true`, never edit `~/.gemini/config/config.json`, and never call `ManageSidecar`. State on line 1 that **`Weekly Studio Pulse` is created DISABLED and will not run until you enable it**, and emit `<automation-card sidecar-id="weekly-studio-pulse"></automation-card>` on its own line.
