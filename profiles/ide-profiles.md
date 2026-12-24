# 🖥️ Antigravity IDE Profiles & Extension Catalog

> **Important Scope Note:** Named Antigravity IDE profiles live in Antigravity's **global** user config, not inside individual project folders. Foundry scaffolds per-project `.vscode/settings.json` + `.vscode/extensions.json` from `templates/baselines/vscode/<profile>/`, then matches you to an existing profile—or gives you the exact 3-step recipe below.

---

## 📋 Profile Registry (`15` Profiles)

| Profile Name | Baseline Folder | Archetypes Using It | Recommended Extension IDs |
| :--- | :--- | :--- | :--- |
| **`Default`** | `vscode/default` | Foundry, `agy-plugin-mcp`, docs | Universal base (4): `editorconfig.editorconfig`, `pkief.material-icon-theme`, `usernamehw.errorlens`, `bierner.markdown-preview-github-styles` |
| **`Web & TS`** | `vscode/web-ts` | `web-ts`, `browser-extension`, `cross-platform-desktop` (Tauri) | 4 universal + `dbaeumer.vscode-eslint`, `esbenp.prettier-vscode`, `svelte.svelte-vscode`, `bradlc.vscode-tailwindcss` |
| **`Python`** | `vscode/python` | `python-app`, Python MCP servers | 4 universal + `ms-python.python`, `charliermarsh.ruff`, `tamasfe.even-better-toml` |
| **`Rust`** | `vscode/rust-core` | `rust-cli-daemon`, `cross-platform-desktop` (Slint/`iced`) | 4 universal + `rust-lang.rust-analyzer`, `tamasfe.even-better-toml`, `fill-labs.dependi`, `vadimcn.vscode-lldb` |
| **`Rust GTK4`** | `vscode/rust-gtk4` | `rust-gtk4` | `Rust` profile + `redhat.vscode-xml` |
| **`GNOME Shell`** | `vscode/gnome-gjs` | `gnome-shell-gjs` | 4 universal + `rust-lang.rust-analyzer`, `tamasfe.even-better-toml`, `redhat.vscode-xml`, `dbaeumer.vscode-eslint` |
| **`Go`** | `vscode/go` | `go-app` | 4 universal + `golang.go` |
| **`Android`** | `vscode/kotlin-android` | `android-kotlin`, `mobile-cross-platform` (KMP) | 4 universal + `fwcd.kotlin`, `mathiasfrohlich.kotlin`, `vscjava.vscode-gradle` |
| **`Mobile`** | `vscode/flutter` | `mobile-cross-platform` (Flutter) | 4 universal + `dart-code.flutter`, `dart-code.dart-code` |
| **`Godot`** | `vscode/godot` | `godot-game` | 4 universal + `geequlim.godot-tools`, `rust-lang.rust-analyzer` *(if `gdext`)* |
| **`Lua & Mods`** | `vscode/lua-addon-mod` | `lua-addon-mod` | 4 universal + `sumneko.lua`, `johnnymorganz.stylua` |
| **`C# & .NET`** | `vscode/csharp-dotnet` | `csharp-dotnet` | 4 universal + `ms-dotnettools.csdevkit`, `csharpier.csharpier-vscode` |
| **`C++ Native`** | `vscode/cpp-native` | `cpp-native` | 4 universal + `llvm-vs-code-extensions.vscode-clangd`, `ms-vscode.cmake-tools`, `vadimcn.vscode-lldb` |
| **`Java & JVM`** | `vscode/java-mod-jvm` | `java-mod-jvm` | 4 universal + `redhat.java`, `vscjava.vscode-gradle`, `vscjava.vscode-java-debug`, `vscjava.vscode-java-test` |
| **`Infra & IaC`** | `vscode/infra-iac` | `infra-iac` | 4 universal + `redhat.vscode-yaml`, `opentofu.vscode-opentofu`, `redhat.ansible`, `timonwong.shellcheck` |

---

## 🛠️ Quick Profile Setup Recipe (When Spinning Up a New Profile)

1. In Antigravity IDE, press `Ctrl+Shift+P` (`Cmd+Shift+P` on macOS) → **`Profiles: New Profile`** and name it cleanly.
2. Under **Contents → Source**, set the top 5 rows (`Settings`, `Keyboard Shortcuts`, `Tasks`, `MCP Servers`, `Snippets`) to **`Default`** so only **`Extensions`** stays profile-specific.
3. Install the profile's extensions and assign workspaces via **Add Folder**.
