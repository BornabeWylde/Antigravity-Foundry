---
name: stack-python
description: >-
  Layer 2 Python 3.12+ App/CLI/Automation SSoT: uv, src/ layout, PEP 484 +
  pyright/mypy --strict, ruff, pytest, platformdirs, and scrubbed rotating
  diagnostics. Load before editing Python projects.
---

# 🐍 Layer 2 Blueprint — Python App / CLI / Automation (`stack-python`)

*Dormant blueprint — promote into `standards/<standards_plugin_name>/skills/stack-python/` when `/newproject` forges the first `python-app` repository.*

## Toolchain & Layout
- **Runtime & Manager:** Python `3.12+` with **`uv`** (fast isolated venvs and lockfiles).
- **PEP 668 Airlock:** Never install `pip` packages globally onto the OS system Python.
- **Modern `src/` Layout:** Use `pyproject.toml`, `src/<pkg>/`, and `tests/` (avoid legacy `setup.py` or bare `requirements.txt` unless exporting for deployment).

## Typing Contracts & Pillar F Hygiene
- Enforce **PEP 484** type annotations on all public functions, methods, and boundary models (dataclasses or Pydantic for external I/O).
- Run strict static typechecking (`pyright` or `mypy --strict`) alongside formatting and linting.
- Order modules cleanly: Imports → Constants/Types → Public API → Core Logic → Private Helpers.
- Document public boundaries concisely; justify any `# type: ignore[...]` or `# noqa: ...` inline.

## Cross-Platform Paths, Diagnostics & Zero-Leak Privacy (Pillars A, B & D)
- Use `platformdirs` / XDG Base Directories for config, data, cache, and state paths—never hardcode `/home/...` or `/` separators.
- Write bounded rotating logs via `logging.handlers.RotatingFileHandler` under the OS state dir, plus atomic `last-crash.log` via `sys.excepthook`.
- Expose a headless read-only `--diagnostics` CLI flag (never rotates logs or clears `last-crash.log`).
- Route logs, crash reports, and bundles through unit-tested `scrub_sensitive_text()` (stripping case-insensitive word-boundary hostnames, usernames/home paths, IPv4/IPv6/MACs, emails, serials, and tokens/keys/DB URLs).

## Verification Loop (Sandboxed)
1. `uv run ruff check .`
2. `uv run ruff format --check .`
3. `uv run pyright` *(or `uv run mypy --strict src`)*
4. `uv run pytest`
