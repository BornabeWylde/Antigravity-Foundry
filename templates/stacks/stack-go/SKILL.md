---
name: stack-go
description: >-
  Layer 2 Go 1.24+ CLI, TUI, Daemon & Service SSoT: cmd/internal layout, OS
  build tags, %w error wrapping, context, log/slog scrubbed diagnostics, and
  race-checked tests. Load before editing Go code.
---

# 🐹 Layer 2 Blueprint — Go CLI / TUI / Daemon / Service (`stack-go`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-go/` when `/newproject` forges the first `go-app` repository.*

## Toolchain & Layout
- **Runtime:** Go `1.24+` (modules + standard library first; optional `cobra`, `bubbletea`/`lipgloss`, `chi`).
- **Layout:** `cmd/<bin>/main.go`, OS-agnostic `internal/` (including `internal/diagnostics/`), and `pkg/` only when intentionally exporting a public library.
- **Containers:** Use rootless **`podman`** (`Containerfile`) for containerized services.

## Core vs. OS Adapter Boundary (Pillar A)
- Keep domain logic under `internal/` strictly OS-agnostic.
- Isolate OS-specific behavior behind build-tagged files (`_linux.go`, `_windows.go`, `_darwin.go`).
- Use `os.UserConfigDir()` and `os.UserCacheDir()` (XDG on Linux) instead of hardcoded `/home/...` paths.

## Idiomatic Go & Pillar F Hygiene
- **Never Ignore Errors:** Check every returned `error`; use `_ = ...` only with an explicit *why* comment.
- **Wrap & Propagate:** Wrap errors with `fmt.Errorf("context: %w", err)` and thread `context.Context` through cancellable or I/O-bound paths.
- **No Bare `panic()`:** Reserve `panic()` strictly for impossible startup/test invariants.
- **Contracts & Suppressions:** Write crisp Go doc comments on exported symbols; justify any `//nolint:... // reason` inline.

## Full-Loop Self-Diagnostics & Zero-Leak Privacy (Pillars B & D)
- Use `log/slog` with a bounded rotating state-dir writer and panic recovery into atomic `last-crash.log`.
- Expose a headless read-only `--diagnostics` flag (or `/diag` endpoint) that never mutates logs or clears `last-crash.log`.
- Route all log/bundle output through unit-tested `scrubSensitiveText()` (word-boundary hostnames, usernames/home paths, IPs/MACs, emails, hardware serials, and tokens/keys/DB URLs).

## Verification Loop (Sandboxed)
1. `test -z "$(gofmt -l .)"`
2. `go vet ./...`
3. `go test -race ./...`
4. `golangci-lint run` *(when installed)*
