---
name: stack-flutter
description: >-
  Layer 2 Flutter & Dart 3+ SSoT: OS-agnostic Dart domain layer, strict
  analysis_options, adaptive light/dark + reduced motion, and scrubbed crash
  diagnostics. Load before editing Flutter/Dart code.
---

# 📱 Layer 2 Blueprint — Flutter / Dart 3+ (`stack-flutter`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-flutter/` when `/newproject` forges the first Flutter mobile or cross-platform desktop repository.*

## Toolchain & Layout
- **Stack:** Flutter + Dart `3+`.
- **Core vs. Shell Boundary (Pillar A):** Isolate pure domain models, rules, and state management inside an OS-agnostic Dart layer separate from platform UI, method channels, and plugin adapters.
- **Platform Reality:** Build, test, and run Android and Linux Desktop locally on Linux; building/signing iOS `.ipa` binaries requires macOS + Xcode (or a macOS CI runner).

## Strict Analysis & Pillar F Guardrails
- Enable strict static typing in `analysis_options.yaml`:
  - `strict-casts: true`
  - `strict-inference: true`
  - `strict-raw-types: true`
- Avoid dynamic casts, empty `catch` blocks, and unguarded `!` null assertions on external/JSON data.
- Document public widgets, repositories, and state controllers concisely with `///` dartdoc.

## Visual Craft, Zero Telemetry & Diagnostics (Pillars B, C & D)
- **Adaptive Native UI:** Respect live OS dark/light theme, dynamic color tokens, `100–200ms` responsive transitions, and OS reduced-motion (`MediaQuery.disableAnimationsOf(context)`).
- **Zero Telemetry:** Never bundle third-party analytics or remote crash-reporting SDKs.
- **Self-Diagnostics:** Capture uncaught errors via `FlutterError.onError` and `PlatformDispatcher.instance.onError` into atomic `last-crash.log`, write bounded rotating local logs, and provide a Settings **Copy / Save Diagnostics** view routed through unit-tested `scrubSensitiveText()`.

## Verification Loop (Sandboxed)
1. `dart format --output=none --set-exit-if-changed .`
2. `flutter analyze`
3. `flutter test`
