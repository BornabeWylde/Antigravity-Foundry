<div align="center">

# 🔨 Antigravity-Foundry

**A standalone, cross-OS project hub, scaffolding factory, Side-Pane Mission Control MCP App, and 3-Layer standards system built for Google Antigravity (App, IDE, and CLI).**

[![Release](https://img.shields.io/github/v/release/BornabeWylde/Antigravity-Foundry?style=flat-square&color=3584e4)](https://github.com/BornabeWylde/Antigravity-Foundry/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/BornabeWylde/Antigravity-Foundry/ci.yml?style=flat-square&label=CI)](https://github.com/BornabeWylde/Antigravity-Foundry/actions)
[![License](https://img.shields.io/github/license/BornabeWylde/Antigravity-Foundry?style=flat-square)](./LICENSE)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-5e5c64?style=flat-square)
[![Discord](https://img.shields.io/badge/Discord-Join%20Community-5865F2?style=flat-square&logo=discord&logoColor=white)](https://discord.gg/EmadSpC82h)

<p>
  <a href="#-get-started-in-60-seconds">⚡ Quick Start</a> ·
  <a href="#-how-it-works">🧭 How It Works</a> ·
  <a href="#-fast--vibe-mode-vs-structured-mode">🎛️ Vibe vs. Structured</a> ·
  <a href="#-17-built-in-stacks--unknown-stack-auto-research">🧩 17 Stacks</a> ·
  <a href="#-what-this-is-and-isnt">💬 Disclaimers</a> ·
  <a href="#-zero-risk-setup-updating--migration">🔄 Upgrading</a>
</p>

</div>

<p align="center">
  <img src="./assets/foundry-tour.gif" alt="Antigravity-Foundry guided onboarding, brainstorming, scaffolding, and live Side-Pane Mission Control cockpit" width="900" />
</p>

> [!TIP]
> **New to Coding or AI Vibe-Coding?**
> You don't need to know terminal commands or software architecture jargon. Download the ZIP, open the folder in Google Antigravity, and type **`/init`** — Foundry walks you through plain-English choice cards, works on **Free, Plus, Pro, and Ultra** Antigravity plans, lets you choose **✨ Fast / Vibe Mode** or **🛡️ Structured Mode**, and cleanly removes itself in 5 seconds with **`/uninstall`** if you ever change your mind.

Instead of cluttering your active coding repos with brainstorming notes, new-project setup, and cross-repo audits, keep them all in **one dedicated local Foundry folder**. Run `/init` once, pin the **`Foundry`** project folder in your sidebar (keeping individual chats unpinned inside their own project folders), and Foundry auto-spawns your **`💡 Brainstorming`** room—progressively unlocking **`📐 Forge`**, **`🛰️ Mission Control`** (with your customizable 5-tab **`<StudioShort> Hub`** right-pane MCP App), **`🛠️ Meta: Foundry vX.Y`**, and single-chat versioned **`<Emoji> <Project>: vX.Y.Z`** Hubs as your studio grows.

---

## ⚡ Get Started in 60 Seconds

### Option A — Local Tool *(Recommended for most people)*
1. Click **Code → Download ZIP** on GitHub and extract it anywhere (e.g., `~/Projects/Foundry` or `C:\Projects\Foundry`) — **or** clone it:
   ```bash
   git clone https://github.com/BornabeWylde/Antigravity-Foundry.git Foundry
   ```
2. Open that folder in **Google Antigravity** (App, IDE, or CLI).
3. Start a new chat and run:
   ```text
   /init
   ```

### Option B — Your Own Private GitHub Backup *(Optional)*
1. Click **Use this template → Create a new repository** on GitHub and choose **Private** *(recommended—your rendered `standards/<studio>-standards/` plugin contains your local host paths and project list)*.
2. Clone your private repo locally, open it in Google Antigravity, and run `/init`.

*(Zero third-party Python dependencies. Works on Linux, macOS, and Windows with Python 3.10+.)*

---

## 🧭 How It Works

Foundry keeps your Antigravity sidebar clutter-free by unlocking chats **only when you actually need them**—paired with the customizable 5-tab right-pane **`<StudioShort> Hub`** cockpit for full-height live ledgers, `📥 Studio Inbox`, real sidebar titles, full in-pane rendered plans + Plan History (`/approve` + `Open Raw File`), `TODO.md` milestone progress, and a searchable `🧭 Guide & Commands` reference:

```mermaid
flowchart LR
    Init["/init (60s Choice Cards)"] --> Brainstorm["💡 Brainstorming (New App Lab)"]
    Brainstorm --> Forge["📐 Forge (Emoji + 0 Drift)"]
    Forge --> MC["🛰️ Mission Control (5-Tab Studio Hub)"]
    MC --> Hub["<Emoji> <Project>: vX.Y.Z (/hub)"]
```

| Chat Role | Command | Lifecycle | What Happens Automatically |
| :--- | :--- | :--- | :--- |
| **💡 Brainstorming** | `/brainstorm` | Unpinned HQ room *(self-rotating)* | Auto-spawned unpinned by `/init` (New App Idea Lab only; redirects Foundry edits → `🛠️ Meta` & existing-app PM → `🛰️ Mission Control`). Picks a signature `Emoji:`, researches any stack (`search_web` + `context7`), spawns `📐 Forge: <Name>`, unlocks `🛰️ Mission Control` after Project #1, flushes sparks to `.Development/01-References/Ideas.md`, rotates as `✅ Ideas YYYY-MM-DD: <Topic>`, and spawns a fresh `💡 Brainstorming`. |
| **📐 Forge: `<Name>`** | `/newproject` | Disposable *(1 per repo → `✅` rename-only)* | Guided 4-beat wizard across **17 built-in archetypes** + on-demand `stack-<slug>` synthesis + **Clean-Room Re-Forge** (`_Legacy/<App>` → `Legacy-Lessons.md`); stamps `Emoji:` and verifies `0` drift on Day 1. |
| **🛰️ Mission Control** | `/mission-control` | Unpinned HQ room *(Fleet VP)* | Portfolio VP & `"check <Project>"` executive delta advisor (`Project-Touchpoints.json`) + 5-tab **`<StudioShort> Hub`** MCP App (`🏠 Overview` w/ full-height live ledgers, `📥 Studio Inbox` & `A → Z` Fleet Rollup, `📄 Plans` w/ full safe plan renderer + history + `Open Raw File`, `📡 Live Radar`, `🏥 Host & Standards`, and `🧭 Guide & Commands`); redirects Foundry edits → `🛠️ Meta: Foundry vX.Y`; rotates as `✅ MC YYYY-MM-DD: <Topic>`. |
| **`<Emoji> <Project>: vX.Y.Z`** | `/hub` | Single-chat versioned *(per project)* | Open any project and type `/hub`: keeps planning, mockups, and `/approve` in **one** unpinned versioned Hub chat, delegates post-`/approve` coding/testing to a scoped builder subagent, dynamically retitles SemVer on scope shifts, and rotates as `✅ <Project>: vX.Y.Z` on release. |
| **🛠️ Meta: `Foundry vX.Y`** | `/meta` | Double-locked versioned Hub | **3-Room `/meta` Airlock:** `/meta` never runs inside `💡`, `🛰️`, or project Hubs—Foundry engine/standards design runs freely inside `🛠️ Meta: Foundry vX.Y` with tracked edits gated behind `/approve`, rotating `✅ Meta: Foundry vX.Y` per release. |

Inside every project, you also have **`/kickoff`** (read-only 5-lens pulse + `research` subagent recon), **`/new-feature`** (Smart-Defaults + Co-Designer Elevation), **`/triage`** (`Ctrl+Shift+L` / `--diagnostics` first), **`/verify`** (3-Tier QA + Zero-Leak proof + native `browser`/DevTools web checks), **`/wrapup`** (Desk v2 + `HANDOFF.md` pause/resume + `✅` worker rename), **`/upgrade-project`** (Schema v2 drift & baseline sync), **`/audit`** (`run_workflow` parallel 7-Pass hardening ladder), **`/review`** (`run_workflow` parallel 4-lens product review), **`ui-ux`**, **`art-direction`** (`render-contact-sheet.py`), and explicit **read-only cross-project reference** (`Public ↔ Public`, zero cross-repo writes, strict `private_projects` & Foundry isolation).

---

## 🎛️ Fast / Vibe Mode vs. Structured Mode

Pick your speed and coaching style in `/init` — you can change either one anytime:

| Dimension | ✨ Fast / Vibe Mode | 🛡️ Structured Mode |
| :--- | :--- | :--- |
| **Routine Edits** | Flows fast without `/approve` stops on everyday edits | Explicit `/approve` or Plan **Proceed** gate before every edit |
| **Safety Guardrails** | Keeps destructive-git & secret-scan hooks active automatically | Full safety hooks + strict layered build & `/audit` gates |
| **Side-Pane Cockpit** | Live Mission Control radar, plan previews & `TODO.md` progress | Same live cockpit + formal Gate & Advance/Rename rhythm |
| **Best For** | Rapid prototypes, weekend builds, AI vibe-coding | Production apps, multi-repo studios, long-lived codebases |

| Coaching Style | What You Get in Every Chat |
| :--- | :--- |
| **🌱 Guided** *(Beginner / Vibe-Coder)* | Plain-English choices, 1-line analogies for unfamiliar terms, zero jargon walls |
| **⚡ Intermediate** *(Default)* | Balanced explanations, smart defaults, surfaces only real design forks |
| **🔧 Senior** | Terse, high-signal engineering briefs with zero hand-holding |

---

## 🧩 17 Built-In Stacks *(+ Unknown-Stack Auto-Research)*

Build web apps, Python/Rust/Go tools, cross-platform desktop & mobile apps, Godot/Unity/Unreal/Lua/Java games & mods, browser extensions, containers/IaC, or Antigravity plugins—Foundry checks `search_marketplace` for first-party plugins first, and if your stack isn't listed, researches it live via `search_web` + `context7` and synthesizes a reusable `stack-<slug>` guide automatically.

<details>
<summary><strong>Browse all 17 built-in archetypes</strong></summary>

| Archetype | Target OS / Host | Primary Stack |
| :--- | :--- | :--- |
| [`web-ts`](./archetypes/web-ts.md) | Browser / Server | TypeScript + Vite/React/Svelte/Astro/Next or Node/Bun |
| [`python-app`](./archetypes/python-app.md) | Linux / macOS / Windows | Python 3.12+ (`uv`, `ruff`, `pytest`) |
| [`rust-cli-daemon`](./archetypes/rust-cli-daemon.md) | Linux / macOS / Windows | Rust (`clap`, `ratatui`, `tokio`) |
| [`go-app`](./archetypes/go-app.md) | Linux / macOS / Windows / Containers | Go 1.24+ (`cobra`, `slog`, `bubbletea`, `net/http`) |
| [`cross-platform-desktop`](./archetypes/cross-platform-desktop.md) | Linux + Windows + macOS | Tauri v2 / Rust `iced` or `Slint` / Flutter |
| [`rust-gtk4`](./archetypes/rust-gtk4.md) | Linux Desktop | Rust + GTK4 / Libadwaita |
| [`gnome-shell-gjs`](./archetypes/gnome-shell-gjs.md) | GNOME Shell Linux | GJS ESM + St/Clutter + optional Rust D-Bus |
| [`android-kotlin`](./archetypes/android-kotlin.md) | Android | Kotlin + Jetpack Compose + Material 3 + Gradle |
| [`mobile-cross-platform`](./archetypes/mobile-cross-platform.md) | Android + iOS | Flutter (Dart) or Kotlin/Compose Multiplatform |
| [`browser-extension`](./archetypes/browser-extension.md) | Chrome / Firefox / Edge | TypeScript + WXT/Vite + Manifest V3 |
| [`godot-game`](./archetypes/godot-game.md) | Multi-OS + Web/Mobile | Godot 4 (GDScript / optional Rust `gdext`) |
| [`lua-addon-mod`](./archetypes/lua-addon-mod.md) | Game / Editor Hosts | Lua / Luau (`stylua`, `luacheck`/`selene`, `busted`, LuaLS) |
| [`csharp-dotnet`](./archetypes/csharp-dotnet.md) | Cross-OS / Game Hosts | C# & .NET 9/10 (Unity, Godot C#, Avalonia, ASP.NET, Harmony mods) |
| [`cpp-native`](./archetypes/cpp-native.md) | Cross-OS / Native Hosts | Modern C++20/23 (`CMake` + `Ninja`, `clang-tidy`, VST3/CLAP, Unreal) |
| [`java-mod-jvm`](./archetypes/java-mod-jvm.md) | Cross-OS / JVM Hosts | Java 21/25 LTS + Gradle (Minecraft Fabric/NeoForge, Hytale, JVM) |
| [`infra-iac`](./archetypes/infra-iac.md) | Linux / Cloud / Containers | Podman/Docker Compose & Quadlets, OpenTofu, Ansible, CI |
| [`agy-plugin-mcp`](./archetypes/agy-plugin-mcp.md) | Google Antigravity (All OSes) | Antigravity Plugin (`plugin.json`, rules, skills, hooks, MCP Apps) |

</details>

---

## 💬 What This Is (and Isn't)

1. **Opinionated & Not for Everyone:** Foundry encodes a structured, multi-chat Studio OS (separate ideation, clean-room scaffolding, Mission Control, per-project Hubs, bottom-up vertical layers, scrubbed self-diagnostics, and `.Development/` Desk v2 ledgers). If you prefer freeform single-chat prompting, you probably don't need this—though **Fast / Vibe Mode** removes `/approve` gates on routine edits.
2. **Human-in-the-Loop — AI Isn't Magic:** Rules, hooks, and workflow skills dramatically reduce drift and AI slop, **not** human judgment. Models can still hallucinate APIs, miss edge cases, or misread intent—you stay in the loop reviewing plans, testing UI/UX, and approving releases.
3. **100% Customizable & Cleanly Uninstallable (`/uninstall`):** Every rule, archetype, visual style, and script is local Markdown, JSON, and Python 3 stdlib you can inspect and edit freely. Choose **`projects-only`** mode for zero global footprint, or run **`/uninstall`** anytime to remove `~/.gemini/config/plugins/<studio>-standards/` in 5 seconds with zero residue in your existing repos or `~/.gemini/`.
4. **Transparent, CI-Verified Always-On Token Footprint:** **`projects-only`** adds **`0 B` (`0` tokens)** globally; **`global`** mode enforces strict CI byte/token caps on every commit.
   <details>
   <summary><strong>Inspect exact CI byte &amp; token budgets</strong></summary>

   - **`projects-only` mode:** **`0 B` (`0` tokens)** globally in non-Foundry workspaces.
   - **`global` plugin mode:** Rendered `AGENTS.md <= 16,000 B` (`~3,500–4,000` tokens) + compact skill YAML descriptions capped at `<= 200 B` each + read-only Mission Control MCP schema `< 100` model-visible tokens (`< 300` total).
   - **On-Demand Only (`0` always-on tokens):** Stack guides (`stack-*`), `references/` sub-files, and `.Development/` ledgers load strictly on demand; Foundry's own `.agents/rules/agent.md` is capped at `<= 3,500 B` (including Windows CRLF).

   </details>
5. **Independent Community Project:** Built independently by **BornabeWylde** under **GNU GPLv3 + Scaffold Output Exception** (projects you scaffold belong 100% to you under any license)—**not affiliated with, endorsed by, or sponsored by Google or the Google Antigravity team**.

---

## 🔄 Zero-Risk Setup, Updating & Migration

- **Adaptive Scope (`/init`):** Detects existing Antigravity setups read-only and recommends **`projects-only`** (`0` global files; copies rendered rules/hooks/skills only into newly forged projects) vs. **`global`** (`~/.gemini/config/plugins/<studio>-standards/`). The Mission Control MCP App defaults to the right Side Panel (`"sidebar_dashboard_shortcut": false` in `foundry.config.json`).
- **Routine Updates (`/upgrade`):** Manifest-protected SHA-256 upgrader backs up to `.Development/05-Archive/`, updates unmodified engine files, retires obsolete pre-`v1.0` skill folders cleanly, stages any customized files for guided merge, and **never** touches `foundry.config.json`, `registry/ecosystem.md`, or `.Development/`.

<details>
<summary><strong>Upgrading from <code>v0.1.x</code> / <code>v0.2.0</code> to <code>v1.x</code> (2-Step Migration)</strong></summary>

1. **Step 1:** Run **`/upgrade`** inside Foundry (downloads the latest Release ZIP independently of git history while preserving `foundry.config.json`, `registry/ecosystem.md`, and `.Development/`) — **or** if syncing a `git clone` against the clean-slate `v1.x` `main` branch, back up tracked `registry/ecosystem.md` (`cp registry/ecosystem.md .Development/ecosystem.bak.md`), run `git fetch origin main && git reset --hard origin/main`, and restore `cp .Development/ecosystem.bak.md registry/ecosystem.md` (gitignored `foundry.config.json` and `.Development/` stay untouched).
2. **Step 2:** Re-render & sync your local setup via `python3 scripts/init-render.py --apply` (replace `python3` with `python` or `py -3` on Windows) so your hooks, MCP App config, `standards/<studio>-standards/`, and `QUICKSTART.md` refresh cleanly.

</details>

---

<details>
<summary><strong>📂 Repository Structure, Verification &amp; CI (For Contributors &amp; Maintainers)</strong></summary>

- `.agents/` — Thin Foundry charter (`<= 3,500 B`), cross-OS safety hooks, and 9 Foundry skills (`/init`, `/upgrade`, `/brainstorm`, `/newproject`, `/mission-control`, `/meta`, `/approve`, `/wrapup`, `/uninstall`).
- `archetypes/` — **17 built-in stack, game, mod & infra blueprints** + quick-picker matrix (`README.md`).
- `profiles/` — **15 Antigravity IDE profiles** & extension catalog (`ide-profiles.md`).
- `registry/` — Starter ecosystem registry (`ecosystem.md`).
- `standards/template/` — Source templates rendered by `/init` into `standards/<studio>-standards/` (`rules/AGENTS.md <= 16,000 B`, 4 root lifecycle hooks, 5-tab Dual-Identity `<StudioShort> Hub` Side-Pane MCP App, 7 studio skills, 7 dynamic workflow skills, and 4 live Layer 2 `stack-*` skills).
- `templates/` — `templates/common/` (Schema v2 rules, Desk v2 ledgers + optional `01-References/` templates, storefront `README.md.tmpl`), `templates/stacks/` (10 dormant Layer 2 stack blueprints), `templates/baselines/` (Rust, TS & 15 `.vscode/` baselines), and `templates/automations/` (disabled-by-default Weekly Studio Pulse).
- `scripts/` — 100% Python 3 stdlib tooling (`foundry_lib.py`, `init-render.py`, `upgrade-foundry.py`, `sync-global-standards.py`, `audit-portfolio.py`, `check-sanitized.py`).
- `tests/` — Cross-OS `unittest` suite (including automated byte-budget & leak checks) run in GitHub Actions.

```bash
# Strict template/CI sanitization check (before initialization)
python3 scripts/check-sanitized.py

# User-mode check (after running /init locally)
python3 scripts/check-sanitized.py --user-mode

# Cross-OS unit & token-budget tests
python3 -B -m unittest discover -s tests -v
```

</details>

---

## 📄 License

**GNU General Public License v3.0 (GPLv3) + Scaffold Output Exception** — Copyright (c) 2026 **BornabeWylde**. See [LICENSE](./LICENSE) and [CHANGELOG.md](./CHANGELOG.md).

> [!NOTE]
> **Scaffold Output Exception:** Antigravity-Foundry itself is licensed under **GPLv3**. Every project you scaffold with Foundry—along with your local `foundry.config.json`, `registry/ecosystem.md`, and `.Development/` ledgers—belongs **100% to you under any license you choose** (MIT, GPLv3, Apache-2.0, or closed-source Proprietary).

---

<div align="center">
<sub>Independent community project by <strong>BornabeWylde</strong> (not affiliated with Google) · <a href="https://github.com/BornabeWylde">View all projects</a> · <a href="https://discord.gg/EmadSpC82h">Join our Discord</a></sub>
</div>
