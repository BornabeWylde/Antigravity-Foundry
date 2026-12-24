# 🧰 Foundry — Canonical Tooling & IDE Baselines (`templates/baselines/`)

Copy-ready compiler, linter, formatter, and per-stack `.vscode/` baselines paired with Foundry's Layer 2 `stack-*` skills (`4` live + `10` dormant + on-demand Unknown-Stack synthesis).

## 🗺️ Archetype → Stack Standard & Baseline Mapping

| Archetype | Layer 2 `stack-*` Skill(s) | Compiler / Tooling Baseline(s) | `.vscode/` Baseline |
| :--- | :--- | :--- | :--- |
| `rust-gtk4` | `stack-rust-core` + `stack-rust-gtk4` *(live)* | `rust/{clippy,workspace-lints,cargo-config,rustfmt}.toml` | `vscode/rust-gtk4/` |
| `rust-cli-daemon` | `stack-rust-core` *(live)* | `rust/{clippy,workspace-lints,cargo-config,rustfmt}.toml` | `vscode/rust-core/` |
| `gnome-shell-gjs` | `stack-gnome-gjs` *(+ `stack-rust-core` if `daemon/`)* *(live)* | `rust/*.toml` *(if `daemon/`)* | `vscode/gnome-gjs/` |
| `web-ts` | `stack-web-ts` *(live)* | `ts/tsconfig.base.json` | `vscode/web-ts/` |
| `browser-extension` | `stack-web-ts` *(live)* | `ts/tsconfig.base.json` | `vscode/web-ts/` |
| `cross-platform-desktop` | `stack-rust-core` + `stack-web-ts` *(Tauri)* / `stack-flutter` *(dormant)* | `rust/*.toml` + `ts/tsconfig.base.json` | `vscode/web-ts/` or `rust-core/` or `flutter/` |
| `python-app` | `templates/stacks/stack-python/` *(dormant)* | `pyproject.toml` (`uv`, `ruff`, `pyright`) | `vscode/python/` |
| `go-app` | `templates/stacks/stack-go/` *(dormant)* | `go.mod` (`gofmt`, `go vet`, `golangci-lint`) | `vscode/go/` |
| `android-kotlin` | `templates/stacks/stack-kotlin-android/` *(dormant)* | `libs.versions.toml` + Gradle Kotlin DSL | `vscode/kotlin-android/` |
| `mobile-cross-platform` | `stack-flutter` or `stack-kotlin-android` *(dormant)* | `analysis_options.yaml` or `libs.versions.toml` | `vscode/flutter/` or `kotlin-android/` |
| `godot-game` | `templates/stacks/stack-godot/` *(dormant)* | `project.godot` (`untyped_declaration = 2`) | `vscode/godot/` |
| `lua-addon-mod` | `templates/stacks/stack-lua-addon-mod/` *(dormant)* | `.luarc.json`, `stylua.toml`, `.luacheckrc` / `selene.toml` | `vscode/lua-addon-mod/` |
| `csharp-dotnet` | `templates/stacks/stack-csharp-dotnet/` *(dormant)* | `Directory.Build.props` (`Nullable`, `TreatWarningsAsErrors`) | `vscode/csharp-dotnet/` |
| `cpp-native` | `templates/stacks/stack-cpp-native/` *(dormant)* | `CMakePresets.json`, `.clang-format`, `.clang-tidy` | `vscode/cpp-native/` |
| `java-mod-jvm` | `templates/stacks/stack-java-mod-jvm/` *(dormant)* | `libs.versions.toml`, `-Xlint:all`, `@NullMarked`, Spotless | `vscode/java-mod-jvm/` |
| `infra-iac` | `templates/stacks/stack-infra-iac/` *(dormant)* | `.yamllint.yml`, `tofu validate`/`tflint`, `ansible-lint`, `shellcheck` | `vscode/infra-iac/` |
| `agy-plugin-mcp` | *(none — Antigravity plugin / MCP App)* | `plugin.json`, `hooks.json` | `vscode/default/` |
| *(Unlisted stack)* | `stack-<slug>` *(synthesized on demand via `/newproject`)* | Modern strict formatter/linter/test baseline (`search_web` + `context7`) | `vscode/<slug>/` *(auto-mapped by `foundry_lib.py`)* |

> **Gitignore Reminder:** `.cargo/config.toml` and `.vscode/` stay **gitignored** in every repository; `clippy.toml`, `rustfmt.toml`, `Cargo.toml` lints, `tsconfig.json`, `.luarc.json`, `stylua.toml`, `Directory.Build.props`, `.clang-format`, `.clang-tidy`, and `libs.versions.toml` are **tracked**.
