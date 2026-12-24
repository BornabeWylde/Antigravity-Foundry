#!/usr/bin/env python3
"""Cross-OS read-only portfolio auditor, release pre-flight, and host drift checker."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import re
import shutil
import socket
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from foundry_lib import (
    MAX_RULE_BYTES,
    detect_toolchains,
    expand_path,
    get_foundry_root,
    load_config,
    parse_registry_projects,
    run_cmd,
)

CANONICAL_SKILLS = ("approve", "build-install", "meta", "new-feature", "triage", "verify", "wrapup")
DEV_LEDGERS = ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md")
DEV_SUBDIRS = ("01-References", "02-Assets", "03-Planning", "04-QA-Triage", "05-Archive")
SCAN_SKIP_DIRS = {".git", "target", "node_modules", ".venv", "__pycache__", ".gradle", "build", "dist", ".svelte-kit"}
HEADROOM_WARN_BYTES = 1000
GENERIC_HOSTNAMES = {
    "localhost",
    "linux",
    "arch",
    "archlinux",
    "ubuntu",
    "fedora",
    "debian",
    "mint",
    "manjaro",
    "nixos",
    "macos",
    "darwin",
    "windows",
    "desktop",
    "laptop",
    "workstation",
    "server",
    "host",
    "machine",
    "sandbox",
    "container",
}


def detect_personal_hostname() -> str:
    """Return the local short hostname when non-generic and at least 3 characters."""
    raw = socket.gethostname().strip()
    if not raw:
        try:
            raw = Path("/etc/hostname").read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return ""
    short = raw.split(".", 1)[0].strip()
    if len(short) < 3 or short.lower() in GENERIC_HOSTNAMES:
        return ""
    return short


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_cmd_strings(obj: Any) -> list[str]:
    cmds: list[str] = []
    if isinstance(obj, dict):
        if "command" in obj and isinstance(obj["command"], str):
            cmds.append(obj["command"])
        for val in obj.values():
            cmds.extend(extract_cmd_strings(val))
    elif isinstance(obj, list):
        for val in obj:
            cmds.extend(extract_cmd_strings(val))
    return cmds


def _is_ultra_thin_global_sync(project_dir: Path) -> bool:
    sync_path = project_dir / ".agents" / ".foundry-sync.json"
    if not sync_path.is_file():
        return False
    try:
        data = json.loads(sync_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    if (project_dir / ".agents" / "rules" / "studio-standards.md").is_file():
        return False
    if str(data.get("standards_scope") or "global").strip().lower() == "projects-only":
        return False
    return isinstance(data.get("sync_schema"), int) and int(data["sync_schema"]) >= 2


def check_hooks_json(project_dir: Path) -> dict[str, Any]:
    agents_dir = project_dir / ".agents"
    hooks_path = agents_dir / "hooks.json"
    if not hooks_path.is_file():
        if _is_ultra_thin_global_sync(project_dir):
            return {"present": False, "global": True, "ok": True, "hook_count": 0, "issues": []}
        return {"present": False, "ok": False, "issues": ["missing .agents/hooks.json"]}
    issues: list[str] = []
    try:
        data = json.loads(hooks_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"present": True, "ok": False, "issues": [f"invalid JSON: {exc}"]}

    if not isinstance(data, dict):
        return {"present": True, "ok": False, "issues": ["root JSON value is not an object"]}
    if "hooks" in data:
        issues.append("legacy/invalid top-level 'hooks' wrapper key")

    for cmd in extract_cmd_strings(data):
        if ".agents/hooks/" in cmd.replace("\\", "/"):
            issues.append(f"broken relative path '.agents/hooks/' in command: {cmd}")
        m = re.search(r"(?:^|\s)(?:\./|\.\\)?(hooks[/\\][^\s\"']+)", cmd)
        if m:
            rel = m.group(1).replace("\\", "/")
            if not (agents_dir / rel).is_file():
                issues.append(f"missing referenced hook script: ./{rel}")
    return {"present": True, "ok": not issues, "hook_count": len(data), "issues": issues}


def check_plugin_sync(
    src_agents_md: Path,
    installed_agents_md: Path,
    standards_scope: str = "global",
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "source_path": str(src_agents_md),
        "installed_path": str(installed_agents_md),
        "max_bytes": MAX_RULE_BYTES,
        "headroom_bytes": None,
        "low_headroom": False,
        "skill_count": 0,
        "mismatches": [],
        "skipped": False,
        "ok": False,
    }
    if not src_agents_md.is_file():
        result["error"] = "missing source AGENTS.md"
        return result
    src_bytes = src_agents_md.read_bytes()
    src_sha = hashlib.sha256(src_bytes).hexdigest()[:12]
    headroom_bytes = MAX_RULE_BYTES - len(src_bytes)
    result["source_bytes"] = len(src_bytes)
    result["source_sha256"] = src_sha
    result["within_cap"] = len(src_bytes) <= MAX_RULE_BYTES
    result["headroom_bytes"] = headroom_bytes
    result["low_headroom"] = headroom_bytes < HEADROOM_WARN_BYTES

    if standards_scope.strip().lower() == "projects-only":
        result["skipped"] = True
        result["reason"] = "standards_scope is 'projects-only'"
        result["installed_bytes"] = 0
        result["installed_sha256"] = "SKIPPED"
        result["match"] = True
        result["ok"] = result["within_cap"]
        return result

    if not installed_agents_md.is_file():
        result["installed_bytes"] = 0
        result["installed_sha256"] = "MISSING"
        result["match"] = False
        result["mismatches"] = ["rules/AGENTS.md"]
        return result
    dst_bytes = installed_agents_md.read_bytes()
    dst_sha = hashlib.sha256(dst_bytes).hexdigest()[:12]
    result["installed_bytes"] = len(dst_bytes)
    result["installed_sha256"] = dst_sha

    mismatches: list[str] = []
    skill_count = 0
    if src_sha != dst_sha:
        mismatches.append("rules/AGENTS.md")

    if src_agents_md.parent.name == "rules":
        src_plugin_dir = src_agents_md.parent.parent
        dst_plugin_dir = installed_agents_md.parent.parent
        src_plugin_json = src_plugin_dir / "plugin.json"
        if src_plugin_json.is_file():
            dst_plugin_json = dst_plugin_dir / "plugin.json"
            if not dst_plugin_json.is_file() or _sha256_file(src_plugin_json) != _sha256_file(dst_plugin_json):
                mismatches.append("plugin.json")

        src_skills = src_plugin_dir / "skills"
        dst_skills = dst_plugin_dir / "skills"
        if src_skills.is_dir():
            for s_file in sorted(p for p in src_skills.rglob("*") if p.is_file()):
                rel = s_file.relative_to(src_skills)
                if "__pycache__" in rel.parts or s_file.suffix == ".pyc":
                    continue
                if s_file.name == "SKILL.md":
                    skill_count += 1
                d_file = dst_skills / rel
                if not d_file.is_file() or _sha256_file(s_file) != _sha256_file(d_file):
                    mismatches.append(f"skills/{rel.as_posix()}")
        if dst_skills.is_dir():
            for d_file in sorted(p for p in dst_skills.rglob("*") if p.is_file()):
                rel = d_file.relative_to(dst_skills)
                if "__pycache__" in rel.parts or d_file.suffix == ".pyc":
                    continue
                if not src_skills.is_dir() or not (src_skills / rel).is_file():
                    mismatches.append(f"extra:skills/{rel.as_posix()}")

        for opt_json in ("hooks.json", "mcp_config.json"):
            s_opt = src_plugin_dir / opt_json
            d_opt = dst_plugin_dir / opt_json
            if s_opt.is_file():
                if not d_opt.is_file() or _sha256_file(s_opt) != _sha256_file(d_opt):
                    mismatches.append(opt_json)
            elif d_opt.is_file():
                mismatches.append(f"extra:{opt_json}")

        for sub_label in ("hooks", "mcp"):
            s_sub = src_plugin_dir / sub_label
            d_sub = dst_plugin_dir / sub_label
            if s_sub.is_dir():
                for sf in sorted(p for p in s_sub.rglob("*") if p.is_file()):
                    rel = sf.relative_to(s_sub)
                    if "__pycache__" in rel.parts or sf.suffix == ".pyc":
                        continue
                    df = d_sub / rel
                    if not df.is_file() or _sha256_file(sf) != _sha256_file(df):
                        mismatches.append(f"{sub_label}/{rel.as_posix()}")
            if d_sub.is_dir():
                for df in sorted(p for p in d_sub.rglob("*") if p.is_file()):
                    rel = df.relative_to(d_sub)
                    if "__pycache__" in rel.parts or df.suffix == ".pyc":
                        continue
                    if not s_sub.is_dir() or not (s_sub / rel).is_file():
                        mismatches.append(f"extra:{sub_label}/{rel.as_posix()}")

    result["skill_count"] = skill_count
    result["mismatches"] = mismatches
    result["match"] = (src_sha == dst_sha) and not mismatches
    result["ok"] = result["within_cap"] and result["match"]
    return result


def count_unchecked(path: Path) -> tuple[int | None, list[str], list[str]]:
    if not path.is_file():
        return None, [], []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    items = [line.strip() for line in lines if re.match(r"^\s*-\s*\[\s\]", line)]
    dups: list[str] = []
    if path.name == "TODO.md":
        seen: set[str] = set()
        for item in items:
            m = re.search(r"\*\*([^*]+)\*\*", item)
            key = m.group(1).strip().lower() if m else item[:40].lower()
            if key in seen:
                dups.append(key)
            seen.add(key)
    return len(items), items, dups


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


def check_compiler_lints(project_dir: Path) -> dict[str, Any]:
    checked: list[str] = []
    warnings: list[str] = []

    for rel in ("Cargo.toml", "daemon/Cargo.toml"):
        cargo = project_dir / rel
        if not cargo.is_file():
            continue
        checked.append(rel)
        txt = cargo.read_text(encoding="utf-8", errors="replace")
        missing: list[str] = []
        if "[workspace.lints.clippy]" not in txt and "[lints.clippy]" not in txt:
            missing.append("[workspace.lints.clippy]")
        if not re.search(r"(?m)^\s*unwrap_used\s*=", txt):
            missing.append("unwrap_used")
        if missing:
            warnings.append(f"{rel} missing compiler lint(s): {', '.join(missing)}")

    tsconfig = project_dir / "tsconfig.json"
    if tsconfig.is_file():
        checked.append("tsconfig.json")
        raw = tsconfig.read_text(encoding="utf-8", errors="replace")
        stripped = re.sub(r"(?m)//.*$", "", raw)
        missing_ts: list[str] = []
        if not re.search(r'"strict"\s*:\s*true\b', stripped):
            missing_ts.append("strict")
        if not re.search(r'"noUncheckedIndexedAccess"\s*:\s*true\b', stripped):
            missing_ts.append("noUncheckedIndexedAccess")
        if missing_ts:
            warnings.append(f"tsconfig.json missing compiler flag(s): {', '.join(missing_ts)}")

    return {
        "ok": not warnings,
        "checked": checked,
        "warnings": warnings,
    }


def _count_unfolded_done_items(text: str) -> int:
    stripped = re.sub(r"<details\b.*?</details>", "", text, flags=re.I | re.S)
    m = re.search(r"(?m)^##\s+.*?Done\b.*$", stripped)
    if not m:
        return 0
    rest = stripped[m.end() :]
    next_sec = re.search(r"(?m)^##\s+", rest)
    section = rest[: next_sec.start()] if next_sec else rest
    return sum(1 for ln in section.splitlines() if re.match(r"^\s*-\s*\[[xX]\]", ln))


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _parse_handoff_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", text, re.S)
    if not match:
        return {}
    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        if k.strip():
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta


def _target_standards_version(foundry_root: Path, plugin_name: str) -> str:
    pjson = foundry_root / "standards" / plugin_name / "plugin.json"
    if pjson.is_file():
        try:
            data = json.loads(pjson.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("version"):
                return str(data["version"]).strip()
        except (OSError, json.JSONDecodeError):
            pass
    return "0.0.0"


def check_project_sync_state(
    project_name: str,
    project_dir: Path,
    foundry_root: Path,
    target_version: str,
) -> dict[str, Any]:
    sync_path = project_dir / ".agents" / ".foundry-sync.json"
    sync_data: dict[str, Any] = {}
    if sync_path.is_file():
        try:
            loaded = json.loads(sync_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                sync_data = loaded
        except (OSError, json.JSONDecodeError):
            sync_data = {}
    cur_ver = str(sync_data.get("standards_version") or "unversioned")
    desk_schema = int(sync_data.get("desk_schema") or 0) if isinstance(sync_data.get("desk_schema"), int) else 0
    applied = [str(x) for x in (sync_data.get("applied_handoffs") or [])]
    applied_set = set(applied)

    pending: list[str] = []
    handoffs_dir = foundry_root / ".Development" / "handoffs"
    if handoffs_dir.is_dir():
        proj_low = project_name.lower()
        for hfile in sorted(handoffs_dir.glob("*.md")):
            if hfile.name.lower() == "readme.md":
                continue
            raw = hfile.read_bytes()
            fm = _parse_handoff_frontmatter(raw.decode("utf-8", errors="replace"))
            fname_low = hfile.name.lower()
            target_attr = fm.get("project", "").lower()
            matched = (
                fname_low == "_all.md"
                or fname_low == f"{proj_low}.md"
                or fname_low == f"auto-audit-{proj_low}.md"
                or target_attr in ("all", "*", proj_low)
            )
            if not matched:
                continue
            hid = fm.get("id") or f"{hfile.stem}-{hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()[:8]}"
            if hid not in applied_set:
                pending.append(hid)

    return {
        "standards_version": cur_ver,
        "target_version": target_version,
        "desk_schema": desk_schema,
        "applied_handoffs": applied,
        "pending_handoffs": pending,
        "up_to_date": cur_ver == target_version and desk_schema >= 2 and not pending,
    }


def queue_audit_handoffs(
    foundry_root: Path,
    results: list[dict[str, Any]],
) -> dict[str, list[str]]:
    handoffs_dir = foundry_root / ".Development" / "handoffs"
    today = date.today().isoformat()
    written: list[str] = []
    cleared: list[str] = []
    skipped_applied: list[str] = []

    for r in results:
        name = str(r.get("name") or "")
        if not name:
            continue
        actionable = list(r.get("issues") or []) + [
            w for w in (r.get("warnings") or []) if not w.endswith("uncommitted file(s)")
        ]
        auto_file = handoffs_dir / f"auto-audit-{name}.md"
        if not actionable:
            if auto_file.is_file():
                auto_file.unlink()
                cleared.append(name)
            continue

        digest = hashlib.sha256("\n".join(sorted(actionable)).encode("utf-8")).hexdigest()[:8]
        hid = f"audit-{name.lower()}-{digest}"
        applied = set((r.get("sync") or {}).get("applied_handoffs") or [])
        if hid in applied:
            skipped_applied.append(name)
            continue

        bullets = "\n".join(f"- {item}" for item in actionable)
        body = (
            f"---\n"
            f"id: {hid}\n"
            f"project: {name}\n"
            f'title: "Foundry Portfolio Audit Alignment ({today})"\n'
            f"created: {today}\n"
            f"---\n\n"
            f"# Foundry Portfolio Audit Alignment — {name}\n\n"
            f"Generated automatically by Foundry's `audit-portfolio.py --queue-handoffs`.\n\n"
            f"## Items to Resolve\n\n"
            f"{bullets}\n"
        )
        _atomic_write_text(auto_file, body)
        written.append(name)

    return {"written": written, "cleared": cleared, "skipped_applied": skipped_applied}


def check_governance_and_storefront(project_dir: Path, is_private: bool) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    agents_dir = project_dir / ".agents"

    has_arch = (agents_dir / "rules" / "architecture.md").is_file()
    if not has_arch:
        warnings.append("missing .agents/rules/architecture.md")

    placeholders: list[str] = []
    if agents_dir.is_dir():
        for root, _, files in os.walk(agents_dir):
            for fname in sorted(files):
                if not fname.endswith((".md", ".json")):
                    continue
                fpath = Path(root) / fname
                txt = fpath.read_text(encoding="utf-8", errors="replace")
                matches = re.findall(r"\{\{[A-Z0-9_]+\}\}", txt)
                if matches:
                    rel = fpath.relative_to(project_dir).as_posix()
                    placeholders.append(f"{rel}:{matches[0]}")
    if placeholders:
        issues.append(f"unreplaced placeholders in .agents/: {placeholders[:4]}")

    if _is_ultra_thin_global_sync(project_dir):
        missing_skills: list[str] = []
    else:
        missing_skills = [
            s for s in CANONICAL_SKILLS if not (agents_dir / "skills" / s / "SKILL.md").is_file()
        ]
    if missing_skills:
        warnings.append(f"missing base skill(s): {', '.join(missing_skills)}")

    verify_skill = agents_dir / "skills" / "verify" / "SKILL.md"
    if verify_skill.is_file():
        vtxt = verify_skill.read_text(encoding="utf-8", errors="replace").lower()
        if "pillar f" not in vtxt:
            warnings.append("verify/SKILL.md missing Pillar F hygiene check")
        if "zero-leak" not in vtxt and "scrub_sensitive_text" not in vtxt:
            warnings.append("verify/SKILL.md missing Zero-Leak / scrub_sensitive_text check")

    triage_skill = agents_dir / "skills" / "triage" / "SKILL.md"
    if triage_skill.is_file():
        ttxt = triage_skill.read_text(encoding="utf-8", errors="replace").lower()
        if "--diagnostics" not in ttxt and "last-crash.log" not in ttxt:
            warnings.append("triage/SKILL.md missing Full-Loop diagnostics/logs-first check")

    wrapup_skill = agents_dir / "skills" / "wrapup" / "SKILL.md"
    if not is_private and wrapup_skill.is_file():
        wtxt = wrapup_skill.read_text(encoding="utf-8", errors="replace").lower()
        if "storefront" not in wtxt and "5-tab" not in wtxt:
            warnings.append("wrapup/SKILL.md missing Public Storefront / 5-Tab check")

    dev_dir = project_dir / ".Development"
    missing_ledgers = [f for f in DEV_LEDGERS if not (dev_dir / f).is_file()]
    missing_subdirs = [s for s in DEV_SUBDIRS if not (dev_dir / s).is_dir()]
    if missing_ledgers:
        warnings.append(f"missing .Development ledger(s): {', '.join(missing_ledgers)}")
    if missing_subdirs:
        warnings.append(f"missing .Development subfolder(s): {', '.join(missing_subdirs)}")

    for ledger in DEV_LEDGERS:
        lpath = dev_dir / ledger
        if not lpath.is_file():
            continue
        unfolded = _count_unfolded_done_items(lpath.read_text(encoding="utf-8", errors="replace"))
        if unfolded > 8:
            warnings.append(f"{ledger} has {unfolded} unfolded Done items (>8; fold older entries into <details>)")

    triage_dir = dev_dir / "04-QA-Triage"
    if triage_dir.is_dir():
        lingering = sorted(p.name for p in triage_dir.iterdir() if p.is_file() and p.name != ".gitkeep")
        if lingering:
            warnings.append(f"04-QA-Triage/ has {len(lingering)} unarchived file(s): {', '.join(lingering[:3])}")

    missing_readme_bits: list[str] = []
    readme_polish_hints: list[str] = []
    if not is_private:
        readme = project_dir / "README.md"
        if not readme.is_file():
            warnings.append("missing README.md")
            missing_readme_bits.append("README.md")
        else:
            rtxt = readme.read_text(encoding="utf-8", errors="replace")
            if "flat-square" not in rtxt:
                missing_readme_bits.append("flat-square badges")
            if "diagnostics" not in rtxt.lower():
                missing_readme_bits.append("Diagnostics section")
            if missing_readme_bits:
                warnings.append(f"README.md storefront missing: {', '.join(missing_readme_bits)}")
            if not re.search(r"(?m)^\s*>\s*\[!(?:TIP|NOTE|IMPORTANT)\]", rtxt):
                readme_polish_hints.append("GitHub Alert (> [!TIP] / > [!NOTE])")
            if "<details>" not in rtxt.lower():
                readme_polish_hints.append("collapsed <details> section")

    return {
        "ok": not issues and not warnings,
        "has_architecture_md": has_arch,
        "unreplaced_placeholders": placeholders,
        "missing_skills": missing_skills,
        "missing_ledgers": missing_ledgers,
        "missing_subdirs": missing_subdirs,
        "missing_readme_bits": missing_readme_bits,
        "readme_polish_hints": readme_polish_hints,
        "issues": issues,
        "warnings": warnings,
    }


def audit_project(
    name: str,
    projects_root: Path,
    private_projects: set[str],
    username: str,
    deep_governance: bool = False,
    hostname: str | None = None,
) -> dict[str, Any]:
    d = projects_root / name
    is_private = name in private_projects
    res: dict[str, Any] = {"name": name, "path": str(d), "is_private": is_private, "issues": [], "warnings": []}
    if not d.is_dir():
        res["issues"].append("missing project directory")
        res["status"] = "FAIL"
        return res

    has_git = (d / ".git").exists()
    if has_git:
        rc_sb, sb, err_sb = run_cmd(["git", "-C", str(d), "status", "-sb"])
        sb_lines = sb.splitlines() if rc_sb == 0 else []
        branch_hdr = sb_lines[0] if sb_lines else f"ERR:{err_sb}"
        dirty_lines = sb_lines[1:]
        rc_c, commit, _ = run_cmd(["git", "-C", str(d), "log", "-1", "--format=%h %cs %s"])
        rc_t, tag, _ = run_cmd(["git", "-C", str(d), "describe", "--tags", "--abbrev=0"])
        rc_r, remote, _ = run_cmd(["git", "-C", str(d), "remote", "get-url", "origin"])
        res["git"] = {
            "branch_header": branch_hdr,
            "dirty_count": len(dirty_lines),
            "dirty_sample": dirty_lines[:6],
            "latest_commit": commit if rc_c == 0 else "(no commits)",
            "latest_tag": tag if rc_t == 0 else None,
            "origin": remote if rc_r == 0 else None,
        }
        if len(dirty_lines) > 0:
            res["warnings"].append(f"{len(dirty_lines)} uncommitted file(s)")
        if is_private and rc_r == 0 and remote:
            priv_ok, priv_msg = check_github_private_remote(remote)
            res["git"]["remote_private_verified"] = priv_ok
            if priv_ok is False:
                res["issues"].append(priv_msg)
            elif priv_ok is None:
                res["warnings"].append(priv_msg)

        rc_ls, tracked, _ = run_cmd(["git", "-C", str(d), "ls-files"])
        tracked_list = tracked.splitlines() if rc_ls == 0 else []
    else:
        res["git"] = {
            "branch_header": "(no git repo)",
            "dirty_count": 0,
            "dirty_sample": [],
            "latest_commit": "(no git repo)",
            "latest_tag": None,
            "origin": None,
        }
        res["warnings"].append("not a git repository")
        tracked_list = []

    secret_hits = [
        f
        for f in tracked_list
        if re.search(r"(^|/)\.env($|\.(?!example|sample|template))|\.pem$|\.key$|\.sqlite$|\.db$", f, re.I)
    ]
    res["tracked_secrets"] = secret_hits
    if secret_hits:
        res["issues"].append(f"tracked secret-like files: {secret_hits}")

    dev = d / ".Development"
    ledgers: dict[str, Any] = {}
    for fn in ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md"):
        cnt, items, dups = count_unchecked(dev / fn)
        ledgers[fn] = {"open": cnt, "top": [x[:110] for x in items[:2]], "dups": dups}
        if dups:
            res["warnings"].append(f"duplicate TODO titles: {dups}")
    res["ledgers"] = ledgers

    agent_md = d / ".agents" / "rules" / "agent.md"
    if agent_md.is_file():
        txt = agent_md.read_text(encoding="utf-8", errors="replace")
        has_port = bool(re.search(r"portability", txt, re.I))
        has_always_on = bool(re.match(r"\A---\r?\n.*?\btrigger:\s*always_on\b.*?\r?\n---(?:\r?\n|$)", txt, re.S))
        res["agent_md"] = {"bytes": len(txt), "portability": has_port, "always_on": has_always_on}
        if not has_port:
            res["warnings"].append("missing Portability declaration in .agents/rules/agent.md")
        if not has_always_on:
            res["warnings"].append("missing 'trigger: always_on' frontmatter in .agents/rules/agent.md")
    else:
        res["agent_md"] = {"missing": True}
        res["issues"].append("missing .agents/rules/agent.md")

    hooks = check_hooks_json(d)
    res["hooks"] = hooks
    if not hooks["ok"]:
        res["issues"].extend([f"hooks: {i}" for i in hooks["issues"]])

    priv_hits = check_tracked_privacy_portability(d, username, projects_root, hostname) if has_git else []
    res["privacy_portability_hits"] = priv_hits
    if priv_hits:
        res["warnings"].extend(priv_hits[:5])

    scanned = scan_project_files(d)
    lic_files = [f for f in os.listdir(d) if f.upper().startswith(("LICENSE", "COPYING"))]
    manifest = parse_manifest_info(d, metadata_paths=scanned["metadata"])
    res["license_files"] = lic_files
    res["manifest"] = manifest
    res["issues"].extend(manifest.get("manifest_errors", []))
    if is_private:
        if lic_files:
            res["issues"].append(f"private project MUST NOT have OSS license files: {lic_files}")
        if manifest.get("license") not in (None, "UNLICENSED", "Proprietary"):
            res["issues"].append(f"private project has OSS license metadata: {manifest.get('license')}")
    elif not lic_files:
        res["warnings"].append("missing root LICENSE file")

    changelog = d / "CHANGELOG.md"
    cl_sections: list[str] = []
    if changelog.is_file():
        cl_sections = [
            ln.strip()
            for ln in changelog.read_text(encoding="utf-8", errors="replace").splitlines()
            if ln.strip().startswith("## ")
        ][:4]
    metainfo = scanned["metainfo"]
    desktop = scanned["desktop"]
    diag_files = scanned["diag"]
    res["changelog"] = {"present": changelog.is_file(), "sections": cl_sections}
    res["desktop"] = desktop
    res["diag_files"] = diag_files

    appstream_results: dict[str, Any] = {}
    has_appstream = shutil.which("appstreamcli") is not None
    for mi in metainfo:
        if has_appstream:
            rc_a, out_a, err_a = run_cmd(["appstreamcli", "validate", "--no-net", str(d / mi)])
            last = out_a.splitlines()[-1] if out_a else err_a
            appstream_results[mi] = {"ok": rc_a == 0, "output": last}
            if rc_a != 0:
                res["issues"].append(f"appstreamcli failed on {mi}: {last}")
        else:
            appstream_results[mi] = {"ok": None, "output": "appstreamcli not installed"}
    res["metainfo"] = appstream_results

    if not changelog.is_file():
        res["warnings"].append("missing CHANGELOG.md")

    todo_text = (dev / "TODO.md").read_text(encoding="utf-8", errors="replace") if (dev / "TODO.md").is_file() else ""
    diag_queued = bool(re.search(r"^\s*-\s*\[\s\].*diag", todo_text, re.I | re.M))
    if not diag_files and not diag_queued:
        res["warnings"].append("no diagnostics module found or queued in TODO.md")

    if deep_governance:
        gov = check_governance_and_storefront(d, is_private)
        res["governance"] = gov
        res["issues"].extend(gov["issues"])
        res["warnings"].extend(gov["warnings"])

    lints = check_compiler_lints(d)
    res["lints"] = lints
    res["warnings"].extend(lints["warnings"])

    res["status"] = "FAIL" if res["issues"] else ("WARN" if res["warnings"] else "PASS")
    return res


def print_portfolio_report(
    plugin_name: str,
    plugin: dict[str, Any],
    results: list[dict[str, Any]],
    unregistered: list[str],
    projects_root: Path,
) -> None:
    if plugin.get("skipped"):
        headroom_note = " [LOW HEADROOM]" if plugin.get("low_headroom") else ""
        print(
            f"{plugin_name}: SKIPPED (projects-only) | source={plugin.get('source_bytes')}B "
            f"| cap={plugin.get('max_bytes')}B | headroom={plugin.get('headroom_bytes')}B{headroom_note}"
        )
    else:
        sync_flag = "OK" if plugin.get("ok") else "DRIFT"
        headroom_note = " [LOW HEADROOM]" if plugin.get("low_headroom") else ""
        print(
            f"{plugin_name}: {sync_flag} | source={plugin.get('source_bytes')}B ({plugin.get('source_sha256')}) "
            f"| installed={plugin.get('installed_bytes')}B ({plugin.get('installed_sha256')}) "
            f"| cap={plugin.get('max_bytes')}B | headroom={plugin.get('headroom_bytes')}B{headroom_note}"
        )
        if plugin.get("mismatches"):
            print(f"WARN {plugin_name} mismatches: {plugin['mismatches']}")
    if unregistered:
        print(f"WARN unregistered folders under {projects_root}: {unregistered}")
    print()
    print("| Project | Status | Sync | Git | Open (T/B/F/D) | Hooks | Lints | Diag | Release |")
    print("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for r in results:
        if "git" not in r:
            print(f"| {r['name']} | {r['status']} | - | missing | - | - | - | - | - |")
            continue
        sync_info = r.get("sync") or {}
        cur_ver = str(sync_info.get("standards_version") or "unversioned")
        sync_lbl = cur_ver if cur_ver == "unversioned" else f"v{cur_ver}"
        pending_cnt = len(sync_info.get("pending_handoffs") or [])
        if pending_cnt:
            sync_lbl = f"{sync_lbl} (+{pending_cnt})"
        g = r["git"]
        dirty = "clean" if g["dirty_count"] == 0 else f"{g['dirty_count']} dirty"
        tag = g["latest_tag"] or "no-tag"
        ld = r["ledgers"]
        counts = "/".join(
            str(ld[k]["open"] if ld[k]["open"] is not None else "-")
            for k in ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md")
        )
        hooks_ok = "ok" if r["hooks"]["ok"] else "ERR"
        lint_info = r.get("lints", {})
        lints_ok = "-" if not lint_info.get("checked") else ("ok" if lint_info.get("ok") else "warn")
        diag = "yes" if r["diag_files"] else "todo"
        rel_bits = ["private" if r["is_private"] else ("LIC" if r["license_files"] else "no-LIC")]
        rel_bits.append("CL" if r["changelog"]["present"] else "no-CL")
        print(f"| {r['name']} | {r['status']} | {sync_lbl} | {dirty} ({tag}) | {counts} | {hooks_ok} | {lints_ok} | {diag} | {' '.join(rel_bits)} |")

    any_notes = False
    for r in results:
        polish_hints = (r.get("governance") or {}).get("readme_polish_hints") or []
        if r.get("issues") or r.get("warnings") or polish_hints:
            if not any_notes:
                print("\nDetails:")
                any_notes = True
            for i in r.get("issues", []):
                print(f"  [FAIL] {r['name']}: {i}")
            for w in r.get("warnings", []):
                print(f"  [WARN] {r['name']}: {w}")
            if polish_hints:
                print(f"  [INFO] {r['name']}: README.md storefront polish suggestion: {', '.join(polish_hints)}")


def _is_documented_suppression(code_part: str) -> bool:
    if "#[allow(" in code_part:
        m = re.search(r"//(.*)$", code_part)
        return bool(m and len(m.group(1).strip()) >= 3)
    m_ts = re.search(r"@ts-(?:ignore|nocheck)\b(.*)$", code_part)
    if m_ts:
        return len(m_ts.group(1).strip(" :-\t*/")) >= 3
    m_es = re.search(r"eslint-disable(?:-next-line|-line)?\b(.*)$", code_part)
    if m_es:
        tail = m_es.group(1)
        return "--" in tail and len(tail.split("--", 1)[1].strip(" \t*/")) >= 3
    m_go = re.search(r"//\s*nolint(?::[^\s/]+)?(.*)$", code_part)
    if m_go:
        tail = m_go.group(1).strip()
        if "//" in tail:
            return len(tail.split("//", 1)[1].strip()) >= 3
        return len(tail) >= 3
    return False


def run_release_preflight(
    project_name: str,
    projects_root: Path,
    private_projects: set[str],
    username: str,
    hostname: str | None = None,
) -> int:
    r = audit_project(project_name, projects_root, private_projects, username, hostname=hostname)
    if "git" not in r:
        print(f"FAIL: Project directory not found: {r['path']}")
        return 1

    checks: list[tuple[str, str, str]] = []

    def add_check(label: str, ok: bool, detail: str) -> None:
        checks.append((label, "PASS" if ok else "FAIL", detail))

    if r["is_private"]:
        add_check("Public release airlock", False, f"{project_name} is marked private/closed-source")
    else:
        add_check("Public release airlock", True, "open-source project eligible")

    g = r["git"]
    bh = g["branch_header"]
    in_sync = ("ahead" not in bh) and ("behind" not in bh)
    add_check("Clean working tree", g["dirty_count"] == 0, f"dirty={g['dirty_count']}")
    add_check("Origin remote synced", bool(g["origin"]) and in_sync, bh)

    manifest_ver = r["manifest"].get("version")
    d = Path(r["path"])
    cl_ok = False
    if r["changelog"]["present"] and manifest_ver:
        cl_txt = (d / "CHANGELOG.md").read_text(encoding="utf-8", errors="replace")
        cl_ok = bool(re.search(rf"(?m)^##\s*\[?v?{re.escape(manifest_ver)}\]?", cl_txt))
    add_check("Manifest + CHANGELOG version", bool(manifest_ver) and cl_ok, f"version={manifest_ver} changelog_match={cl_ok}")

    for mi in r["metainfo"]:
        mi_txt = (d / mi).read_text(encoding="utf-8", errors="replace")
        mi_match = bool(manifest_ver) and f'version="{manifest_ver}"' in mi_txt
        add_check(f"Metainfo version ({mi})", mi_match, f"expected={manifest_ver}")
        if r["metainfo"][mi]["ok"] is not None:
            add_check(f"appstreamcli ({mi})", r["metainfo"][mi]["ok"] is True, r["metainfo"][mi]["output"])

    has_dfv = shutil.which("desktop-file-validate") is not None
    for df in r["desktop"]:
        if has_dfv:
            rc_d, out_d, err_d = run_cmd(["desktop-file-validate", str(d / df)])
            add_check(f"desktop-file-validate ({df})", rc_d == 0, out_d or err_d or "OK")

    add_check("Root LICENSE present", bool(r["license_files"]), str(r["license_files"]))
    add_check("Diagnostics module present", bool(r["diag_files"]), str(r["diag_files"][:3]))
    add_check("Zero tracked secrets", not r["tracked_secrets"], str(r["tracked_secrets"]))
    add_check("Zero privacy/portability hits", not r["privacy_portability_hits"], f"hits={len(r['privacy_portability_hits'])}")

    bugs_path = d / ".Development" / "Bug-Ledger.md"
    high_bugs: list[str] = []
    if bugs_path.is_file():
        for ln in bugs_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.match(r"^\s*-\s*\[\s\]", ln) and re.search(r"\[(High|Critical)\]", ln, re.I):
                high_bugs.append(ln.strip()[:80])
    add_check("Zero open High/Critical bugs", not high_bugs, str(high_bugs))

    rc_sup, out_sup, _ = run_cmd(
        [
            "git",
            "-C",
            str(d),
            "grep",
            "-n",
            "-E",
            r"(#\[allow\(|@ts-ignore|@ts-nocheck|eslint-disable|//\s*nolint)",
            "--",
            "*.rs",
            "*.ts",
            "*.tsx",
            "*.js",
            "*.svelte",
            "*.go",
            ":(exclude).agents",
            ":(exclude).Development",
            ":(exclude)*test*",
        ]
    )
    undoc_sup: list[str] = []
    if rc_sup == 0 and out_sup:
        for ln in out_sup.splitlines():
            parts = ln.split(":", 2)
            code_part = parts[2] if len(parts) == 3 else ln
            if not _is_documented_suppression(code_part):
                undoc_sup.append(ln[:100])
    if undoc_sup:
        checks.append(("Pillar F warning suppressions", "WARN", f"{len(undoc_sup)} undocumented: {undoc_sup[:3]}"))
    else:
        checks.append(("Pillar F warning suppressions", "PASS", "0 undocumented"))

    print(f"Release Pre-Flight: {project_name} (v{manifest_ver or '?'})")
    failed = 0
    for label, status, detail in checks:
        if status == "FAIL":
            failed += 1
        print(f"  [{status}] {label}: {detail}")

    if failed == 0 and manifest_ver and not r["is_private"]:
        print(
            f'\nReady to tag:\n  cd "{d}" && git tag -a v{manifest_ver} -m "Release v{manifest_ver}" && git push origin v{manifest_ver}'
        )
    return 0 if failed == 0 else 1


def check_host_truth(src_agents_md: Path) -> int:
    if not src_agents_md.is_file():
        print(f"FAIL: Missing {src_agents_md}")
        return 1
    txt = src_agents_md.read_text(encoding="utf-8", errors="replace")
    sec1 = txt.split("## 🔍 2.", 1)[0]
    live = detect_toolchains()
    drifts = 0
    for label, ver in sorted(live.items()):
        if not re.search(rf"(?<![A-Za-z0-9_-]){re.escape(label)}(?![A-Za-z0-9_-])", sec1):
            continue
        if re.search(rf"(?<![0-9.]){re.escape(ver)}(?![0-9.])", sec1):
            print(f"  [PASS] {label}: {ver}")
        else:
            drifts += 1
            print(f"  [DRIFT] {label}: live={ver} not found in Section 1 of AGENTS.md")
    return 0 if drifts == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-OS read-only portfolio auditor for Antigravity-Foundry.")
    parser.add_argument("--foundry-root", help="Override Foundry root directory")
    parser.add_argument("--config", help="Override foundry.config.json path")
    parser.add_argument("--project", help="Audit a single project under projects_root")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--release", help="Run single-source release pre-flight for a project")
    parser.add_argument("--check-host", action="store_true", help="Check live host tool versions against AGENTS.md")
    parser.add_argument(
        "--governance",
        action="store_true",
        help="Include deep .agents/, base skills, .Development/ desk, and public README storefront checks",
    )
    parser.add_argument(
        "--queue-handoffs",
        action="store_true",
        help="Write auto-audit-<Project>.md PM handoffs in Foundry .Development/handoffs/ and clear resolved ones",
    )
    args = parser.parse_args()

    foundry_root = get_foundry_root(args.foundry_root)
    config_path = Path(args.config) if args.config else None
    try:
        config = load_config(foundry_root, config_path)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    plugin_name = str(config["standards_plugin_name"])
    projects_root = expand_path(str(config["projects_root"]))
    plugins_dir = expand_path(str(config["plugins_dir"]))
    private_projects = set(config.get("private_projects") or [])
    ignored_dirs = set(config.get("ignored_project_dirs") or []) | {foundry_root.name}
    src_agents_md = foundry_root / "standards" / plugin_name / "rules" / "AGENTS.md"
    installed_agents_md = plugins_dir / plugin_name / "rules" / "AGENTS.md"

    if args.check_host:
        return check_host_truth(src_agents_md)

    username = getpass.getuser()
    hostname = detect_personal_hostname()
    if args.release:
        return run_release_preflight(args.release, projects_root, private_projects, username, hostname=hostname)

    registry_projects = [row["name"] for row in parse_registry_projects(foundry_root / "registry" / "ecosystem.md")]
    all_dirs = (
        sorted(
            p.name
            for p in projects_root.iterdir()
            if p.is_dir() and p.name not in ignored_dirs and not p.name.startswith(".")
        )
        if projects_root.is_dir()
        else []
    )
    unregistered = [p for p in all_dirs if p not in registry_projects]
    targets = [args.project] if args.project else (registry_projects or all_dirs)
    standards_scope = str(config.get("standards_scope") or "global")
    plugin = check_plugin_sync(src_agents_md, installed_agents_md, standards_scope=standards_scope)
    target_version = _target_standards_version(foundry_root, plugin_name)
    results = [
        audit_project(
            name,
            projects_root,
            private_projects,
            username,
            deep_governance=args.governance,
            hostname=hostname,
        )
        for name in targets
    ]
    for r in results:
        if "git" in r:
            r["sync"] = check_project_sync_state(r["name"], Path(r["path"]), foundry_root, target_version)

    queued_handoffs: dict[str, list[str]] | None = None
    if args.queue_handoffs:
        queued_handoffs = queue_audit_handoffs(foundry_root, results)
        for r in results:
            if "git" in r:
                r["sync"] = check_project_sync_state(r["name"], Path(r["path"]), foundry_root, target_version)

    if args.json:
        payload: dict[str, Any] = {"plugin_sync": plugin, "unregistered_dirs": unregistered, "projects": results}
        if queued_handoffs is not None:
            payload["queued_handoffs"] = queued_handoffs
        print(json.dumps(payload, indent=2))
    else:
        print_portfolio_report(plugin_name, plugin, results, unregistered, projects_root)
        if queued_handoffs is not None:
            print(
                f"\nHandoffs queued: written={queued_handoffs['written']} "
                f"cleared={queued_handoffs['cleared']} skipped_applied={queued_handoffs['skipped_applied']}"
            )
            print("Run sync-global-standards.py to refresh the /upgrade-project bundle.")

    has_failures = (not plugin.get("ok")) or any(r["status"] == "FAIL" for r in results)
    return 1 if has_failures else 0


if __name__ == "__main__":
    sys.exit(main())
