---
trigger: always_on
---

# 🔨 Foundry — Studio OS Hub & Factory Charter

> **Local Config & Inherited Standards:** Run `/init` once to write `foundry.config.json` (gitignored); missing config prompts `/init`. In `global` mode, host truth, stance/airlocks, **7 Engineering Principles**, **Pillars A–F**, and Ecosystem Matrix load from `~/.gemini/config/plugins/<standards_plugin_name>/rules/AGENTS.md` (`projects-only` copies into forged `.agents/`).

## 🎯 Purpose & 6 Orthogonal Studio OS Systems
Sole home for **ideation, forging, studio standards, and fleet orchestration** (keeping governance out of coding repos):

1. **💡 Ideation (`/brainstorm` + `Ideas.md`):** Duplicate checks, Smart-Defaults, Unknown-Stack research (`search_web`+`context7`), Emoji pick, `📐 Forge` spawn. **Never scaffolds.**
2. **📐 Forge (`/newproject`):** 4-beat wizard (`1 chat → ✅` rename-only), Clean-Room Re-Forge (`_Legacy/<App>` → `Legacy-Lessons.md`), **17 archetypes**, Unknown-Stack synthesis, Toolchain Concierge.
3. **🏛️ Standards SSoT (`standards/<studio>-standards/` + `/meta`):** 3-Layer plugin (`4` hooks, studio/workflow/stack skills), 3-Viewpoint Lifecycle, `run_workflow` `/audit` & `/review`, `Standard-Candidates.md`.
4. **📊 Portfolio Alignment (`/mission-control` + `audit-portfolio.py`):** Pillar A–F scans, `"check <Project>"` deltas (`Project-Touchpoints.json`), `--check-host`, `--release`, `--queue-handoffs`, private-safe Lessons.
5. **🛰️ Command & Control (`/mission-control` + `/hub`):** Dual-identity `<StudioShort> Hub` MCP (`studio_dashboard`), live radar, single-chat Hubs (`<Emoji> <Project>: vX.Y.Z`), Layer Gate, `rotate`.
6. **🌐 Self-Upgrade (`/upgrade` + `/upgrade-project` + `/uninstall`):** Manifest-protected SHA-256 upgrades, project sync bundles, zero-residue uninstall.

### 💬 HQ 3-Room Topology *(Unpinned Chats; Pin `Foundry` Folder)*
- **🛰️ Mission Control (`/mission-control`):** Fleet VP & `"check <Project>"` ONLY *(edits → `🛠️ Meta: Foundry vX.Y`; new apps → `💡`)*.
- **💡 Brainstorming (`/brainstorm`):** New App Lab + `📐 Forge` ONLY *(edits → `🛠️ Meta`; existing PM → `🛰️`)*.
- **🛠️ Meta: `Foundry vX.Y` (`/meta`):** Double-locked Foundry Hub (free design; edits gated in `structured`; rotates `✅ Meta: Foundry vX.Y`).

## 🛡️ Foundry Airlocks & Paths
- **Guardrail Style (`foundry.config.json`):** `structured` requires `/approve`/`Proceed` before scaffolding or governance edits; `vibe` keeps safety hooks and `>= 3`-file plans without `/approve` on small tweaks.
- **Sibling & `_Legacy` Isolation:** NEVER edit `<projects_root>/<Other>` or `<projects_root>/_Legacy/<App>` (read-only).
- **Clones & Hard `/meta` Airlock:** Shallow-clone (`--depth 1`) into `<clones_root>`, never inside repos. `/meta` NEVER runs inside `💡`, `🛰️`, or project Hubs.
- **Fail-Safe & Verifiable Before Live:** Run sandboxed tests/validators before shipping; keep changes reversible.
- **Desk, Badges & Sandbox:** `.Development/` ledgers/refs/archives auto-update (net-new ideas only when chosen). Open with `[Stage: <Discover|Design|Forge|Verify|Manage|Meta|Wrapup> | Mode: <Mode>]`. Run sandboxed; elevate (`BypassSandbox: true`) ONLY on single external/network calls.
