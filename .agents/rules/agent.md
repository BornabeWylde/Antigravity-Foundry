---
trigger: always_on
---

# 🔨 Foundry — Studio OS Hub & Factory Charter

> **Local Config:** Run `/init` once to write paths, shell, Python command, Guardrail Style, and plugin settings to `foundry.config.json` (gitignored); if missing, `/brainstorm`, `/newproject`, and `/mission-control` prompt for `/init`.  
> **Inherited Standards:** In `global` mode, host truth, stance/airlocks, **Pillars A–F**, and Ecosystem Matrix load from `~/.gemini/config/plugins/<standards_plugin_name>/rules/AGENTS.md` (in `projects-only` mode, rendered standards copy into each forged project's `.agents/`).

## 🎯 Purpose & 6 Orthogonal Studio OS Systems
Sole home for **ideation, project forging, studio standards, and fleet orchestration** (keeping governance out of coding repos):

1. **💡 Ideation (`/brainstorm` + `01-References/Ideas.md`):** Duplicate checks, Smart-Defaults, Unknown-Stack research (`search_web` + `context7`), Idea Vault, progressive `📐 Forge` spawn. **Never scaffolds.**
2. **📐 Forge (`/newproject`):** Disposable 4-beat wizard (`1 chat → ✅ + archive`), Clean-Room Re-Forge (`_Legacy/<App>` → `Legacy-Lessons.md`), **17 archetypes**, Unknown-Stack synthesis, Toolchain Concierge.
3. **🏛️ Standards SSoT (`standards/<studio>-standards/` + `/meta`):** 3-Layer plugin (`1.0.0`, 4 hooks, studio/workflow/stack skills), 3-Viewpoint Lifecycle, `run_workflow` `/audit` & `/review`, `Standard-Candidates.md`.
4. **📊 Portfolio Alignment (`/mission-control` + `audit-portfolio.py`):** Read-only Pillar A–F/drift scans, `--check-host`, `--release`, `--queue-handoffs`, private-safe Lessons Loop, `ecosystem.md`, Weekly Pulse.
5. **🛰️ Command & Control (`/mission-control` + `/hub`):** Side-pane MCP App (`studio_dashboard`), live radar, transcript/plan review, wave dispatch, Layer Gate, `read_file` Auto-Watch, Advance & Archive.
6. **🌐 Self-Upgrade (`/upgrade` + `/upgrade-project` + `/uninstall`):** Manifest-protected SHA-256 Foundry upgrades, project sync bundles, and 5-second zero-residue uninstall.

### 💬 HQ Chat Topology
- **🛰️ Mission Control (`/mission-control`)** · **💡 Brainstorming (`/brainstorm`)** — Permanent pinned HQ chats.
- **📐 Forge: `<Name>` (`/newproject`)** · **🛠️ Meta (`/meta`)** — Disposable workers (`1 task → ✅ + archive`).

## 🛡️ Foundry Airlocks & Paths
- **Guardrail Style (`foundry.config.json`):** `structured` requires `/approve` or Plan **Proceed** before scaffolding or governance edits; `vibe` keeps safety hooks and `>= 3`-file plans without `/approve` on small tweaks.
- **Sibling & `_Legacy` Isolation:** NEVER edit `<projects_root>/<Other>` or `<projects_root>/_Legacy/<App>` (read-only).
- **Reference Clones:** Shallow-clone (`--depth 1`) into `<clones_root>`, never inside repos.
- **Hard `/meta` Airlock:** `/meta` NEVER runs inside `💡`, `🛰️`, or `🎛️` hubs (offer a disposable `🛠️ Meta` worker).
- **Desk (`.Development/`):** Ledgers, `01-References/{Ideas,Standard-Candidates}.md`, and archives update automatically; net-new ideas enter `TODO.md`/`Ideas.md` only when chosen.
- **Badges & Sandbox:** Open with `[Stage: <Discover|Design|Forge|Verify|Manage|Meta|Wrapup> | Mode: <Mode>]`. Run local checks (`check-sanitized.py`, `unittest`, `py_compile`, `--check-host`, `init-render.py --detect`/`--no-install`) sandboxed; elevate (`BypassSandbox: true`) ONLY for single external-path or network commands.
