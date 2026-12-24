#!/usr/bin/env python3
"""Antigravity PreToolUse hook (write_file | edit_file) — Canonical Antigravity Foundry Template.

Scans written/edited content (including multi-edit `Edits[]` payloads) for
accidental secrets, OAuth tokens, API keys, or private keys before writing.
"""

import json
import re
import sys

PATTERNS = [
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("Google OAuth client secret", re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Discord bot token", re.compile(r"\b[MN][A-Za-z0-9_-]{23,28}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,45}\b")),
    ("API secret key (sk-)", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")),
    ("Slack webhook", re.compile(r"hooks\.slack\.com/services/[A-Za-z0-9_/]+")),
    (
        "Generic api_key assignment",
        re.compile(r"\bapi[_-]?key\b\s*[:=]\s*['\"][^'\"]{12,}", re.IGNORECASE),
    ),
    (
        "Generic secret assignment",
        re.compile(
            r"\b(?:client_secret|private_key|access_token|refresh_token)\b\s*[:=]\s*['\"][^'\"]{12,}",
            re.IGNORECASE,
        ),
    ),
    # Append project-specific secret patterns below during /newproject if needed.
]


def emit(obj: dict[str, str]) -> None:
    sys.stdout.write(json.dumps(obj) + "\n")


def main() -> None:
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        emit({"decision": "allow"})
        return

    args = (data.get("toolCall") or {}).get("args") or {}
    target_path = str(args.get("Path") or args.get("path") or "")
    base_name = target_path.replace("\\", "/").rsplit("/", 1)[-1]

    # Allow gitignored .env, .env.example, and this hook script itself
    if base_name in (".env", ".env.example", "scan-secrets-edit.py"):
        emit({"decision": "allow"})
        return

    parts: list[str] = []
    for key in ("Content", "Replacement"):
        val = args.get(key)
        if isinstance(val, str):
            parts.append(val)

    edits = args.get("Edits")
    if isinstance(edits, list):
        for item in edits:
            if isinstance(item, dict) and isinstance(item.get("Replacement"), str):
                parts.append(item["Replacement"])

    text = "\n".join(parts)
    if not text:
        emit({"decision": "allow"})
        return

    hits = [name for name, pattern in PATTERNS if pattern.search(text)]
    if not hits:
        emit({"decision": "allow"})
        return

    emit(
        {
            "decision": "force_ask",
            "reason": f"Possible secret detected ({', '.join(hits)}) in edit to {base_name or '(file)'}. Secrets belong in .env or OS keyring, never tracked files.",
        }
    )


if __name__ == "__main__":
    main()
