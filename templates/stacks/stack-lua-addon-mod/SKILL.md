---
name: stack-lua-addon-mod
description: >-
  Layer 2 Lua & Luau Addon/Mod/Game SSoT: WoW taint safety, Neovim lua/,
  Factorio deterministic storage, Roblox --!strict, LÖVE2D, LuaLS, stylua,
  luacheck, and busted. Load before editing Lua/Luau.
---

# 🌙 Layer 2 Blueprint — Lua & Luau Addons, Mods & Games (`stack-lua-addon-mod`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-lua-addon-mod/` when `/newproject` forges the first `lua-addon-mod` repository.*

## Toolchain & Host Targets
- **Targets:** **World of Warcraft Addons** (`.toc` multi-flavor interface IDs, `SavedVariables`, `LibStub`/Ace3), **Neovim Plugins** (`lua/<pkg>/`, lazy `setup(opts)`), **Factorio Mods** (`info.json`, `data.lua`/`control.lua`), **Roblox Luau** (`--!strict`, Rojo `default.project.json`), and **LÖVE2D Games** (`conf.lua`, `main.lua`, `data/ASSETS_LICENSE.md`).
- **Core Separation (Pillar A):** Isolate pure state, math, and parsing tables in host-free `core/` Lua modules so `busted` unit tests run headless under standard `lua`/`luajit` without booting the game client.

## Type Contracts, Taint & Determinism Guardrails (Pillar F)
- **LuaLS & Strict Luau:** Configure `.luarc.json` (`diagnostics.globals` scoped strictly to the target host: `vim`, `love`, `game`/`script`, or WoW APIs) and annotate public boundaries with **`---@param` / `---@return` / `---@class` EmmyLua/LuaLS** contracts (or `--!strict` native type annotations in Roblox Luau).
- **Host Safety Laws:**
  - *WoW:* Guard protected frames behind `InCombatLockdown()`; never pollute `_G` (scope state to addon namespace table `local _, ns = ...`; hook securely via `hooksecurefunc`).
  - *Factorio:* Store mutable state exclusively in `storage` (never top-level upvalues that desync multiplayer save/load) and never call non-deterministic `os.time` / raw `math.random` in simulation ticks.
  - *Roblox:* Never trust client `RemoteEvent` / `RemoteFunction` payloads on the server without strict runtime schema and ownership checks.
  - *LÖVE2D:* Drive movement/springs with `dt` in `love.update(dt)` and log third-party art/audio in `data/ASSETS_LICENSE.md`.

## Sandboxed Diagnostics & Zero-Leak Privacy (Pillars B & D)
- Adapt Pillar B idiomatically to sandboxed mod hosts: maintain a bounded in-memory ring buffer (`SavedVariables` + copyable `/<addon> diag` dialog in WoW; `helpers.write_file` in Factorio; `love.filesystem` `logs/` in LÖVE2D; `vim.fn.stdpath("state")` in Neovim).
- Route all diagnostic exports through unit-tested `scrub_sensitive_text()` (redacting RealID/BattleTag/account tokens, OS usernames/home paths, hostnames, IPs, and webhooks).

## Verification Loop (Sandboxed)
1. `stylua --check .`
2. `luacheck .` *(or `selene .` for Roblox Luau)*
3. `lua-language-server --check .` *(when installed)*
4. `busted` *(headless pure-core & scrubber unit tests)*
