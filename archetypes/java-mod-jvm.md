# ☕ Archetype: Java 21/25 LTS & Minecraft / Hytale JVM Mod (`java-mod-jvm`)

- **Best For:** **Minecraft Fabric & NeoForge mods** (single-loader or MultiLoader `common/` + `fabric/` + `neoforge/`), **Hytale mods & server plugins**, and portable **Java 21/25 LTS** services/tools.
- **Stack:** **Java 21+ LTS** + **Gradle Wrapper (`./gradlew` + `libs.versions.toml` + Toolchains)** + **`-Xlint:all` & JSpecify `@NullMarked`** + **Spotless** + **JUnit 5**.
- **Pre-Flight Tool Checks:** `java --version`, `javac --version`, `gradle --version` *(for initial wrapper generation if needed)*.
- **Tracked Skeleton:** `gradlew`, `gradlew.bat`, `gradle/wrapper/`, `gradle/libs.versions.toml`, `settings.gradle.kts`, `build.gradle.kts`, `common/src/main/java/` + `common/src/test/java/` *(or `src/main/java/` + `src/test/java/`)*, `data/ASSETS_LICENSE.md` *(for textures/models/audio)*, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `.gradle/`, `build/`, `run/`, `out/`, `.idea/`, `logs/`, `crash-reports/`, `local.properties`, `.env`.
- **Domain Rule Key Points:**
  - Isolate pure game rules/registries in loader-free core packages so `./gradlew check` runs headless **JUnit 5** tests without launching Minecraft/Hytale.
  - **Mixin & Dedicated-Server Hygiene:** Prefer loader events first, then surgical `@Inject` / `@WrapOperation` (avoid brittle `@Overwrite`/`@Redirect`); never import client-only classes (`net.minecraft.client.*`) in common/server paths; offload HTTP/disk I/O off the 50ms main server/render tick via `CompletableFuture`.
  - Enforce `-Xlint:all`, `@NullMarked` nullability contracts, Javadoc `@throws`, Spotless formatting, and `data/ASSETS_LICENSE.md` asset provenance.
  - **Scrubbed Diagnostics (Pillars B & D):** Expose read-only `/<modid> diag` (or `--diagnostics`) routed through unit-tested `ScrubSensitiveText` (stripping session tokens, auth headers, OS usernames/paths, hostnames, and player IPs).
- **AGY IDE Profile:** `Java & JVM Mods`.
