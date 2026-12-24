#!/usr/bin/env python3
"""Antigravity global PostToolUse hook (write_file | edit_file) — Polyglot Autoformatter.

Pure Python 3 stdlib. Resolves project-local formatters upward from
`toolCall.args.Path` bounded strictly by `stdin["cwd"]` (never assuming the
hook process working directory is the workspace root). Always emits `{}` and
exits 0 (fail-open protojson contract).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

# --- Constants ---

SKIP_DIR_PARTS = {
    ".git",
    ".agents",
    ".Development",
    "node_modules",
    "target",
    ".venv",
    "dist",
    "build",
    ".svelte-kit",
    ".gradle",
    ".godot",
    ".output",
    ".wxt",
    ".terraform",
    "bin",
    "obj",
}
WEB_EXTS = {
    ".ts",
    ".tsx",
    ".mts",
    ".cts",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".svelte",
    ".vue",
    ".astro",
    ".css",
    ".scss",
    ".html",
    ".json",
}
EDITION_RE = re.compile(r'(?m)^\s*edition\s*=\s*"(\d{4})"')
FORMAT_TIMEOUT_SECS = 8


# --- Helpers ---


def _bounded_ancestors(target: Path, cwd_root: Path) -> list[Path]:
    """Return `[target.parent, ..., cwd_root]` bounded by `cwd_root`."""
    ancestors: list[Path] = []
    cur = target.parent
    while True:
        ancestors.append(cur)
        if cur == cwd_root or cur.parent == cur:
            break
        cur = cur.parent
    return ancestors


def _local_node_bin(directory: Path, name: str) -> Path | None:
    exe = f"{name}.cmd" if os.name == "nt" else name
    candidate = directory / "node_modules" / ".bin" / exe
    if candidate.is_file() and (os.name == "nt" or os.access(candidate, os.X_OK)):
        return candidate
    return None


def _local_venv_bin(directory: Path, name: str) -> Path | None:
    if os.name == "nt":
        candidate = directory / ".venv" / "Scripts" / f"{name}.exe"
    else:
        candidate = directory / ".venv" / "bin" / name
    if candidate.is_file() and (os.name == "nt" or os.access(candidate, os.X_OK)):
        return candidate
    return None


def _read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _resolve_rust(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    if shutil.which("rustfmt") is None:
        return None

    rfmt_dir: Path | None = None
    rfmt_has_edition = False
    for d in ancestors:
        for cfg_name in ("rustfmt.toml", ".rustfmt.toml"):
            cfg_path = d / cfg_name
            if cfg_path.is_file():
                rfmt_dir = d
                if EDITION_RE.search(_read_text_safe(cfg_path)):
                    rfmt_has_edition = True
                break
        if rfmt_dir is not None:
            break

    # Walk upward through Cargo.toml files so `edition.workspace = true`
    # inherits `[workspace.package] edition` from an ancestor workspace manifest.
    first_cargo_dir: Path | None = None
    cargo_edition: str | None = None
    for d in ancestors:
        cargo_path = d / "Cargo.toml"
        if not cargo_path.is_file():
            continue
        if first_cargo_dir is None:
            first_cargo_dir = d
        if cargo_edition is None:
            match = EDITION_RE.search(_read_text_safe(cargo_path))
            if match:
                cargo_edition = match.group(1)
                break

    if rfmt_dir is None and first_cargo_dir is None:
        return None

    run_cwd = rfmt_dir or first_cargo_dir
    if run_cwd is None:
        return None
    if rfmt_has_edition:
        return (["rustfmt", str(target)], run_cwd)
    edition = cargo_edition or "2024"
    return (["rustfmt", "--edition", edition, str(target)], run_cwd)


def _resolve_web(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    # Strictly project-local binaries only — never fall back to global prettier/biome.
    for d in ancestors:
        if (d / "biome.json").is_file() or (d / "biome.jsonc").is_file():
            biome_bin = _local_node_bin(d, "biome")
            if biome_bin is not None:
                return ([str(biome_bin), "format", "--write", str(target)], d)
        prettier_bin = _local_node_bin(d, "prettier")
        if prettier_bin is not None:
            return ([str(prettier_bin), "--write", "--ignore-unknown", str(target)], d)
    return None


def _resolve_python(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    ruff_cfg_dir: Path | None = None
    for d in ancestors:
        if (d / "ruff.toml").is_file() or (d / ".ruff.toml").is_file():
            ruff_cfg_dir = d
            break
        pyproject = d / "pyproject.toml"
        if pyproject.is_file() and "[tool.ruff" in _read_text_safe(pyproject):
            ruff_cfg_dir = d
            break
    if ruff_cfg_dir is None:
        return None

    ruff_cmd: str | None = None
    for d in ancestors:
        local_ruff = _local_venv_bin(d, "ruff")
        if local_ruff is not None:
            ruff_cmd = str(local_ruff)
            break
    if ruff_cmd is None:
        ruff_cmd = shutil.which("ruff")
    if ruff_cmd is None:
        return None
    return ([ruff_cmd, "format", str(target)], ruff_cfg_dir)


def _resolve_go(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    gofmt = shutil.which("gofmt")
    if gofmt is None:
        return None
    for d in ancestors:
        if (d / "go.mod").is_file():
            return ([gofmt, "-w", str(target)], d)
    return None


def _resolve_dart(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    dart = shutil.which("dart")
    if dart is None:
        return None
    for d in ancestors:
        if (d / "pubspec.yaml").is_file():
            return ([dart, "format", str(target)], d)
    return None


def _resolve_kotlin(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    ktlint = shutil.which("ktlint")
    if ktlint is None:
        return None
    for d in ancestors:
        if (d / "build.gradle.kts").is_file() or (d / "gradlew").is_file():
            return ([ktlint, "--format", str(target)], d)
    return None


def _resolve_gdscript(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    project_dir: Path | None = None
    for d in ancestors:
        if (d / "project.godot").is_file():
            project_dir = d
            break
    if project_dir is None:
        return None

    gdformat: str | None = None
    for d in ancestors:
        local_bin = _local_venv_bin(d, "gdformat")
        if local_bin is not None:
            gdformat = str(local_bin)
            break
    if gdformat is None:
        gdformat = shutil.which("gdformat")
    if gdformat is None:
        return None
    return ([gdformat, str(target)], project_dir)


def _resolve_lua(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    stylua = shutil.which("stylua")
    if stylua is None:
        return None
    for d in ancestors:
        if (d / "stylua.toml").is_file() or (d / ".stylua.toml").is_file():
            return ([stylua, str(target)], d)
    return None


def _resolve_cpp(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    clang_format = shutil.which("clang-format")
    if clang_format is None:
        return None
    for d in ancestors:
        if (d / ".clang-format").is_file():
            return ([clang_format, "-i", str(target)], d)
    return None


def _resolve_opentofu(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    fmt_bin = shutil.which("tofu") or shutil.which("terraform")
    if fmt_bin is None:
        return None
    for d in ancestors:
        if (d / ".terraform.lock.hcl").is_file() or any(d.glob("*.tf")):
            return ([fmt_bin, "fmt", str(target)], d)
    return None


def _resolve_formatter(target: Path, ancestors: list[Path]) -> tuple[list[str], Path] | None:
    suffix = target.suffix.lower()
    if suffix == ".rs":
        return _resolve_rust(target, ancestors)
    if suffix in WEB_EXTS:
        return _resolve_web(target, ancestors)
    if suffix in (".py", ".pyi"):
        return _resolve_python(target, ancestors)
    if suffix == ".go":
        return _resolve_go(target, ancestors)
    if suffix == ".dart":
        return _resolve_dart(target, ancestors)
    if suffix in (".kt", ".kts"):
        return _resolve_kotlin(target, ancestors)
    if suffix == ".gd":
        return _resolve_gdscript(target, ancestors)
    if suffix in (".lua", ".luau"):
        return _resolve_lua(target, ancestors)
    if suffix in (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"):
        return _resolve_cpp(target, ancestors)
    if suffix in (".tf", ".tfvars"):
        return _resolve_opentofu(target, ancestors)
    return None


# --- Public API ---


def format_from_payload(data: dict[str, Any]) -> bool:
    """Run a project-local formatter for a PostToolUse payload.

    Returns True when a formatter command was invoked, False when skipped.
    """
    if data.get("error"):
        return False

    raw_cwd = str(data.get("cwd") or "").strip()
    if not raw_cwd:
        ws_paths = data.get("workspacePaths")
        if isinstance(ws_paths, list) and ws_paths:
            raw_cwd = str(ws_paths[0] or "").strip()
    if not raw_cwd:
        return False

    args = (data.get("toolCall") or {}).get("args") or {}
    raw_path = str(args.get("Path") or args.get("path") or "").strip()
    if not raw_path:
        return False

    cwd_root = Path(raw_cwd).expanduser().resolve()
    raw_target = Path(raw_path).expanduser()
    target = (raw_target if raw_target.is_absolute() else (cwd_root / raw_target)).resolve()

    if not target.is_file() or target.name.endswith(".tmpl"):
        return False
    try:
        rel = target.relative_to(cwd_root)
    except ValueError:
        return False
    if any(part in SKIP_DIR_PARTS for part in rel.parts):
        return False

    ancestors = _bounded_ancestors(target, cwd_root)
    resolved = _resolve_formatter(target, ancestors)
    if resolved is None:
        return False

    cmd, run_cwd = resolved
    subprocess.run(
        cmd,
        cwd=str(run_cwd),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=FORMAT_TIMEOUT_SECS,
        check=False,
    )
    return True


def main() -> int:
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        if isinstance(data, dict):
            format_from_payload(data)
    except Exception:
        # Fail-open: formatting hooks must never break agent tool calls.
        pass
    sys.stdout.write("{}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
