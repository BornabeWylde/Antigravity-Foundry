# 🌙 Archetype: Lua / Luau Game Addon, Mod & Plugin (`lua-addon-mod`)

- **Best For:** World of Warcraft addons (`.toc` / Ace3), Factorio mods (`info.json`), Roblox Luau experiences (`--!strict` / Rojo), LÖVE2D indie games (`conf.lua`), and Neovim plugins (`lua/<pkg>/`).
- **Stack:** Lua `5.1`–`5.4` / LuaJIT / **Luau** + **LuaLS (`lua-language-server`)** + **`stylua`** + **`luacheck`** (or **`selene`** for Luau) + **`busted`** headless unit tests.
- **Pre-Flight Tool Checks:** `stylua --version`, `lua-language-server --version`, `luacheck --version` *(or `selene --version`)*, `busted --version` *(or `love --version` / `nvim --version`)*.
- **Tracked Skeleton:** `.luarc.json`, `stylua.toml`, `.luacheckrc` *(or `selene.toml`)*, `core/` (host-free pure Lua logic), host entry (`<Addon>.toc`, `info.json`, `default.project.json`, `conf.lua`, or `lua/<pkg>/init.lua`), `tests/`, `data/ASSETS_LICENSE.md` *(if art/audio bundled)*, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `SavedVariables/`, `.rojo/`, `*.rbxlx.lock`, `dist/`, `release/`, `.luacov`, `.env`.
- **Domain Rule Key Points:**
  - Isolate pure math, parsing, and state logic inside host-free `core/` tables so `busted` runs headless in milliseconds without booting WoW, Factorio, Roblox Studio, or LÖVE2D.
  - Annotate all module boundaries with **`---@param` / `---@return` / `---@class` EmmyLua/LuaLS** contracts (or `--!strict` in Luau) and scope host globals cleanly in `.luarc.json`.
  - **Host-Specific Safety:** Respect `InCombatLockdown()` & `hooksecurefunc` taint rules in WoW (zero `_G` leaks); keep mutable Factorio state inside deterministic `storage`; validate every Roblox `RemoteEvent` payload on the server; drive LÖVE2D motion via `dt` and log assets in `data/ASSETS_LICENSE.md`.
  - **Sandboxed Diagnostics & Zero-Leak (Pillars B & D):** Maintain a bounded ring buffer (`/<addon> diag` copyable export or host state-dir log) routed through unit-tested `scrub_sensitive_text()` (stripping BattleTags/account tokens, OS usernames/paths, hostnames, IPs, and webhooks).
- **AGY IDE Profile:** `Lua & Mods`.
