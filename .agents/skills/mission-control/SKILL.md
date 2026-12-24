---
name: mission-control
description: >-
  Foundry 🛰️ Mission Control: live chat radar, wave dispatch, read-only
  portfolio/drift audits, lessons harvest, release pre-flights & sidebar
  hygiene. Use on /mission-control.
---

# 🛰️ Workflow: Foundry Mission Control (`/mission-control`)

## Step 0 — Initialization Guardrail
Check whether `foundry.config.json` exists at the repository root. If **missing**, **STOP** and say: `"Foundry isn't initialized yet (foundry.config.json not found). Run /init first to configure your Foundry."`

## Purpose
Serve as Foundry HQ's single permanent pinned **`🛰️ Mission Control`** command center (**System 4 — Portfolio & Fleet Alignment** + **System 5 — Command & Control**): orchestrating live multi-project chats, running read-only portfolio/host/release audits (`scripts/audit-portfolio.py`), harvesting Cross-Project Lessons (`Standard-Candidates.md`), maintaining `registry/ecosystem.md`, configuring the disabled-by-default `weekly-studio-pulse` sidecar, and keeping the Antigravity sidebar spotless.

## Strict Airlocks
- **Hard `/meta` Airlock (NEVER Edit Governance Here):** `/meta` is **NEVER** executed inside `🛰️ Mission Control`, `💡 Brainstorming`, or any project's `🎛️ Hub`. If `/meta` is invoked here (or when a harvested lesson requires multi-file Foundry engine/skill edits), politely decline in-place edits and offer to spawn a fresh disposable **`🛠️ Meta — <Topic>`** worker chat (`--current-project`, `--model auto`, `/meta` alone on the **very last line** of its starter prompt).
- **Read-Only Sibling & `_Legacy` Filesystems:** NEVER edit files inside `<projects_root>/<Other>` or `<projects_root>/_Legacy/<App>`. Cross-project work is dispatched via `conversations_ctl.py create --project-id <pid>` or queued PM handoffs (`--queue-handoffs`).
- **Private-Repo Privacy Airlock:** Never extract, expose, or publish proprietary code, schemas, or transcript content from projects listed in `private_projects` (or marked `Proprietary` / `Private` in `agent.md`).
- **Guardrail Style & Deletion Airlock:** In `structured` mode (`foundry.config.json`), wait for `/approve` or Plan **Proceed** before updating `registry/ecosystem.md`, running `sync-global-standards.py`, or writing the disabled `weekly-studio-pulse` sidecar. Confirm before batch-archiving; never call `delete <id> --yes` without explicit user confirmation.
- **Sandbox Split:** Keep native **`read_file(..., StartLine=N)`** on `<appDataDir>/brain/<id>/.system_generated/logs/transcript.jsonl` + plan artifacts and `audit-portfolio.py --check-host` **sandboxed** (zero prompts); because the shell sandbox isolates sibling brain folders (`exists=False` inside sandboxed `run_command`), elevate (`BypassSandbox: true`) ONLY for standalone `conversations_ctl.py inspect <other-id>`, `ConversationService` HTTP calls, cross-repo `audit-portfolio.py` scans, or `sync-global-standards.py`.

## Shared Helper Path
Read `host.python_cmd` and `standards_plugin_name` from `foundry.config.json`:
```bash
<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py
```

## Standardized Sidebar Naming & Plan-Agnostic Models

| Role / Lane | Standard Title Pattern | On `/wrapup` (`Mode: done`) | Default Model Flag |
| :--- | :--- | :--- | :--- |
| **Permanent HQ / Project Hubs *(pinned)*** | `🛰️ Mission Control` · `💡 Brainstorming` · `🎛️ Hub` | Protected | *(Current chat)* |
| **Project Forge / Meta *(disposable)*** | `📐 Forge: <Name>` · `🛠️ Meta — <Topic>` | `✅ Forge: <Name>` · `✅ Meta — <Topic>` | `--model auto` *(inherits active plan model)* |
| **Ordered Phase / Layer** | `📐 Phase N` · `🚀 Layer N — <Topic>` | `✅ Phase N` · `✅ Layer N — <Topic>` | `--model auto` *(or `pro` / higher-reasoning tier for heavy arch)* |
| **Feature / Fix** | `🚀 Feature — <Topic>` · `🩺 Fix — <Topic>` | `✅ Feature — <Topic>` · `✅ Fix — <Topic>` | `--model auto` *(or `pro` / higher-reasoning tier for deep bugs)* |
| **Audit / Review / Upgrade** | `🔍 Audit — <YYYY-MM>` · `🧭 Review — <Topic>` · `🔄 Upgrade — vX.Y.Z` | Leading `✅` | `--model auto` *(or `pro` for Passes 3–5)* |

---

## Execution Capabilities

### 1. Entry, MCP Side-Pane & Fleet Live-Chat Radar
- State `[Stage: Manage | Mode: mission-control]`.
- When `<standards_plugin_name>_mission-control` (`studio_dashboard`) is available, call `studio_dashboard` (`{}`) on entry so **Foundry Mission Control** opens/refreshes in the right Side Panel *(to opt in to the Left Sidebar shortcut too, set `"sidebar_dashboard_shortcut": true` in `foundry.config.json` or `STUDIO_DASHBOARD_SIDEBAR=1`)*.
- List active conversations (`BypassSandbox: true`): `<ctl> list --all-pages --json`. Group by `projectId` / role (`RUNNING`/`NEEDS_ALLOW` workers, pinned `🛰️`/`💡`/`🎛️` hubs, and `✅` workers ready for **Advance & Archive**) with `[Title](conversation://<id>)` links. Offer `<ctl> update --current --title "🛰️ Mission Control" --pin` if not pinned yet.

### 2. On-Demand Plan & Transcript Review *(Zero-Prompt `read_file` First)*
- **Default = zero unsolicited glances:** Antigravity's native sidebar, completion notifications, and the 0-token right-pane **Foundry Mission Control** 10s radar handle passive monitoring.
- When the user explicitly asks to check or review a worker, read compact `<appDataDir>/brain/<id>/.system_generated/logs/transcript.jsonl` via **native `read_file(..., StartLine=N)`** (~300–900 tokens, zero prompts) and `<appDataDir>/brain/<id>/<artifact>.md` directly via `read_file`. If a CLI summary is explicitly needed, `<ctl> inspect <conversation-id> --tail 8` requires **`BypassSandbox: true`** (the shell sandbox isolates sibling brain folders with `exists=False`).

### 3. Guided One-Step-at-a-Time Layer Gate & Advance & Archive Rhythm
- **Guided One-Step-at-a-Time Layer Gate:** Before spawning `Phase N+1`, `Layer N+1`, or a dependent fleet wave, check live radar + target `.Development/{TODO,Bug-Ledger}.md` and `03-Planning/HANDOFF.md` (read-only) to confirm `Phase N` / `Layer N` is `✅` with zero `RUN_STATE_RUNNING` workers or blocking `🔴 Critical` / `🟠 High` bugs.
- **Advance & Archive Rhythm:** Once the user confirms a `✅` worker is complete / ready for the next phase:
  1. **Archive** the completed chat (`<ctl> archive <completed-id>`, or `<ctl> complete <completed-id> --archive` if missing `✅`), and
  2. **Spawn** the next phase/wave worker (`<ctl> create --project-id "<pid>" --title "..." --model auto --prompt "..."`), placing the executable `/command` alone on the **very last line** (Trailing Slash-Command Rule) and returning `[Title](conversation://<new-id>)`.

### 4. Strictly Opt-In Auto-Watch Pattern *(Native `schedule` + `read_file`)*
- **Default = OFF (zero polling):** Do **not** auto-schedule timers after spawning workers; rely on native sidebar/completion notifications + the 0-token right-pane 10s radar.
- Only when the user **explicitly asks for hands-off watching**, schedule a quiet native **`schedule`** wakeup (`DurationSeconds: 180`–`300` or `*/5 * * * *`, `IsDaemon: false` — never shell `sleep`, never 30/60s spam), inspect compact `<appDataDir>/brain/<worker-id>/.system_generated/logs/transcript.jsonl` + plan artifacts via **native `read_file(..., StartLine=N)`** (~300–900 tokens, **zero `BypassSandbox` prompts**; `<ctl> inspect <other-id>` needs `BypassSandbox: true`), and cancel via `manage_task` when done.

### 5. Portfolio Audits, Host Truth, Releases, Lessons Loop & Weekly Pulse
Load [references/portfolio-and-pulse.md](references/portfolio-and-pulse.md) whenever executing filesystem portfolio or standards operations:
- **Portfolio Health & Drift Audit:** `<python_cmd> scripts/audit-portfolio.py` (`BypassSandbox: true`).
- **Host Toolchain Drift Check:** `<python_cmd> scripts/audit-portfolio.py --check-host` (sandboxed).
- **Release Pre-Flight & PM Dispatch:** `<python_cmd> scripts/audit-portfolio.py --release <Project>` and `--queue-handoffs` + `<python_cmd> scripts/sync-global-standards.py`.
- **Cross-Project Lessons Loop (`Standard-Candidates.md`):** Read-only harvest (private-repo safe) routed into `stack-*` / studio skills via a disposable `🛠️ Meta` worker.
- **Registry Sync & Optional `weekly-studio-pulse` Sidecar:** Maintain `registry/ecosystem.md` + plugin sync, or install `weekly-studio-pulse` strictly **DISABLED** by default.
