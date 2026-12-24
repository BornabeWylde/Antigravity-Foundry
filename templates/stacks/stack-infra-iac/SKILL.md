---
name: stack-infra-iac
description: >-
  Layer 2 Declarative Infra, Podman & IaC SSoT: rootless Quadlets/Compose,
  OpenTofu/Terraform, Ansible, SOPS/age secret airlocks, tflint/ansible-lint,
  and rollback plans. Load before editing IaC.
---

# 🏗️ Layer 2 Blueprint — Declarative Infra, Podman & IaC (`stack-infra-iac`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-infra-iac/` when `/newproject` forges the first `infra-iac` repository.*

## Toolchain & Layout
- **Targets:** **Rootless Podman Quadlets** (`quadlets/*.container`, `*.network`, `*.volume`) & **`compose.yaml`**, **OpenTofu / Terraform** (`modules/`, `envs/`), **Ansible** (`roles/`, `playbooks/`, `inventory/`), and **CI/CD Pipelines**.
- **Podman-First Portability (Pillar A):** Default to rootless `podman` / `podman compose` and systemd user Quadlets (`~/.config/containers/systemd/`), while keeping OCI `Containerfile` and `compose.yaml` standards-compliant across Linux distros.

## Determinism, Least Privilege & Linting Contracts (Pillar F)
- **Pin Everything:** Pin OCI images by version tag + `@sha256:` digest (never `:latest` in production), commit `.terraform.lock.hcl` provider hashes, and pin third-party GitHub Actions to full 40-char commit SHAs.
- **Container Hardening:** Declare explicit healthchecks, resource caps, read-only rootfs where feasible, `NoNewPrivileges=true`, and `--cap-drop=ALL` (adding back only minimal required capabilities).
- **Typed IaC & Idempotent Ansible:** Add `type`, `description`, and `validation {}` blocks to OpenTofu inputs; write idempotent Ansible tasks using fully qualified collection names (`ansible.builtin.*`) safe under `--check --diff`; guard helper scripts with `#!/usr/bin/env bash`, `set -euo pipefail`, and `shellcheck`.

## Zero-Secret Airlock, Rollback & Scrubbed Diagnostics (Pillars B & D)
- **Zero Tracked Secrets or State:** Always gitignore `.env`, `.env.*`, `*.tfstate*`, `.terraform/`, `*secret*.tfvars`, and unencrypted vault keys. Inject secrets solely via **Podman Secrets**, **systemd `LoadCredentialEncrypted`**, **SOPS + `age`**, or OIDC workload identity.
- **Reversible Operations:** Document an explicit rollback command/snapshot step for every stateful migration or firewall/network change; remind local host operators to verify a Btrfs/Limine (or VM/volume) snapshot before system-level cutovers.
- **Read-Only `scripts/diagnostics.sh` (`--diagnostics`):** Collect service/container health (`podman ps`, `systemctl --user status`, `journalctl --user --no-hostname -n 100`) strictly read-only through a tested zero-leak scrubber stripping tokens, DB URLs, passwords, emails, hostnames, usernames, and public/LAN IPs.

## Verification Loop (Sandboxed)
1. `yamllint .` & `shellcheck scripts/*.sh` & `shfmt -d scripts/`
2. `tofu fmt -check -recursive` & `tofu validate` & `tflint` *(when `*.tf` present)*
3. `ansible-lint` *(when playbooks/roles present)*
