# 🎮 Archetype: 2D / 3D Game (`godot-game`)

- **Best For:** Dedicated 2D or 3D indie games with physics, tilemaps, shaders, audio mixing, and one-click export to Linux, Windows, macOS, Android, and Web.
- **Stack:** **Godot 4.x** + **GDScript** (fast iteration, clean scene tree) with optional **Rust (`gdext`)** for heavy simulation later.
- **Pre-Flight Tool Checks:** `godot --version`, Vulkan/GPU driver check (verify GPU/display driver rendering).
- **Tracked Skeleton:** `project/` (`scenes/`, `scripts/`, `assets/`, `shaders/`), `data/ASSETS_LICENSE.md` (strict provenance log!), `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `.godot/`, `export/`, `*.import` cache notes (track `*.import` per Godot docs, ignore `.godot/`!), `export_presets.cfg` if containing signing keys.
- **Domain Rule Key Points:**
  - Scene composition over god-scripts; typed GDScript (`var speed: float = 200.0`).
  - **Asset Provenance Law:** Log every external, CC0, font, audio, or AI-generated asset in `data/ASSETS_LICENSE.md` before commit. Never bundle copyrighted IP.
  - Fixed-timestep physics (`_physics_process`) separate from visuals (`_process`); keep input actions abstracted in Input Map for keyboard + gamepad support.
  - **Crafted Art & Style Anchor (`art-direction`, Pillar C):** Route crisp UI/tokens/cards through `librsvg`-safe SVGs (`render-contact-sheet.py` + `scour --enable-id-stripping=false`) and rich backgrounds/textures through optimized 2× WebP/PNG (`image-generator` with a locked per-project **Style Anchor** prompt & hero reference).
  - **Fluid Motion, Audio & Accessibility (`ui-ux` + `art-direction`):** Drive `dt`-independent spring physics from `_process(delta)`, physical lift/tilt/contact shadows, `30–50ms` staggered cascades, tactile micro-foley with rising streak pitch + an always-visible 1-click **Mute** toggle, silent "show, don't tell" tutorials, and a Reduced Motion option.
  - **Full-Loop Diagnostics, Zero-Leak & Strict Typing (Pillars B, D & F):** Maintain bounded `user://logs/` + `last-crash.log` + in-game **Copy / Save Diagnostics** routed through `scrub_sensitive_text()` (stripping OS usernames, home paths, hostnames, IPs, and hardware serials); enable strict GDScript static-type warnings-as-errors (`untyped_declaration = 2`) and Rust `[workspace.lints.clippy]` + `clippy.toml` if `gdext` is used.
- **AGY IDE Profile:** `Godot`.
