# 🏗️ Archetype: Declarative Infra, Podman Quadlets & IaC (`infra-iac`)

- **Best For:** Self-hosted & cloud infrastructure stacks using **rootless Podman Quadlets / `compose.yaml`**, **OpenTofu / Terraform**, **Ansible** roles/playbooks, and hardened **CI/CD automation**.
- **Stack:** **Rootless Podman** + **OpenTofu (`tofu` + `tflint`)** + **Ansible (`ansible-lint`)** + **Bash (`shellcheck` + `shfmt`)** + **`yamllint`**.
- **Pre-Flight Tool Checks:** `podman --version`, `tofu --version` *(optional)*, `ansible-lint --version` *(optional)*, `shellcheck --version`, `yamllint --version`.
- **Tracked Skeleton:** `quadlets/` *(or `compose.yaml`)*, `infra/` (`*.tf` or `playbooks/` + `roles/`), `scripts/diagnostics.sh`, `.yamllint.yml`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `.env`, `.env.*`, `*.tfstate`, `*.tfstate.*`, `.terraform/`, `*secret*.tfvars`, `*.pem`, `*.key`, `.vault_pass*`, `inventory/host_vars/*secret*`.
- **Domain Rule Key Points:**
  - **Podman-First & Pinned Supply Chain:** Default to rootless `podman` / systemd user Quadlets; pin container images by version + `@sha256:` digest (never `:latest`), lock OpenTofu providers, pin GitHub Actions to full 40-char commit SHAs, and harden containers (`--cap-drop=ALL`, `NoNewPrivileges=true`, healthchecks).
  - **Typed & Idempotent IaC (Pillar F):** Validate OpenTofu variables with `type` + `validation {}`, use FQCNs (`ansible.builtin.*`) safe under `--check --diff`, and lint all scripts with `shellcheck` (`set -euo pipefail`).
  - **Zero-Secret & Rollback Airlock (Pillars B & D):** Never commit plaintext secrets or `.tfstate`; use Podman Secrets, systemd encrypted credentials, or SOPS/`age`. Document an explicit rollback step for every stateful change and expose read-only `scripts/diagnostics.sh` (`journalctl --user --no-hostname`) routed through a zero-leak scrubber.
- **AGY IDE Profile:** `Infra & IaC`.
