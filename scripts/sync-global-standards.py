#!/usr/bin/env python3
"""Cross-OS global Antigravity standards plugin validator & atomic SHA-256 sync."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from foundry_lib import (
    ALLOWED_PLUGIN_KEYS,
    MAX_RULE_BYTES,
    atomic_write_bytes,
    atomic_write_text,
    build_upgrade_bundle,
    expand_path,
    format_ecosystem_matrix,
    get_foundry_root,
    load_config,
)

ECOSYSTEM_HEADING = "## 🗺️ 4. Studio Ecosystem & Compatibility Matrix"


def _sha256_hex(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_source(src_dir: Path) -> tuple[dict[str, Any], int]:
    plugin_json_path = src_dir / "plugin.json"
    agents_md_path = src_dir / "rules" / "AGENTS.md"
    if not plugin_json_path.is_file() or not agents_md_path.is_file():
        raise FileNotFoundError(f"Missing required plugin.json or rules/AGENTS.md under {src_dir}")

    plugin_data = json.loads(plugin_json_path.read_text(encoding="utf-8"))
    if not isinstance(plugin_data, dict):
        raise ValueError("plugin.json must be a JSON object.")
    name = plugin_data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("plugin.json must define a non-empty string 'name'.")
    unknown_keys = sorted(set(plugin_data.keys()) - ALLOWED_PLUGIN_KEYS)
    if unknown_keys:
        raise ValueError(f"plugin.json contains unsupported top-level keys: {unknown_keys}")

    for opt_json in ("hooks.json", "mcp_config.json"):
        opt_path = src_dir / opt_json
        if opt_path.is_file():
            json.loads(opt_path.read_text(encoding="utf-8"))

    mcp_dir = src_dir / "mcp"
    if mcp_dir.is_dir():
        for py_file in sorted(mcp_dir.rglob("*.py")):
            if "__pycache__" in py_file.parts:
                continue
            compile(py_file.read_text(encoding="utf-8"), str(py_file), "exec")

    rule_bytes = len(agents_md_path.read_bytes())
    if rule_bytes > MAX_RULE_BYTES:
        raise ValueError(
            f"rules/AGENTS.md is {rule_bytes} bytes (exceeds Antigravity {MAX_RULE_BYTES}-byte per-file cap)."
        )
    return plugin_data, rule_bytes


def _refresh_ecosystem_matrix(root: Path, src_dir: Path, config: dict[str, Any]) -> bool:
    registry_path = root / "registry" / "ecosystem.md"
    agents_md_path = src_dir / "rules" / "AGENTS.md"
    if not registry_path.is_file() or not agents_md_path.is_file():
        return False
    text = agents_md_path.read_text(encoding="utf-8")
    if ECOSYSTEM_HEADING not in text:
        return False
    prefix = text.split(ECOSYSTEM_HEADING, 1)[0]
    matrix = format_ecosystem_matrix(registry_path, list(config.get("private_projects") or []))
    updated = f"{prefix}{ECOSYSTEM_HEADING}\n\n{matrix}\n"
    if updated == text:
        return False
    atomic_write_text(agents_md_path, updated)
    return True


def _validate_plugin_name(plugin_name: str) -> str:
    cleaned = plugin_name.strip()
    if not cleaned or cleaned in (".", "..") or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise ValueError(f"Unsafe plugin name: {plugin_name!r}")
    return cleaned


def _check_tree_parity(src_sub: Path, dst_sub: Path, label: str, mismatches: list[str]) -> None:
    if src_sub.is_dir():
        for s_file in sorted(p for p in src_sub.rglob("*") if p.is_file()):
            rel = s_file.relative_to(src_sub)
            if "__pycache__" in rel.parts or s_file.suffix == ".pyc":
                continue
            d_file = dst_sub / rel
            if not d_file.is_file() or _sha256_hex(s_file) != _sha256_hex(d_file):
                mismatches.append(f"{label}/{rel.as_posix()}")
        if dst_sub.is_dir():
            for d_file in sorted(p for p in dst_sub.rglob("*") if p.is_file()):
                rel = d_file.relative_to(dst_sub)
                if "__pycache__" in rel.parts or d_file.suffix == ".pyc":
                    continue
                if not (src_sub / rel).is_file():
                    mismatches.append(f"extra:{label}/{rel.as_posix()}")
    elif dst_sub.is_dir():
        for d_file in sorted(p for p in dst_sub.rglob("*") if p.is_file()):
            rel = d_file.relative_to(dst_sub)
            if "__pycache__" in rel.parts or d_file.suffix == ".pyc":
                continue
            mismatches.append(f"extra:{label}/{rel.as_posix()}")


def _atomic_swap_tree(src_sub: Path, dst_dir: Path, name: str) -> None:
    dst_sub = dst_dir / name
    if not src_sub.is_dir():
        if dst_sub.exists():
            shutil.rmtree(dst_sub)
        return
    tmp_sub = dst_dir / f".{name}.staging"
    backup_sub = dst_dir / f".{name}.old"
    if tmp_sub.exists():
        shutil.rmtree(tmp_sub)
    shutil.copytree(
        src_sub,
        tmp_sub,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    for s_file in src_sub.rglob("*"):
        if s_file.is_file():
            rel = s_file.relative_to(src_sub)
            if "__pycache__" in rel.parts or s_file.suffix == ".pyc":
                continue
            d_file = tmp_sub / rel
            if not d_file.is_file() or _sha256_hex(s_file) != _sha256_hex(d_file):
                shutil.rmtree(tmp_sub, ignore_errors=True)
                raise RuntimeError(f"SHA-256 verification failed for {name}/{rel.as_posix()}")
    if backup_sub.exists():
        shutil.rmtree(backup_sub)
    had_dst = dst_sub.exists()
    if had_dst:
        dst_sub.rename(backup_sub)
    try:
        tmp_sub.rename(dst_sub)
    except Exception:
        if had_dst and backup_sub.exists() and not dst_sub.exists():
            backup_sub.rename(dst_sub)
        raise
    if backup_sub.exists():
        shutil.rmtree(backup_sub)


def uninstall_global_standards(
    foundry_root: Path | None = None,
    config_path: Path | None = None,
    dest_override: Path | None = None,
    plugin_name_override: str | None = None,
) -> dict[str, Any]:
    root = get_foundry_root(foundry_root)
    config: dict[str, Any] = {}
    cfg_path = config_path or (root / "foundry.config.json")
    if cfg_path.is_file():
        config = load_config(root, cfg_path)

    raw_name = plugin_name_override if plugin_name_override is not None else str(config.get("standards_plugin_name") or "")
    if not raw_name.strip():
        raise ValueError(
            "Could not determine plugin name (foundry.config.json not found or missing 'standards_plugin_name'). "
            "Pass --plugin-name <studio-slug>-standards."
        )
    plugin_name = _validate_plugin_name(raw_name)

    plugins_dir_raw = str(config.get("plugins_dir") or "~/.gemini/config/plugins")
    plugins_root = expand_path(plugins_dir_raw).resolve()
    dst_dir = dest_override.expanduser().resolve() if dest_override else (plugins_root / plugin_name).resolve()

    if not dest_override:
        if dst_dir == plugins_root or dst_dir.parent != plugins_root:
            raise ValueError(f"Refusing to delete unsafe path outside plugins directory: {dst_dir}")

    if dst_dir.is_symlink():
        dst_dir.unlink()
        return {"ok": True, "removed": True, "plugin_name": plugin_name, "dest_dir": str(dst_dir)}
    if dst_dir.is_dir():
        shutil.rmtree(dst_dir)
        return {"ok": True, "removed": True, "plugin_name": plugin_name, "dest_dir": str(dst_dir)}
    return {"ok": True, "removed": False, "plugin_name": plugin_name, "dest_dir": str(dst_dir)}


def sync_global_standards(
    foundry_root: Path | None = None,
    config_path: Path | None = None,
    dest_override: Path | None = None,
    check_only: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    root = get_foundry_root(foundry_root)
    config = load_config(root, config_path)
    plugin_name = _validate_plugin_name(str(config["standards_plugin_name"]))
    src_dir = root / "standards" / plugin_name
    dst_dir = dest_override.expanduser().resolve() if dest_override else expand_path(config["plugins_dir"]) / plugin_name

    scope = str(config.get("standards_scope") or "global").strip().lower()
    if scope == "projects-only" and not force:
        return {
            "ok": True,
            "skipped": True,
            "reason": "standards_scope is 'projects-only'",
            "plugin_name": plugin_name,
            "source_dir": str(src_dir),
            "dest_dir": str(dst_dir),
            "rule_bytes": 0,
            "max_rule_bytes": MAX_RULE_BYTES,
            "skill_count": 0,
            "hook_count": 0,
            "mcp_count": 0,
            "mismatches": [],
        }

    if not check_only:
        _refresh_ecosystem_matrix(root, src_dir, config)
        build_upgrade_bundle(root, src_dir, list(config.get("private_projects") or []), standards_scope=scope)

    _, rule_bytes = _validate_source(src_dir)

    if check_only:
        mismatches: list[str] = []
        for rel in ("plugin.json", "rules/AGENTS.md"):
            s_file = src_dir / rel
            d_file = dst_dir / rel
            if not d_file.is_file() or _sha256_hex(s_file) != _sha256_hex(d_file):
                mismatches.append(rel)
        for opt_json in ("hooks.json", "mcp_config.json"):
            s_opt = src_dir / opt_json
            d_opt = dst_dir / opt_json
            if s_opt.is_file():
                if not d_opt.is_file() or _sha256_hex(s_opt) != _sha256_hex(d_opt):
                    mismatches.append(opt_json)
            elif d_opt.is_file():
                mismatches.append(f"extra:{opt_json}")
        _check_tree_parity(src_dir / "skills", dst_dir / "skills", "skills", mismatches)
        _check_tree_parity(src_dir / "hooks", dst_dir / "hooks", "hooks", mismatches)
        _check_tree_parity(src_dir / "mcp", dst_dir / "mcp", "mcp", mismatches)

        skill_count = sum(1 for p in (src_dir / "skills").glob("*/SKILL.md")) if (src_dir / "skills").is_dir() else 0
        hook_count = len(json.loads((src_dir / "hooks.json").read_text(encoding="utf-8"))) if (src_dir / "hooks.json").is_file() else 0
        mcp_count = (
            len((json.loads((src_dir / "mcp_config.json").read_text(encoding="utf-8")).get("mcpServers") or {}))
            if (src_dir / "mcp_config.json").is_file()
            else 0
        )
        return {
            "ok": not mismatches,
            "plugin_name": plugin_name,
            "source_dir": str(src_dir),
            "dest_dir": str(dst_dir),
            "rule_bytes": rule_bytes,
            "max_rule_bytes": MAX_RULE_BYTES,
            "skill_count": skill_count,
            "hook_count": hook_count,
            "mcp_count": mcp_count,
            "mismatches": mismatches,
        }

    (dst_dir / "rules").mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(dst_dir / "plugin.json", (src_dir / "plugin.json").read_bytes())
    atomic_write_bytes(dst_dir / "rules" / "AGENTS.md", (src_dir / "rules" / "AGENTS.md").read_bytes())

    _atomic_swap_tree(src_dir / "skills", dst_dir, "skills")
    _atomic_swap_tree(src_dir / "hooks", dst_dir, "hooks")
    if (src_dir / "hooks.json").is_file():
        atomic_write_bytes(dst_dir / "hooks.json", (src_dir / "hooks.json").read_bytes())
    elif (dst_dir / "hooks.json").is_file():
        (dst_dir / "hooks.json").unlink()

    _atomic_swap_tree(src_dir / "mcp", dst_dir, "mcp")
    if (src_dir / "mcp_config.json").is_file():
        atomic_write_bytes(dst_dir / "mcp_config.json", (src_dir / "mcp_config.json").read_bytes())
    elif (dst_dir / "mcp_config.json").is_file():
        (dst_dir / "mcp_config.json").unlink()

    for rel in ("plugin.json", "rules/AGENTS.md"):
        if _sha256_hex(src_dir / rel) != _sha256_hex(dst_dir / rel):
            raise RuntimeError(f"SHA-256 verification failed for {rel}")

    skill_count = sum(1 for p in (dst_dir / "skills").glob("*/SKILL.md")) if (dst_dir / "skills").is_dir() else 0
    hook_count = len(json.loads((dst_dir / "hooks.json").read_text(encoding="utf-8"))) if (dst_dir / "hooks.json").is_file() else 0
    mcp_count = (
        len((json.loads((dst_dir / "mcp_config.json").read_text(encoding="utf-8")).get("mcpServers") or {}))
        if (dst_dir / "mcp_config.json").is_file()
        else 0
    )

    return {
        "ok": True,
        "plugin_name": plugin_name,
        "source_dir": str(src_dir),
        "dest_dir": str(dst_dir),
        "rule_bytes": rule_bytes,
        "max_rule_bytes": MAX_RULE_BYTES,
        "skill_count": skill_count,
        "hook_count": hook_count,
        "mcp_count": mcp_count,
        "mismatches": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and sync global Antigravity standards plugin.")
    parser.add_argument("--foundry-root", help="Override Foundry root directory")
    parser.add_argument("--config", help="Override foundry.config.json path")
    parser.add_argument("--dest", help="Override destination plugin directory")
    parser.add_argument("--check", action="store_true", help="Read-only parity check without copying")
    parser.add_argument("--uninstall", action="store_true", help="Remove only Foundry's global standards plugin")
    parser.add_argument("--plugin-name", help="Override plugin directory name for --uninstall")
    parser.add_argument("--force", action="store_true", help="Sync even when standards_scope is 'projects-only'")
    args = parser.parse_args()

    if args.uninstall:
        try:
            res = uninstall_global_standards(
                foundry_root=Path(args.foundry_root) if args.foundry_root else None,
                config_path=Path(args.config) if args.config else None,
                dest_override=Path(args.dest) if args.dest else None,
                plugin_name_override=args.plugin_name,
            )
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        if res["removed"]:
            print(f"OK: Uninstalled {res['plugin_name']} from {res['dest_dir']}")
        else:
            print(f"OK: {res['plugin_name']} was not installed at {res['dest_dir']} (nothing to remove)")
        return 0

    try:
        res = sync_global_standards(
            foundry_root=Path(args.foundry_root) if args.foundry_root else None,
            config_path=Path(args.config) if args.config else None,
            dest_override=Path(args.dest) if args.dest else None,
            check_only=args.check,
            force=args.force,
        )
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if res.get("skipped"):
        print(f"SKIPPED: {res['plugin_name']} ({res['reason']}; no global plugin synced)")
        return 0

    if args.check:
        if res["ok"]:
            print(
                f"OK: {res['plugin_name']} in sync -> {res['dest_dir']} "
                f"(AGENTS.md: {res['rule_bytes']} / {res['max_rule_bytes']} bytes, "
                f"skills: {res['skill_count']}, hooks: {res['hook_count']}, mcp: {res['mcp_count']})"
            )
            return 0
        print(f"DRIFT: {res['plugin_name']} mismatches: {res['mismatches']}", file=sys.stderr)
        return 1

    print(
        f"OK: Synced {res['plugin_name']} -> {res['dest_dir']} "
        f"(AGENTS.md: {res['rule_bytes']} / {res['max_rule_bytes']} bytes, "
        f"skills: {res['skill_count']}, hooks: {res['hook_count']}, mcp: {res['mcp_count']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
