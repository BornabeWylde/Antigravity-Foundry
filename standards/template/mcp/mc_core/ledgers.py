"""Desk v2 ledger scanning, full-length `<details>` Markdown reader, and touchpoint deltas."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from . import (
    DEV_LEDGERS,
    IGNORED_PROJECT_DIRS,
    LEDGER_CHAR_CAP,
    LEDGER_READ_CAP_BYTES,
    LICENSE_LINE_RE,
    infer_project_emoji,
    is_private_agent_charter,
    read_json_dict,
)
from .scrub import scrub_sensitive_text, truncate

SHA_HEX_RE = re.compile(r"^[0-9a-f]{7,40}$", re.I)


def parse_registry_project_names(foundry_root: Path | None) -> list[str]:
    """Return active project names listed in `registry/ecosystem.md`."""
    if foundry_root is None:
        return []
    reg = foundry_root / "registry" / "ecosystem.md"
    if not reg.is_file():
        return []
    names: list[str] = []
    in_active = False
    for line in reg.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip().startswith("## "):
            in_active = "Active Projects" in line
            continue
        if in_active and line.startswith("| **`"):
            m = re.match(r"^\|\s*\*\*`([^`]+)`\*\*", line)
            if m:
                name = m.group(1).strip()
                if name and name not in names:
                    names.append(name)
    return names


def count_ledger_items(path: Path, *, max_titles: int = 2) -> tuple[int, list[str]]:
    """Count open `- [ ]` items and extract up to `max_titles` scrubbed titles."""
    if not path.is_file():
        return 0, []
    titles: list[str] = []
    count = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.match(r"^\s*-\s*\[\s\]", line):
            count += 1
            if len(titles) < max_titles:
                m_bold = re.search(r"\*\*([^*]+)\*\*", line)
                raw_title = m_bold.group(1).strip() if m_bold else re.sub(r"^\s*-\s*\[\s\]\s*", "", line).strip()
                if raw_title:
                    titles.append(truncate(scrub_sensitive_text(raw_title), 90))
    return count, titles


def parse_todo_roadmap(todo_path: Path) -> dict[str, Any]:
    """Parse `TODO.md` into shipped/open milestone counts and bounded Now/Epics highlights."""
    empty: dict[str, Any] = {
        "shipped": 0,
        "open": 0,
        "total": 0,
        "progress_pct": 0.0,
        "now": [],
        "epics": [],
    }
    if not todo_path.is_file():
        return empty
    try:
        lines = todo_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return empty

    section = "header"
    in_done_details = False
    seen_archive_sep = False
    now_items: list[str] = []
    epic_items: list[str] = []
    open_count = 0
    shipped_count = 0

    for line in lines:
        stripped = line.strip()
        low = stripped.lower()
        if stripped.startswith("## "):
            in_done_details = False
            seen_archive_sep = False
            if "now" in low:
                section = "now"
            elif "later" in low or "epic" in low:
                section = "epics"
            elif "done" in low or "shipped" in low:
                section = "done"
            elif "parked" in low:
                section = "parked"
            else:
                section = "other"
            continue
        if stripped.startswith("### "):
            if section in {"epics", "other"} and "epic" in low:
                section = "epics"
            continue

        if section == "parked":
            continue

        if section == "done":
            stripped_low = stripped.lower()
            if stripped_low.startswith("<details"):
                in_done_details = True
                seen_archive_sep = False
                continue
            if stripped_low.startswith("</details"):
                in_done_details = False
                seen_archive_sep = False
                continue
            if re.match(r"^\s*-\s*\[[xX]\]", line):
                shipped_count += 1
                continue
            if in_done_details and stripped.startswith("|") and stripped.endswith("|"):
                if re.match(r"^\|\s*:?-{3,}", stripped):
                    seen_archive_sep = True
                elif seen_archive_sep:
                    shipped_count += 1
            continue

        if re.match(r"^\s*-\s*\[\s\]", line):
            open_count += 1
            title = _extract_checkbox_title(line)
            if title:
                if section in {"now", "header"}:
                    if len(now_items) < 6:
                        now_items.append(title)
                else:
                    if len(epic_items) < 6:
                        epic_items.append(title)
        elif re.match(r"^\s*-\s*\[[xX]\]", line):
            shipped_count += 1

    total = shipped_count + open_count
    pct = round((shipped_count / total) * 100.0, 1) if total > 0 else 0.0
    return {
        "shipped": shipped_count,
        "open": open_count,
        "total": total,
        "progress_pct": pct,
        "now": now_items,
        "epics": epic_items,
    }


def read_handoff_summary(handoff_path: Path) -> str:
    """Return a single-line scrubbed summary from an active `03-Planning/HANDOFF.md`."""
    if not handoff_path.is_file():
        return ""
    try:
        with handoff_path.open("rb") as handle:
            raw = handle.read(4096).decode("utf-8", errors="replace")
    except OSError:
        return ""
    lines = raw.splitlines()
    idx = 0
    if lines and lines[0].strip() == "---":
        idx = 1
        while idx < len(lines) and lines[idx].strip() != "---":
            idx += 1
        idx += 1
    for line in lines[idx:]:
        cleaned = line.strip().lstrip("#>-* ").strip()
        if not cleaned or cleaned.lower() in {"handoff", "session handoff", "---"}:
            continue
        return truncate(scrub_sensitive_text(cleaned), 140)
    return "Active HANDOFF.md checkpoint"


def read_bounded_ledger_markdown(path: Path, *, max_chars: int = LEDGER_CHAR_CAP) -> str:
    """Read full-length scrubbed Markdown from a non-private ledger, preserving `<details>` blocks."""
    if not path.is_file():
        return ""
    try:
        with path.open("rb") as handle:
            raw = handle.read(LEDGER_READ_CAP_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return ""

    out_lines: list[str] = []
    for line in raw.splitlines():
        low = line.strip().lower()
        if low.startswith("<!--") and low.endswith("-->"):
            continue
        out_lines.append(scrub_sensitive_text(line))

    text = "\n".join(out_lines).strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit("\n", 1)[0].rstrip()
    return (cut or text[:max_chars].rstrip()) + "\n\n… *(truncated — open full file in Side Panel)*"


def load_touchpoints_map(foundry_root: Path | None) -> dict[str, dict[str, Any]]:
    """Read latest per-project event from `.Development/01-References/Project-Touchpoints.json`."""
    if foundry_root is None:
        return {}
    tp_path = foundry_root / ".Development" / "01-References" / "Project-Touchpoints.json"
    if not tp_path.is_file():
        return {}
    raw = read_json_dict(tp_path)
    if not raw:
        return {}
    projects_obj = raw.get("projects") if isinstance(raw.get("projects"), dict) else raw
    if not isinstance(projects_obj, dict):
        return {}

    latest_by_proj: dict[str, dict[str, Any]] = {}
    for pname, entries in projects_obj.items():
        if pname in {"schema", "updated_at"}:
            continue
        if isinstance(entries, dict):
            latest_by_proj[str(pname)] = entries
        elif isinstance(entries, list):
            valid = [e for e in entries if isinstance(e, dict)]
            if valid:
                latest_by_proj[str(pname)] = max(valid, key=lambda e: str(e.get("timestamp") or ""))
    return latest_by_proj


def compute_touchpoint_delta(project_dir: Path, entry: dict[str, Any] | None) -> dict[str, Any] | None:
    """Compute read-only `"Last reviewed · +N commits since"` summary from a touchpoint entry."""
    if not entry:
        return None
    raw_ts = str(entry.get("timestamp") or "").strip()
    date_part = raw_ts[:10] if len(raw_ts) >= 10 else "recently"
    last_sha = str(entry.get("last_git_sha") or "").strip()
    commits_since: int | None = None
    if last_sha and SHA_HEX_RE.fullmatch(last_sha) and (project_dir / ".git").exists():
        commits_since = _git_commits_since(project_dir, last_sha)

    if commits_since is not None:
        noun = "commit" if commits_since == 1 else "commits"
        short_label = f"Last reviewed · +{commits_since} {noun} since"
        summary = f"Last reviewed {date_part} · +{commits_since} {noun} since"
    else:
        short_label = f"Last reviewed {date_part}"
        summary = f"Last reviewed {date_part}"

    return {
        "last_reviewed": date_part,
        "commits_since": commits_since,
        "short_label": short_label,
        "summary": summary,
    }


def quick_git_clean(project_dir: Path) -> tuple[bool, int]:
    """Return `(is_clean, dirty_count)` via bounded `git status --porcelain`."""
    if not (project_dir / ".git").exists():
        return True, 0
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_dir), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=2,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            return True, 0
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        return len(lines) == 0, len(lines)
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        return True, 0


def scan_projects_desk(
    foundry_root: Path | None,
    projects_root: Path | None,
    *,
    private_names: set[str],
) -> list[dict[str, Any]]:
    """Scan Foundry + registered/discovered sibling desks sorted case-insensitively `A → Z`."""
    discovered_dirs: list[Path] = []
    seen_low: set[str] = set()

    if foundry_root is not None and foundry_root.is_dir():
        discovered_dirs.append(foundry_root)
        seen_low.add(foundry_root.name.lower())

    reg_names = parse_registry_project_names(foundry_root)
    if projects_root is not None and projects_root.is_dir():
        for name in reg_names:
            candidate = projects_root / name
            if candidate.is_dir() and name.lower() not in seen_low and name not in IGNORED_PROJECT_DIRS:
                discovered_dirs.append(candidate)
                seen_low.add(name.lower())
        try:
            extra_dirs = sorted(p for p in projects_root.iterdir() if p.is_dir() and not p.name.startswith("."))
        except OSError:
            extra_dirs = []
        for pdir in extra_dirs:
            if pdir.name.lower() in seen_low or pdir.name in IGNORED_PROJECT_DIRS:
                continue
            if (pdir / ".Development").is_dir() or (pdir / ".agents").is_dir():
                discovered_dirs.append(pdir)
                seen_low.add(pdir.name.lower())

    discovered_dirs.sort(key=lambda p: p.name.lower())
    touchpoints_map = load_touchpoints_map(foundry_root)
    touchpoints_low = {k.lower(): v for k, v in touchpoints_map.items()}
    foundry_name_low = foundry_root.name.lower() if foundry_root is not None else "foundry"
    cfg_lic = (
        str(read_json_dict(foundry_root / "foundry.config.json").get("default_license") or "").strip()
        if foundry_root is not None
        else ""
    )

    private_low = {n.lower() for n in private_names}
    rows: list[dict[str, Any]] = []
    for pdir in discovered_dirs:
        pname = pdir.name
        is_foundry_repo = (foundry_root is not None and pdir == foundry_root) or pname.lower() == foundry_name_low
        agent_md = pdir / ".agents" / "rules" / "agent.md"
        agent_txt = agent_md.read_text(encoding="utf-8", errors="replace") if agent_md.is_file() else ""
        is_private = (not is_foundry_repo) and ((pname.lower() in private_low) or is_private_agent_charter(agent_txt))
        if is_private:
            private_names.add(pname)
            private_low.add(pname.lower())

        emoji = infer_project_emoji(pdir, agent_txt, is_foundry=is_foundry_repo)
        dev_dir = pdir / ".Development"
        counts: dict[str, int] = {}
        highlights: list[str] = []
        bug_titles: list[str] = []
        for key, fname in DEV_LEDGERS:
            cnt, item_titles = count_ledger_items(dev_dir / fname, max_titles=5 if key == "bugs" else 2)
            counts[key] = cnt
            if not is_private and key == "bugs":
                bug_titles = item_titles
            if not is_private and key in {"bugs", "todo"} and len(highlights) < 2:
                for title in item_titles:
                    if len(highlights) < 2:
                        highlights.append(title)

        todo_file = dev_dir / "TODO.md"
        todo_roadmap = parse_todo_roadmap(todo_file)
        handoff_file = dev_dir / "03-Planning" / "HANDOFF.md"
        handoff_active = handoff_file.is_file()
        sync_data = read_json_dict(pdir / ".agents" / ".foundry-sync.json")
        if is_foundry_repo and not sync_data:
            standards_ver = "hq"
        else:
            standards_ver = str(sync_data.get("standards_version") or "unversioned")
        clean_tree, dirty_count = quick_git_clean(pdir)

        if counts.get("bugs", 0) > 0:
            status = "WARN"
        elif not clean_tree:
            status = "DIRTY"
        else:
            status = "PASS"

        milestones = {
            "shipped": todo_roadmap["shipped"],
            "open": todo_roadmap["open"],
            "total": todo_roadmap["total"],
            "progress_pct": todo_roadmap["progress_pct"],
        }
        tp_delta = compute_touchpoint_delta(pdir, touchpoints_low.get(pname.lower()))

        if is_private:
            top_focus = "Closed-source privacy airlock — counts & status only"
            safe_highlights: list[str] = []
            license_label = "Private"
            todo_uri: str | None = None
            safe_roadmap: dict[str, Any] = {
                "now": [],
                "epics": [],
                "bugs": [],
                "handoff_summary": "",
            }
            safe_ledgers: dict[str, str] = {
                "todo": "",
                "bugs": "",
                "friction": "",
                "debt": "",
                "handoff": "",
            }
        else:
            top_focus = highlights[0] if highlights else ("HANDOFF checkpoint active" if handoff_active else "Clean")
            safe_highlights = highlights
            if is_foundry_repo:
                license_label = "Internal"
            else:
                lic_m = LICENSE_LINE_RE.search(agent_txt)
                raw_lic = lic_m.group(1).strip() if lic_m else ""
                short_lic = raw_lic.split("—", 1)[0].split("(", 1)[0].replace("*", "").replace("`", "").strip()
                license_label = (short_lic[:20] if short_lic else cfg_lic) or "GPLv3"
            todo_uri = todo_file.resolve().as_uri() if todo_file.is_file() else None
            safe_roadmap = {
                "now": todo_roadmap["now"],
                "epics": todo_roadmap["epics"],
                "bugs": bug_titles,
                "handoff_summary": read_handoff_summary(handoff_file) if handoff_active else "",
            }
            safe_ledgers = {
                "todo": read_bounded_ledger_markdown(dev_dir / "TODO.md"),
                "bugs": read_bounded_ledger_markdown(dev_dir / "Bug-Ledger.md"),
                "friction": read_bounded_ledger_markdown(dev_dir / "Friction-Log.md"),
                "debt": read_bounded_ledger_markdown(dev_dir / "Technical-Debt.md"),
                "handoff": read_bounded_ledger_markdown(handoff_file) if handoff_active else "",
            }

        rows.append(
            {
                "name": pname,
                "emoji": emoji,
                "is_foundry": is_foundry_repo,
                "is_private": is_private,
                "license": license_label,
                "status": status,
                "clean_tree": clean_tree,
                "dirty_count": dirty_count,
                "handoff_active": handoff_active,
                "standards_version": standards_ver,
                "counts": counts,
                "milestones": milestones,
                "roadmap": safe_roadmap,
                "ledgers": safe_ledgers,
                "top_focus": top_focus,
                "open_highlights": safe_highlights,
                "todo_uri": todo_uri,
                "touchpoint": tp_delta,
            }
        )
    return rows


# --- Helpers ---


def _extract_checkbox_title(line: str) -> str:
    m_bold = re.search(r"\*\*([^*]+)\*\*", line)
    raw = m_bold.group(1).strip() if m_bold else re.sub(r"^\s*-\s*\[[ xX]\]\s*", "", line).strip()
    return truncate(scrub_sensitive_text(raw), 96) if raw else ""


def _git_commits_since(project_dir: Path, base_sha: str) -> int | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(project_dir), "rev-list", "--count", f"{base_sha}..HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            return None
        return int(proc.stdout.strip())
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired, ValueError):
        return None
