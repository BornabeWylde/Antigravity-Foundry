# 🧩 Foundry — Archetype Quick-Picker Matrix

Use this matrix during `/newproject` (or when comparing stacks) to pick the cleanest foundation across all **17 built-in archetypes** *(plus on-demand `stack-<slug>` synthesis for any unlisted stack via `search_web` + `context7`)*.

| Archetype | Target OS / Host | Primary Stack | AGY IDE Profile | Best For |
| :--- | :--- | :--- | :--- | :--- |
| [`web-ts.md`](./web-ts.md) | Browser / Server | TypeScript + Vite/React/Svelte/Astro/Next or Node/Bun | `Web & TS` | Web apps, PWAs, dashboards, REST/JSON APIs, headless TS servers & bots. |
| [`python-app.md`](./python-app.md) | Linux / macOS / Windows | Python 3.12+ (`uv`, `ruff`, `pytest`) | `Python` | CLI utilities, automation, data/AI pipelines, local tools. |
| [`rust-cli-daemon.md`](./rust-cli-daemon.md) | Linux / macOS / Windows | Rust (`clap`, `ratatui`, `tokio`/`zbus`) | `Rust` | Fast CLI tools, TUIs, background daemons, pure `*-core` libraries. |
| [`go-app.md`](./go-app.md) | Linux / macOS / Windows / Containers | Go 1.24+ (`cobra`, `slog`, `bubbletea`, `net/http`) | `Go` | Single-binary CLIs, TUIs, background daemons, HTTP/gRPC services. |
| [`cross-platform-desktop.md`](./cross-platform-desktop.md) | Linux + Windows + macOS | Tauri v2 / Rust `iced` or `Slint` / Flutter | `Web & TS` / `Rust` / `Mobile` | Native GUI apps shipping across Linux, Windows, and macOS. |
| [`rust-gtk4.md`](./rust-gtk4.md) | Linux Desktop (All Distros/DEs) | Rust + GTK4 / Libadwaita | `Rust GTK4` | Native Linux desktop apps, hardware daemons, audio/creative utilities. |
| [`gnome-shell-gjs.md`](./gnome-shell-gjs.md) | GNOME Shell Linux | GJS ESM + St/Clutter + optional Rust D-Bus | `GNOME Shell` | Top-bar hubs, GNOME Shell extensions, window/panel tools. |
| [`android-kotlin.md`](./android-kotlin.md) | Android | Kotlin + Jetpack Compose + Material 3 + Gradle | `Android` | Native Android phone, tablet, or Wear OS apps. |
| [`mobile-cross-platform.md`](./mobile-cross-platform.md) | Android + iOS | Flutter (Dart) or Kotlin/Compose Multiplatform | `Mobile` | Apps targeting both Android and iOS from one codebase. |
| [`browser-extension.md`](./browser-extension.md) | Chrome / Firefox / Edge | TypeScript + WXT/Vite + Manifest V3 | `Web & TS` | Cross-browser extensions, popups, side panels, content scripts. |
| [`godot-game.md`](./godot-game.md) | Multi-OS + Web/Mobile | Godot 4 (GDScript / optional Rust `gdext`) | `Godot` | 2D/3D indie games with physics, shaders, and multi-OS export. |
| [`lua-addon-mod.md`](./lua-addon-mod.md) | Game / Editor Hosts | Lua / Luau (`stylua`, `luacheck`/`selene`, `busted`, LuaLS) | `Lua & Mods` | WoW addons, Factorio mods, Roblox Luau, Neovim plugins, LÖVE2D games. |
| [`csharp-dotnet.md`](./csharp-dotnet.md) | Cross-OS / Game Hosts | C# & .NET 9/10 (`dotnet`, `CSharpier`, `xUnit`, Harmony) | `C# & .NET` | Unity/Godot C# games, Avalonia/ASP.NET apps, RimWorld/Stardew/Harmony mods. |
| [`cpp-native.md`](./cpp-native.md) | Cross-OS / Native Hosts | Modern C++20/23 (`CMake` + `Ninja`, `clang-tidy`, `Catch2`) | `C++ Native` | VST3/CLAP audio DSP plugins, Unreal Engine plugins, emulators, Vulkan/SDL3. |
| [`java-mod-jvm.md`](./java-mod-jvm.md) | Cross-OS / JVM Hosts | Java 21/25 LTS + Gradle (`@NullMarked`, Spotless, JUnit 5) | `Java & JVM` | Minecraft Fabric/NeoForge MultiLoader mods, Hytale mods, JVM apps. |
| [`infra-iac.md`](./infra-iac.md) | Linux / Cloud / Containers | Podman/Docker Compose & Quadlets, OpenTofu, Ansible, CI | `Infra & IaC` | Self-hosted stacks, declarative infrastructure, SOPS/age secret workflows. |
| [`agy-plugin-mcp.md`](./agy-plugin-mcp.md) | Google Antigravity (All OSes) | Antigravity Plugin (`plugin.json`, rules, skills, hooks, MCP) | `Default` / `Web & TS` / `Python` | Reusable Antigravity plugins, slash-command skills, hooks, and MCP Apps. |

> **Portability Tip:** Starting on one OS doesn't lock you in—split business logic into a pure OS-agnostic `*-core` module and keep OS/UI/host code isolated in thin adapters.
