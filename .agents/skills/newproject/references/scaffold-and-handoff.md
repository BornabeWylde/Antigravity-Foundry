# 🏗️ Forge Reference — Cross-OS Scaffold (`global` vs. `projects-only`), Verification Gate & Startup Hand-Off

Reference sub-guide for [newproject](../SKILL.md) (Beat 4). Load after `/approve` (or **Proceed**) when scaffolding `<projects_root>/<Name>`.

## 1. Adaptive Day-1 Scaffold (`global` vs. `projects-only`)
Follow `.agents/rules/archetype-standards.md`, `templates/README.md`, and `archetypes/<slug>.md` — substituting **every** `{{...}}` placeholder cleanly:
- **In `standards_scope == "global"` (Ultra-Thin 3-File `.agents/` Shell):**
  - Write `.agents/rules/agent.md` (**Schema v2** from `templates/common/rules/agent.md.tmpl`, including `- **Emoji:** <ProjectEmoji>`, `trigger: always_on`), `.agents/rules/architecture.md`, and `.agents/.foundry-sync.json` **v2** (`sync_schema: 2`, `agent_schema: 2`, `standards_plugin`, `standards_version`, `standards_scope: "global"`, `desk_schema: 2`, `stack_standards: [...]`, `applied_handoffs: []`, `synced_at`). Omit local copies of global hooks and promoted skills.
- **In `standards_scope == "projects-only"` (Zero-Global-Footprint Self-Contained `.agents/`):**
  - Write `.agents/rules/agent.md` (**Schema v2**), `.agents/rules/architecture.md`, and copy `standards/<standards_plugin_name>/rules/AGENTS.md` → `.agents/rules/studio-standards.md`.
  - Copy `templates/common/hooks/{dangerous-git.py,scan-secrets-edit.py,hooks.json.tmpl}` → `.agents/hooks/` + `.agents/hooks.json` (stamped with `host.python_cmd`), all 7 `templates/common/skills/*/` skills, and the entire rendered `standards/<standards_plugin_name>/skills/*/` tree (`kickoff`, `hub` + `conversations_ctl.py`, `audit`, `review`, `ui-ux`, `art-direction` + `render-contact-sheet.py`, `upgrade-project` + `bundle/`, and relevant `stack-*` skills) → `.agents/skills/`.
  - Stamp `.agents/.foundry-sync.json` **v2** with `"standards_scope": "projects-only"`.
- **IDE, Compiler Baselines, Desk v2 & Storefront (Both Modes):**
  - Copy `.vscode/{settings,extensions}.json` from `templates/baselines/vscode/<profile>/` (gitignored) and seed tracked compiler/linter baselines (`templates/baselines/rust/` or `ts/tsconfig.base.json` or stack equivalent).
  - Copy `templates/common/development/{TODO,Bug-Ledger,Friction-Log,Technical-Debt}.md` → `.Development/` + 5 subfolders (`01-References`–`05-Archive` with `.gitkeep`; optional `01-References/{Decisions,Visual-Brand,QA-Playbook}.md` on opt-in; `Legacy-Lessons.md` in Re-Forge Mode; `Standard-Candidates.md` if logged).
  - Copy `templates/common/README.md.tmpl` → `README.md` (omit `LICENSE` & public badges for private repos), `.editorconfig`, `.gitignore`, and minimal source skeleton.

## 2. Mandatory Cross-OS Post-Scaffold Verification Gate
1. Confirm zero unreplaced `{{` placeholders remain in `.agents/` or `.Development/`.
2. `git -C "<projects_root>/<Name>" init -b main`.
3. Validate JSON configs (`<python_cmd> -c "import json,sys; [json.load(open(p,encoding='utf-8')) for p in sys.argv[1:]]" .agents/.foundry-sync.json .vscode/settings.json .vscode/extensions.json` + `.agents/hooks.json` if present).
4. *(If `.agents/hooks/` exists)* `<python_cmd> -B -m py_compile .agents/hooks/dangerous-git.py .agents/hooks/scan-secrets-edit.py`.
5. Run `<python_cmd> standards/<standards_plugin_name>/skills/upgrade-project/scripts/inspect-project.py --project-dir "<projects_root>/<Name>" --bundle standards/<standards_plugin_name>/skills/upgrade-project/bundle` (`BypassSandbox: true`) — confirm **`UP TO DATE` (`0` drift)**.
6. `git -C "<projects_root>/<Name>" status --short` — confirm only tracked baseline files appear.

## 3. Hand-Off, IDE Concierge & Unified `/hub` Startup Kick-Off Prompt
- Deliver clickable `file://` summary, matching IDE Profile from `profiles/ide-profiles.md`, and **First 3 Actions**: (1) Open `<projects_root>/<Name>` and paste the single **Startup Kick-Off Prompt** below (ending with **`/hub`**) to auto-adopt its unpinned **`<ProjectEmoji> <Name>: v0.1.0`** Hub + `hub_layer_builder` directly into Layer 1 planning, (2) Review the Layer 1 plan inside `<ProjectEmoji> <Name>: v0.1.0` & click **Proceed** / `/approve`, (3) Run `/wrapup` after each verified vertical layer.
- **Startup Kick-Off Prompt:** Include Day-1 `<ProjectEmoji> <Name>: v0.1.0` Hub auto-rename + `hub_layer_builder` activation, state-aware high-reasoning model step-up check, `Legacy-Lessons.md` first-read (in Re-Forge Mode), strict **Bottom-Up Vertical Slice** (`Layer 1: Pure Core + Tests` → `Layer 2: Adapter` → `Layer 3: Thin UI` → `Layer 4: Scrubbed Diagnostics & Polish`), **Single-Chat Layer Close-Out** (close each verified layer with a crisp 1-line check-in *"Layer N is ✅ — reply 'Start Layer N+1' when ready"*; zero self-copy-paste prompts or stale standalone-chat rename notices), and place **`/hub` alone on the very last line** (Trailing Slash-Command Rule). Remind user to register `<Name>` in `registry/ecosystem.md` via `🛰️ Mission Control` (`/mission-control`), and rename this Forge chat cleanly to `✅ Forge: <Name>` (**Rename-Only** — never auto-archive or ask to archive).
