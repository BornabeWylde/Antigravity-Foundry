---
name: uninstall
description: >-
  Cleanly remove Antigravity-Foundry's global standards plugin without touching
  existing projects, ~/.gemini/GEMINI.md, other plugins, MCP servers, or IDE
  profiles. Use when invoking /uninstall.
---

# 🧹 Workflow: Uninstall Foundry (`/uninstall`)

## Purpose
Revert Antigravity-Foundry's global footprint safely and idempotently so your original Antigravity setup and existing projects remain 100% intact.

## Execution Steps
1. **Stage Declaration:**
   - State `[Stage: Meta | Mode: uninstall]`.
2. **Inspect What Foundry Installed:**
   - Check whether `foundry.config.json` exists at the repository root. If present, read `standards_plugin_name`, `standards_scope`, `plugins_dir`, and `host.python_cmd` (falling back to `python3`, `python`, or `py -3` if absent).
   - Summarize concisely:
     - **Will remove (only if installed):** `<plugins_dir>/<standards_plugin_name>/`
     - **Local gitignored files inside Foundry (left for you to delete with the folder):** `foundry.config.json`, `QUICKSTART.md`, `standards/<standards_plugin_name>/`
     - **Never touched:** Existing projects, `~/.gemini/GEMINI.md`, other plugins, MCP servers, and IDE profiles.
3. **Confirm Before Removing:**
   - If the user has not explicitly confirmed removal in this prompt, ask once for confirmation and **STOP** until confirmed.
4. **Remove Global Plugin (Unsandboxed):**
   - Run the safe single-plugin uninstaller (`BypassSandbox: true`):
     ```bash
     <python_cmd> scripts/sync-global-standards.py --uninstall
     ```
     *(If `foundry.config.json` is missing and the user knows their plugin name, pass `--plugin-name <studio-slug>-standards`.)*
5. **Confirm Zero Residue:**
   - Report the exact command result.
   - Tell the user they can now safely delete the Foundry folder whenever they want, with zero residue left in their existing projects or `~/.gemini/` configuration.
