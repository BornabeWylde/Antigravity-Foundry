#!/usr/bin/env python3
"""Antigravity PreToolUse hook (run_command) — Canonical Antigravity Foundry Template.

Guards against catastrophic deletes, .env leaks, interactive git, staging
local-only workspace paths, and destructive git ops while preserving user
approval prompts for unsandboxed (BypassSandbox: true) commands.
"""

import json
from pathlib import Path
import re
import sys

GIT_GLOBAL_OPT = (
    r'(?:\s+(?:(?:-[Cc]|--git-dir|--work-tree)\s+(?:"[^"]+"|\'[^\']+\'|\S+)'
    r'|--(?:git-dir|work-tree)=(?:"[^"]+"|\'[^\']+\'|\S+)'
    r'|--no-pager|--literal-pathspecs|--glob-pathspecs|--noglob-pathspecs|--icase-pathspecs))'
)
GIT_ADD_PREFIX = rf"\bgit{GIT_GLOBAL_OPT}*\s+add\b"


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
    cmd = str(args.get("CommandLine") or args.get("commandLine") or "")
    cwd = str(data.get("cwd") or "")
    bypass_sandbox = bool(args.get("BypassSandbox") or args.get("bypassSandbox"))

    # 1. Block catastrophic recursive deletes targeting root, drive root, or home
    rm_target = r"(/|/\*|~|\$HOME)(?:\s|$)"
    rm_short = (
        rf"(?:^|[;&|\s])rm\s+(?:-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*|-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*)\s+{rm_target}"
    )
    rm_split = (
        r"(?:^|[;&|\s])rm\s+(?:-[^\n]*\s+)*"
        r"(?:-[a-zA-Z]*r[a-zA-Z]*|--recursive)\s+(?:-[^\n]*\s+)*"
        r"(?:-[a-zA-Z]*f[a-zA-Z]*|--force)\s+" + rm_target
    )
    rm_split_rev = (
        r"(?:^|[;&|\s])rm\s+(?:-[^\n]*\s+)*"
        r"(?:-[a-zA-Z]*f[a-zA-Z]*|--force)\s+(?:-[^\n]*\s+)*"
        r"(?:-[a-zA-Z]*r[a-zA-Z]*|--recursive)\s+" + rm_target
    )
    win_target = r"(?:[A-Za-z]:[\\/]\*?|\$env:USERPROFILE|\$HOME|%USERPROFILE%|~|\\|/)(?:\s|$)"
    ps_rm = (
        r"(?:^|[;&|\s])(?:Remove-Item|ri)\b[^\n]*"
        r"(?:-Recurse\b[^\n]*-Force\b|-Force\b[^\n]*-Recurse\b)[^\n]*\s+" + win_target
    )
    cmd_rd = (
        r"(?:^|[;&|\s])(?:rd|rmdir)\b[^\n]*"
        r"(?:/s\b[^\n]*/q\b|/q\b[^\n]*/s\b)[^\n]*\s+" + win_target
    )
    if (
        re.search(rm_short, cmd)
        or re.search(rm_split, cmd)
        or re.search(rm_split_rev, cmd)
        or re.search(ps_rm, cmd, re.IGNORECASE)
        or re.search(cmd_rd, cmd, re.IGNORECASE)
    ):
        emit(
            {
                "decision": "deny",
                "reason": "Blocked catastrophic recursive delete targeting root, drive root, or home directory.",
            }
        )
        return

    # 2. Block reading/printing .env contents in terminal (allow .env.example)
    if re.search(
        r"\b(?:cat|head|tail|more|less|bat|type|Get-Content|gc)\b[^\n]*(?:^|\s|[/\\])(\.env)(?!\.example\b)(?:\b|$)",
        cmd,
        re.IGNORECASE,
    ):
        emit(
            {
                "decision": "deny",
                "reason": "Blocked: printing .env in terminal is prohibited. Inspect .env.example instead.",
            }
        )
        return

    # 3. Git-specific safety checks
    if re.search(r"\bgit\b", cmd):
        if re.search(r"\b(?:rebase|add|commit)\b[^\n]*\s-i\b", cmd):
            emit(
                {
                    "decision": "deny",
                    "reason": "Blocked interactive git (-i): agent cannot drive interactive prompts.",
                }
            )
            return

        if re.search(GIT_ADD_PREFIX, cmd):
            always_local = re.search(
                r"(?:^|\s|[/\\])(?:\.Development|\.vscode|\.cargo[/\\]config\.toml|\.local-storage|foundry\.config\.json)(?:[/\\]|\b)",
                cmd,
                re.IGNORECASE,
            ) or re.search(r"(?:^|\s|[/\\])\.env(?!\.example\b)\b", cmd, re.IGNORECASE)
            if always_local:
                emit(
                    {
                        "decision": "deny",
                        "reason": "Blocked: never stage local-only paths (.Development/, .vscode/, .cargo/config.toml, .local-storage/, foundry.config.json) or .env.",
                    }
                )
                return

            target_dir = Path(cwd) if cwd else None
            c_match = re.search(r'\bgit\b[^\n]*\s-C\s+(?:"([^"]+)"|\'([^\']+)\'|(\S+))', cmd)
            if c_match:
                raw_c = c_match.group(1) or c_match.group(2) or c_match.group(3)
                c_path = Path(raw_c)
                target_dir = c_path if c_path.is_absolute() or target_dir is None else (target_dir / c_path)
            is_public_foundry = bool(target_dir) and (target_dir / "foundry.config.example.json").is_file()
            if not is_public_foundry and re.search(
                r"(?:^|\s|[/\\])\.agents(?:[/\\]|\b)",
                cmd,
                re.IGNORECASE,
            ):
                emit(
                    {
                        "decision": "deny",
                        "reason": "Blocked: never stage .agents/ in this workspace.",
                    }
                )
                return

        if re.search(GIT_ADD_PREFIX + r"[^\n]*(?:\s-f\b|\s--force\b)", cmd):
            emit(
                {
                    "decision": "force_ask",
                    "reason": "Force-staging (git add -f / --force) can stage gitignored secrets or local-only files. Confirm explicitly.",
                }
            )
            return

        if re.search(r"--no-verify|--no-gpg-sign", cmd):
            emit(
                {
                    "decision": "force_ask",
                    "reason": "Git command skips hooks (--no-verify) or GPG signing. Approve only if explicitly requested.",
                }
            )
            return

        destructive = [
            (r"\bpush\b[^\n]*(?:\s--force\b|\s-f\b)", "force push"),
            (r"\breset\b[^\n]*--hard\b", "hard reset"),
            (r"\bclean\b[^\n]*-[^\n]*[fdx]", "git clean (destructive)"),
            (r"\bbranch\b[^\n]*-[dD]\b[^\n]*\b(?:main|master)\b", "delete main/master branch"),
        ]
        for pattern, label in destructive:
            if re.search(pattern, cmd):
                emit(
                    {
                        "decision": "force_ask",
                        "reason": f"Destructive git command ({label}) requires explicit confirmation.",
                    }
                )
                return

    # 4. Never silently auto-allow unsandboxed host/network commands
    if bypass_sandbox:
        emit({"decision": "ask"})
        return

    emit({"decision": "allow"})


if __name__ == "__main__":
    main()
