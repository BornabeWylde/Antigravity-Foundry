---
name: stack-kotlin-android
description: >-
  Layer 2 Kotlin, Jetpack Compose & KMP SSoT: Material 3 dynamic color,
  ViewModel + StateFlow UDF, Dispatchers.IO, zero runtime !!, secret airlocks,
  and scrubbed diagnostics. Load for Kotlin/Android.
---

# 🤖 Layer 2 Blueprint — Kotlin / Jetpack Compose / KMP (`stack-kotlin-android`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-kotlin-android/` when `/newproject` forges the first `android-kotlin` or KMP repository.*

## Toolchain & Layout
- **Stack:** Kotlin + Jetpack Compose + Material 3 + Gradle Kotlin DSL (`build.gradle.kts` + `gradle/libs.versions.toml`).
- **Layout:** `app/` for native Android, or `shared/` (OS-agnostic domain/state) + `composeApp/` for Kotlin Multiplatform (KMP).
- **Identifiers:** Lowercase `io.github.<github-handle>.<slug>` (no hyphens).

## Architecture, UI & Pillar F Guardrails
- **Unidirectional Data Flow:** Drive Compose UI from `ViewModel` + immutable `StateFlow` state. Keep disk, database, and network I/O on `Dispatchers.IO`—never block the main thread.
- **Material 3 & Accessibility:** Support dynamic color, edge-to-edge system bars, light/dark themes, and Android reduced-motion (`Settings.Global.ANIMATOR_DURATION_SCALE`) from Day 1. Follow `ui-ux` and `art-direction`.
- **Null Safety & Compiler Strictness:** Avoid runtime `!!` assertions; propagate typed results or sealed UI error states. Enable strict Kotlin compiler warnings and lint checks.

## Signing Airlock, Zero Telemetry & Diagnostics (Pillars B & D)
- **Secret Hygiene:** Never commit keystores (`*.jks`, `*.keystore`), passwords, API keys, or `google-services.json`. Keep local config in gitignored `local.properties` or OS keystore.
- **Zero Telemetry:** Never bundle silent analytics or crash-reporting SDKs that phone home.
- **Self-Diagnostics:** Maintain bounded rotating local logs, uncaught-exception capture into atomic `last-crash.log`, and a Settings **Copy / Save Diagnostics** screen routed through unit-tested `scrubSensitiveText()`.

## Verification Loop (Sandboxed Once Gradle Cache Warmed)
1. `./gradlew lint`
2. `./gradlew test`
3. `./gradlew assembleDebug`
