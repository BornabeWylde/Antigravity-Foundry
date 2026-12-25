#!/usr/bin/env python3
"""Read-only delta cursor & atomic touchpoint ledger helper for Studio Mission Control.

Pure Python 3 stdlib (zero external dependencies, zero studio-specific tokens).
Maintains `.Development/01-References/Project-Touchpoints.json` (gitignored,
pretty-printed, capped at the last 10 events per project) with strict
closed-source redaction for private repositories.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# --- Constants ---

TOUCHPOINTS_SCHEMA = 1
MAX_EVENTS_PER_PROJECT = 10
TOUCHPOINTS_REL_PATH = Path(".Development") / "01-References" / "Project-Touchpoints.json"
SHA_HEX_RE = re.compile(r"^[0-9a-f]{7,40}$", re.I)
LICENSE_LINE_RE = re.compile(r"(?m)^\s*-\s*\*\*License(?:\s+Policy)?:?\*\*:?\s*(.+)$")

GENERIC_HOSTNAMES = frozenset(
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

SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9._-]{10,}\.[A-Za-z0-9._-]{10,}\b"), "[REDACTED_JWT]"),
    (
        re.compile(
            r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|xox[baprs]-[A-Za-z0-9-]{15,})\b"
        ),
        "[REDACTED_TOKEN]",
    ),
    (
        re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s\"'`]+", re.I),
        "[REDACTED_DB_URL]",
    ),
    (re.compile(r"(?i)\b(bearer|token|apikey|api_key|secret|password)\s*[:=]\s*([^\s,;\"'`]{6,})"), r"\1=[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?:/home/|/Users/)[A-Za-z0-9._-]+"), "/home/[USER]"),
    (re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+", re.I), r"C:\\Users\\[USER]"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "[REDACTED_IP]"),
)


# --- Public API ---


def scrub_sensitive_text(text: str) -> str:
    """Redact emails, tokens, home paths, IPs, and personal hostnames case-insensitively."""
    if not text:
        return ""
    out = text
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    host = _detect_personal_hostname()
    if host:
        out = re.sub(rf"\b{re.escape(host)}\b", "[HOST]", out, flags=re.I)
    return out


def resolve_foundry_and_projects(
    foundry_root: Path | None = None,
    projects_root: Path | None = None,
) -> tuple[Path, Path]:
    """Resolve `(foundry_root, projects_root)` from args, `foundry.config.json`, or parent layout."""
    res_foundry = (foundry_root or Path.cwd()).expanduser().resolve()
    if projects_root is not None:
        return res_foundry, projects_root.expanduser().resolve()
    cfg = _read_json_dict(res_foundry / "foundry.config.json")
    raw_proj = str(cfg.get("projects_root") or "").strip()
    if raw_proj:
        cand = Path(os.path.expandvars(raw_proj)).expanduser()
        return res_foundry, cand.resolve()
    return res_foundry, res_foundry.parent.resolve()


def resolve_brain_root(brain_root: Path | None = None) -> Path:
    """Resolve Antigravity's local `brain/` conversation directory."""
    if brain_root is not None:
        return brain_root.expanduser().resolve()
    env_brain = os.environ.get("ANTIGRAVITY_BRAIN_ROOT", "").strip()
    if env_brain:
        return Path(env_brain).expanduser().resolve()
    app_data = os.environ.get("ANTIGRAVITY_APP_DATA_DIR", "").strip()
    if app_data:
        return Path(app_data).expanduser().resolve() / "brain"
    return Path.home() / ".gemini" / "antigravity" / "brain"


def is_private_agent_charter(agent_txt: str) -> bool:
    """Return True strictly when `agent.md` declares a Proprietary / Private / Closed-Source license."""
    m = LICENSE_LINE_RE.search(agent_txt)
    if not m:
        return False
    lic = m.group(1).strip()
    if re.search(r"\binternal\b", lic, re.I):
        return False
    return bool(re.search(r"\b(?:proprietary|private)\b|closed-source", lic, re.I))


def is_project_private(
    project_name: str,
    foundry_root: Path,
    projects_root: Path | None = None,
) -> bool:
    """Discover whether `project_name` is closed-source across config, bundle, registry, and `agent.md`."""
    pname_low = project_name.strip().lower()
    if not pname_low or pname_low in {"foundry", foundry_root.name.lower()}:
        return False

    cfg = _read_json_dict(foundry_root / "foundry.config.json")
    for item in cfg.get("private_projects") or []:
        if isinstance(item, str) and item.strip().lower() == pname_low:
            return True

    standards_dir = foundry_root / "standards"
    if standards_dir.is_dir():
        for manifest_path in sorted(standards_dir.glob("*/skills/upgrade-project/bundle/manifest.json")):
            mdata = _read_json_dict(manifest_path)
            for item in mdata.get("private_projects") or []:
                if isinstance(item, str) and item.strip().lower() == pname_low:
                    return True

    reg_path = foundry_root / "registry" / "ecosystem.md"
    if reg_path.is_file():
        for line in reg_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("| **`"):
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            m_name = re.match(r"^\*\*`([^`]+)`\*\*", cols[0]) if cols else None
            if (
                m_name
                and m_name.group(1).strip().lower() == pname_low
                and len(cols) >= 3
                and not re.search(r"\binternal\b", cols[2], re.I)
                and re.search(r"\b(?:private|proprietary)\b|closed-source", cols[2], re.I)
            ):
                return True

    if projects_root is not None:
        agent_md = projects_root / project_name / ".agents" / "rules" / "agent.md"
        if agent_md.is_file():
            try:
                atxt = agent_md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                atxt = ""
            if is_private_agent_charter(atxt):
                return True

    return False


def load_touchpoints_ledger(foundry_root: Path) -> dict[str, list[dict[str, Any]]]:
    """Load normalized `{project_name: [events...]}` from `Project-Touchpoints.json`."""
    tp_path = foundry_root / TOUCHPOINTS_REL_PATH
    raw = _read_json_dict(tp_path)
    if not raw:
        return {}
    projects_obj = raw.get("projects") if isinstance(raw.get("projects"), dict) else raw
    if not isinstance(projects_obj, dict):
        return {}
    normalized: dict[str, list[dict[str, Any]]] = {}
    for pname, entries in projects_obj.items():
        if pname in {"schema", "updated_at"}:
            continue
        if isinstance(entries, dict):
            normalized[str(pname)] = [entries]
        elif isinstance(entries, list):
            valid = [e for e in entries if isinstance(e, dict)]
            if valid:
                normalized[str(pname)] = valid
    return normalized


def compute_project_delta(
    foundry_root: Path,
    project_name: str,
    *,
    projects_root: Path | None = None,
    brain_root: Path | None = None,
    chat_id: str | None = None,
    max_git_commits: int = 15,
) -> dict[str, Any]:
    """Compute a live delta cursor (`start_line` + `git log <sha>..HEAD --stat`) without stale cache assumptions."""
    res_foundry, res_projects = resolve_foundry_and_projects(foundry_root, projects_root)
    res_brain = resolve_brain_root(brain_root)
    project_dir = res_projects / project_name
    is_priv = is_project_private(project_name, res_foundry, res_projects)

    ledger = load_touchpoints_ledger(res_foundry)
    lookup_low = {k.lower(): k for k in ledger}
    canonical_key = lookup_low.get(project_name.lower(), project_name)
    history = ledger.get(canonical_key, [])
    last_entry = max(history, key=lambda e: str(e.get("timestamp") or "")) if history else None

    prev_chat_id = str(last_entry.get("chat_id") or "").strip() if last_entry else ""
    req_chat_id = (chat_id or "").strip()
    effective_chat_id = req_chat_id or prev_chat_id
    prev_line = int(last_entry.get("last_transcript_line") or 0) if last_entry else 0

    transcript_path = (
        (res_brain / effective_chat_id / ".system_generated" / "logs" / "transcript.jsonl")
        if effective_chat_id
        else None
    )
    transcript_exists = bool(transcript_path and transcript_path.is_file())
    total_lines = _count_file_lines(transcript_path) if transcript_exists and transcript_path is not None else 0

    if last_entry is None:
        start_line = 1
        transcript_reset = False
        transcript_reason = "first_touchpoint"
    elif req_chat_id and prev_chat_id and req_chat_id != prev_chat_id:
        start_line = 1
        transcript_reset = True
        transcript_reason = "chat_rotated"
    elif not effective_chat_id or not transcript_exists:
        start_line = 1
        transcript_reset = bool(prev_chat_id or prev_line > 0)
        transcript_reason = "transcript_missing"
    elif total_lines < prev_line:
        start_line = 1
        transcript_reset = True
        transcript_reason = "transcript_truncated"
    else:
        start_line = prev_line + 1
        transcript_reset = False
        transcript_reason = "ok"

    new_transcript_lines = max(0, total_lines - (start_line - 1)) if transcript_exists else 0

    has_git = (project_dir / ".git").exists()
    head_sha = _git_stdout(project_dir, ["rev-parse", "HEAD"]) if has_git else ""
    latest_tag = _git_stdout(project_dir, ["describe", "--tags", "--abbrev=0"]) if has_git else ""
    clean_tree, dirty_count = _git_clean_state(project_dir) if has_git else (True, 0)
    prev_sha = str(last_entry.get("last_git_sha") or "").strip() if last_entry else ""

    commits_since: int | None = None
    git_reset = False
    git_reason = "no_git" if not has_git else "first_touchpoint"
    git_log_stat = ""

    if has_git and head_sha:
        if prev_sha and SHA_HEX_RE.fullmatch(prev_sha) and _git_is_ancestor(project_dir, prev_sha, head_sha):
            git_reason = "ok"
            cnt_raw = _git_stdout(project_dir, ["rev-list", "--count", f"{prev_sha}..HEAD"])
            commits_since = int(cnt_raw) if cnt_raw.isdigit() else 0
            if commits_since > 0:
                if is_priv:
                    git_log_stat = f"[Closed-source privacy airlock — +{commits_since} commit(s) since last touchpoint]"
                else:
                    raw_stat = _git_stdout(
                        project_dir,
                        ["log", f"{prev_sha}..HEAD", f"-n{max_git_commits}", "--stat", "--oneline"],
                    )
                    git_log_stat = scrub_sensitive_text(raw_stat)
        else:
            if prev_sha:
                git_reset = True
                git_reason = "sha_missing_or_rebased"
            if not is_priv:
                raw_recent = _git_stdout(project_dir, ["log", "-n5", "--stat", "--oneline"])
                git_log_stat = scrub_sensitive_text(raw_recent)

    return {
        "project": project_name,
        "project_dir": str(project_dir),
        "project_exists": project_dir.is_dir(),
        "is_private": is_priv,
        "touchpoint_count": len(history),
        "last_touchpoint": last_entry,
        "transcript": {
            "chat_id": effective_chat_id,
            "transcript_path": str(transcript_path) if transcript_path else "",
            "exists": transcript_exists,
            "previous_line": prev_line,
            "total_lines": total_lines,
            "start_line": start_line,
            "new_lines": new_transcript_lines,
            "cursor_reset": transcript_reset,
            "reason": transcript_reason,
        },
        "git": {
            "has_git": has_git,
            "previous_sha": prev_sha,
            "head_sha": head_sha,
            "latest_tag": latest_tag,
            "clean_tree": clean_tree,
            "dirty_count": dirty_count,
            "commits_since": commits_since,
            "cursor_reset": git_reset,
            "reason": git_reason,
            "log_stat": git_log_stat,
        },
    }


def record_touchpoint(
    foundry_root: Path,
    project_name: str,
    *,
    action: str,
    projects_root: Path | None = None,
    brain_root: Path | None = None,
    chat_id: str = "",
    chat_title: str = "",
    last_transcript_line: int | None = None,
    last_git_sha: str | None = None,
    version: str = "",
    decision_summary: str = "",
    next_expected: str = "",
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Atomically append a touchpoint event (capped at 10/project) with closed-source privacy redaction."""
    cleaned_project = project_name.strip()
    if not cleaned_project:
        raise ValueError("project_name must not be empty.")
    cleaned_action = action.strip() or "review"

    res_foundry, res_projects = resolve_foundry_and_projects(foundry_root, projects_root)
    res_brain = resolve_brain_root(brain_root)
    project_dir = res_projects / cleaned_project
    is_priv = is_project_private(cleaned_project, res_foundry, res_projects)

    resolved_sha = (last_git_sha or "").strip()
    if not resolved_sha and (project_dir / ".git").exists():
        resolved_sha = _git_stdout(project_dir, ["rev-parse", "HEAD"])

    cleaned_cid = chat_id.strip()
    if last_transcript_line is None:
        if cleaned_cid:
            tpath = res_brain / cleaned_cid / ".system_generated" / "logs" / "transcript.jsonl"
            resolved_line = _count_file_lines(tpath) if tpath.is_file() else 0
        else:
            resolved_line = 0
    else:
        resolved_line = max(0, int(last_transcript_line))

    ts = (timestamp or "").strip() or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cleaned_ver = scrub_sensitive_text(version.strip())

    if is_priv:
        safe_title = f"{cleaned_project} · Private Hub" if (cleaned_cid or chat_title.strip()) else ""
        safe_summary = "Closed-source checkpoint recorded (details airlocked)"
        safe_next = "Private"
    else:
        safe_title = scrub_sensitive_text(chat_title.strip())
        safe_summary = scrub_sensitive_text(decision_summary.strip())
        safe_next = scrub_sensitive_text(next_expected.strip())

    entry: dict[str, Any] = {
        "timestamp": ts,
        "chat_id": cleaned_cid,
        "chat_title": safe_title,
        "last_transcript_line": resolved_line,
        "last_git_sha": resolved_sha,
        "version": cleaned_ver,
        "action": scrub_sensitive_text(cleaned_action),
        "decision_summary": safe_summary,
        "next_expected": safe_next,
    }

    ledger = load_touchpoints_ledger(res_foundry)
    lookup_low = {k.lower(): k for k in ledger}
    canonical_key = lookup_low.get(cleaned_project.lower(), cleaned_project)
    existing = list(ledger.get(canonical_key, []))
    existing.append(entry)
    ledger[canonical_key] = existing[-MAX_EVENTS_PER_PROJECT:]

    ordered_projects = {k: ledger[k] for k in sorted(ledger.keys(), key=lambda s: s.lower())}
    payload = {
        "schema": TOUCHPOINTS_SCHEMA,
        "updated_at": ts,
        "projects": ordered_projects,
    }
    tp_path = res_foundry / TOUCHPOINTS_REL_PATH
    _atomic_write_json(tp_path, payload)

    return {
        "ok": True,
        "path": str(tp_path),
        "project": canonical_key,
        "is_private": is_priv,
        "event_count": len(ordered_projects[canonical_key]),
        "entry": entry,
    }


# --- Helpers ---


def _detect_personal_hostname() -> str:
    try:
        raw = socket.gethostname().strip()
    except OSError:
        return ""
    short = raw.split(".", 1)[0].strip()
    if len(short) < 3 or short.lower() in GENERIC_HOSTNAMES:
        return ""
    return short


def _read_json_dict(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(rendered)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _count_file_lines(path: Path) -> int:
    try:
        with path.open("rb") as handle:
            return sum(1 for _ in handle)
    except OSError:
        return 0


def _git_stdout(project_dir: Path, args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_dir), *args],
            capture_output=True,
            text=True,
            timeout=3,
            encoding="utf-8",
            errors="replace",
        )
        return proc.stdout.strip() if proc.returncode == 0 else ""
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        return ""


def _git_is_ancestor(project_dir: Path, old_sha: str, head_sha: str) -> bool:
    try:
        cat_proc = subprocess.run(
            ["git", "-C", str(project_dir), "cat-file", "-e", f"{old_sha}^{{commit}}"],
            capture_output=True,
            timeout=2,
        )
        if cat_proc.returncode != 0:
            return False
        anc_proc = subprocess.run(
            ["git", "-C", str(project_dir), "merge-base", "--is-ancestor", old_sha, head_sha],
            capture_output=True,
            timeout=2,
        )
        return anc_proc.returncode == 0
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        return False


def _git_clean_state(project_dir: Path) -> tuple[bool, int]:
    out = _git_stdout(project_dir, ["status", "--porcelain"])
    if not out:
        return True, 0
    lines = [ln for ln in out.splitlines() if ln.strip()]
    return len(lines) == 0, len(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compute delta review cursors and atomically update Project-Touchpoints.json."
    )
    parser.add_argument("--foundry-root", default=".", help="Foundry workspace root (default: current directory)")
    parser.add_argument("--projects-root", help="Override sibling Projects root directory")
    parser.add_argument("--brain-root", help="Override local Antigravity brain directory")
    sub = parser.add_subparsers(dest="command", required=True)

    p_delta = sub.add_parser("delta", help="Compute live transcript StartLine and git delta since last touchpoint")
    p_delta.add_argument("--project", required=True, help="Target project name")
    p_delta.add_argument("--chat-id", help="Active Hub conversation ID (overrides stored chat_id)")
    p_delta.add_argument("--json", action="store_true", help="Emit JSON output")

    p_rec = sub.add_parser("record", help="Record an atomic privacy-airlocked touchpoint event (capped at 10/project)")
    p_rec.add_argument("--project", required=True, help="Target project name")
    p_rec.add_argument("--action", default="review", help="Event action (review, audit, handoff, release, wave)")
    p_rec.add_argument("--chat-id", default="", help="Active Hub conversation ID")
    p_rec.add_argument("--chat-title", default="", help="Active Hub sidebar title")
    p_rec.add_argument("--last-transcript-line", type=int, default=None, help="Explicit transcript line cursor")
    p_rec.add_argument("--last-git-sha", default=None, help="Explicit git HEAD SHA (auto-detected when omitted)")
    p_rec.add_argument("--version", default="", help="Target or shipped SemVer (e.g. v0.2.0)")
    p_rec.add_argument("--decision-summary", default="", help="1-line summary of findings or decisions")
    p_rec.add_argument("--next-expected", default="", help="Next expected milestone or layer")
    p_rec.add_argument("--timestamp", default=None, help="Optional ISO-8601 UTC timestamp override")
    p_rec.add_argument("--json", action="store_true", help="Emit JSON output")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    f_root = Path(args.foundry_root)
    p_root = Path(args.projects_root) if args.projects_root else None
    b_root = Path(args.brain_root) if args.brain_root else None

    try:
        if args.command == "delta":
            rep = compute_project_delta(
                f_root,
                args.project,
                projects_root=p_root,
                brain_root=b_root,
                chat_id=args.chat_id,
            )
            if args.json:
                sys.stdout.write(json.dumps(rep, indent=2) + "\n")
            else:
                tr = rep["transcript"]
                gt = rep["git"]
                priv_lbl = " [PRIVATE AIRLOCK]" if rep["is_private"] else ""
                print(f"Project:    {rep['project']}{priv_lbl} ({rep['project_dir']})")
                print(
                    f"Transcript: chat={tr['chat_id'] or '-'} | StartLine={tr['start_line']} "
                    f"(+{tr['new_lines']} new / {tr['total_lines']} total, status={tr['reason']})"
                )
                print(
                    f"Git Delta:  commits_since={gt['commits_since']} | head={gt['head_sha'][:10] or '-'} "
                    f"| clean={gt['clean_tree']} (dirty={gt['dirty_count']}, status={gt['reason']})"
                )
                if gt["log_stat"]:
                    print(gt["log_stat"])
            return 0

        if args.command == "record":
            res = record_touchpoint(
                f_root,
                args.project,
                action=args.action,
                projects_root=p_root,
                brain_root=b_root,
                chat_id=args.chat_id,
                chat_title=args.chat_title,
                last_transcript_line=args.last_transcript_line,
                last_git_sha=args.last_git_sha,
                version=args.version,
                decision_summary=args.decision_summary,
                next_expected=args.next_expected,
                timestamp=args.timestamp,
            )
            if args.json:
                sys.stdout.write(json.dumps(res, indent=2) + "\n")
            else:
                ent = res["entry"]
                print(
                    f"OK: Recorded touchpoint for {res['project']} "
                    f"(events={res['event_count']}/{MAX_EVENTS_PER_PROJECT}, "
                    f"line={ent['last_transcript_line']}, sha={ent['last_git_sha'][:10] or '-'})"
                )
            return 0
    except (ValueError, OSError) as exc:
        sys.stderr.write(f"ERROR: {exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
