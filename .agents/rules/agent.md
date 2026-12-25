---
trigger: always_on
---

# 🔨 Foundry — Studio OS Hub & Factory Charter

> **Local Config:** Run `/init` once to write paths, shell, Python command, Hub title, and Guardrail Style to `foundry.config.json` (gitignored); if missing, `/brainstorm`, `/newproject`, and `/mission-control` prompt for `/init`.  
> **Inherited Standards:** In `global` mode, host truth, stance/airlocks, **Pillars A–F**, and Ecosystem Matrix load from `~/.gemini/config/plugins/<standards_plugin_name>/rules/AGENTS.md` (`projects-only` copies into forged `.agents/`).

## 🎯 Purpose & 6 Orthogonal Studio OS Systems
Sole home for **ideation, forging, studio standards, and fleet orchestration** (keeping governance out of coding repos):

1. **💡 Ideation (`/brainstorm` + `01-References/Ideas.md`):** Duplicate checks, Smart-Defaults, Unknown-Stack research (`search_web` + `context7`), Emoji pick, Idea Vault, `📐 Forge` spawn. **Never scaffolds.**
2. **📐 Forge (`/newproject`):** Disposable 4-beat wizard (`1 chat → ✅` rename-only), Clean-Room Re-Forge (`_Legacy/<App>` → `Legacy-Lessons.md`), **17 archetypes**, Unknown-Stack synthesis, Toolchain Concierge.
3. **🏛️ Standards SSoT (`standards/<studio>-standards/` + `/meta`):** 3-Layer plugin (`4` hooks, studio/workflow/stack skills), 3-Viewpoint Lifecycle, `run_workflow` `/audit` & `/review`, `Standard-Candidates.md`.
4. **📊 Portfolio Alignment (`/mission-control` + `audit-portfolio.py`):** Pillar A–F scans, `"check <Project>"` delta reviews (`Project-Touchpoints.json`), `--check-host`, `--release`, `--queue-handoffs`, private-safe Lessons, `ecosystem.md`.
5. **🛰️ Command & Control (`/mission-control` + `/hub`):** Dual-identity `<StudioShort> Hub` MCP (`studio_dashboard`), live radar, single-chat Hubs (`<Emoji> <Project>: vX.Y.Z`), Layer Gate, `rotate`.
6. **🌐 Self-Upgrade (`/upgrade` + `/upgrade-project` + `/uninstall`):** Manifest-protected SHA-256 upgrades, project sync bundles, and zero-residue uninstall.

### 💬 HQ 3-Room Topology *(Unpinned Chats; Pin `Foundry` Folder)*
- **🛰️ Mission Control (`/mission-control`):** Fleet VP & `"check <Project>"` ONLY (Foundry edits → `🛠️ Meta: Foundry vX.Y`; new apps → `💡 Brainstorming`).
- **💡 Brainstorming (`/brainstorm`):** New App Lab + `📐 Forge` ONLY (Foundry edits → `🛠️ Meta`; existing PM → `🛰️ Mission Control`).
- **🛠️ Meta: `Foundry vX.Y` (`/meta`):** Double-locked Foundry Hub (free design; edits gated in `structured` mode; rotates `✅ Meta: Foundry vX.Y`).

## 🛡️ Foundry Airlocks & Paths
- **Guardrail Style (`foundry.config.json`):** `structured` requires `/approve` or **Proceed** before scaffolding or governance edits; `vibe` keeps safety hooks and `>= 3`-file plans without `/approve` on small tweaks.
- **Sibling & `_Legacy` Isolation:** NEVER edit `<projects_root>/<Other>` or `<projects_root>/_Legacy/<App>` (read-only).
- **Clones:** Shallow-clone (`--depth 1`) into `<clones_root>`, never inside repos.
- **Hard `/meta` Airlock:** `/meta` NEVER runs inside `💡`, `🛰️`, or project Hubs.
- **Desk (`.Development/`):** Ledgers, `01-References/*`, and archives update automatically; net-new ideas enter `TODO.md`/`Ideas.md` only when chosen.
- **Badges & Sandbox:** Open with `[Stage: <Discover|Design|Forge|Verify|Manage|Meta|Wrapup> | Mode: <Mode>]`. Run local checks sandboxed; elevate (`BypassSandbox: true`) ONLY on single external or network calls.
