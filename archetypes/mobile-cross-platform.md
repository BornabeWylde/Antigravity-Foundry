# 📱 Archetype: Cross-Platform Mobile (`mobile-cross-platform`)

- **Best For:** Mobile apps targeting **both Android and iOS** (and optionally Desktop/Web) from one shared codebase.
- **Stack Decision Guide (pick in Beat 2):**
  - **Flutter (Dart):** Fastest path to polished Android + iOS + Desktop UIs with hot reload and huge widget ecosystem.
  - **Kotlin Multiplatform / Compose Multiplatform:** Best if you love Kotlin/Android-first ergonomics and want shared business logic + UI.
- **Pre-Flight Tool Checks:** `flutter doctor` / `dart --version` (Flutter), or `java -version` + `adb` (KMP).
- **Honest Platform Caveat:** **Building/signing actual iOS `.ipa` binaries requires macOS + Xcode** (or a cloud CI runner like GitHub Actions macOS). On Linux or Windows you can build, test, and run Android + Linux Desktop locally immediately.
- **Tracked Skeleton:** `lib/` + `android/` + `ios/` + `test/` (Flutter), or `composeApp/` + `shared/` (KMP), `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `.dart_tool/`, `build/`, `.gradle/`, `local.properties`, `ios/Pods/`, `*.jks`, `*.keystore`.
- **Domain Rule Key Points:**
  - **Core vs. Platform Shell (Pillar A):** Isolate pure domain/state logic in `shared/` (KMP) or an OS-agnostic Dart domain layer separate from platform UI/plugin adapters.
  - **Full-Loop Diagnostics & Zero-Leak Privacy (Pillars B & D):** Zero silent telemetry; maintain bounded rotating local logs, crash capture (`last-crash.log`), and Settings **Copy / Save Diagnostics** routed through unit-tested `scrubSensitiveText()`.
  - **Visual Craft & Motion (`ui-ux` + `art-direction`, Pillar C):** Respect native dark/light + dynamic tokens, crisp vector assets, `100–200ms` responsive transitions, and OS reduced-motion preferences.
  - **Compiler Guardrails (Pillar F):** Enable Dart `strict-casts`, `strict-inference`, and `strict-raw-types` in `analysis_options.yaml` (Flutter) or strict Kotlin compiler warnings / zero runtime `!!` (KMP).
- **AGY IDE Profile:** `Mobile` (Flutter/Dart or Android/Kotlin).
