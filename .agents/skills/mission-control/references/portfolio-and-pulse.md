# 📊 Mission Control Reference — Portfolio Audits, Touchpoints, Releases, Lessons Loop & Weekly Pulse

Reference sub-guide for [mission-control](../SKILL.md). Load when running filesystem portfolio audits, host checks, release pre-flights, touchpoint updates, Cross-Project Lessons harvests, `registry/ecosystem.md` updates, or Weekly Studio Pulse setup.

## 1. Portfolio Health Dashboard & Host Drift (`scripts/audit-portfolio.py`)
- **Portfolio & Standards Drift Scan (Read-Only):**
  - Run `<python_cmd> scripts/audit-portfolio.py` (`BypassSandbox: true`; add `--governance` for deep `.agents/`, Desk v2, and public `README.md` storefront checks) across `<projects_root>/*` (`Foundry`, `Clones`, `Exports`, and `_Legacy` automatically ignored).
  - Audits **Pillars A–F**, `agent.md` Schema v2, compiler lints, Desk v2 hygiene, and private-project license airlocks (`PASS` / `WARN` / `FAIL`).
- **Host Environment Drift Check (Sandboxed):**
  - Run `<python_cmd> scripts/audit-portfolio.py --check-host` (`BypassSandbox: false`) against Section 1 of `standards/<standards_plugin_name>/rules/AGENTS.md`.

## 2. Single-Source Release Pre-Flight, PM Dispatch & Touchpoint Recording
- **Release Pre-Flight:** Run `<python_cmd> scripts/audit-portfolio.py --release <Project>` (`BypassSandbox: true`) before tagging `vX.Y.Z` (blocks public release of `private_projects`).
- **Zero-Prompt PM Dispatch:** Run `<python_cmd> scripts/audit-portfolio.py --queue-handoffs` (`BypassSandbox: true`) to queue deterministic `auto-audit-<Project>.md` work orders in `.Development/handoffs/`, then run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`; or `init-render.py --apply --no-install` in `projects-only` mode) so sibling repos pick them up via `/upgrade-project`.
- **Record Touchpoint Event:** Whenever running `--release <Project>`, queuing a handoff, or completing a `"check <Project>"` review, record the updated cursor (`10`-event cap, `private_projects`-redacted) via:
  ```bash
  <python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/touchpoints_ctl.py \
    --foundry-root . record --project "<Project>" --action <review|audit|handoff|release> \
    --version "<vX.Y.Z>" --decision-summary "<1-line summary>" --next-expected "<next milestone>"
  ```
- **Copy-Paste Prompts:** Place any executable `/command` (`/upgrade-project`, `/triage`, `/new-feature`, `/wrapup`) alone on the **very last line**.

## 3. Ecosystem Registry & Global Plugin Sync
- When registering/retiring a single project row in `registry/ecosystem.md` (keeping rendered `AGENTS.md <= 16,000 B` baseline and well under `24,000 B`):
  1. In `structured` mode, present the exact diff and **STOP** for `/approve` (or **Proceed**). *(For any Foundry feature, rule, skill, MCP, or template design/edits, enforce the **3-Room Strict Redirect Contract** and route to **`🛠️ Meta: Foundry vX.Y`** ending with `/meta` on the very last line.)*
  2. Apply the registry row edit and run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`; cleanly skipped in `projects-only` mode).

## 4. Cross-Project Lessons Loop & `Standard-Candidates.md` Harvest *(Read-Only Preview → `🛠️ Meta`)*
1. **Read-Only Scan:** Inspect sibling `<projects_root>/*/.Development/01-References/Standard-Candidates.md` files (flagged live in **`<hub_title>` → `📥 Studio Inbox`**) plus recent `## ✅ Done` entries in `Bug-Ledger.md` and `Friction-Log.md` (`BypassSandbox: true`).
2. **Private-Repo Privacy Airlock:** Skip proprietary business logic, schemas, auth flows, and internal paths from `private_projects`—keep strictly reusable framework/OS/UX lessons.
3. **3-Room Routing via `🛠️ Meta: Foundry vX.Y`:** Route 1–3 line additions into progressive-disclosure `stack-*`, `ui-ux`, or `art-direction` skills (rather than inflating `AGENTS.md`) via **`🛠️ Meta: Foundry vX.Y`** (ending with `/meta` on the very last line).

## 5. Optional `/automation` Weekly Studio Pulse *(Disabled-by-Default Sidecar)*
1. Read Antigravity's built-in `automation` skill and `templates/automations/weekly-studio-pulse.sidecar.json.tmpl` (substituting `<foundry_path>`, `<projects_root>`, `<python_cmd>`, and detected host IANA timezone).
2. After `/approve`, write `~/.gemini/config/sidecars/weekly-studio-pulse/sidecar.json` using snake_case `"builtin": "schedule"`, `"restart_policy": "always"`, and explicit non-wildcard `agent_permissions`.
3. **NEVER auto-enable:** Never write `"enabled": true`, never edit `~/.gemini/config/config.json`, and never call `ManageSidecar`. State on line 1 that **`Weekly Studio Pulse` is created DISABLED and will not run until you enable it**, and emit `<automation-card sidecar-id="weekly-studio-pulse"></automation-card>` on its own line.
