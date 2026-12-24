# 🐍 Archetype: Python App / CLI / Automation / AI (`python-app`)

- **Best For:** Fast automation scripts, data/AI pipelines, scrapers, local APIs (`FastAPI`), or rapid prototypes.
- **Stack:** Python `3.12+` + **`uv`** (fast venv/dependency manager, zero global `pip` pollution) + **`ruff`** (lint + format) + **`pytest`**.
- **Pre-Flight Tool Checks:** `python3 --version`, `uv --version`, `ruff --version`, `pytest --version`.
- **Tracked Skeleton:** `pyproject.toml`, `src/<pkg>/`, `tests/`, `.editorconfig`, `.gitignore`.
- **Ignore Extras:** `.venv/`, `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.ruff_cache/`, `dist/`, `.env`, `.env.*`.
- **Domain Rule Key Points:**
  - Modern `src/` layout with `pyproject.toml` (never legacy `setup.py` or bare `requirements.txt` unless exporting for deployment).
  - Type hints on all public functions/classes; clean dataclasses / Pydantic models for external I/O.
  - Verify with `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pytest`.
  - **Cross-Platform Paths & Zero-Leak Diagnostics (Pillars A, B & D):** Use XDG / `platformdirs` paths (never hardcode `/home/...`), bounded `RotatingFileHandler` logs + `last-crash.log`, read-only `--diagnostics` CLI flag, and unit-tested `scrub_sensitive_text()`.
  - **Strict Typing Contracts (Pillar F):** Enforce PEP 484 annotations across boundaries and verify with strict static typechecking (`pyright` or `mypy --strict`) alongside `ruff` and `pytest`.
  - Never install pip packages globally onto your OS system Python (PEP 668).
- **AGY IDE Profile:** `Python`.
