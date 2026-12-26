---
name: mission-control
description: >-
  Foundry 🛰️ Mission Control: live chat radar, "check <Project>" delta reviews,
  wave dispatch, read-only portfolio audits, lessons harvest & release gates.
  Use on /mission-control.
---

# 🛰️ Workflow: Foundry Mission Control (`/mission-control`)

## Step 0 — Initialization Guardrail
Check whether `foundry.config.json` exists at the repository root. If **missing**, **STOP** and say: `"Foundry isn't initialized yet (foundry.config.json not found). Run /init first to configure your Foundry."`

## Purpose
Serve as Foundry HQ's **Portfolio VP & Fleet PM command center** (**System 4** + **System 5**): `"check <Project>"` executive delta reviews (`Project-Touchpoints.json`), multi-project chat orchestration, read-only portfolio/host/release audits (`scripts/audit-portfolio.py`), Cross-Project Lessons harvests (`Standard-Candidates.md`), `registry/ecosystem.md`, and sidebar hygiene.

## 3-Room Strict Redirect Contract & Airlocks
- **`🛰️ Mission Control` = Portfolio VP / Fleet PM ONLY (3-Room Redirects):**
  - **Foundry engine/governance design or edits → `🛠️ Meta: Foundry vX.Y`:** `/meta` is **NEVER** executed inside `🛰️ Mission Control`, `💡 Brainstorming`, or any project Hub. Decline in-place Foundry edits here, optionally jot 1 line in `.Development/TODO.md` or `Friction-Log.md`, link active `🛠️ Meta: Foundry vX.Y` (or spawn unpinned via `<ctl> create --current-project --title "🛠️ Meta: Foundry vX.Y" --model auto`), and place `/meta` alone on the **very last line**.
  - **New-app ideas → `💡 Brainstorming`:** Redirect greenfield ideation and `📐 Forge` intake to `💡 Brainstorming` (`/brainstorm` on the **very last line**).
- **Read-Only Siblings & Private-Repo Privacy Airlock:** NEVER edit `<projects_root>/<Other>` or `_Legacy/<App>`. Never extract, expose, or cache proprietary code, schemas, or transcript snippets from `private_projects` in `Project-Touchpoints.json` or briefs.
- **Unpinned Chats & Rename-Only Sidebar Policy:** Never pass `--pin` (pin `Foundry` folder). Rename completed/rotated chats to `✅ ...` — **NEVER** auto-archive, pass `--archive`, or ask to archive (users archive manually). Keep reviews, onboarding, rotations, and waves crisp (**One Decision Per Turn, ~15–25 lines**).
- **Guardrail Style & Sandbox Split:** In `structured` mode (`foundry.config.json`), wait for `/approve` or **Proceed** before editing `registry/ecosystem.md`, running `sync-global-standards.py`, or writing `weekly-studio-pulse`; confirm before `delete <id> --yes`. Keep native **`read_file(..., StartLine=N)`** on `<appDataDir>/brain/<id>/.system_generated/logs/transcript.jsonl` + artifacts and `audit-portfolio.py --check-host` **sandboxed (`0` prompts)**; elevate (`BypassSandbox: true`) ONLY for standalone `<ctl> inspect <other-id>` (`exists=False` in sandbox), `<tp_ctl>`, LS HTTP calls, cross-repo `audit-portfolio.py`, or `sync-global-standards.py`.

## Shared Helper Paths (`<ctl>` / `<tp_ctl>`)
Read `host.python_cmd` and `standards_plugin_name` from `foundry.config.json`:
```bash
<ctl>    = <python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py
<tp_ctl> = <python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/touchpoints_ctl.py
```

## Standardized Sidebar Naming & Rotation (`Unpinned Chats`)

| Role / Room | Active Title | On `rotate` / `/wrapup` (`Mode: done` — Rename-Only) | Default Model Flag |
| :--- | :--- | :--- | :--- |
| **Foundry Fleet VP** | `🛰️ Mission Control` | `✅ MC #01: <Topic>` *(`max_existing + 1`)* | *(Current chat)* |
| **Foundry Idea Lab** | `💡 Brainstorming` | `✅ Brainstorm: <Project>` | *(Current chat)* |
| **Foundry Engine Hub** | `🛠️ Meta: Foundry vX.Y` | `✅ Meta: Foundry vX.Y` → `🛠️ Meta: Foundry vX.(Y+1)` | `--model auto` *(or `pro` heavy arch)* |
| **Per-Project Hub** | `<ProjectEmoji> <Project>: vX.Y.Z` | `✅ <Project>: vX.Y.Z` | `--model auto` |
| **Disposable Workers** | `📐 Forge: <Name>` · `🛠️ Meta (<Project>): <Scope>` | `✅ Forge: <Name>` · `✅ Meta (<Project>): <Scope>` | `--model auto` |

---

## Execution Capabilities

### 1. Entry, On-Demand `<hub_title>` Side Panel, UI Plugin Pills, Onboarding & Bidirectional `rotate`
- State `[Stage: Manage | Mode: mission-control]`.
- **On-Demand Only Side Panel (`auto_open_side_pane` default `false`):** NEVER auto-call `studio_dashboard` on entry, close-out, or any turn unprompted — call `studio_dashboard` (`{}`) ONLY when explicitly asked to open **`<hub_title>`** in the right Side Panel. Surface 1-click `[<View Title>](sidecar://<sidecar-id>/<view-path>)` pills sparingly via **`ui-plugin-navigation`** only for running sidecar UI plugins (`has_web_ui: true` & `SIDECAR_UI_ENTRYPOINT_AUX_PANE`).
- List active conversations (`BypassSandbox: true`): `<ctl> list --all-pages --json`. Group by `projectId`/role (`RUNNING`/`NEEDS_ALLOW`, active Hubs, `✅` chats) with `[Title](conversation://<id>)` links.
- **Bidirectional Rotation (`rotate` & Manual New Chat — Rename-Only, Date-Free):**
  - *Manual new `/mission-control`:* If untitled and an older unarchived `🛰️ Mission Control` exists, propose `<Topic>` once and offer to rename it (`<ctl> propose-archive-title --role mc --topic "<Topic>" --current-project` → `<ctl> update <old-id> --unpin --title "✅ MC #NN: <Topic>"`) and title this chat `🛰️ Mission Control`, or leave as scratch. If none exists, offer `<ctl> update --current --title "🛰️ Mission Control"`.
  - *In-chat `rotate`:* Confirm `<Topic>` → compute `✅ MC #NN: <Topic>` (`max_existing + 1`) via `<ctl> propose-archive-title --role mc --topic "<Topic>" --current-project` → spawn fresh unpinned `🛰️ Mission Control` (`--model auto`) → rename outgoing (`<ctl> update --current --unpin --title "✅ MC #NN: <Topic>"`).

### 2. Executive PM Review Mode (`"check <Project>"` / `"look at <Project>"`) & Delta Touchpoints
Use `.Development/01-References/Project-Touchpoints.json` strictly as a **delta cursor**:
1. **Compute Live Delta Cursor (`BypassSandbox: true`):** `<tp_ctl> --foundry-root . delta --project "<Project>" --chat-id "<active-hub-id>" --json` *(auto-resets on rotated chat/rebased SHA; enforces count-only output for `private_projects`)*.
2. **Delta-Only Read (`0` Prompts for Transcript/Artifacts):** Read new Hub lines via **native `read_file(..., StartLine=start_line)`** on `<appDataDir>/brain/<hub-id>/.system_generated/logs/transcript.jsonl` + latest plan/walkthrough artifacts (`<ctl> inspect <other-id>` needs `BypassSandbox: true` due to `exists=False`), plus live `<projects_root>/<Project>/.Development/{TODO,Bug-Ledger,Friction-Log,Technical-Debt}.md`, `03-Planning/HANDOFF.md`, and `01-References/Standard-Candidates.md`.
3. **Synthesize Brief & Record Cursor:** Deliver **(a) Delta Since Last Touch**, **(b) Pillar A–F & Ecosystem Check** (`Standard-Candidates.md`), and **(c) Recommended Next Move** + fenced 4-block prompt (`Goal`, `Read First`, `Airlocks / Stop-Gate`, `Done When`, `/command` alone on **very last line**). Update `Project-Touchpoints.json` (`10`-event cap, private-repo redacted) via `<tp_ctl> record` (`BypassSandbox: true`; exact flags in `references/portfolio-and-pulse.md`).

### 3. Guided Layer Gate, Advance & Rename Rhythm & Opt-In Auto-Watch
- **Guided One-Step-at-a-Time Layer Gate:** Before dispatching `Layer N+1` or a fleet wave, confirm `Layer N` is `✅` with zero `RUN_STATE_RUNNING` chats, active `HANDOFF.md`, or `🔴 Critical`/`🟠 High` bugs.
- **Advance & Rename Rhythm (Rename-Only):** Once a worker or rotated Hub is confirmed complete, rename it via `<ctl> complete <completed-id>` (`✅ ...`), then dispatch the next unpinned chat (`--model auto`) or copy-paste brief with `/command` on the **very last line**.
- **Opt-In Auto-Watch (`Default = OFF`):** Never auto-poll. Only when explicitly requested, schedule `schedule` (`DurationSeconds: 180`–`300` or `*/5 * * * *`, `IsDaemon: false`), read deltas via **native `read_file(..., StartLine=N)`**, and cancel via `manage_task`.

### 4. Portfolio Audits, Host Truth, Releases, Lessons Loop & Weekly Pulse
Load [references/portfolio-and-pulse.md](references/portfolio-and-pulse.md) for `audit-portfolio.py` (`--check-host`, `--release <Project>`, `--queue-handoffs`), `Standard-Candidates.md` harvest routing to `🛠️ Meta: Foundry vX.Y`, `registry/ecosystem.md` updates, and disabled-by-default `weekly-studio-pulse` setup (`touchpoints_ctl.py` `record` flags included).
