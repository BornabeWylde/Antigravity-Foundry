"""Cross-OS git remote, file scanner, manifest parser, and privacy/portability checks."""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

from foundry_lib import run_cmd

from . import GENERIC_HOSTNAMES, SCAN_SKIP_DIRS, detect_personal_hostname


def scan_project_files(project_dir: Path) -> dict[str, list[str]]:
    buckets: dict[str, list[str]] = {
        "metadata": [],
        "metainfo": [],
        "desktop": [],
        "diag": [],
    }
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in SCAN_SKIP_DIRS]
        root_path = Path(root)
        for fname in files:
            rel = (root_path / fname).relative_to(project_dir).as_posix()
            low = fname.lower()
            if fname == "metadata.json":
                buckets["metadata"].append(rel)
            if low.endswith(".metainfo.xml"):
                buckets["metainfo"].append(rel)
            if low.endswith(".desktop"):
                buckets["desktop"].append(rel)
            if "diag" in low:
                buckets["diag"].append(rel)
    for key in buckets:
        buckets[key].sort()
    return buckets


def parse_manifest_info(project_dir: Path, metadata_paths: list[str] | None = None) -> dict[str, Any]:
    info: dict[str, Any] = {
        "version": None,
        "license": None,
        "private": None,
        "metadata_jsons": [],
        "manifest_errors": [],
    }
    cargo = project_dir / "Cargo.toml"
    if cargo.is_file():
        txt = cargo.read_text(encoding="utf-8", errors="replace")
        ver_m = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', txt)
        lic_m = re.search(r'(?m)^\s*license\s*=\s*"([^"]+)"', txt)
        info["manifest"] = "Cargo.toml"
        info["version"] = ver_m.group(1) if ver_m else None
        info["license"] = lic_m.group(1) if lic_m else None

    pkg = project_dir / "package.json"
    if pkg.is_file():
        try:
            pj = json.loads(pkg.read_text(encoding="utf-8"))
            info["manifest"] = info.get("manifest") or "package.json"
            info["version"] = info["version"] or pj.get("version")
            info["license"] = info["license"] or pj.get("license")
            info["private"] = pj.get("private")
        except Exception as exc:
            info["manifest_errors"].append(f"invalid package.json: {exc}")

    pyproject = project_dir / "pyproject.toml"
    if pyproject.is_file() and not info["version"]:
        txt = pyproject.read_text(encoding="utf-8", errors="replace")
        ver_m = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', txt)
        if ver_m:
            info["manifest"] = info.get("manifest") or "pyproject.toml"
            info["version"] = ver_m.group(1)

    plugin_json = project_dir / "plugin.json"
    if plugin_json.is_file() and not info["version"]:
        try:
            pl = json.loads(plugin_json.read_text(encoding="utf-8"))
            if isinstance(pl, dict) and pl.get("version"):
                info["manifest"] = info.get("manifest") or "plugin.json"
                info["version"] = pl.get("version")
        except Exception as exc:
            info["manifest_errors"].append(f"invalid plugin.json: {exc}")

    meta_list = metadata_paths if metadata_paths is not None else scan_project_files(project_dir)["metadata"]
    for rel in meta_list:
        try:
            mj = json.loads((project_dir / rel).read_text(encoding="utf-8"))
            info["metadata_jsons"].append(
                {
                    "path": rel,
                    "uuid": mj.get("uuid"),
                    "version": mj.get("version"),
                    "version_name": mj.get("version-name"),
                    "shell_version": mj.get("shell-version"),
                }
            )
            if not info["version"] and mj.get("version-name"):
                info["version"] = mj.get("version-name")
        except Exception as exc:
            info["metadata_jsons"].append({"path": rel, "error": str(exc)})
    return info


def check_tracked_privacy_portability(
    project_dir: Path,
    username: str,
    projects_root: Path,
    hostname: str | None = None,
) -> list[str]:
    hits: list[str] = []
    safe_placeholders = {
        "alice",
        "bob",
        "charlie",
        "dana",
        "zoe",
        "otheruser",
        "user",
        "example",
        "test",
        "demo",
        "someone",
        "foo",
        "bar",
        "runner",
        "username",
    }
    raw_host = (detect_personal_hostname() if hostname is None else hostname).strip()
    short_host = raw_host.split(".", 1)[0].strip()
    effective_host = (
        short_host
        if len(short_host) >= 3 and short_host.lower() not in GENERIC_HOSTNAMES
        else ""
    )
    effective_user = (
        username
        if username and username.lower() not in safe_placeholders and username.lower() != "root"
        else ""
    )
    pattern_parts = [
        r"/home/[A-Za-z0-9._-]+",
        r"/Users/[A-Za-z0-9._-]+",
        r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+",
    ]
    if effective_user:
        pattern_parts.append(rf"\b{re.escape(effective_user)}\b")
    if effective_host:
        pattern_parts.append(rf"\b{re.escape(effective_host)}\b")
    root_posix = projects_root.as_posix()
    if root_posix and len(root_posix) > 6:
        pattern_parts.append(re.escape(root_posix))

    privacy_re = re.compile("|".join(pattern_parts), re.I)
    user_path_re = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\Users\\)([A-Za-z0-9._-]+)", re.I)
    real_user_re = re.compile(rf"\b{re.escape(effective_user)}\b", re.I) if effective_user else None
    real_host_re = re.compile(rf"\b{re.escape(effective_host)}\b", re.I) if effective_host else None
    arch_re = re.compile(r"\b(pacman|paru)\b")
    multi_distro_re = re.compile(r"\b(Debian|Ubuntu|Fedora|apt|dnf|brew|winget)\b", re.I)

    rc_ls, ls_out, _ = run_cmd(["git", "-C", str(project_dir), "ls-files"])
    if rc_ls != 0 or not ls_out:
        return hits

    for rel in ls_out.splitlines():
        rel_posix = rel.replace("\\", "/")
        if not rel_posix or rel_posix.startswith((".agents/", ".Development/")) or rel_posix in (".agents", ".Development"):
            continue
        target = project_dir / rel_posix
        try:
            raw = target.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            continue
        content = raw.decode("utf-8", errors="replace")

        if not rel_posix.startswith(("docs/", "README", "CHANGELOG", "LICENSE")) and privacy_re.search(content):
            for lineno, line in enumerate(content.splitlines(), start=1):
                if not privacy_re.search(line):
                    continue
                if "/home/<user>" in line or "/Users/<user>" in line or "C:\\Users\\<user>" in line:
                    continue
                found_users = user_path_re.findall(line)
                has_real_user = bool(real_user_re and real_user_re.search(line))
                has_real_host = bool(real_host_re and real_host_re.search(line))
                has_real_root = bool(root_posix and len(root_posix) > 6 and root_posix.lower() in line.lower())
                if not has_real_user and not has_real_host and not has_real_root:
                    if found_users and all(u.lower() in safe_placeholders for u in found_users):
                        continue
                entry = f"{rel_posix}:{lineno}:{line}"
                hits.append(f"privacy:{entry[:120]}")

        if not rel_posix.endswith((".md", ".sh")) and arch_re.search(content) and not multi_distro_re.search(content):
            for lineno, line in enumerate(content.splitlines(), start=1):
                if arch_re.search(line):
                    entry = f"{rel_posix}:{lineno}:{line}"
                    hits.append(f"arch_only:{entry[:120]}")
    return hits


def check_github_private_remote(remote: str) -> tuple[bool | None, str]:
    m = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", remote)
    if not m or not shutil.which("gh"):
        return None, f"private project has unverified origin remote: {remote}"
    slug = f"{m.group(1)}/{m.group(2)}"
    rc, out, _ = run_cmd(["gh", "repo", "view", slug, "--json", "isPrivate", "-q", ".isPrivate"])
    if rc == 0 and out.strip().lower() == "true":
        return True, f"verified private on GitHub ({slug})"
    if rc == 0 and out.strip().lower() == "false":
        return False, f"CRITICAL: private project remote {slug} is PUBLIC on GitHub!"
    return None, f"private project has unverified origin remote: {remote}"
