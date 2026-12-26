# 🦀 Archetype: Native Linux Desktop App (`rust-gtk4`)

- **Best For:** Fast, native GTK4/Libadwaita Linux desktop apps (all distros & DEs; Wayland & X11), hardware utilities, daemons (`uinput` / `hidraw` / audio), and local-first tools.
- **Stack:** Rust (`rustc 1.100+`) + GTK4 `4.24` / Libadwaita `1.10` (`gtk4`, `adw`, `gio`, `glib`).
- **Pre-Flight Tool Checks:** `rustc --version`, `cargo --version`, `clang --version`, `pkg-config --modversion gtk4 libadwaita-1`, `desktop-file-validate`, `appstreamcli --version`, `rsvg-convert --version`, `scour --version`.
- **Tracked Skeleton:** `crates/` (split `*-core`, optional `*d` daemon, `*-gui`), `data/` (`.desktop`, `.service`, `.rules`, `.metainfo.xml`, `ASSETS_LICENSE.md` if media-heavy), `.editorconfig`, `.gitignore`.
- **Local Configs:** `.cargo/config.toml` (`clang` + `-fuse-ld=lld`), `.vscode/` (`rust-lang.rust-analyzer`, `tamasfe.even-better-toml`, `vadimcn.vscode-lldb`, `fill-labs.dependi`, `redhat.vscode-xml`); formatting runs globally via `autoformat.py`.
- **Install Targets:** `~/.local/bin/<bin>`, `~/.local/share/applications/<app-id>.desktop`, `~/.config/systemd/user/<daemon>.service` (if daemon).
- **Domain Rule Key Points:**
  - Zero warnings under `cargo clippy --all-targets -- -D warnings` + `rustfmt`.
  - Enforce Pillar F at compile time: workspace `[workspace.lints.clippy]` (`unwrap_used = "warn"`, `dbg_macro = "warn"`, `todo = "warn"`, `undocumented_unsafe_blocks = "warn"`, inherited via `[lints] workspace = true`) + root `clippy.toml` (`allow-unwrap-in-tests = true`, `allow-expect-in-tests = true`).
  - Build bottom-up (`*-core` + unit/`proptest` tests → daemon/OS adapter → GTK4 UI → polish); avoid `.unwrap()`/`.expect()` on fallible runtime paths.
  - Defer GUI workspace dependencies (`gtk4`, `libadwaita`, and any shared GTK4/Adw chrome crate) to Layer 3 when `*-gui` is created rather than pre-declaring them in root `[workspace.dependencies]` on Day 1 so Layer 1–2 builds stay free of `unused_workspace_dependencies` warnings.
  - Libadwaita 1.x modern widgets only (`adw::NavigationSplitView`, `adw::PreferencesDialog`, `adw::AlertDialog`, `adw::ToastOverlay`).
  - `glib::clone!` weak refs; never block the GLib main loop.
  - Pure Wayland hygiene (HiDPI, keyboard shortcuts, `uinput` instead of `xdotool`); when an optional `*d` daemon grabs OS input (`EVIOCGRAB`), HID, or display state, require an independent-thread deadman/autorelease watchdog + bounded foreground smoke + adversarial Pass 4–5 `/audit` before enabling persistent services.
  - Asset validators: `gtk4-builder-tool`, `desktop-file-validate`, `appstreamcli`, `glib-compile-schemas`.
  - **Full-Loop Self-Diagnostics & Zero-Leak Privacy (Pillars B & D):** Bounded rotating logs in `$XDG_STATE_HOME/<app>/logs/` (split `daemon.log` + `gui.log` + `.prev.log`), subsystem `INFO`/`WARN`/`ERROR` lifecycle logging, atomic panic capture to `last-crash.log` with next-launch toast, headless read-only `--diagnostics` + in-app **Logs & Diagnostics** (`Copy` + `Save`), and unit-tested `scrub_sensitive_text()` (never gather raw user content/serials; `journalctl --no-hostname`).
  - **Visual Craft & Motion (`ui-ux` + `art-direction`, Pillar C):** Respect Freedesktop dark/light & accent portals (`@accent_bg_color`); validate scalable `<app-id>.svg` and symbolic SVGs via closed-loop `render-contact-sheet.py` + `scour --enable-id-stripping=false`; use `100–200ms` silent critically-damped curves for utilities (or frame-clock `dt`-independent springs + micro-foley + 1-click **Mute** for games) and honor `gtk-enable-animations` reduced-motion.
- **AGY IDE Profile:** `Rust GTK4` .
