"""Zero-leak sensitive text scrubbing helpers for the Studio Hub MCP server."""

from __future__ import annotations

import getpass
import re
import socket
from pathlib import Path

GENERIC_HOSTNAMES: frozenset[str] = frozenset(
    {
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
)

SECRET_SCRUB_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:sk|rk|pk)-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[REDACTED_JWT]"),
    (re.compile(r"\b(?:postgres(?:ql)?|mysql|redis|mongodb(?:\+srv)?)://[^\s\"'`]+", re.I), "[REDACTED_DB_URL]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+"), "/home/[USER]"),
    (re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+"), r"C:\\Users\\[USER]"),
)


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


def scrub_sensitive_text(
    text: str,
    *,
    username: str | None = None,
    hostname: str | None = None,
) -> str:
    """Redact personal usernames, non-generic hostnames, home paths, emails, and credentials."""
    if not text:
        return ""
    out = text
    for pattern, replacement in SECRET_SCRUB_PATTERNS:
        out = pattern.sub(replacement, out)

    live_user = (getpass.getuser() if username is None else username).strip()
    if len(live_user) >= 3 and live_user.lower() not in {"root", "user", "test", "demo", "runner"}:
        out = re.sub(rf"\b{re.escape(live_user)}\b", "[USER]", out, flags=re.I)

    live_host = (detect_personal_hostname() if hostname is None else hostname).strip()
    short_host = live_host.split(".", 1)[0].strip()
    if len(short_host) >= 3 and short_host.lower() not in GENERIC_HOSTNAMES:
        out = re.sub(rf"\b{re.escape(short_host)}\b", "[HOST]", out, flags=re.I)
    return out


def truncate(text: str, limit: int = 120) -> str:
    """Collapse whitespace and bound string length cleanly with an ellipsis."""
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    return flat[: limit - 1] + "…"
