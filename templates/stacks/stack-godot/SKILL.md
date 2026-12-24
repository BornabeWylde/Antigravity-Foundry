---
name: stack-godot
description: >-
  Layer 2 Godot 4.x Game SSoT: strict typed GDScript, optional Rust gdext,
  dt-independent springs, ASSETS_LICENSE.md provenance, mute/reduced-motion,
  and scrubbed diagnostics. Load for Godot games.
---

# 🎮 Layer 2 Blueprint — Godot 4.x Game (`stack-godot`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-godot/` when `/newproject` forges the first `godot-game` repository.*

## Toolchain & Layout
- **Stack:** Godot `4.x` + strictly typed **GDScript** (optional Rust **`gdext`** for heavy simulation—pair with `stack-rust-core` lints).
- **Layout:** `project/` (`scenes/`, `scripts/`, `assets/`, `shaders/`) and tracked `data/ASSETS_LICENSE.md`. Track `*.import` files per Godot conventions; ignore `.godot/` and `export/`.

## Scene Architecture & Strict GDScript (Pillar F)
- Prefer focused scene composition over monolithic god-scripts.
- Enforce static types everywhere (`var speed: float = 200.0`) and enable strict GDScript warnings-as-errors (`untyped_declaration = 2`).
- **Fixed vs. Visual Loop:** Run simulation/physics inside `_physics_process(delta)` and drive visual juice / `dt`-independent springs inside `_process(delta)`.
- Abstract keyboard and gamepad bindings through Godot's Input Map (never hardcode raw keycodes in gameplay logic).

## Asset Provenance, Art Direction & Game Feel (Pillar C)
- **Asset Provenance Law:** Log every external, CC0, font, audio, or AI-generated asset in `data/ASSETS_LICENSE.md` before committing. Never bundle copyrighted IP.
- Load **`art-direction`** and lock a per-project **Golden Anchor** style prompt. Use `librsvg`-safe SVGs (`render-contact-sheet.py` + `scour --enable-id-stripping=false`) for crisp UI/tokens/cards and optimized 2× WebP/PNG textures for rich backgrounds.
- Support `30–50ms` staggered cascades, tactile micro-foley with an always-visible 1-click **Mute** toggle, silent "show, don't tell" onboarding, and an accessible **Reduced Motion** option.

## Diagnostics & Zero-Leak Privacy (Pillars B & D)
- Maintain bounded logs under `user://logs/` plus atomic `last-crash.log`.
- Expose an in-game **Copy / Save Diagnostics** panel routed through unit-tested `scrub_sensitive_text()` (redacting OS usernames, home paths, hostnames, IPs, and hardware serials).
- Test rendering explicitly on Linux Wayland + Vulkan/OpenGL drivers without locking out AMD/Intel/Mesa GPUs.
