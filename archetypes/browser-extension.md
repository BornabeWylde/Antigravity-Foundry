# 🧩 Archetype: Cross-Browser Extension — Manifest V3 (`browser-extension`)

- **Best For:** Cross-browser extensions (Chrome, Firefox, Edge, Brave, Vivaldi) using Manifest V3 — popups, side panels, content scripts, background service workers/event pages, DevTools panels, or browser productivity tools.
- **Stack:** TypeScript (`"strict": true`, `"noUncheckedIndexedAccess": true`) + **WXT** *(recommended modern MV3 framework with multi-browser manifest generation & HMR)* or Vite (`@crxjs/vite-plugin` / `vite-plugin-web-extension`) + `webextension-polyfill` (or WXT's built-in `browser.*` wrapper) + Svelte/React/Preact/vanilla UI + `pnpm`.
- **Pre-Flight Tool Checks:** `node --version`, `pnpm --version`, `jq --version`, `zip --version` *(optional: `web-ext --version` for Firefox linting/signing)*.
- **Tracked Skeleton:** `entrypoints/` (or `src/{background,content,popup,options}`), `public/icons/` (scalable SVG + exported PNGs 16/32/48/128), `wxt.config.ts` (or manifest templates), `package.json`, `tsconfig.json`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `node_modules/`, `.output/`, `.wxt/`, `dist/`, `web-ext-artifacts/`, `*.xpi`, `*.crx`, `*.zip`, `.env`, `.env.*` *(keep `.env.example` tracked)*.
- **Local Configs:** `cross-OS autoformat hook` (`prettier` / `biome` on touched `.ts`/`.tsx`/`.svelte`/`.json`/`.css`).
- **Distribution Path:** GitHub Releases (`vX.Y.Z` tags → packaged `.zip`/`.xpi` artifacts) → Chrome Web Store, Firefox Add-ons (AMO), Edge Add-ons.
- **Domain Rule Key Points:**
  - **Cross-Browser MV3 Parity:** Use `browser.*` promise APIs (never Chrome-only `chrome.*` callbacks without polyfill); handle Chromium `service_worker` vs. Firefox `background.scripts` & `browser_specific_settings.gecko.id` cleanly via build targets.
  - **Least-Privilege Permissions & Privacy (Pillar D):** Request minimal `permissions` and `host_permissions` (prefer `activeTab` + `optional_permissions` over `<all_urls>`); strict MV3 CSP (zero `eval`, zero remote-hosted code); zero silent telemetry.
  - **State, Visuals & Zero-Leak Diagnostics (Pillars B, C & D):** Persist state in `browser.storage.local` / `sync` (never rely on volatile service-worker globals, which sleep after ~30s); validate scalable SVG icons via `render-contact-sheet.py` before exporting `16/32/48/128` PNGs and honor `prefers-reduced-motion`; expose bounded ring-buffer logs + read-only **Copy / Save Diagnostics** in popup/options routed through unit-tested `scrubSensitiveText()` (stripping hostnames, home paths, IPs, emails, URLs/query tokens, cookies, and auth headers).
  - **Verification:** `pnpm typecheck` (`tsc --noEmit`), lint/format, `vitest` unit tests, dual-target build (`chrome` + `firefox`), and `jq empty` on generated `manifest.json`.
- **AGY IDE Profile:** `Web & TS` .
