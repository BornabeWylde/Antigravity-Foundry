---
name: meta
description: >-
  Unlock project-local governance files (.agents/, .vscode/, root configs) in a
  disposable Meta chat and resolve .Development/Friction-Log.md. Use on /meta.
---

# 🛠️ Workflow: Meta Maintenance (`/meta`)

## Step 0 — Hard Permanent Hub Airlock
`/meta` is **NEVER** executed inside **`🎛️ Hub`**, **`💡 Brainstorming`**, or **`🛰️ Mission Control`**.
- If running inside a permanent hub, **STOP** immediately (`0` governance edits), politely decline in-place edits, and offer to spawn a fresh disposable **`🛠️ Meta (<Project>): <Scope>`** worker chat (e.g., `🛠️ Meta (<Project>): vX.Y.Z Upgrade`, with `/meta` alone on the **very last line** of its starter prompt).

## Purpose
Review, edit, or optimize project-local workspace governance files (`.agents/`, `.vscode/`, `.cargo/`, `.gitignore`, `.editorconfig`) that Foundry does not manage globally.

*(Note: Machine-global host truth, universal operating rules, the 6 Craftsmanship Pillars (A–F), and your Ecosystem Matrix are managed inside Foundry and synced to `~/.gemini/config/plugins/{{STANDARDS_PLUGIN}}/`—never duplicate them here and never edit `{{FOUNDRY_PATH}}` from this workspace.)*

## Execution Steps
1. **Stage Declaration:** State `[Stage: Meta | Mode: governance]`.
2. **Inspect Friction Log & Scope:**
   - Read `.Development/Friction-Log.md` (`## 🚀 Now`) for logged workflow, toolchain, or agent friction awaiting resolution.
   - Identify the target governance surface (`.agents/rules/`, `.agents/skills/`, `.agents/hooks/`, `.vscode/`, root configs).
3. **Review & Propose:**
   - Present proposed governance adjustments concisely with clear tradeoffs.
   - **STOP** and wait strictly for `/approve` (or clicking **Proceed** on a Plan Artifact) before modifying governance files. Never execute from plain-text replies ("confirm", "yes", "looks good", statements, or questions).
4. **Apply & Verify:**
   - Apply approved edits, validate any modified JSON/TOML/Python/shell files, and confirm all cross-referenced paths exist.
   - Summarize changes and automatically check off `[x]` / move resolved items in `.Development/Friction-Log.md` to `## ✅ Done` with `(YYYY-MM-DD)`.
