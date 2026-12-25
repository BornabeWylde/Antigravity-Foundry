---
name: init
description: >-
  Interactive, idempotent onboarding wizard: detects OS/shell/Python/toolchains,
  writes foundry.config.json, renders standards, and auto-spawns 💡
  Brainstorming. Use on /init.
---

# 🚀 Workflow: Initialize Foundry (`/init`)

## Purpose
Configure **Antigravity-Foundry** for your machine and workflow in one guided, re-runnable flow—without editing tracked scripts. Safe to re-run anytime to change Guardrail Style, switch `global` vs. `projects-only`, or refresh detected toolchains. Load [references/few-shot-examples.md](references/few-shot-examples.md) for canonical 4-line Beat 1 & Beat 4 output shapes.

## 4-Beat Onboarding Flow

### Beat 1 — Auto-Detect Host Environment (Sandboxed)
State `[Stage: Meta | Mode: init]`.
*(Works identically whether downloaded as a ZIP or cloned via git — no GitHub account required.)*
1. Run detection (try `python3`, falling back to `python` or `py -3` on Windows):
   ```bash
   python3 scripts/init-render.py --detect --json
   ```
2. Summarize detected OS, shell, `<python_cmd>` + version, `git`, `gh`, container engine, installed toolchains, and `~/.gemini/config/plugins/` status.
   - If few or no dev tools are installed yet, reassure warmly in 1 line: *"Totally fine if you're starting fresh — Foundry only checks what you have now and helps install what a project needs later."*
   - If `has_existing_agy_setup` is **true**, list what was found (`~/.gemini/GEMINI.md`, `other_existing_plugins`, `global_rules_files`, `global_skills`) so the user knows Foundry will recommend **`projects-only`** to keep it untouched.
   - Note whether `foundry.config.json` already exists (re-run mode).

### Beat 2 — Preferences & Guardrail Choice Cards
1. Call `ask_question` with crisp, plain-English choice cards:
   - **Experience Level / Coaching Style** (single-select):
     - `(Recommended if new to coding) New to Coding / Guided — plain English, explain every step, suggest simple defaults`
     - `Intermediate Builder — concise "why" notes without over-explaining basics`
     - `Senior / Experienced — terse, high-density engineering shorthand`
   - **Visual & UI Style Preference** (single-select):
     - `(Recommended) Clean & Native — native OS look, calm surfaces, crisp icons, zero clutter`
     - `Decide Per Project — no house aesthetic locked; pick a fresh look for each app`
     - `Tactile & Crafted — warm physical materials, directional light, subtle depth`
     - `Bold & Expressive — vibrant accents, confident typography & playful shapes`
   - **Default license** (single-select): `(Recommended) MIT — simple & open`, `GPLv3 — stays open-source`, `Apache-2.0 — open with patent grant`, `Proprietary / Private — keep code to yourself`
   - **Guardrail Style** (single-select):
     - `(Recommended) Structured — asks /approve before editing code so nothing changes by surprise + agent-managed .Development/ notes`
     - `Fast / Vibe Mode — keeps safety hooks & plans for big changes, without asking /approve on small tweaks`
   - **Standards Scope** (single-select — adapt option order to `has_existing_agy_setup`):
     - If `has_existing_agy_setup` is **true**: `(Recommended) Foundry-forged projects only — keeps your existing Antigravity setup and repos 100% untouched`, `Global plugin — apply across all workspaces alongside your current setup`
     - If `has_existing_agy_setup` is **false**: `(Recommended) Global plugin — all workspaces inherit your rules, hooks, MCP dashboard & workflow skills`, `Foundry-forged projects only — zero global footprint`
   - **Which Google Antigravity surfaces do you use?** (multi-select): `App`, `IDE`, `CLI`
   - **Scan your Projects root to pre-seed `registry/ecosystem.md`?** (single-select): `(Recommended if you have existing repos) Yes — read-only scan`, `No — start with a blank registry (best if starting fresh)`
2. Ask in 2–3 short lines for any values not already provided (reassure beginners they can reply **`defaults`**): **Studio / Author name**, **GitHub handle** *(optional)*, **Projects root folder** *(showing the detected OS default)*, and **Side-Pane Hub tab title** *(optional — defaults to `<StudioShort> Hub`)*.

### Beat 3 — Optional Read-Only Projects Scan
If the user opted in to scanning their Projects root:
1. Run (`BypassSandbox: true` only if outside this workspace): `<python_cmd> scripts/init-render.py --scan-projects "<projects_root>" --json`
2. Present a compact table (`Project | Detected Stack | License | Git`) and confirm which projects to register and which (if any) are **private** (never open-sourced). Note that `/mission-control` can align existing repos anytime via `/upgrade-project` or copy-paste prompts.

### Beat 4 — Render, Sync & Progressive Auto-Spawn (`💡 Brainstorming` Only!)
1. Render inside the sandbox via a temporary answers JSON file (then delete the temp file):
   ```bash
   <python_cmd> scripts/init-render.py --apply --answers-json "<temp_answers.json>" --no-install
   ```
   *(Writes `foundry.config.json` with `"hub_title": "<StudioShort> Hub"`, `"sidebar_dashboard_shortcut": false`, and `"auto_open_side_pane": false` On-Demand Only defaults, stamps `<python_cmd>` into hooks & MCP config, renders `standards/<studio-slug>-standards/` + Schema v2 `bundle/`, bootstraps `.Development/` + `01-References/Ideas.md`, and generates `QUICKSTART.md`.)*
2. Apply `standards_scope`:
   - `standards_scope == "global"`: run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`), then run a fail-open MCP refresh (`BypassSandbox: true`) so the updated 5-tab `<hub_title>` MCP UI activates immediately without restarting Antigravity: `POST http://${ANTIGRAVITY_LS_ADDRESS:-localhost:5387}/exa.language_server_pb.LanguageServerService/RefreshMcpServers` with header `x-codeium-csrf-token: ${ANTIGRAVITY_CSRF_TOKEN}` and JSON `{"serverName": "<standards_plugin_name>_mission-control"}` *(fail-open: if headless CLI or LS is unavailable, tell the user to click **MCP Servers → Refresh**)*.
   - `standards_scope == "projects-only"`: skip global install (or run `<python_cmd> scripts/sync-global-standards.py --uninstall` if a global plugin was previously installed).
3. **Progressive Auto-Spawn (`💡 Brainstorming` ONLY — Unpinned, No Empty `🛰️ Mission Control` Yet!):**
   - Check active Foundry chats via `<python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py list --current-project --all-pages --json` (`BypassSandbox: true`; graceful manual fallback if running in headless CLI / LS unavailable).
   - If no active (non-archived) `💡 Brainstorming` chat exists yet, **auto-spawn `💡 Brainstorming` ONLY (unpinned — never pass `--pin`)**:
     ```bash
     <python_cmd> -B standards/<standards_plugin_name>/skills/hub/scripts/conversations_ctl.py create \
       --current-project --title "💡 Brainstorming" --model auto --tag hub \
       --prompt "Welcome to Foundry Ideas & Brainstorming! Load our ecosystem and Idea Vault so we're ready for our first project spark.
/brainstorm"
     ```
   - **Do NOT spawn `🛰️ Mission Control` yet** — `💡 Brainstorming` automatically unlocks unpinned `🛰️ Mission Control` right after your first project scaffolds! *(If the user imported existing projects in Beat 3 and specifically asks for `🛰️ Mission Control` right away, note they can run `/mission-control` anytime.)*
4. **3-Click Sidebar Setup Guide & Welcome Handoff:**
   - Include a crisp **3-Click Sidebar Setup** box in your welcome summary:
     1. **Pin the `Foundry` project folder** in the Antigravity sidebar *(keep individual chats unpinned so they stay grouped inside their own project folder)*.
     2. **Set `Auto Pin: Off`** in sidebar settings.
     3. **Choose Conversations (Flat) view + Alphabetical (`A → Z`) sort** — active Hubs stay on top while completed chats rename cleanly to `✅ ...` for you to archive manually whenever ready.
   - Link [QUICKSTART.md](./QUICKSTART.md) and **`[💡 Brainstorming](conversation://<id>)`** as their 1-click jump into building!
