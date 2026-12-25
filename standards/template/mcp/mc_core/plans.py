"""Implementation plan discovery, outline extraction, and full scrubbed plan rendering."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import MAX_PLAN_HISTORY, PLAN_FULL_CHAR_CAP, PLAN_PREVIEW_CHAR_CAP, PLAN_READ_CAP_BYTES, UUID_DIR_RE
from .scrub import scrub_sensitive_text, truncate


def find_latest_plan_artifact(conv_dir: Path | None) -> Path | None:
    """Return the most recently modified `implementation_plan*.md` inside a brain folder."""
    if conv_dir is None or not conv_dir.is_dir():
        return None
    plans: list[tuple[float, str, Path]] = []
    try:
        for entry in conv_dir.iterdir():
            if not entry.is_file() or entry.name.startswith("."):
                continue
            if entry.name.startswith("implementation_plan") and entry.suffix.lower() == ".md":
                try:
                    mtime = entry.stat().st_mtime
                except OSError:
                    mtime = 0.0
                plans.append((mtime, entry.name, entry))
    except OSError:
        return None
    if not plans:
        return None
    plans.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return plans[0][2]


def extract_plan_preview(plan_path: Path, *, max_chars: int = PLAN_PREVIEW_CHAR_CAP) -> dict[str, Any] | None:
    """Extract a scrubbed, bounded outline (title, headings, key bullets) from an implementation plan."""
    if not plan_path.is_file():
        return None
    try:
        with plan_path.open("rb") as handle:
            raw = handle.read(PLAN_READ_CAP_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return None

    title = ""
    outline_lines: list[str] = []
    in_fence = False
    for raw_line in raw.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue
        if stripped.startswith("# "):
            heading = scrub_sensitive_text(stripped[2:].strip())
            if not title:
                title = heading
            outline_lines.append(f"# {heading}")
        elif stripped.startswith("## ") or stripped.startswith("### "):
            outline_lines.append(scrub_sensitive_text(stripped))
        elif re.match(r"^(?:[-*+]|\d+\.)\s+", raw_line.lstrip()) and len(raw_line) - len(raw_line.lstrip()) <= 2:
            outline_lines.append(truncate(scrub_sensitive_text(stripped), 160))

    if not outline_lines:
        fallback = scrub_sensitive_text(" ".join(raw.split()))
        if fallback:
            outline_lines.append(fallback)

    built: list[str] = []
    total_len = 0
    truncated = False
    for line in outline_lines:
        add_len = len(line) + (1 if built else 0)
        if total_len + add_len > max_chars:
            remaining = max_chars - total_len - (2 if built else 1)
            if remaining > 24:
                built.append(line[:remaining].rstrip() + "…")
            truncated = True
            break
        built.append(line)
        total_len += add_len

    safe_filename = scrub_sensitive_text(plan_path.name)
    return {
        "filename": safe_filename,
        "title": title or safe_filename,
        "outline": "\n".join(built),
        "uri": plan_path.resolve().as_uri(),
        "truncated": truncated,
    }


def read_full_plan_markdown(plan_path: Path, *, max_chars: int = PLAN_FULL_CHAR_CAP) -> tuple[str, str, bool]:
    """Read a full scrubbed implementation plan bounded at `max_chars`, returning `(title, content, truncated)`."""
    try:
        with plan_path.open("rb") as handle:
            raw = handle.read(PLAN_READ_CAP_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return scrub_sensitive_text(plan_path.name), "", False

    title = ""
    scrubbed_lines: list[str] = []
    for line in raw.splitlines():
        clean_line = scrub_sensitive_text(line)
        if not title and clean_line.lstrip().startswith("# "):
            title = clean_line.lstrip()[2:].strip()
        scrubbed_lines.append(clean_line)

    full_text = "\n".join(scrubbed_lines).strip()
    truncated = len(full_text) > max_chars
    if truncated:
        cut = full_text[:max_chars].rsplit("\n", 1)[0].rstrip()
        full_text = (cut or full_text[:max_chars].rstrip()) + "\n\n… *(truncated — click Open Raw File for full plan)*"
    return (title or scrub_sensitive_text(plan_path.name)), full_text, truncated


def collect_non_private_plans(
    brain_root: Path,
    conversations: list[dict[str, Any]],
    *,
    selected_plan_id: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """Collect recent non-private `implementation_plan_*.md` history (latest-first with `A → Z` tie-break)."""
    records: list[tuple[float, dict[str, Any], Path]] = []
    for conv in conversations:
        if conv.get("is_private"):
            continue
        cid = str(conv.get("conversation_id") or "").strip()
        if not cid or not UUID_DIR_RE.fullmatch(cid):
            continue
        conv_dir = brain_root / cid
        if not conv_dir.is_dir():
            continue
        try:
            entries = list(conv_dir.iterdir())
        except OSError:
            continue
        for entry in entries:
            if not entry.is_file() or entry.name.startswith("."):
                continue
            if not (entry.name.startswith("implementation_plan") and entry.suffix.lower() == ".md"):
                continue
            try:
                mtime = entry.stat().st_mtime
            except OSError:
                mtime = 0.0
            title = ""
            try:
                with entry.open("rb") as handle:
                    head = handle.read(2048).decode("utf-8", errors="replace")
                for ln in head.splitlines():
                    if ln.lstrip().startswith("# "):
                        title = truncate(scrub_sensitive_text(ln.lstrip()[2:].strip()), 90)
                        break
            except OSError:
                pass
            safe_fname = scrub_sensitive_text(entry.name)
            updated_label = (
                datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")
                if mtime > 0
                else ""
            )
            meta = {
                "plan_id": f"{cid}/{entry.name}",
                "conversation_id": cid,
                "conversation_title": conv["title"],
                "conversation_link": conv["link"],
                "project": conv["project"],
                "filename": safe_fname,
                "title": title or safe_fname,
                "uri": entry.resolve().as_uri(),
                "updated_at": updated_label,
                "updated_epoch": round(mtime, 3),
            }
            records.append((mtime, meta, entry))

    records.sort(
        key=lambda item: (
            -item[0],
            str(item[1].get("project") or "").lower(),
            str(item[1].get("filename") or "").lower(),
        )
    )
    capped = records[:MAX_PLAN_HISTORY]
    plan_list = [meta for _, meta, _ in capped]

    if not capped:
        return [], None

    chosen_meta, chosen_path = capped[0][1], capped[0][2]
    if selected_plan_id:
        for _, meta, path in capped:
            if meta["plan_id"] == selected_plan_id:
                chosen_meta, chosen_path = meta, path
                break

    full_title, full_content, truncated = read_full_plan_markdown(chosen_path)
    active_plan = dict(chosen_meta)
    active_plan["title"] = full_title or chosen_meta["title"]
    active_plan["content"] = full_content
    active_plan["truncated"] = truncated
    return plan_list, active_plan
