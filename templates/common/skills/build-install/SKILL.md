---
name: build-install
description: >-
  Build {{PROJECT_NAME}} locally and install/refresh its local runtime artifacts
  on the developer host. Use when invoking /build-install.
---

# 🏗️ Workflow: Build & Local Install (`/build-install`)

## Purpose
Compile or bundle {{PROJECT_NAME}} cleanly inside the sandbox, then install only the target runtime artifacts onto the developer host.

## Execution Steps
1. State `[Stage: Build | Mode: install]`.
2. **Build (Sandboxed — `BypassSandbox: false`):**
   - {{BUILD_COMMANDS}}
3. **Pre-Install Adversarial & Daemon Safety Gate *(High-Risk OS/Host Layers)*:** Before the first live host install of any daemon, input/hardware tool, shell extension, or DB/auth layer, run a read-only adversarial Pass 4 + Pass 5 `/audit` (blocking I/O, fd flags, grab/ungrab lifecycle, error paths, teardown). For input (`EVIOCGRAB`)/HID/display daemons, require an independent-thread deadman watchdog and bounded foreground run (`env <APP>_AUTORELEASE_SECS=10 <bin> ...`) before `systemctl --user enable --now`.
4. **Install / Refresh Local Runtime (`BypassSandbox: true` ONLY for the single host install step if outside workspace):**
   - {{INSTALL_COMMANDS}}
5. **Report:** Confirm installed paths/versions; for input/HID/display daemons print a 1-line keyboard Recovery Command directly above one directory-safe launch or verification command prefixed with `cd "{{PROJECT_PATH}}" && ...`.
