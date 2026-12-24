---
name: stack-csharp-dotnet
description: >-
  Layer 2 C# & .NET 9/10 App, Unity, Godot & Harmony Mod SSoT: zero-Update-GC,
  Nullable + WarningsAsErrors, CSharpier/dotnet format, xUnit, and scrubbed
  diagnostics. Load before editing C# code.
---

# 🎯 Layer 2 Blueprint — C# & .NET Apps, Games & Mods (`stack-csharp-dotnet`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-csharp-dotnet/` when `/newproject` forges the first `csharp-dotnet` repository.*

## Toolchain & Layout
- **Targets:** **.NET 9/10** cross-platform apps (**Avalonia UI**, **ASP.NET Core**, CLIs), **Unity** (`Assets/<Project>/` with `.asmdef` assembly splits), **Godot 4 C#**, and **C# Game Mods** (**RimWorld** Harmony + XML Defs, **Stardew Valley** SMAPI `manifest.json`, **Terraria** tModLoader, **BepInEx/Harmony**).
- **Engine-Agnostic Core (Pillar A):** Keep domain rules, state, and serialization inside a pure `src/<App>.Core/` class library (`.asmdef` with `noEngineReferences: true` in Unity) so `dotnet test` runs in milliseconds without launching the engine or game host.

## Compiler Guardrails, Hot Paths & Harmony Hygiene (Pillar F)
- Enforce `<Nullable>enable</Nullable>`, `<ImplicitUsings>enable</ImplicitUsings>`, `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`, and `<AnalysisLevel>latest-recommended</AnalysisLevel>` via root `Directory.Build.props`.
- Document public APIs with `/// <summary>` and `<exception cref="...">` XML contracts; justify any `#pragma warning disable` inline with matching `#pragma warning restore`.
- **Unity / Game Loop Hot Paths:** Zero LINQ, boxing, string concatenation, `GetComponent` lookups, or closure allocations inside `Update()` / `FixedUpdate()` / audio callbacks; cache references and pool buffers.
- **Harmony Mod Safety:** Use unique Harmony IDs (`io.github.<github-handle>.<mod>`), prefer non-destructive `Prefix` / `Postfix` / `Transpiler` patches (never blind full-method overwrites unless unavoidable), and pair lifecycle hooks with `UnpatchAll(id)` teardown.

## Cross-OS Paths, Diagnostics & Zero-Leak Privacy (Pillars A, B & D)
- Resolve paths via XDG Base Directories on Linux / `Environment.SpecialFolder` on Windows & macOS (`Path.Combine`, never hardcoded `/` or `\` separators).
- Write bounded rotating logs + atomic `last-crash.log` (`AppDomain.CurrentDomain.UnhandledException` / `TaskScheduler.UnobservedTaskException`), expose headless `--diagnostics` (or in-game/mod-menu **Copy Diagnostics**), and route all outputs through unit-tested `ScrubSensitiveText()` (redacting OS usernames/paths, SteamIDs/auth tokens, hostnames, IPs, and serials).

## Verification Loop (Sandboxed)
1. `dotnet format --verify-no-changes` *(or `dotnet csharpier --check .`)*
2. `dotnet build --no-Incremental -warnaserror`
3. `dotnet test`
