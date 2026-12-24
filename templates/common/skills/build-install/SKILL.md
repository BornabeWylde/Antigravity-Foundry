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
3. **Install / Refresh Local Runtime (`BypassSandbox: true` ONLY for the single host install step if outside workspace):**
   - {{INSTALL_COMMANDS}}
4. **Report:** Confirm installed paths/versions and provide one directory-safe launch or verification command prefixed with `cd "{{PROJECT_PATH}}" && ...`.
