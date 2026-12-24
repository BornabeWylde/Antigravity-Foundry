---
name: new-feature
description: >-
  Plan, scope, and vet a new {{PROJECT_NAME}} feature or epic from
  .Development/TODO.md before implementation. Use when starting a new feature
  or invoking /new-feature.
---

# 🚀 Workflow: New Feature Planning (`/new-feature`)

## Purpose
Guide a new {{PROJECT_NAME}} feature or epic from `.Development/TODO.md` through scoped architectural vetting, portability checks, and cross-project compatibility checks before requesting `/approve` or **Proceed**.

## Execution Steps
1. **Stage Declaration & Grounding:**
   - State `[Stage: Plan | Mode: feature]`.
   - Read `.Development/TODO.md` (`## 🚀 Now` first, then top of `### 📦 Product-Epics`) if the feature wasn't named explicitly.
   - If the feature touches UI screens/controls, read **`ui-ux`**; if it touches SVG icons/artwork, `image-generator` assets, or motion/game-feel/micro-foley, read **`art-direction`**.
2. **Scoped Architectural Vetting (one step / 1–2 focused questions at a time):**
   - Clarify only what is not already locked:
     1. **UX & Surface:** Which screen, view, command, or API boundary is involved?
     2. **Portability & Compatibility:** Does it stay distro/DE/GPU-portable (avoiding developer-machine-only assumptions) and compatible with sibling projects listed in `{{STANDARDS_PLUGIN}}`?
     3. **State, Zero-Leak Privacy & Full-Loop Diagnostics:** What config/state changes, what `INFO`/`WARN`/`ERROR` lifecycle logs and read-only `--diagnostics` / Copy & Save surfaces apply (Pillar B), and confirm never-gather-first + `scrub_sensitive_text()` unit tests (Pillar D).
     4. **Dependencies:** Confirm zero new dependencies are needed, or justify any proposed dependency upfront.
     5. **Layered Build Order & Verification:** Plan strictly bottom-up (core logic + unit/property tests → OS/API adapter → UI/UX → polish), proving one vertical slice end-to-end before expanding scope or polishing UI.
3. **Ground Truth Verification:**
   - Check `.agents/rules/architecture.md` to reuse existing canonical hubs (Thin Core / Hub-on-Second-Consumer).
   - Verify exact dependency versions and APIs in local manifests/lockfiles.
4. **Proposal Output & Co-Designer Elevation:**
   - Before `/approve` on user-facing features, UX, visuals, or games, pitch **1–3 concrete Top-Studio Elevations** from the end-user's first 10 seconds tagged **`Now (High-Leverage Polish)`** vs. **`Later (Park in TODO.md)`**.
   - For changes touching ≥ 3 files (or new systems), create a **uniquely named** plan artifact (`implementation_plan_{slug}.md`) with `RequestFeedback: true` so the **Proceed** button renders.
   - Reserve `.Development/03-Planning/Brainstorm-*.md` strictly for multi-epic brainstorming.
   - Stop and wait for **Proceed** (or `/approve`) before touching application code.
