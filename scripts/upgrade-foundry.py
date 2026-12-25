#!/usr/bin/env python3
"""Manifest-protected self-upgrader for Antigravity-Foundry.

Pure Python 3 stdlib (zero external dependencies). Protects user config,
registry/ecosystem.md, .Development/ notes, user-added files, and any
locally customized engine files using .foundry-manifest.json SHA-256 sums.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from foundry_lib import atomic_write_bytes, atomic_write_text, get_foundry_root  # noqa: E402

# --- Constants ---

DEFAULT_REPO = "BornabeWylde/Antigravity-Foundry"
ALLOWED_GITHUB_HOSTS = {
    "api.github.com",
    "github.com",
    "codeload.github.com",
    "objects.githubusercontent.com",
}
MANIFEST_NAME = ".foundry-manifest.json"
MANIFEST_SCHEMA = 1
SACRED_TOP_LEVEL = {
    "foundry.config.json",
    "QUICKSTART.md",
    ".Development",
    ".vscode",
    ".git",
    ".env",
}
SACRED_REL_PATHS = {"registry/ecosystem.md"}
HOOK_NORMALIZE_PATHS = {
    ".agents/hooks.json",
    "templates/common/hooks/hooks.json.tmpl",
}
EXECUTABLE_REL_PREFIXES = (
    "scripts/",
    ".agents/hooks/",
    "templates/common/hooks/",
    "standards/template/hooks/",
    "standards/template/mcp/",
)
EXECUTABLE_EXACT_PATHS = {
    "standards/template/skills/art-direction/scripts/render-contact-sheet.py",
    "standards/template/skills/upgrade-project/scripts/inspect-project.py",
    "standards/template/skills/hub/scripts/conversations_ctl.py",
    "standards/template/skills/hub/scripts/touchpoints_ctl.py",
}
RETIRED_ENGINE_PATHS = {
    ".agents/skills/manage/SKILL.md",
}
USER_AGENT = "Antigravity-Foundry-Upgrader"
VERSION_HEADING_RE = re.compile(r"^##\s+\[?v?(\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.]+)?)\]?", re.MULTILINE)


# --- Helpers ---


class _AllowlistedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject HTTP redirects to non-HTTPS or non-allowlisted hosts."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        _validate_github_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _validate_github_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Refusing non-HTTPS URL: {url}")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_GITHUB_HOSTS:
        raise ValueError(f"Refusing redirect or download from non-allowlisted host: {host}")


def _is_executable_path(rel_posix: str) -> bool:
    if "/audit_checks/" in f"/{rel_posix}" or "/mc_core/" in f"/{rel_posix}":
        return False
    if rel_posix in EXECUTABLE_EXACT_PATHS:
        return True
    if rel_posix.startswith(EXECUTABLE_REL_PREFIXES) and rel_posix.endswith((".py", ".sh")):
        return True
    if "/scripts/" in rel_posix and rel_posix.endswith(".py"):
        return True
    return False


def _load_json_dict(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _extract_version_from_changelog(root: Path) -> str | None:
    changelog = root / "CHANGELOG.md"
    if not changelog.is_file():
        return None
    text = changelog.read_text(encoding="utf-8", errors="replace")
    match = VERSION_HEADING_RE.search(text)
    return match.group(1) if match else None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_hash_bytes(data: bytes) -> bytes:
    """Normalize CRLF -> LF for text files so Windows checkouts never trigger false conflicts."""
    if b"\x00" in data[:4096]:
        return data
    return data.replace(b"\r\n", b"\n")


def detect_local_version(foundry_root: Path) -> str:
    manifest = _load_json_dict(foundry_root / MANIFEST_NAME)
    if isinstance(manifest.get("version"), str) and manifest["version"].strip():
        return manifest["version"].strip().lstrip("v")
    cl_ver = _extract_version_from_changelog(foundry_root)
    return cl_ver or "0.0.0"


def normalize_hook_bytes(rel_posix: str, data: bytes, python_cmd: str | None) -> bytes:
    """Normalize /init-stamped python_cmd back to python3 before hashing hooks."""
    if rel_posix not in HOOK_NORMALIZE_PATHS or not python_cmd or python_cmd == "python3":
        return data
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    needle = f'"command": "{python_cmd} '
    replacement = '"command": "python3 '
    if needle in text:
        text = text.replace(needle, replacement)
    return text.encode("utf-8")


def is_sacred(rel_posix: str, studio_plugin_name: str | None) -> bool:
    rel_clean = rel_posix.replace("\\", "/").lstrip("/")
    if not rel_clean:
        return True
    parts = rel_clean.split("/")
    top = parts[0]
    if top in SACRED_TOP_LEVEL:
        return True
    if rel_clean in SACRED_REL_PATHS:
        return True
    if top.startswith(".env.") and top != ".env.example":
        return True
    if studio_plugin_name and rel_clean.startswith(f"standards/{studio_plugin_name}/"):
        return True
    return False


# --- Network & Archive Handling ---


def _build_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_AllowlistedRedirectHandler())


def fetch_release_info(repo: str, tag: str | None = None, timeout: int = 15) -> dict[str, Any]:
    if tag:
        url = f"https://api.github.com/repos/{repo}/releases/tags/{urllib.parse.quote(tag)}"
    else:
        url = f"https://api.github.com/repos/{repo}/releases/latest"
    _validate_github_url(url)
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
        },
    )
    opener = _build_opener()
    try:
        with opener.open(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 403:
            raise RuntimeError(
                "GitHub API rate limit reached (60 req/hr anonymous). "
                "Download the release ZIP manually and re-run with --zip <path>."
            ) from exc
        if exc.code == 404:
            target = f"tag '{tag}'" if tag else "latest release"
            raise RuntimeError(f"Could not find {target} in {repo}.") from exc
        raise RuntimeError(f"GitHub API request failed (HTTP {exc.code}).") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Unable to reach GitHub ({exc.reason}). "
            "If offline, download the release ZIP and re-run with --zip <path>."
        ) from exc

    if not isinstance(payload, dict):
        raise RuntimeError("Unexpected GitHub release API response.")
    return payload


def download_release_zip(url: str, dest_file: Path, timeout: int = 60) -> None:
    _validate_github_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    opener = _build_opener()
    dest_file.parent.mkdir(parents=True, exist_ok=True)
    try:
        with opener.open(req, timeout=timeout) as resp:
            data = resp.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Failed to download release archive (HTTP {exc.code}). "
            "Try downloading manually and passing --zip <path>."
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Unable to download release archive ({exc.reason}). "
            "Try downloading manually and passing --zip <path>."
        ) from exc
    atomic_write_bytes(dest_file, data)


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> Path:
    """Safely extract a release ZIP, rejecting Zip-Slip traversal attacks."""
    dest_resolved = dest_dir.resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            member_name = info.filename
            if member_name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", member_name):
                raise ValueError(f"Unsafe absolute path in ZIP archive: {member_name}")
            parts = Path(member_name.replace("\\", "/")).parts
            if ".." in parts:
                raise ValueError(f"Unsafe path traversal in ZIP archive: {member_name}")
            target = (dest_resolved / member_name).resolve()
            if target != dest_resolved and dest_resolved not in target.parents:
                raise ValueError(f"ZIP entry escapes extraction root: {member_name}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)

    entries = [p for p in dest_resolved.iterdir() if p.name != "__MACOSX"]
    extracted_root = entries[0] if len(entries) == 1 and entries[0].is_dir() else dest_resolved

    if not (extracted_root / "scripts" / "init-render.py").is_file() or not (
        extracted_root / "standards" / "template"
    ).is_dir():
        raise ValueError(
            "Archive does not look like a valid Antigravity-Foundry release "
            "(missing scripts/init-render.py or standards/template/)."
        )
    return extracted_root


# --- Classification, Backup & Apply ---


def _collect_incoming_files(incoming_root: Path, studio_plugin_name: str | None) -> tuple[str, dict[str, str]]:
    manifest = _load_json_dict(incoming_root / MANIFEST_NAME)
    manifest_files = manifest.get("files")
    if isinstance(manifest_files, dict) and manifest_files:
        version = str(manifest.get("version") or _extract_version_from_changelog(incoming_root) or "unknown").lstrip("v")
        filtered: dict[str, str] = {}
        for rel, sha in sorted(manifest_files.items()):
            rel_posix = str(rel).replace("\\", "/")
            if rel_posix == MANIFEST_NAME or is_sacred(rel_posix, studio_plugin_name):
                continue
            if (incoming_root / rel_posix).is_file():
                filtered[rel_posix] = str(sha)
        return version, filtered

    version = _extract_version_from_changelog(incoming_root) or "unknown"
    scanned: dict[str, str] = {}
    for path in sorted(incoming_root.rglob("*")):
        if not path.is_file():
            continue
        rel_posix = path.relative_to(incoming_root).as_posix()
        if rel_posix == MANIFEST_NAME or "__pycache__" in rel_posix.split("/") or path.suffix == ".pyc":
            continue
        if is_sacred(rel_posix, studio_plugin_name):
            continue
        scanned[rel_posix] = sha256_bytes(_canonical_hash_bytes(path.read_bytes()))
    return version, scanned


def classify_upgrade(
    foundry_root: Path,
    incoming_root: Path,
    force_engine: bool = False,
) -> dict[str, Any]:
    config = _load_json_dict(foundry_root / "foundry.config.json")
    host_cfg = config.get("host") if isinstance(config.get("host"), dict) else {}
    python_cmd = str(host_cfg.get("python_cmd")) if host_cfg.get("python_cmd") else None
    studio_plugin_name = (
        str(config.get("standards_plugin_name")) if config.get("standards_plugin_name") else None
    )

    local_manifest = _load_json_dict(foundry_root / MANIFEST_NAME)
    has_manifest = isinstance(local_manifest.get("files"), dict)
    old_files: dict[str, str] = (
        {str(k).replace("\\", "/"): str(v) for k, v in local_manifest["files"].items()}
        if has_manifest
        else {}
    )
    local_version = detect_local_version(foundry_root)
    incoming_version, incoming_files = _collect_incoming_files(incoming_root, studio_plugin_name)

    added: list[str] = []
    updated: list[str] = []
    unchanged: list[str] = []
    conflicts: list[str] = []
    skipped_sacred: list[str] = []

    for path in sorted(incoming_root.rglob("*")):
        if path.is_file():
            rel = path.relative_to(incoming_root).as_posix()
            if rel != MANIFEST_NAME and is_sacred(rel, studio_plugin_name):
                skipped_sacred.append(rel)

    for rel, new_sha in sorted(incoming_files.items()):
        local_path = foundry_root / rel
        if not local_path.is_file():
            added.append(rel)
            continue
        raw_local = local_path.read_bytes()
        norm_local = normalize_hook_bytes(rel, _canonical_hash_bytes(raw_local), python_cmd)
        local_sha = sha256_bytes(norm_local)
        if local_sha == new_sha:
            unchanged.append(rel)
            continue
        if force_engine or (has_manifest and rel in old_files and local_sha == old_files[rel]):
            updated.append(rel)
        else:
            conflicts.append(rel)

    user_extras: list[str] = []
    retired: list[str] = []
    for rel in sorted(old_files.keys()):
        if rel not in incoming_files and (foundry_root / rel).is_file() and not is_sacred(rel, studio_plugin_name):
            if rel in RETIRED_ENGINE_PATHS:
                raw_local = (foundry_root / rel).read_bytes()
                local_sha = sha256_bytes(normalize_hook_bytes(rel, _canonical_hash_bytes(raw_local), python_cmd))
                if force_engine or local_sha == old_files[rel]:
                    retired.append(rel)
                    continue
            user_extras.append(rel)

    return {
        "local_version": local_version,
        "incoming_version": incoming_version,
        "has_manifest": has_manifest,
        "python_cmd": python_cmd,
        "studio_plugin_name": studio_plugin_name,
        "standards_scope": str(config.get("standards_scope") or "global"),
        "added": added,
        "updated": updated,
        "retired": retired,
        "unchanged": unchanged,
        "conflicts": conflicts,
        "skipped_sacred": sorted(set(skipped_sacred)),
        "preserved_extras": user_extras,
        "incoming_files": incoming_files,
        "old_files": old_files,
    }


def create_backup_zip(foundry_root: Path, old_version: str, rel_paths: list[str]) -> Path:
    archive_dir = foundry_root / ".Development" / "05-Archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    safe_ver = re.sub(r"[^A-Za-z0-9._-]+", "-", old_version) or "unknown"
    backup_path = archive_dir / f"foundry-backup-v{safe_ver}.zip"
    counter = 1
    while backup_path.exists():
        backup_path = archive_dir / f"foundry-backup-v{safe_ver}-{counter}.zip"
        counter += 1

    to_backup = sorted(set(rel_paths + ([MANIFEST_NAME] if (foundry_root / MANIFEST_NAME).is_file() else [])))
    with zipfile.ZipFile(backup_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in to_backup:
            src = foundry_root / rel
            if src.is_file():
                zf.write(src, arcname=rel)
    return backup_path


def apply_upgrade(
    foundry_root: Path,
    incoming_root: Path,
    target_version: str | None = None,
    force_engine: bool = False,
    run_render: bool = True,
    sync_global: bool = False,
) -> dict[str, Any]:
    plan = classify_upgrade(foundry_root, incoming_root, force_engine=force_engine)
    resolved_version = (target_version or plan["incoming_version"]).lstrip("v")

    backup_candidates = list(plan["updated"]) + list(plan["conflicts"]) + list(plan.get("retired") or [])
    backup_path: Path | None = None
    if backup_candidates or plan["added"]:
        backup_path = create_backup_zip(foundry_root, plan["local_version"], backup_candidates)

    for rel in plan.get("retired") or []:
        retired_path = foundry_root / rel
        if retired_path.is_file():
            retired_path.unlink()
            parent = retired_path.parent
            while parent != foundry_root and parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent

    for rel in plan["added"] + plan["updated"]:
        src = incoming_root / rel
        dst = foundry_root / rel
        atomic_write_bytes(dst, src.read_bytes())
        if os.name != "nt" and _is_executable_path(rel):
            mode = stat.S_IMODE(dst.stat().st_mode)
            os.chmod(dst, mode | 0o111)

    staging_dir: Path | None = None
    if plan["conflicts"]:
        safe_ver = re.sub(r"[^A-Za-z0-9._-]+", "-", resolved_version) or "new"
        staging_dir = foundry_root / ".Development" / "03-Planning" / f"upgrade-v{safe_ver}"
        for rel in plan["conflicts"]:
            src = incoming_root / rel
            dst = staging_dir / rel
            atomic_write_bytes(dst, src.read_bytes())

    new_manifest_files: dict[str, str] = {}
    conflict_set = set(plan["conflicts"])
    old_files = plan["old_files"]
    for rel, new_sha in sorted(plan["incoming_files"].items()):
        if rel in conflict_set:
            if rel in old_files:
                new_manifest_files[rel] = old_files[rel]
            continue
        new_manifest_files[rel] = new_sha

    manifest_payload = {
        "schema": MANIFEST_SCHEMA,
        "version": resolved_version,
        "files": new_manifest_files,
    }
    atomic_write_text(foundry_root / MANIFEST_NAME, json.dumps(manifest_payload, indent=2) + "\n")

    render_result: dict[str, Any] | None = None
    sync_result: dict[str, Any] | None = None
    config_path = foundry_root / "foundry.config.json"
    if run_render and config_path.is_file():
        init_script = foundry_root / "scripts" / "init-render.py"
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(init_script),
                "--foundry-root",
                str(foundry_root),
                "--apply",
                "--no-install",
                "--json",
            ],
            capture_output=True,
            text=True,
        )
        render_result = {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stderr": proc.stderr.strip(),
        }
        if sync_global and plan["standards_scope"] == "global" and proc.returncode == 0:
            sync_script = foundry_root / "scripts" / "sync-global-standards.py"
            if sync_script.is_file():
                sproc = subprocess.run(
                    [sys.executable, "-B", str(sync_script), "--foundry-root", str(foundry_root)],
                    capture_output=True,
                    text=True,
                )
                sync_result = {
                    "ok": sproc.returncode == 0,
                    "returncode": sproc.returncode,
                    "stdout": sproc.stdout.strip(),
                    "stderr": sproc.stderr.strip(),
                }

    return {
        "mode": "apply",
        "from_version": plan["local_version"],
        "to_version": resolved_version,
        "has_manifest": plan["has_manifest"],
        "force_engine": force_engine,
        "added": plan["added"],
        "updated": plan["updated"],
        "retired": plan.get("retired") or [],
        "unchanged_count": len(plan["unchanged"]),
        "conflicts": plan["conflicts"],
        "skipped_sacred": plan["skipped_sacred"],
        "preserved_extras": plan["preserved_extras"],
        "backup_zip": str(backup_path) if backup_path else None,
        "conflict_staging_dir": str(staging_dir) if staging_dir else None,
        "render": render_result,
        "sync_global": sync_result,
    }


def _print_summary(result: dict[str, Any]) -> None:
    if result.get("mode") == "check":
        print(f"Installed: v{result['local_version']}")
        if result.get("latest_version"):
            print(f"Latest:    v{result['latest_version']}")
        if result.get("update_available") is not None:
            status = "Update available" if result["update_available"] else "Up to date"
            print(f"Status:    {status}")
        if result.get("release_url"):
            print(f"Release:   {result['release_url']}")
        if result.get("conflicts"):
            print(f"Customized (will be staged, never overwritten): {len(result['conflicts'])}")
            for rel in result["conflicts"]:
                print(f"  - {rel}")
        if result.get("added") is not None:
            print(f"New files: {len(result['added'])}, Unmodified updates: {len(result['updated'])}")
        return

    print(f"Upgraded: v{result['from_version']} -> v{result['to_version']}")
    print(
        f"Added: {len(result['added'])}, Updated: {len(result['updated'])}, "
        f"Unchanged: {result['unchanged_count']}, Conflicts staged: {len(result['conflicts'])}"
    )
    if result.get("backup_zip"):
        print(f"Rollback backup: {result['backup_zip']}")
    if result.get("conflict_staging_dir"):
        print(f"Customized files preserved! Incoming versions staged at: {result['conflict_staging_dir']}")
        for rel in result["conflicts"]:
            print(f"  - {rel}")
    if result.get("render"):
        rstat = "OK" if result["render"]["ok"] else f"FAILED ({result['render']['stderr']})"
        print(f"Re-render (init-render.py --apply): {rstat}")
    if result.get("sync_global"):
        sstat = "OK" if result["sync_global"]["ok"] else f"FAILED ({result['sync_global']['stderr']})"
        print(f"Global plugin sync: {sstat}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Manifest-protected self-upgrader for Antigravity-Foundry.")
    parser.add_argument("--foundry-root", help="Override Foundry workspace directory")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="Check latest release or preview a local --zip")
    action.add_argument("--apply", action="store_true", help="Apply upgrade safely using manifest protection")
    parser.add_argument("--tag", help="Target a specific release tag (e.g., v0.1.3)")
    parser.add_argument("--zip", dest="zip_path", help="Use a local release ZIP instead of downloading from GitHub")
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub owner/repo (default: {DEFAULT_REPO})")
    parser.add_argument(
        "--force-engine",
        action="store_true",
        help="Update differing engine files even without a matching manifest (never touches sacred user data)",
    )
    parser.add_argument("--no-render", action="store_true", help="Skip re-running init-render.py --apply")
    parser.add_argument("--sync-global", action="store_true", help="Run sync-global-standards.py after re-render")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    foundry_root = get_foundry_root(args.foundry_root)
    if not args.check and not args.apply:
        args.check = True

    try:
        if args.zip_path:
            zip_file = Path(args.zip_path).expanduser().resolve()
            if not zip_file.is_file():
                raise FileNotFoundError(f"ZIP archive not found: {zip_file}")
            with tempfile.TemporaryDirectory() as tmp:
                incoming_root = safe_extract_zip(zip_file, Path(tmp) / "extracted")
                if args.check:
                    plan = classify_upgrade(foundry_root, incoming_root, force_engine=args.force_engine)
                    result: dict[str, Any] = {
                        "mode": "check",
                        "source": str(zip_file),
                        "local_version": plan["local_version"],
                        "latest_version": plan["incoming_version"],
                        "update_available": plan["local_version"] != plan["incoming_version"],
                        "has_manifest": plan["has_manifest"],
                        "added": plan["added"],
                        "updated": plan["updated"],
                        "conflicts": plan["conflicts"],
                        "skipped_sacred": plan["skipped_sacred"],
                        "preserved_extras": plan["preserved_extras"],
                    }
                else:
                    result = apply_upgrade(
                        foundry_root,
                        incoming_root,
                        target_version=args.tag,
                        force_engine=args.force_engine,
                        run_render=not args.no_render,
                        sync_global=args.sync_global,
                    )
        else:
            release = fetch_release_info(args.repo, tag=args.tag)
            latest_tag = str(release.get("tag_name") or "").strip()
            latest_version = latest_tag.lstrip("v") or "unknown"
            local_version = detect_local_version(foundry_root)
            zipball_url = str(release.get("zipball_url") or "")
            if args.check:
                result = {
                    "mode": "check",
                    "source": args.repo,
                    "local_version": local_version,
                    "latest_version": latest_version,
                    "latest_tag": latest_tag,
                    "update_available": local_version != latest_version,
                    "release_url": str(release.get("html_url") or ""),
                    "release_notes": str(release.get("body") or ""),
                    "zipball_url": zipball_url,
                    "has_manifest": (foundry_root / MANIFEST_NAME).is_file(),
                }
            else:
                if not zipball_url:
                    raise RuntimeError("Release metadata does not include a zipball_url.")
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    dl_zip = tmp_path / "release.zip"
                    download_release_zip(zipball_url, dl_zip)
                    incoming_root = safe_extract_zip(dl_zip, tmp_path / "extracted")
                    result = apply_upgrade(
                        foundry_root,
                        incoming_root,
                        target_version=latest_version,
                        force_engine=args.force_engine,
                        run_render=not args.no_render,
                        sync_global=args.sync_global,
                    )
    except Exception as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        _print_summary(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
