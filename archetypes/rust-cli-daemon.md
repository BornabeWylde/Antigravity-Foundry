# ⚡ Archetype: Cross-Platform Rust CLI / TUI / Daemon (`rust-cli-daemon`)

- **Best For:** Blazing-fast terminal tools, TUIs (`ratatui`), system daemons, build helpers, or reusable Rust libraries intended for Linux, Windows, and macOS.
- **Stack:** Rust (`rustc 1.100+`), `clap` (CLI), optional `ratatui` + `crossterm` (TUI), optional `tokio` / `zbus` (daemon).
- **Pre-Flight Tool Checks:** `rustc --version`, `cargo --version`, `clang --version`, `jq`.
- **Tracked Skeleton:** `src/` (or `crates/<name>-core` + `crates/<name>-cli`), `tests/`, `.editorconfig`, `.gitignore`.
- **Local Configs:** `.cargo/config.toml` (`clang` + `-fuse-ld=lld` for Linux); formatting runs globally via `autoformat.py`.
- **Install Target:** `~/.local/bin/<bin>` (Linux), or Cargo/GitHub Release binaries for Windows/macOS.
- **Domain Rule Key Points:**
  - Strict separation of core logic (`lib.rs` / `*-core`) from CLI/arg parsing (`main.rs`) and OS-specific hooks (`#[cfg(target_os = ...)]`); build bottom-up (`*-core` + unit/`proptest` tests → adapter/CLI).
  - Zero warnings under `cargo clippy --all-targets -- -D warnings`, clean exit codes, `--json` output flag where useful for scripting.
  - Enforce Pillar F at compile time: `[workspace.lints.clippy]` (or `[lints.clippy]`) with `unwrap_used = "warn"`, `dbg_macro = "warn"`, `todo = "warn"`, `undocumented_unsafe_blocks = "warn"` + root `clippy.toml` (`allow-unwrap-in-tests = true`, `allow-expect-in-tests = true`).
  - Cross-platform path handling via `std::path::PathBuf` and `dirs`/`etcetera` (never hardcode `/home/...` or `/` separators in core logic).
  - **Fail-Safe & Verifiable Before Live (Daemons):** Handle `SIGTERM`/`SIGINT` teardown cleanly; daemons grabbing OS input (`EVIOCGRAB`), HID, or display state MUST ship an independent-thread deadman/autorelease watchdog and pass behavioral contract tests + adversarial Pass 4–5 `/audit` + bounded foreground smoke (`env <APP>_AUTORELEASE_SECS=10`) before enabling persistent services.
  - **Full-Loop Self-Diagnostics & Zero-Leak Privacy (Pillars B & D):** Bounded rotating logs in `$XDG_STATE_HOME/<app>/logs/` (or standard OS state dir), subsystem `INFO`/`WARN`/`ERROR` lifecycle events, atomic `last-crash.log` panic hook, headless read-only `--diagnostics` flag (never rotates logs or clears `last-crash.log`; works on corrupt config), and unit-tested `scrub_sensitive_text()`.
- **AGY IDE Profile:** `Rust GTK4` (already has `rust-analyzer` + TOML + LLDB) or dedicated `Rust Core`.
