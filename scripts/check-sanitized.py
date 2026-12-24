#!/usr/bin/env python3
"""Cross-OS sanitizer & validator for Antigravity-Foundry.

Validates forbidden files, leaked secrets, personal host paths, JSON validity,
Python syntax (in-memory, zero .pyc writes), and optional --policy / --deny rules.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}
FORBIDDEN_DIR_NAMES = {".Development", "__pycache__"}
FORBIDDEN_FILE_SUFFIXES = (".pyc", ".pyo", ".pem", ".key", ".sqlite", ".db")
FORBIDDEN_FILE_NAMES = {"foundry.config.json", "QUICKSTART.md"}
SAFE_PATH_USERS = {"user", "alice", "bob", "charlie", "example", "your-name", "runner", "username", "test"}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("Google OAuth client secret", re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Discord bot token", re.compile(r"\b[MN][A-Za-z0-9_-]{23,28}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,45}\b")),
    ("API secret key (sk-)", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")),
    ("Slack webhook", re.compile(r"hooks\.slack\.com/services/[A-Za-z0-9_/]+")),
]

HOST_PATH_RE = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\Users\\)([A-Za-z0-9._-]+)")
MNT_PATH_RE = re.compile(r"/mnt/([A-Za-z0-9._-]+)")


def _is_binary(data: bytes) -> bool:
    return b"\x00" in data[:4096]


def _load_policy_rules(policy_path: Path | None, deny_terms: list[str]) -> list[dict[str, Any]]:
    rules: list[dict[str, Any]] = []
    if policy_path:
        raw = json.loads(policy_path.read_text(encoding="utf-8"))
        entries = raw.get("rules", []) if isinstance(raw, dict) else []
        for entry in entries:
            if not isinstance(entry, dict) or not entry.get("pattern"):
                continue
            rules.append(
                {
                    "label": str(entry.get("label") or entry["pattern"]),
                    "regex": re.compile(str(entry["pattern"]), re.IGNORECASE),
                    "allowed_paths": {str(p).replace("\\", "/") for p in (entry.get("allowed_paths") or [])},
                }
            )
    for term in deny_terms:
        rules.append(
            {
                "label": f"deny:{term}",
                "regex": re.compile(re.escape(term), re.IGNORECASE),
                "allowed_paths": set(),
            }
        )
    return rules


def scan_tree(
    root: Path,
    policy_path: Path | None = None,
    deny_terms: list[str] | None = None,
    user_mode: bool = False,
) -> list[str]:
    findings: list[str] = []
    rules = _load_policy_rules(policy_path, deny_terms or [])

    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        for dname in list(dirnames):
            if dname == ".git":
                dirnames.remove(dname)
                continue
            if dname in FORBIDDEN_DIR_NAMES:
                if user_mode and dname == ".Development":
                    dirnames.remove(dname)
                    continue
                rel_dir = (current / dname).relative_to(root).as_posix()
                findings.append(f"{rel_dir}:0:forbidden directory '{dname}'")
                dirnames.remove(dname)
                continue
            if dname in SKIP_DIRS:
                dirnames.remove(dname)

        for fname in sorted(filenames):
            fpath = current / fname
            rel = fpath.relative_to(root).as_posix()

            if fname in FORBIDDEN_FILE_NAMES:
                if user_mode:
                    continue
                findings.append(f"{rel}:0:forbidden local file '{fname}'")
                continue
            if (fname == ".env" or fname.startswith(".env.")) and fname != ".env.example":
                findings.append(f"{rel}:0:forbidden secret file '{fname}'")
                continue
            if fname.lower().endswith(FORBIDDEN_FILE_SUFFIXES):
                findings.append(f"{rel}:0:forbidden binary/key/db artifact '{fname}'")
                continue

            raw_bytes = fpath.read_bytes()
            if _is_binary(raw_bytes):
                continue
            text = raw_bytes.decode("utf-8", errors="replace")

            if fname.endswith(".json") or fname.endswith(".json.tmpl"):
                try:
                    json.loads(text)
                except Exception as exc:
                    findings.append(f"{rel}:0:invalid JSON ({exc})")

            if fname.endswith(".py"):
                try:
                    compile(text, rel, "exec")
                except SyntaxError as exc:
                    findings.append(f"{rel}:{exc.lineno or 0}:Python syntax error ({exc.msg})")

            skip_secret_scan = fname in ("scan-secrets-edit.py", "check-sanitized.py")
            rel_parts = Path(rel).parts
            skip_host_path_scan = user_mode and len(rel_parts) >= 2 and rel_parts[0] == "standards" and rel_parts[1] != "template"
            for lineno, line in enumerate(text.splitlines(), start=1):
                if not skip_secret_scan:
                    for label, pattern in SECRET_PATTERNS:
                        if pattern.search(line):
                            findings.append(f"{rel}:{lineno}:possible secret ({label})")

                if not skip_host_path_scan:
                    for match in HOST_PATH_RE.finditer(line):
                        user = match.group(1)
                        if user.lower() not in SAFE_PATH_USERS and not user.startswith(("<", "{")) and user.strip(".") != "":
                            findings.append(f"{rel}:{lineno}:personal host path '{match.group(0)}'")

                    for match in MNT_PATH_RE.finditer(line):
                        seg = match.group(1)
                        if not seg.startswith(("<", "{")):
                            findings.append(f"{rel}:{lineno}:personal mount path '{match.group(0)}'")

                for rule in rules:
                    if rel in rule["allowed_paths"]:
                        continue
                    if rule["regex"].search(line):
                        findings.append(f"{rel}:{lineno}:disallowed pattern ({rule['label']})")

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Antigravity-Foundry tree for leaks, secrets, JSON, and Python syntax.")
    parser.add_argument("--root", help="Root directory to scan (defaults to repo root)")
    parser.add_argument("--policy", help="Optional JSON policy file with denylist regex rules")
    parser.add_argument("--deny", action="append", default=[], help="Extra literal string to block (repeatable)")
    parser.add_argument(
        "--user-mode",
        action="store_true",
        help="Allow initialized local Foundry files (foundry.config.json, QUICKSTART.md, .Development/, rendered standards/<studio>-standards/ paths)",
    )
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve() if args.root else Path(__file__).resolve().parent.parent
    policy_path = Path(args.policy).expanduser().resolve() if args.policy else None

    findings = scan_tree(root, policy_path=policy_path, deny_terms=args.deny, user_mode=args.user_mode)
    if findings:
        for item in findings:
            print(f"FAIL: {item}", file=sys.stderr)
        print(f"Sanitization check FAILED ({len(findings)} issue(s)).", file=sys.stderr)
        return 1

    print(f"OK: Sanitization, JSON, and Python checks passed for {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
