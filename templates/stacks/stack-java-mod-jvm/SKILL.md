---
name: stack-java-mod-jvm
description: >-
  Layer 2 Java 21/25 LTS & Minecraft/Hytale Mod SSoT: Fabric/NeoForge
  MultiLoader, surgical Mixins, Gradle Toolchains, -Xlint:all + @NullMarked,
  Spotless, and JUnit 5. Load before editing Java/mods.
---

# ☕ Layer 2 Blueprint — Java 21/25 LTS & JVM Mods (`stack-java-mod-jvm`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-java-mod-jvm/` when `/newproject` forges the first `java-mod-jvm` repository.*

## Toolchain & Layout
- **Targets:** **Minecraft Mods** (**Fabric** `fabric.mod.json` & **NeoForge** `META-INF/neoforge.mods.toml` — single-loader or MultiLoader `common/` + `fabric/` + `neoforge/`), **Hytale Server/Client Mods & Plugins**, and cross-OS **Java 21/25 LTS** applications.
- **Reproducible Gradle Spine:** Commit the Gradle Wrapper (`./gradlew`), centralize dependencies in `gradle/libs.versions.toml`, pin Java Toolchains (`JavaLanguageVersion.of(21)`), and keep pure game rules/math in loader-free packages testable via headless **JUnit 5** without booting the game client.

## Type Nullability, Mixin Hygiene & Tick Performance (Pillar F)
- Enable `-Xlint:all -Werror`, **JSpecify `@NullMarked`** packages (with ErrorProne / NullAway where supported), **Spotless** deterministic formatting, and concise Javadoc (`@throws`) on public APIs.
- **Surgical Mixin & Sidedness Laws (Minecraft / JVM Mods):**
  - Prefer official Fabric/NeoForge events first; when Mixins are required, use surgical `@Inject` or MixinExtras `@WrapOperation` — avoid destructive `@Overwrite` and fragile `@Redirect` that break modpack compatibility.
  - **Dedicated Server Airlock:** Never reference client-only rendering/input classes (`net.minecraft.client.*`) from common or server-loaded classes (`NoClassDefFoundError` crash on dedicated servers).
  - **Main-Tick Budget (`< 50ms` / 20 TPS):** Never perform blocking HTTP, SQLite/disk I/O, or heavy world scans synchronously on the server or render tick; run work on a bounded `CompletableFuture` executor and marshal state mutations back onto the main-thread executor.

## Diagnostics, Provenance & Zero-Leak Privacy (Pillars B, C & D)
- Track all textures, models, Blockbench assets, and sounds in `data/ASSETS_LICENSE.md`.
- Expose a read-only `/<modid> diag` command (or `--diagnostics` CLI flag) writing/copying bounded scrubbed diagnostics routed through unit-tested `ScrubSensitiveText` (redacting Minecraft/Hytale session tokens, auth headers, OS usernames/home paths, hostnames, and player IPs).

## Verification Loop (Sandboxed)
1. `./gradlew spotlessCheck`
2. `./gradlew check` *(compiles with `-Xlint:all`, validates Mixin/mod metadata, and runs JUnit 5 tests)*
