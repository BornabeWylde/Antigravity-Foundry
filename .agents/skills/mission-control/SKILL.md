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
Serve as Foundry HQ's **Portfolio VP & Fleet PM command center** (**System 4 — Portfolio & Fleet Alignment** + **System 5 — Command & Control**): running `"check <Project>"` executive delta reviews (`Project-Touchpoints.json`), orchestrating multi-project chats, running read-only portfolio/host/release audits (`scripts/audit-portfolio.py`), harvesting Cross-Project Lessons (`Standard-Candidates.md`), maintaining `registry/ecosystem.md`, and keeping the Antigravity sidebar spotless.

## 3-Room Strict Redirect Contract & Airlocks
- **`🛰️ Mission Control` = Portfolio VP / Fleet PM ONLY (3-Room Redirects):**
  - **Foundry feature/engine/governance design or edits → `🛠️ Meta: Foundry vX.Y`:** `/meta` is **NEVER** executed inside `🛰️ Mission Control`, `💡 Brainstorming`, or any project Hub. Decline in-place Foundry engine/skill/MCP/template design or edits here, optionally jot a 1-line note in Foundry `.Development/TODO.md` or `Friction-Log.md`, link active `🛠️ Meta: Foundry vX.Y` (or offer to spawn unpinned via `<ctl> create --current-project --title "🛠️ Meta: Foundry vX.Y" --model auto`), and end any handoff prompt with `/meta` alone on the **very last line**.
  - **New-app ideas → `💡 Brainstorming`:** Redirect greenfield app/game ideation and `📐 Forge` intake to `💡 Brainstorming` (`/brainstorm` on the **very last line**).
- **Read-Only Siblings & Private-Repo Privacy Airlock:** NEVER edit files inside `<projects_root>/<Other>` or `<projects_root>/_Legacy/<App>`. Never extract, expose, or cache proprietary code, schemas, or transcript snippets from `private_projects` (`Proprietary` / `Private`) in `Project-Touchpoints.json` or briefs.
- **Unpinned Chats & Re-Archive Guard:** Never pass `--pin` (pin the `Foundry` folder instead). **NEVER** auto-re-archive a reopened/unarchived or `✅` chat — ask explicitly first.
- **Guardrail Style & Sandbox Split:** In `structured` mode (`foundry.config.json`), wait for `/approve` or Plan **Proceed** before updating `registry/ecosystem.md`, running `sync-global-standards.py`, or writing `weekly-studio-pulse`; confirm before `delete <id> --yes`. Keep native **`read_file(..., StartLine=N)`** on `<appDataDir>/brain/<id>/.system_generated/logs/transcript.jsonl` + artifacts and `audit-portfolio.py --check-host` **sandboxed (`0` prompts)**; elevate (`BypassSandbox: true`) ONLY for standalone `<ctl> inspect <other-id>` (`exists=False` in sandbox), `<tp_ctl>`, `ConversationService` HTTP calls, cross-repo `audit-portfolio.py` scans, or `sync-global-standards.py`.

## Shared Helper Paths
Read `host.python_cmd` and `standards_plugin_name` from `foundry.config.json`:
```bash
<ctl>    = <python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py
<tp_ctl> = <python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/touchpoints_ctl.py
```

## Standardized Sidebar Naming & Rotation (`Unpinned Chats`)

| Role / Room | Active Title | On Archive / `rotate` / `/wrapup` (`Mode: done`) | Default Model Flag |
| :--- | :--- | :--- | :--- |
| **Foundry Fleet VP** | `🛰️ Mission Control` | `✅ MC YYYY-MM-DD: <Topic>` *(`#2`/`#3` same-day)* | *(Current chat)* |
| **Foundry Idea Lab** | `💡 Brainstorming` | `✅ Ideas YYYY-MM-DD: <Topic>` *(`#2`/`#3` same-day)* | *(Current chat)* |
| **Foundry Engine Hub** | `🛠️ Meta: Foundry vX.Y` | `✅ Meta: Foundry vX.Y` → `🛠️ Meta: Foundry vX.(Y+1)` | `--model auto` *(or `pro` for heavy arch)* |
| **Per-Project Hub** | `<ProjectEmoji> <Project>: vX.Y.Z` | `✅ <Project>: vX.Y.Z` | `--model auto` |
| **Disposable Workers** | `📐 Forge: <Name>` · `🛠️ Meta: <Scope>` | `✅ Forge: <Name>` · `✅ Meta: <Scope>` | `--model auto` |

---

## Execution Capabilities

### 1. Entry, `<hub_title>` Side-Pane, UI Plugin Pills, Manual-Chat Onboarding & Bidirectional `rotate`
- State `[Stage: Manage | Mode: mission-control]`.
- When `<standards_plugin_name>_mission-control` (`studio_dashboard`) is available, check `foundry.config.json` (`auto_open_side_pane`, default `true`): call `studio_dashboard` (`{}`) automatically on entry only when `auto_open_side_pane` is not `false` so **`<hub_title>`** opens/refreshes in the right Side Panel; when `"auto_open_side_pane": false`, skip automatic `studio_dashboard` calls on entry and post-task refreshes (only call `studio_dashboard` when explicitly requested). When an enabled, running sidecar-backed UI plugin (`sidecar.json` with `has_web_ui: true` & `SIDECAR_UI_ENTRYPOINT_AUX_PANE`) is relevant to the current task, follow **`ui-plugin-navigation`** to surface a 1-click `[<View Title>](sidecar://<sidecar-id>/<view-path>)` toggle pill sparingly (never emit `sidecar://` links for non-sidecar MCP servers or disabled plugins).
- List active conversations (`BypassSandbox: true`): `<ctl> list --all-pages --json`. Group by `projectId` / role (`RUNNING`/`NEEDS_ALLOW` first, active Hubs `<Emoji> <Project>: vX.Y.Z` / `🛰️` / `💡` / `🛠️ Meta: Foundry vX.Y`, and `✅` chats ready for **Advance & Archive**) with `[Title](conversation://<id>)` links.
- **Bidirectional Rotation (`rotate` & Manual New Chat):**
  - *Manual new `/mission-control` chat:* If this chat is untitled and an older unarchived `🛰️ Mission Control` exists, propose a `<Topic>` summary once and ask whether to retire/archive the outgoing chat (`<ctl> propose-archive-title --role mc --topic "<Topic>" --current-project` → `<ctl> update <old-id> --unpin --title "✅ MC YYYY-MM-DD: <Topic>" --archive`) and title this chat `🛰️ Mission Control` (unpinned), or leave this chat as scratch. If no active `🛰️ Mission Control` exists, offer `<ctl> update --current --title "🛰️ Mission Control"` (never `--pin`).
  - *In-chat `rotate`:* Propose `<Topic>` for confirmation → compute collision-free `✅ MC YYYY-MM-DD: <Topic>` (`#2`/`#3`) via `<ctl> propose-archive-title --role mc --topic "<Topic>" --current-project` → spawn fresh unpinned `🛰️ Mission Control` (`--model auto`) → rename & archive outgoing (`<ctl> update --current --unpin --title "✅ MC YYYY-MM-DD: <Topic>" --archive`).

### 2. Executive PM Review Mode (`"check <Project>"` / `"look at <Project>"`) & Delta Touchpoints
Never rely on stale cached state — use `.Development/01-References/Project-Touchpoints.json` strictly as a **delta cursor**:
1. **Compute Live Delta Cursor (`BypassSandbox: true`):**
   ```bash
   <tp_ctl> --foundry-root . delta --project "<Project>" --chat-id "<active-hub-id>" --json
   ```
   *(Auto-resets `start_line = 1` if the Hub chat rotated/deleted and resets git range cleanly if `last_git_sha` was rebased/missing; enforces count-only output for `private_projects`.)*
2. **Delta-Only Read (`0` Prompts for Transcript/Artifacts):**
   - Read **only new lines** on `<Project>`'s active Hub transcript via **native `read_file(..., StartLine=start_line)`** on `<appDataDir>/brain/<hub-id>/.system_generated/logs/transcript.jsonl` + latest plan/walkthrough artifacts (`<ctl> inspect <other-id>` needs `BypassSandbox: true` since the shell sandbox reports `exists=False` on sibling brain folders).
   - Read live `<projects_root>/<Project>/.Development/{TODO,Bug-Ledger,Friction-Log,Technical-Debt}.md`, `03-Planning/HANDOFF.md`, and `01-References/Standard-Candidates.md` (if present).
3. **Synthesize Executive Advisor Brief & Record Cursor:**
   - Deliver: **(a) Delta Since Last Touch** (`+N` commits, layers shipped, active `HANDOFF.md`/bugs), **(b) Pillar A–F & Ecosystem Check** (shared touchpoints, `Standard-Candidates.md` items ready for `🛠️ Meta`), and **(c) Recommended Next Move** + fenced 4-block copy-paste prompt (following `standards/<standards_plugin_name>/skills/hub/references/worker-brief-and-examples.md`: `Goal`, `Read First`, `Airlocks / Stop-Gate`, `Done When`) for `<Emoji> <Project>: vX.Y.Z` with the executable `/command` alone on the **very last line**.
   - Atomically update `Project-Touchpoints.json` (`10`-event cap, private-repo redacted) via `<tp_ctl> --foundry-root . record --project "<Project>" --action review --chat-id "<hub-id>" --chat-title "<title>" --version "<vX.Y.Z>" --decision-summary "<1-line>" --next-expected "<next>"` (`BypassSandbox: true`).

### 3. Guided One-Step Layer Gate, Advance & Archive Rhythm & Opt-In Auto-Watch
- **Guided One-Step-at-a-Time Layer Gate:** Before dispatching `Phase N+1` / `Layer N+1` or a fleet wave, confirm `Layer N` is `✅` with zero `RUN_STATE_RUNNING` chats, active `HANDOFF.md`, or `🔴 Critical` / `🟠 High` bugs.
- **Advance & Archive Rhythm:** Once the user confirms a `✅` worker or rotated Hub is complete: (1) archive it (`<ctl> archive <completed-id>`, or `<ctl> complete <completed-id> --archive` — never auto-re-archiving reopened chats), and (2) dispatch the next unpinned chat (`--model auto`) or copy-paste brief with the target `/command` on the **very last line**.
- **Strictly Opt-In Auto-Watch (`Default = OFF`):** Never auto-poll (`DurationSeconds` never 30/60s). Only when explicitly requested, schedule native **`schedule`** (`DurationSeconds: 180`–`300` or `*/5 * * * *`, `IsDaemon: false`), read delta lines via **native `read_file(..., StartLine=N)`**, and cancel via `manage_task` when done.

### 4. Portfolio Audits, Host Truth, Releases, Lessons Loop & Weekly Pulse
Load [references/portfolio-and-pulse.md](references/portfolio-and-pulse.md) for `audit-portfolio.py` (`--check-host`, `--release <Project>`, `--queue-handoffs`), `Standard-Candidates.md` harvest routing to `🛠️ Meta: Foundry vX.Y`, `registry/ecosystem.md` updates, and disabled-by-default `weekly-studio-pulse` setup (recording `audit`/`handoff`/`release` touchpoints via `<tp_ctl> record`).
