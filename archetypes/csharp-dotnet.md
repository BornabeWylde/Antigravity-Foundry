# 🎯 Archetype: C# & .NET App, Unity/Godot Game & Harmony Mod (`csharp-dotnet`)

- **Best For:** Cross-OS `.NET 9/10` desktop/server apps (**Avalonia UI**, **ASP.NET Core**), **Unity** games/tools, **Godot 4 C#** games, and C# game mods (**RimWorld**, **Stardew Valley SMAPI**, **Terraria tModLoader**, **BepInEx/Harmony**).
- **Stack:** **C# 13 / .NET 9+** (`Directory.Build.props` strict analyzers + `Nullable`) + **CSharpier / `dotnet format`** + **xUnit / NUnit (`dotnet test`)**.
- **Pre-Flight Tool Checks:** `dotnet --info`, `dotnet --list-sdks`.
- **Tracked Skeleton:** `Directory.Build.props`, `<App>.slnx` *(or `.sln`)*, `src/<App>.Core/` (engine-free class library), `src/<App>/` *(or `Assets/<App>/` `.asmdef` / `ModEntry.cs`)*, `tests/<App>.Core.Tests/`, `data/ASSETS_LICENSE.md` *(for games/mods)*, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `bin/`, `obj/`, `[Ll]ibrary/`, `[Tt]emp/`, `[Ll]ogs/`, `UserSettings/`, `.vs/`, `*.user`, `packages/`, `.env`.
- **Domain Rule Key Points:**
  - Keep core domain rules and serialization in an engine-free `<App>.Core` assembly (`noEngineReferences: true` `.asmdef` in Unity) tested headlessly via `dotnet test`.
  - Enforce `<Nullable>enable</Nullable>`, `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`, and `<AnalysisLevel>latest-recommended</AnalysisLevel>` in `Directory.Build.props` + `///` XML boundary docs.
  - **Hot-Path & Harmony Discipline:** Zero per-frame LINQ, boxing, or closure GC allocations inside Unity/Godot `Update()` loops; in Harmony mods, use unique IDs (`io.github.<github-handle>.<mod>`), non-destructive `Prefix`/`Postfix`/`Transpiler` patches, and clean `UnpatchAll(id)` teardown.
  - **Full-Loop Diagnostics & Zero-Leak (Pillars A, B & D):** Use cross-OS XDG / `SpecialFolder` paths, bounded rotating logs + `last-crash.log`, read-only `--diagnostics` / mod-menu **Copy Diagnostics**, and unit-tested `ScrubSensitiveText()` (stripping OS usernames/paths, SteamIDs/tokens, hostnames, and IPs).
- **AGY IDE Profile:** `C# & .NET`.
