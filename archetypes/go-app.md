# 🐹 Archetype: Cross-Platform Go CLI / TUI / Daemon / Service (`go-app`)

- **Best For:** Fast, single-binary cross-platform CLIs, TUIs (`bubbletea`), HTTP/gRPC backend services, system daemons, or container-native tools targeting Linux, Windows, and macOS.
- **Stack:** Go `1.24+` (modules + standard library first), `cobra` (CLI, or stdlib `flag` for simple tools), `log/slog` (structured logging), optional `bubbletea` + `lipgloss` (TUI), optional `net/http` / `chi` (API), `Podman`/`Docker` `Containerfile` for services.
- **Pre-Flight Tool Checks:** `go version`, `golangci-lint --version` *(optional)*, `podman`/`docker --version` *(if containerized service)*, `jq --version`. 
- **Tracked Skeleton:** `cmd/<bin>/main.go`, `internal/` (OS-agnostic domain core + `internal/diagnostics/`), `pkg/` *(only if intentionally exporting a public Go library)*, `go.mod`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `bin/`, `dist/`, `coverage.out`, `*.test`, `.env`, `.env.*` *(keep `.env.example` tracked)*.
- **Local Configs:** `cross-OS autoformat hook` (`gofmt -w` on touched `.go` files).
- **Install Target:** `~/.local/bin/<bin>` (Linux via `go build -o ~/.local/bin/<bin> ./cmd/<bin>`), or cross-compiled GitHub Release binaries (`GOOS`/`GOARCH`) + optional GHCR container image.
- **Domain Rule Key Points:**
  - **Core vs. Adapter Boundary (Pillar A):** Keep `internal/` domain logic OS-agnostic; isolate OS-specific code behind build tags (`_linux.go`, `_windows.go`, `_darwin.go`) and use `os.UserConfigDir()` / `os.UserCacheDir()` (XDG on Linux) instead of hardcoded `/home/...` paths.
  - **Idiomatic Go & Pillar F Hygiene:** Never ignore returned errors (`_ = ...` only with explicit *why* comment); wrap errors with `fmt.Errorf("...: %w", err)`; propagate `context.Context` for cancellation/timeouts; avoid bare `panic()` outside startup/tests; justify any `//nolint` inline.
  - **Full-Loop Self-Diagnostics & Zero-Leak Privacy (Pillars B & D):** Structured `log/slog` with bounded rotating state-dir writer, panic recovery into `last-crash.log`, read-only `--diagnostics` CLI flag (or `/diag` endpoint) that never mutates logs, and unit-tested `scrubSensitiveText()` redacting word-boundary hostnames, usernames/home paths, IPs/MACs, emails, hardware serials, and tokens/DB URLs; document exported boundaries with Go doc comments.
  - **Verification:** `gofmt -l .`, `go vet ./...`, `go test -race ./...`, and `golangci-lint run` *(if installed)*.
- **AGY IDE Profile:** `Go` *(create when needed)*.
