---
name: upgrade
description: >-
  Check for and apply official Antigravity-Foundry GitHub Releases using
  manifest-protected SHA-256 checks without clobbering config, registry, or
  notes. Use on /upgrade.
---

# 🔄 Workflow: Manifest-Protected Self-Upgrade (`/upgrade`)

## Purpose
Pull and apply newer **Antigravity-Foundry** releases (`BornabeWylde/Antigravity-Foundry`) across **ZIP, `git clone`, and Template** installs without clobbering `foundry.config.json`, `registry/ecosystem.md`, `.Development/` notes, or locally customized files.

## 4-Beat Upgrade Flow

### Beat 1 — Check Upstream Release (Read-Only)
1. State `[Stage: Meta | Mode: upgrade]`.
2. Read `host.python_cmd` from `foundry.config.json` (fallback: `python3` / `python` / `py -3`).
3. Run read-only check (`BypassSandbox: true` for GitHub API; or `--zip "<path>"` offline):
   ```bash
   <python_cmd> scripts/upgrade-foundry.py --check --json
   ```
4. Present **`Installed → Latest`** version, release notes, and confirm sacred protected files (`foundry.config.json`, `registry/ecosystem.md`, `.Development/`, `.vscode/`, `.git/`, `.env`, `QUICKSTART.md`, `standards/<studio>-standards/`).
5. **STOP** and wait for `/approve` before applying changes (in `structured` mode).

### Beat 2 — Apply Manifest-Protected Upgrade (After Approval)
1. Run `<python_cmd> scripts/upgrade-foundry.py --apply --json` (`BypassSandbox: true` for download; or `--zip "<path>"` offline) — backing up to `.Development/05-Archive/`, updating unmodified engine files, retiring unmodified obsolete pre-`v1.0` skill folders, staging any customized conflicts to `.Development/03-Planning/upgrade-v<new>/`, and re-running `init-render.py --apply --no-install`.
2. If `"standards_scope": "global"`, run `<python_cmd> scripts/sync-global-standards.py` (`BypassSandbox: true`), then run a fail-open MCP refresh (`BypassSandbox: true`) so the updated 5-tab `<hub_title>` MCP UI activates immediately without restarting Antigravity: `POST http://${ANTIGRAVITY_LS_ADDRESS:-localhost:5387}/exa.language_server_pb.LanguageServerService/RefreshMcpServers` with header `x-codeium-csrf-token: ${ANTIGRAVITY_CSRF_TOKEN}` and JSON `{"serverName": "<standards_plugin_name>_mission-control"}` *(fail-open: if headless CLI or LS is unavailable, tell the user to click **MCP Servers → Refresh**)*.

### Beat 3 — Guided Merge of Any Customized Engine Files
If `conflicts` is non-empty, list each staged file under `.Development/03-Planning/upgrade-v<new>/`, summarize upstream vs. local changes, merge only after `/approve`, and remove the staging folder once resolved.

### Beat 4 — Verify & Sidebar Hygiene Reminder
Run sandboxed `<python_cmd> scripts/check-sanitized.py --user-mode` and `<python_cmd> -B -m unittest discover -s tests`, remind the user of the **3-Click Sidebar Setup** (**1.** Pin the `Foundry` project folder while keeping individual chats unpinned, **2.** Set **`Auto Pin: Off`**, **3.** Switch to **Conversations / Flat view + Alphabetical `A → Z` sort**), and note they can run `/upgrade-project` inside sibling repos anytime.
