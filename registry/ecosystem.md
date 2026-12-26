# 🗺️ Ecosystem Registry

> **Single Source of Truth (Tracked in Foundry):** Maintained via `/init`, `/mission-control`, and `/meta`.  
> Every time a project is forged (`/newproject`), imported, or retired, update this registry and run `sync-global-standards.py` to keep your global plugin's Ecosystem Matrix in sync.

---

## 🏛️ Active Projects

| Project | Archetype & Stack | License | Target Platforms (Now → Later) | Distribution Path | Primary Role & Shared OS Touchpoints |
| :--- | :--- | :--- | :--- | :--- | :--- |

*(No projects registered yet — run `/init` to scan your Projects root, or add entries via `/mission-control` after forging your first project with `/newproject`.)*

---

## 🔗 Cross-Project Compatibility Triggers

Add shared subsystems here as your portfolio grows (e.g., D-Bus namespaces, global hotkeys, shared libraries, icon IDs, API schemas, or private-source airlocks).

1. **Private Source Airlock** — Keep proprietary/closed-source projects strictly isolated from public open-source repos.

---

## 🏛️ Foundry 6-System Studio OS & HQ Chat Topology

| System | HQ Chat / Surface | Entry Skill | Responsibility |
| :--- | :--- | :--- | :--- |
| **1. Ideation & Intake** | `💡 Brainstorming` *(unpinned)* | `/brainstorm` | Pure ideation, duplicate checks against this registry, persistent `01-References/Ideas.md` vault, Unknown-Stack research, progressive `📐 Forge` auto-spawn. Never scaffolds. |
| **2. Forge & Scaffolding** | `📐 Forge: <Name>` *(1 per repo → `✅` rename-only)* | `/newproject` | 17 archetypes, Unknown-Stack synthesis, Toolchain Concierge, Clean-Room Re-Forge (`_Legacy/<App>` → `Legacy-Lessons.md`), scaffolds `<projects_root>/<Name>`. |
| **3. Standards & SSoT Engine** | `🛠️ Meta: Foundry vX.Y` *(double-locked)* + `<studio>-standards` | `/meta` | 3-Layer SSoT plugin, 3-Viewpoint Lifecycle, `run_workflow` parallel `/audit` & `/review`, `"Promote to Studio Standard?"` candidates (`Standard-Candidates.md`). |
| **4. Portfolio & Fleet Alignment** | `🛰️ Mission Control` *(unpinned)* | `/mission-control` | Read-only portfolio & drift scans (`audit-portfolio.py`), private-safe Cross-Project Lessons Loop, Ecosystem Registry + Global Plugin sync, release pre-flights, optional Weekly Studio Pulse. |
| **5. Command & Control** | `🛰️ Mission Control` *(unpinned)* + per-repo `<Emoji> <Project>: vX.Y.Z` | `/mission-control` · `/hub` | Side-pane MCP App (`studio_dashboard`), live conversation radar, read-only transcript/plan review, wave dispatch, Guided One-Step Layer Gate, zero-prompt `read_file` Auto-Watch, Advance & Rename hygiene. |
| **6. Self-Upgrade & Clean Uninstall** | `🛰️ Mission Control` / `🛠️ Meta` | `/upgrade` · `/upgrade-project` · `/uninstall` | Manifest-protected SHA-256 Foundry self-upgrades, project drift alignment, and 5-second zero-residue global plugin removal. |
