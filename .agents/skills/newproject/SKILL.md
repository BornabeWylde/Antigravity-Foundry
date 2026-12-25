---
name: newproject
description: >-
  Guided 4-beat project discovery, Clean-Room Re-Forge, Unknown-Stack synthesis,
  Toolchain Concierge, and cross-OS Day-1 scaffolding across 17 archetypes. Use
  on /newproject.
---

# 🔨 Workflow: Forge or Re-Forge Project (`/newproject`)

## Step 0 — Initialization Guardrail
Check whether `foundry.config.json` exists at the repository root. If **missing**, **STOP** and say: `"Foundry isn't initialized yet (foundry.config.json not found). Run /init first to configure your Foundry."`

## Purpose
Run System 2 (**📐 Forge & Scaffolding**) in a disposable `📐 Forge: <Name>` chat — turning a raw idea, `/brainstorm` brief, or `<projects_root>/_Legacy/<App>` prototype into a clean, verified Day-1 workspace at `<projects_root>/<Name>` (`0` drift, honoring `global` vs. `projects-only` scope from `foundry.config.json`).

## Respectful Smart-Defaults Co-Pilot Ethos
- **Auto-Infer 80% Standard Plumbing:** Lock OS paths (`XDG` / App Support / `%APPDATA%`), Pillar F compiler/linter guardrails, Zero-Leak scrubbed diagnostics, `.gitignore`, `.editorconfig`, `default_license` (or Private), and pure-core vs. adapter layout in a **Locked Smart Defaults** table instead of interrogating over boilerplate.
- **One Decision / One Beat Per Turn (~15–25 Lines):** Walk discovery, Re-Forge review, and Forge design **strictly 1 decision or beat per turn** — never merge Beats 1–3 or dump multiple unresolved forks in one wall of text. Present **plain-English Pros / Cons + `(Recommended)` pick + 1-line "Why"** + 1-line analogies on unfamiliar concepts (adapting tone to `experience_level`).
- **`"Promote to Studio Standard?"` Reflex:** On reusable cross-project choices, ask in 1 sentence: *"Keep this just for `<Name>`, or log it as a Studio Standard candidate for Foundry?"* Save studio picks to `.Development/01-References/Standard-Candidates.md` inside `<Name>` (harvested read-only by `/mission-control`).
- **Shared-Kit Rule-of-Two (`<studio_slug>-kit-<lang>`):** On your **1st** public app in a language, keep diagnostics/scrubber/chrome local inside `<Name>`; on your **2nd** public app in that same language (excluding `private_projects`), suggest reusing or extracting `<studio_slug>-kit-<lang>` and **also offer to queue a clean App #1 migration handoff** (via `🛰️ Mission Control` / `agent.md` `Shared Dependencies` + `/upgrade-project`) so **App #1** replaces its old local diagnostics/scrubber/chrome copy cleanly under `/approve` (respecting sibling-repo airlocks and never touching `private_projects`).

---

## 4-Beat Interactive Flow

### Beat 1 — Forward Guided Lane Picker
State `[Stage: Discover | Mode: newproject]`. Read `foundry.config.json` (`projects_root`, `clones_root`, `github_handle`, `default_license`, `guardrail_style`, `standards_scope`, `experience_level`, `host.python_cmd`, `standards_plugin_name`).

Unless mode, archetype/stack, and target OS/host are already locked, call `ask_question` with two questions (never re-ask answered items):
1. **What kind of project are we building?** (single-select):
   - `(Recommended) Not sure yet — describe my idea in plain English first`
   - `Clean-Room Re-Forge — rebuild an early repo from <projects_root>/_Legacy/<App>`
   - `Web App / Full-Stack / API / Bot or MV3 Extension (TypeScript)` (`web-ts` / `browser-extension`)
   - `Python CLI / Automation / AI Tool` (`python-app`)
   - `Rust CLI / TUI / Daemon` (`rust-cli-daemon`) or `Native Linux GTK4 App` (`rust-gtk4`)
   - `Go CLI / TUI / Service` (`go-app`)
   - `Cross-Platform Desktop App (Tauri v2 / Rust / Flutter)` (`cross-platform-desktop`)
   - `GNOME Shell Extension (GJS ESM)` (`gnome-shell-gjs`)
   - `Mobile App (Kotlin Android or Flutter / KMP)` (`android-kotlin` / `mobile-cross-platform`)
   - `2D / 3D Indie Game (Godot 4, LÖVE2D, Unity C#, or C++)` (`godot-game` / `lua-addon-mod` / `csharp-dotnet` / `cpp-native`)
   - `Game Mod or Editor Plugin (WoW/Factorio/Roblox Lua, RimWorld/Stardew C#, Minecraft/Hytale Java, Unreal/VST C++, Neovim)`
   - `Declarative Infra / Self-Hosted / IaC (Podman/Docker, OpenTofu, Ansible)` (`infra-iac`)
   - `Google Antigravity Plugin / MCP App` (`agy-plugin-mcp`) or `Other Unlisted Stack (Auto-Synthesize)`
2. **Which platforms or hosts might this target (now or later)?** (multi-select):
   - `Linux`, `macOS`, `Windows`, `Web / Browser / Container`, `Android / iOS`, `Game / Editor Host`, `Google Antigravity`

### Beat 2 — Reality Check, Unknown-Stack Research, Legacy Autopsy & Toolchain Concierge
State `[Stage: Design | Mode: reality-check]`.
1. **Built-In (`17`), Marketplace Check & Unlisted Stack / Re-Forge:** Call **`search_marketplace`** first when the idea involves external services, cloud providers, or workflows not covered by installed tools (suggesting `<plugin-card>` matches without auto-installing). Read `archetypes/<slug>.md` and `profiles/ide-profiles.md`. For **Clean-Room Re-Forge** (`<projects_root>/_Legacy/<App>`) or **Unlisted Stack Synthesis**, load [references/reforge-and-unknown-stacks.md](references/reforge-and-unknown-stacks.md) and execute the `search_web` + `context7` protocol and/or thorough read-only `_Legacy/<App>` inventory (`Legacy-Lessons.md` — delegating broad multi-file recon to `invoke_subagent(TypeName="research", Model="flash")` or `read_file` to catalog every existing feature, workflow, edge case, and hardware/OS lesson so **zero functionality is lost**, then rebuilding cleanly with stronger architecture, `Visual-Brand.md` / `ui-ux` / `art-direction` polish, solidified menus, and shared diagnostics, walked **1 decision per turn**).
2. **Toolchain Concierge (Read-Only Probe):** Probe relevant stack tools (`--version`), report **✅ Installed** vs. **⬜ Missing**, and offer a 1-step-at-a-time cross-OS install command if needed.
3. **Flag Real Platform Traps Early:** Surface genuine platform boundaries upfront (e.g., iOS signing requires macOS + Xcode, Wayland input rules, GNOME `St` CSS limits, WoW combat-lockdown taint, Antigravity `24 KB` rule cap).

### Beat 3 — Name, Smart-Defaults Lock & `/approve` Airlock
1. Read `registry/ecosystem.md` to confirm zero duplication, spot compatibility touchpoints, and verify `<projects_root>/<Name>` does **not** exist.
2. Present the **Forge Specification**: Target `<projects_root>/<Name>`, **Signature Emoji (`<ProjectEmoji>`)**, App/Mod/Plugin ID, `stack-*` ID(s), **Locked Smart Defaults Table** (License, Portability, IDE Profile + `.vscode/` baseline, Pillar F lints, Pillar B/D scrubbed diagnostics, `global` 3-file `.agents/` vs. `projects-only` self-contained `.agents/`), optional Re-Forge Keep/Retire table, `<clones_root>` clones, and **Phase 1 Vertical Slice (`Layer 1 → N`)**.
3. **Approval Gate:** STOP and wait for `/approve` or Plan **Proceed** before creating files.

### Beat 4 — Forge, Verify `0` Drift & Hand-Off
State `[Stage: Forge | Mode: scaffold]`.
Load [references/scaffold-and-handoff.md](references/scaffold-and-handoff.md) and execute all 5 steps: promote/synthesize `stack-*` when needed, scaffold `<projects_root>/<Name>` (stamping `{{PROJECT_EMOJI}}` and honoring `global` vs. `projects-only` scope), shallow-clone references to `<clones_root>`, pass the **Mandatory Cross-OS Post-Scaffold Verification Gate** (`inspect-project.py` `UP TO DATE`), and deliver the hand-off + **one unified Startup Kick-Off Prompt** ending with **`/hub` alone on the very last line** (auto-adopting unpinned `<ProjectEmoji> <Name>: v0.1.0` + `hub_layer_builder` directly into Layer 1 planning on Day 1) + rename this Forge chat to `✅ Forge: <Name>` (**Rename-Only** — never auto-archive or ask to archive).
