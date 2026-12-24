# 🤖 Archetype: Native Android App (`android-kotlin`)

- **Best For:** Modern native Android phone, tablet, or Wear OS apps.
- **Stack:** Kotlin + Jetpack Compose + Material 3 + Gradle Kotlin DSL (`build.gradle.kts`, Version Catalog `libs.versions.toml`).
- **Pre-Flight Tool Checks:** `java -version`, `adb version`, `ANDROID_HOME` / Android SDK location, Android Studio / emulator availability.
- **Tracked Skeleton:** `app/`, `gradle/libs.versions.toml`, `settings.gradle.kts`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `.gradle/`, `build/`, `app/build/`, `local.properties`, `*.jks`, `*.keystore`, `google-services.json` (secrets!).
- **Identifiers:** Application ID `io.github.<github-handle>.<slug>` (lowercase, no hyphens—underscores or concatenated).
- **Domain Rule Key Points (Critical Reality Checks):**
  - Material 3 dynamic color + edge-to-edge system bars + dark/light support from Day 1.
  - Strict unidirectional data flow (`ViewModel` + `StateFlow` + Compose UI); zero blocking disk/network calls on main thread (`Dispatchers.IO`).
  - **Signing & Secret Hygiene:** Never commit keystores (`.jks`), passwords, API keys, or `google-services.json`. Store local secrets in gitignored `local.properties` or OS keyring.
  - Validate with `./gradlew lint`, `./gradlew test`, `./gradlew assembleDebug` inside sandbox (once Gradle cache is warmed).
  - **Full-Loop Diagnostics & Zero-Leak Privacy (Pillars B & D):** Zero silent telemetry/analytics SDKs; maintain bounded local rotating logs, uncaught-exception `last-crash.log`, and Settings **Copy / Save Diagnostics** routed through unit-tested `scrubSensitiveText()`.
  - **Visuals, Motion & Compiler Guardrails (Pillars C & F):** Follow Material 3 Expressive (`ui-ux`), validate vector icons/SVGs via `art-direction`, respect Android reduced-motion (`ANIMATOR_DURATION_SCALE`), and avoid runtime `!!` (enable strict Kotlin compiler warnings / lint checks).
  - Prefer user-scoped SDK installations and remind the user to back up system state before installing heavy system-wide SDK packages or emulator images.
- **AGY IDE Profile:** `Android`.
