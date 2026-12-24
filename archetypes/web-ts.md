# 🌐 Archetype: Web App / Full-Stack / API (`web-ts`)

- **Best For:** Modern browser apps, dashboards, landing/docs sites, SPAs, full-stack web apps, JSON/REST/WebSocket APIs, or headless Node/TS servers & Discord bots.
- **Stack Decision Guide (pick in Beat 2):**
  - **Frontend:** TypeScript + **Vite** + React or Svelte (or Astro for docs/content sites; Next.js/SvelteKit if SSR/full-stack).
  - **Backend (if needed):** Rust (`axum`), Node/Bun (`hono` / `fastify`), headless Node/TS services & Discord bots (`Podman`/`Docker`/systemd + SQLite), or serverless edge functions.
  - **Package Manager:** `pnpm` or `bun` (faster, cleaner lockfiles than raw `npm`).
- **Pre-Flight Tool Checks:** `node --version`, `pnpm --version`, `bun --version`, `npm --version`.
- **Tracked Skeleton:** `src/`, `public/`, `index.html`, `package.json`, `tsconfig.json`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `node_modules/`, `dist/`, `build/`, `.next/`, `.svelte-kit/`, `.env`, `.env.*` (keep `.env.example` tracked).
- **Domain Rule Key Points:**
  - Strict TypeScript (`"strict": true` and `"noUncheckedIndexedAccess": true` in `tsconfig.json`), zero `any` on public boundaries.
  - Accessible semantic HTML, keyboard navigation, responsive layout, clean light/dark theme tokens.
  - Never expose server API keys/secrets to client bundles; scan edits with `scan-secrets-edit.py`.
  - Verify with typecheck (`tsc --noEmit`), lint/format (`biome` or `eslint`+`prettier`), unit tests (`vitest`), and production build.
  - **Full-Loop Diagnostics & Zero-Leak Privacy (Pillars B & D):** Maintain bounded rotating logs (`5–10 MiB` for servers/bots; ring buffer for PWAs), crash capture, and read-only `/diag` or UI **Copy / Save Diagnostics** routed through unit-tested `scrubSensitiveText()` (redacting word-boundary hostnames, home paths, IPs/MACs, emails, JWTs/cookies/webhooks/API keys/DB URLs; never log raw user messages or credentials).
  - **Visual Craft & Motion (`ui-ux` + `art-direction`, Pillar C):** Follow Material 3 Expressive (Web/PWA) or structured card components (bots), validate SVGs via `render-contact-sheet.py` and optimize raster assets to 2× WebP, keep utility transitions `100–200ms`, and honor CSS `prefers-reduced-motion`.
- **AGY IDE Profile:** `Web & TS`.
