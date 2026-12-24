# 🖥️ Archetype: Cross-Platform Desktop GUI (`cross-platform-desktop`)

- **Best For:** Desktop apps you want to ship natively on **Linux + Windows + macOS** from one codebase.
- **Stack Decision Guide (pick in Beat 2):**
  - **Tauri v2 (Recommended for rich UIs):** Rust backend + lightweight native webview (TypeScript + Svelte/React + Tailwind). Tiny binaries vs Electron, native menus/tray, strong ecosystem.
  - **Slint or `iced` (Recommended for 100% pure Rust):** GPU-rendered native Rust GUI with zero webview/JS toolchain.
  - **Flutter Desktop (Recommended if also targeting Android/iOS):** Single Dart codebase across desktop + mobile.
- **Pre-Flight Tool Checks:** `rustc`, `node`/`pnpm`/`bun` (if Tauri), `flutter doctor` (if Flutter), `webkit2gtk-4.1` (if Tauri on Linux).
- **Tracked Skeleton:** `crates/<slug>-core/` (pure OS-agnostic logic) + UI layer (`src/` + `src-tauri/`, or `crates/<slug>-ui/`, or `lib/`), `.editorconfig`, `.gitignore`.
- **Domain Rule Key Points:**
  - Keep OS-specific integrations (autostart, tray, hotkeys, notifications, permissions) behind clean trait adapters (`cfg(target_os)`).
  - Verify Wayland compatibility explicitly on Linux (especially global shortcuts, window positioning, WebKitGTK rendering quirks).
  - Include OS-conditional CI/packaging plan (`AppImage`/Flatpak, `.msi`/`.exe`, `.dmg`) in `TODO.md`.
  - **Compiler-Enforced Guardrails (Pillar F):** Configure Rust `[workspace.lints.clippy]` (`unwrap_used`, `dbg_macro`, `todo`, `undocumented_unsafe_blocks`) + root `clippy.toml` (`allow-unwrap-in-tests = true`, `allow-expect-in-tests = true`), and TypeScript `"strict": true` + `"noUncheckedIndexedAccess": true` (Tauri webview).
  - **Full-Loop Self-Diagnostics & Zero-Leak Privacy (Pillars B & D):** Bounded rotating logs in OS state dirs (`XDG` / `Application Support` / `%LOCALAPPDATA%`), atomic `last-crash.log`, read-only `--diagnostics` + GUI `Copy`/`Save`, and unit-tested `scrub_sensitive_text()`.
  - **Native Platform Clothes & Art (`ui-ux` + `art-direction`, Pillar C):** Respect live OS dark/light + accent tokens, validate SVGs via `render-contact-sheet.py` (`scour --enable-id-stripping=false`), keep utility motion within `100–200ms`, and honor `prefers-reduced-motion`.
- **AGY IDE Profile:** `Web & TS` (Tauri), `Rust GTK4` (Slint/`iced`), or `Mobile` (Flutter) — see `profiles/ide-profiles.md`.
