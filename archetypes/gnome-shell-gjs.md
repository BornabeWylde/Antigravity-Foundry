# 🧩 Archetype: GNOME Shell 51+ Extension (`gnome-shell-gjs`)

- **Best For:** Top-bar hubs, panel popovers, notifications/calendar replacements, window managers, and shell UX extensions.
- **Stack:** Pure GJS `1.90+` ESM (`.js`), `St`/`Clutter`, native Shell CSS, Libadwaita `1.10` `prefs.js`, optional Phase 2+ local Rust D-Bus helper (`zbus`, `systemd --user`) for network/heavy work.
- **Pre-Flight Tool Checks:** `gnome-shell --version`, `gjs --version`, `gnome-extensions`, `glib-compile-schemas`, `jq`, `/usr/lib/mutter-devkit`.
- **Tracked Skeleton:** `extension/` (`metadata.json`, `extension.js`, `prefs.js`, `stylesheet.css`, `schemas/`, `ui/`), optional `daemon/`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `*.shell-extension.zip`, `extension/schemas/gschemas.compiled`, `/daemon/target/`.
- **Install Target:** `gnome-extensions pack` → `~/.local/share/gnome-shell/extensions/<slug>@<github-handle>.github.io/`.
- **Domain Rule Key Points (Critical Reality Checks):**
  - **No CSS custom properties (`var(--*)`):** GNOME Shell 51's `libst-51.so` (`libcroco`) only supports `-st-accent-color` / `-st-accent-fg-color`. Reuse native Shell classes for theme & Dark/Light support.
  - **Blur My Shell compatibility:** Mount on native `PopupMenu` / `popup-menu-content` without opaque backdrop hacks.
  - **Strict `enable()` / `disable()` symmetry:** Disconnect every signal, remove every `GLib.Source`, destroy/null every actor, and restore hidden stock UI (e.g., `dateMenu`) cleanly on lock screen / disable.
  - **ESM separation:** Never import Shell-only modules (`St`, `Clutter`, `Main`) into `prefs.js`, or `Gtk`/`Adw` into `extension.js`.
  - **Testing:** Always use isolated `dbus-run-session gnome-shell --devkit --wayland` (never restart the live session).
  - **Full-Loop Diagnostics & Zero-Leak Privacy (Pillars B & D):** Bounded rotating/ring-buffer logs + read-only diagnostics export in `prefs.js` (`Copy` + `Save`) routed through unit-tested `scrubSensitiveText()` (never log raw emails, calendar entries, window titles, tokens, or hostnames; use `journalctl --no-hostname`).
  - **Visuals, Motion & Contracts (Pillars C & F):** Validate symbolic SVGs via `render-contact-sheet.py` (`scour --enable-id-stripping=false`); honor `org.gnome.desktop.interface enable-animations` reduced-motion; enforce JSDoc boundary contracts + ESLint (and `[workspace.lints.clippy]` + `clippy.toml` when optional Rust `daemon/` is present).
- **Useful Upstream Clones (`<clones_root>`):** `gnome-shell`, `blur-my-shell`.
- **AGY IDE Profile:** `GNOME Shell`.
