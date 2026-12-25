"""Live conversation radar, transcript pulse classifier, and sidebar title cache merge."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import (
    ACTIVE_MTIME_WINDOW_SECS,
    DONE_PREFIX,
    IGNORED_PROJECT_DIRS,
    MAX_ARCHIVED_CONVERSATIONS,
    MAX_BRAIN_CONVERSATIONS,
    MAX_BRAIN_SCAN_CANDIDATES,
    NEEDS_ALLOW_IDLE_SECS,
    PERMANENT_HUB_PREFIXES,
    TRANSCRIPT_READ_CAP_BYTES,
    UUID_DIR_RE,
    WAITING_STATUSES,
    read_json_dict,
)
from .plans import extract_plan_preview, find_latest_plan_artifact
from .scrub import scrub_sensitive_text, truncate


def resolve_radar_cache_path(cache_path: Path | None = None) -> Path:
    """Resolve the local sidebar-title & archive cache path (`FOUNDRY_RADAR_CACHE_PATH` override)."""
    if cache_path is not None:
        return cache_path.expanduser()
    env_override = os.environ.get("FOUNDRY_RADAR_CACHE_PATH", "").strip()
    if env_override:
        return Path(env_override).expanduser()
    return Path.home() / ".cache" / "foundry-radar-titles.json"


def try_list_ls_conversations() -> list[dict[str, Any]] | None:
    """Query `ConversationService/ListConversations` fail-openly when LS env vars are available."""
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    if not addr or not token:
        return None
    base = addr if addr.startswith(("http://", "https://")) else f"http://{addr}"
    url = f"{base.rstrip('/')}/product.v1.ConversationService/ListConversations"
    req = urllib.request.Request(
        url,
        data=json.dumps({"pageSize": 50, "includeArchived": False}).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": token,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
            data = json.loads(raw) if raw else {}
            convs = data.get("conversations")
            return [c for c in convs if isinstance(c, dict)] if isinstance(convs, list) else None
    except urllib.error.HTTPError as exc:
        exc.close()
        return None
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return None


def scan_brain_conversations(
    brain_root: Path,
    *,
    known_projects: list[str],
    private_names: set[str],
    ls_conversations: list[dict[str, Any]] | None,
    radar_cache_path: Path | None,
    detail_conversation_id: str | None,
    now_ts: float,
) -> tuple[list[dict[str, Any]], bool, bool]:
    """Scan local `brain/<uuid>/transcript.jsonl` sessions merged with LS and title-cache metadata."""
    ls_map: dict[str, dict[str, Any]] = {}
    ls_connected = ls_conversations is not None
    if ls_conversations:
        for item in ls_conversations:
            cid = str(item.get("id") or "").strip()
            if cid:
                ls_map[cid] = item

    radar_cache, cache_loaded = _load_radar_cache(radar_cache_path)

    candidates: list[tuple[float, str, Path | None]] = []
    seen_ids: set[str] = set()
    if brain_root.is_dir():
        try:
            subdirs = [p for p in brain_root.iterdir() if p.is_dir() and not p.name.startswith(".")]
        except OSError:
            subdirs = []
        for conv_dir in subdirs:
            if not UUID_DIR_RE.fullmatch(conv_dir.name):
                continue
            tpath = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
            if not tpath.is_file():
                continue
            try:
                mtime = tpath.stat().st_mtime
            except OSError:
                mtime = 0.0
            candidates.append((mtime, conv_dir.name, conv_dir))
            seen_ids.add(conv_dir.name)

    for cid, ls_obj in ls_map.items():
        if cid in seen_ids or not UUID_DIR_RE.fullmatch(cid):
            continue
        if brain_root.is_dir() and not (brain_root / cid / ".system_generated" / "logs" / "transcript.jsonl").is_file():
            continue
        state = ls_obj.get("state") if isinstance(ls_obj.get("state"), dict) else {}
        upd_ts = _parse_iso_epoch(state.get("updateTime")) or 0.0
        candidates.append((upd_ts, cid, None))

    candidates.sort(key=lambda item: item[0], reverse=True)
    known_lookup = {name.lower(): name for name in known_projects}
    private_low = {name.lower() for name in private_names}

    results: list[dict[str, Any]] = []
    active_added = 0
    archived_added = 0
    for mtime, cid, conv_dir in candidates[:MAX_BRAIN_SCAN_CANDIDATES]:
        ls_obj = ls_map.get(cid)
        cache_entry = radar_cache.get(cid)
        ann = (ls_obj.get("annotations") if isinstance(ls_obj, dict) else None) or {}
        if isinstance(ann, dict) and isinstance(ann.get("archived"), bool):
            is_archived = ann["archived"]
        elif isinstance(cache_entry, dict) and isinstance(cache_entry.get("archived"), bool):
            is_archived = cache_entry["archived"]
        else:
            is_archived = False

        is_target_detail = detail_conversation_id == cid
        if is_archived:
            if archived_added >= MAX_ARCHIVED_CONVERSATIONS and not is_target_detail:
                continue
        else:
            if active_added >= MAX_BRAIN_CONVERSATIONS and not is_target_detail:
                continue

        parsed = _inspect_single_conversation(
            cid,
            conv_dir=conv_dir,
            mtime=mtime,
            ls_obj=ls_obj,
            cache_entry=cache_entry,
            is_archived=is_archived,
            known_lookup=known_lookup,
            private_low=private_low,
            include_recent=is_target_detail,
            now_ts=now_ts,
        )
        results.append(parsed)
        if is_archived:
            archived_added += 1
        else:
            active_added += 1

    results.sort(
        key=lambda c: (
            1 if c["archived"] else 0,
            0 if c["pulse"] == "NEEDS_ALLOW" else (1 if c["pulse"] == "RUNNING" else 2),
            -float(c["updated_epoch"]),
        )
    )
    return results, ls_connected, cache_loaded


def select_active_banner(conversations: list[dict[str, Any]], *, hub_title: str = "Studio Hub") -> dict[str, Any]:
    """Select the highest-priority active conversation (`NEEDS_ALLOW` before `RUNNING`) for the top banner."""
    needs_allow = [c for c in conversations if c["pulse"] == "NEEDS_ALLOW"]
    running = [c for c in conversations if c["pulse"] == "RUNNING"]
    prioritized = needs_allow + running

    if prioritized:
        top = prioritized[0]
        return {
            "active": True,
            "pulse": top["pulse"],
            "conversation_id": top["conversation_id"],
            "link": top["link"],
            "markdown_pill": top["markdown_pill"],
            "project": top["project"],
            "title": top["title"],
            "model": top["model"],
            "step_count": top["step_count"],
            "stage_pct": top["stage_pct"],
            "stage_label": top["stage_label"],
            "note": top["pulse_note"],
            "running_count": len(running),
            "needs_allow_count": len(needs_allow),
        }

    return {
        "active": False,
        "pulse": "IDLE",
        "conversation_id": "",
        "link": "",
        "markdown_pill": "",
        "project": "Studio",
        "title": "All worker lanes idle — 0 chats waiting on Allow",
        "model": "-",
        "step_count": 0,
        "stage_pct": 100,
        "stage_label": "Idle",
        "note": f"Open Overview, Plans, Live Radar, Health, or Guide in the 5-tab {hub_title} cockpit.",
        "running_count": 0,
        "needs_allow_count": 0,
    }


# --- Helpers ---


def _load_radar_cache(cache_path: Path | None) -> tuple[dict[str, dict[str, Any]], bool]:
    if cache_path is None or not cache_path.is_file():
        return {}, False
    data = read_json_dict(cache_path)
    raw_convs = data.get("conversations")
    if not isinstance(raw_convs, dict):
        return {}, False
    cleaned: dict[str, dict[str, Any]] = {}
    for cid, entry in raw_convs.items():
        if isinstance(cid, str) and isinstance(entry, dict):
            cleaned[cid] = entry
    return cleaned, True


def _read_bounded_jsonl_lines(path: Path, cap_bytes: int = TRANSCRIPT_READ_CAP_BYTES) -> list[str]:
    try:
        size = path.stat().st_size
        with path.open("rb") as handle:
            if size <= cap_bytes:
                raw = handle.read()
                return raw.decode("utf-8", errors="replace").splitlines()
            head = handle.read(32768).decode("utf-8", errors="replace").splitlines()
            handle.seek(max(0, size - (cap_bytes - 32768)))
            tail_raw = handle.read().decode("utf-8", errors="replace").splitlines()
            if tail_raw:
                tail_raw = tail_raw[1:]
            return head[:25] + tail_raw
    except OSError:
        return []


def _parse_iso_epoch(ts: Any) -> float | None:
    if not isinstance(ts, str) or not ts.strip():
        return None
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(cleaned).timestamp()
    except ValueError:
        return None


def _match_project_identifier(raw_id: str, known_lookup: dict[str, str], private_low: set[str]) -> str:
    cleaned = raw_id.strip().rstrip("/\\")
    if not cleaned:
        return ""
    low = cleaned.lower()
    if low in known_lookup:
        return known_lookup[low]
    if low in private_low:
        return known_lookup.get(low, cleaned)
    tail = re.split(r"[/\\]", cleaned)[-1].strip()
    if tail:
        tlow = tail.lower()
        if tlow in known_lookup:
            return known_lookup[tlow]
        if tlow in private_low:
            return known_lookup.get(tlow, tail)
    return ""


def _title_explicitly_targets_project(title: str, names_low: set[str], known_lookup: dict[str, str]) -> str:
    stripped = title.strip()
    if not stripped:
        return ""
    for low_name in sorted(names_low, key=len, reverse=True):
        if not low_name:
            continue
        esc = re.escape(low_name)
        if re.search(rf"^\s*[\W_]*{esc}\b", stripped, re.I) or re.search(
            rf"(?:\bHub\b|\bForge\b|—|:|-)\s*{esc}\b",
            stripped,
            re.I,
        ):
            return known_lookup.get(low_name, low_name.capitalize())
    return ""


def _inspect_single_conversation(
    cid: str,
    *,
    conv_dir: Path | None,
    mtime: float,
    ls_obj: dict[str, Any] | None,
    cache_entry: dict[str, Any] | None,
    is_archived: bool,
    known_lookup: dict[str, str],
    private_low: set[str],
    include_recent: bool,
    now_ts: float,
) -> dict[str, Any]:
    artifact_names: list[str] = []
    if conv_dir is not None and conv_dir.is_dir():
        try:
            for entry in sorted(conv_dir.iterdir(), key=lambda p: p.name):
                if entry.is_file() and not entry.name.startswith("."):
                    artifact_names.append(entry.name)
        except OSError:
            pass

    plan_path = find_latest_plan_artifact(conv_dir)
    tpath = (conv_dir / ".system_generated" / "logs" / "transcript.jsonl") if conv_dir is not None else None
    raw_lines = _read_bounded_jsonl_lines(tpath) if (tpath is not None and tpath.is_file()) else []

    step_count = 0
    error_steps = 0
    last_model = ""
    first_user_title = ""
    proj_scores: dict[str, int] = {}
    proj_order: dict[str, int] = {}
    has_plan_write = (plan_path is not None) or any(name.startswith("implementation_plan") for name in artifact_names)
    has_walkthrough = any(name.startswith("walkthrough") for name in artifact_names)
    has_workspace_edit = False
    post_plan_workspace_edit = False

    last_step_type = ""
    last_step_status = ""
    last_step_ts = mtime
    last_planner_tool_calls: list[dict[str, Any]] = []
    results_since_last_planner = 0
    last_planner_text = ""
    last_planner_requested_feedback = False
    recent_steps: list[dict[str, Any]] = []

    proj_path_re = re.compile(r"[/\\]Projects[/\\]([A-Za-z0-9._-]+)")
    cd_proj_re = re.compile(r"\bcd\s+['\"]?[^'\"\n]*[/\\]Projects[/\\]([A-Za-z0-9._-]+)")

    def _record_proj_signal(raw_name: str, weight: int) -> None:
        if not raw_name or raw_name in IGNORED_PROJECT_DIRS:
            return
        canonical = known_lookup.get(raw_name.lower(), raw_name)
        if canonical not in proj_order:
            proj_order[canonical] = len(proj_order)
        proj_scores[canonical] = proj_scores.get(canonical, 0) + weight

    for line in raw_lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue

        step_count += 1
        idx_val = obj.get("step_index")
        if isinstance(idx_val, int) and idx_val + 1 > step_count:
            step_count = idx_val + 1

        stype = str(obj.get("type") or "UNKNOWN")
        status = str(obj.get("status") or "DONE").upper()
        last_step_type = stype
        last_step_status = status

        parsed_ts = _parse_iso_epoch(obj.get("created_at"))
        if parsed_ts is not None:
            last_step_ts = max(last_step_ts, parsed_ts)

        model_val = obj.get("model")
        if isinstance(model_val, str) and model_val.strip():
            last_model = model_val.strip()

        exit_code = obj.get("exit_code")
        if (isinstance(exit_code, int) and exit_code != 0) or ("ERROR" in status):
            error_steps += 1

        line_weight = 5 if stype == "USER_INPUT" else 1
        for match_proj in proj_path_re.findall(line):
            _record_proj_signal(match_proj, line_weight)

        content_txt = str(obj.get("content") or obj.get("response") or obj.get("text") or "")
        if stype == "USER_INPUT" and content_txt.strip() and not first_user_title:
            cleaned_u = re.sub(r"<[^>]+>", " ", content_txt).strip()
            first_line = next((ln.strip() for ln in cleaned_u.splitlines() if ln.strip()), "")
            if first_line:
                first_user_title = truncate(first_line, 64)

        if stype == "PLANNER_RESPONSE":
            tcalls = obj.get("tool_calls")
            last_planner_tool_calls = [tc for tc in tcalls if isinstance(tc, dict)] if isinstance(tcalls, list) else []
            results_since_last_planner = 0
            last_planner_text = content_txt
            last_planner_requested_feedback = False
            for tc in last_planner_tool_calls:
                tname = str(tc.get("name") or "")
                targs = tc.get("args") if isinstance(tc.get("args"), dict) else {}
                targs_str = json.dumps(targs)
                if tname in {"write_file", "edit_file"}:
                    target_path = str(targs.get("Path") or "")
                    for mp in proj_path_re.findall(target_path):
                        _record_proj_signal(mp, 6)
                    if "implementation_plan" in targs_str:
                        has_plan_write = True
                        if "true" in targs_str.lower():
                            last_planner_requested_feedback = True
                    elif "walkthrough" in targs_str:
                        has_walkthrough = True
                    elif "/brain/" not in targs_str:
                        has_workspace_edit = True
                        if has_plan_write:
                            post_plan_workspace_edit = True
                elif tname == "run_command":
                    cmdline = str(targs.get("CommandLine") or "")
                    for mp in cd_proj_re.findall(cmdline):
                        _record_proj_signal(mp, 5)
        elif stype != "USER_INPUT":
            results_since_last_planner += 1

        if include_recent:
            recent_steps.append(
                {
                    "step_index": idx_val if isinstance(idx_val, int) else step_count - 1,
                    "type": stype,
                    "status": status,
                    "snippet": truncate(scrub_sensitive_text(content_txt), 110) if content_txt.strip() else "",
                }
            )
            if len(recent_steps) > 6:
                recent_steps.pop(0)

    ann = (ls_obj.get("annotations") if isinstance(ls_obj, dict) else None) or {}
    meta = (ls_obj.get("metadata") if isinstance(ls_obj, dict) else None) or {}
    state = (ls_obj.get("state") if isinstance(ls_obj, dict) else None) or {}
    raw_ls_title = str(
        (ann.get("title") if isinstance(ann, dict) else "")
        or (state.get("summary") if isinstance(state, dict) else "")
        or ""
    ).strip()
    cached_title = str(cache_entry.get("title") or "").strip() if isinstance(cache_entry, dict) else ""
    sidebar_title = raw_ls_title or cached_title
    ls_run_state = str((state.get("runState") if isinstance(state, dict) else "") or "").strip()
    if isinstance(ann, dict) and isinstance(ann.get("pinned"), bool):
        pinned = ann["pinned"]
    elif isinstance(cache_entry, dict) and isinstance(cache_entry.get("pinned"), bool):
        pinned = cache_entry["pinned"]
    else:
        pinned = False

    explicit_pid = str(
        (meta.get("projectId") if isinstance(meta, dict) else "")
        or (cache_entry.get("project_id") if isinstance(cache_entry, dict) else "")
        or ""
    ).strip()
    detected_project = _match_project_identifier(explicit_pid, known_lookup, private_low)
    if not detected_project and proj_scores:
        detected_project = max(proj_scores, key=lambda name: (proj_scores[name], -proj_order[name]))
    if not detected_project and sidebar_title:
        detected_project = _title_explicitly_targets_project(
            sidebar_title,
            set(known_lookup.keys()) | private_low,
            known_lookup,
        )

    priv_from_title = _title_explicitly_targets_project(sidebar_title, private_low, known_lookup)
    if not priv_from_title and not detected_project:
        fallback_subject = sidebar_title or first_user_title
        for priv in private_low:
            if priv and re.search(rf"\b{re.escape(priv)}\b", fallback_subject, re.I):
                priv_from_title = known_lookup.get(priv, priv.capitalize())
                break

    if priv_from_title and not detected_project:
        detected_project = priv_from_title

    project_label = detected_project or "Studio"
    is_private = (project_label.lower() in private_low) or bool(priv_from_title)

    display_title = sidebar_title or first_user_title or f"Session {cid[:8]}"
    stripped_title = display_title.strip()
    is_done_title = stripped_title.startswith(DONE_PREFIX)
    is_hub = (
        not is_done_title
        and (
            any(stripped_title.startswith(p) for p in PERMANENT_HUB_PREFIXES)
            or bool(re.match(r"^🛠\ufe0f?\s*Meta:\s*Foundry\s+v\d+\.\d+", stripped_title, re.I))
            or (
                not stripped_title.startswith(("📐", "🚀", "🩺", "🔍", "🧭", "🔄", "🛠️", "🛠"))
                and bool(re.search(r":\s*v\d+\.\d+", stripped_title))
            )
        )
    )

    pulse, pulse_note = _classify_pulse(
        last_step_type=last_step_type,
        last_step_status=last_step_status,
        last_step_ts=last_step_ts,
        mtime=mtime,
        last_planner_tool_calls=last_planner_tool_calls,
        results_since_last_planner=results_since_last_planner,
        last_planner_text=last_planner_text,
        last_planner_requested_feedback=last_planner_requested_feedback,
        has_plan_write=has_plan_write,
        post_plan_workspace_edit=post_plan_workspace_edit,
        is_done_title=is_done_title,
        ls_run_state=ls_run_state,
        now_ts=now_ts,
    )

    if is_done_title or has_walkthrough:
        stage_pct, stage_label = 100, "4. Wrapup / Done"
    elif post_plan_workspace_edit or has_workspace_edit:
        stage_pct, stage_label = 75, "3. Build & Verify"
    elif has_plan_write:
        stage_pct, stage_label = 50, "2. Plan / Proceed Gate"
    else:
        stage_pct, stage_label = 25, "1. Recon / Discover"

    updated_epoch = max(mtime, last_step_ts)
    updated_str = (
        datetime.fromtimestamp(updated_epoch, tz=timezone.utc).strftime("%H:%M:%S")
        if updated_epoch > 0
        else "--:--:--"
    )

    if is_private:
        safe_title = f"{project_label} · Private Session"
        safe_artifacts: list[str] = []
        safe_note = "Closed-source privacy airlock: counts & pulse status only."
        safe_recent: list[dict[str, Any]] = []
        safe_has_plan = False
        safe_plan_filename = ""
        safe_plan_uri: str | None = None
        safe_plan_preview: dict[str, Any] | None = None
    else:
        safe_title = truncate(scrub_sensitive_text(display_title), 72)
        safe_artifacts = [scrub_sensitive_text(a) for a in artifact_names[:6]]
        safe_note = scrub_sensitive_text(pulse_note)
        safe_recent = recent_steps if include_recent else []
        safe_has_plan = plan_path is not None
        safe_plan_filename = scrub_sensitive_text(plan_path.name) if plan_path is not None else ""
        safe_plan_uri = plan_path.resolve().as_uri() if plan_path is not None else None
        safe_plan_preview = (
            extract_plan_preview(plan_path)
            if (include_recent and plan_path is not None)
            else None
        )

    return {
        "conversation_id": cid,
        "link": f"conversation://{cid}",
        "markdown_pill": f"[{safe_title}](conversation://{cid})",
        "project": project_label,
        "is_private": is_private,
        "archived": is_archived,
        "is_control_hub": is_hub,
        "pinned": pinned,
        "title": safe_title,
        "pulse": pulse,
        "pulse_note": safe_note,
        "stage_pct": stage_pct,
        "stage_label": stage_label,
        "step_count": step_count,
        "error_steps": error_steps,
        "model": last_model or "default",
        "artifact_count": len(artifact_names),
        "artifacts": safe_artifacts,
        "has_plan": safe_has_plan,
        "plan_filename": safe_plan_filename,
        "plan_uri": safe_plan_uri,
        "plan_preview": safe_plan_preview,
        "recent_steps": safe_recent,
        "updated_at": updated_str,
        "updated_epoch": round(updated_epoch, 3),
    }


def _classify_pulse(
    *,
    last_step_type: str,
    last_step_status: str,
    last_step_ts: float,
    mtime: float,
    last_planner_tool_calls: list[dict[str, Any]],
    results_since_last_planner: int,
    last_planner_text: str,
    last_planner_requested_feedback: bool,
    has_plan_write: bool,
    post_plan_workspace_edit: bool,
    is_done_title: bool,
    ls_run_state: str,
    now_ts: float,
) -> tuple[str, str]:
    if last_step_status in WAITING_STATUSES:
        return "NEEDS_ALLOW", f"Step waiting on user permission ({last_step_status})"

    elapsed = max(0.0, now_ts - max(last_step_ts, mtime))
    pending_calls = len(last_planner_tool_calls) > results_since_last_planner

    if pending_calls:
        names = [str(tc.get("name") or "") for tc in last_planner_tool_calls]
        args_blob = json.dumps([tc.get("args") for tc in last_planner_tool_calls])
        needs_gate = (
            "ask_question" in names
            or bool(re.search(r'"BypassSandbox"\s*:\s*(?:true|"true")', args_blob, re.I))
        )
        if needs_gate and elapsed >= 1.0:
            return "NEEDS_ALLOW", f"Waiting on user Allow / input ({', '.join(names[:2])})"
        if elapsed >= NEEDS_ALLOW_IDLE_SECS and ls_run_state != "RUN_STATE_IDLE":
            return "NEEDS_ALLOW", f"Pending tool execution > {int(NEEDS_ALLOW_IDLE_SECS)}s ({', '.join(names[:2])})"
        return "RUNNING", f"Executing tool batch ({', '.join(names[:2])})"

    if ls_run_state == "RUN_STATE_RUNNING":
        return "RUNNING", "Active turn in progress"

    if last_step_type and last_step_type != "PLANNER_RESPONSE":
        if ls_run_state == "RUN_STATE_IDLE" and elapsed > 30.0:
            return "IDLE", "Turn idle"
        if elapsed <= 60.0:
            return "RUNNING", f"Processing {last_step_type.lower()}"

    if (
        not is_done_title
        and has_plan_write
        and not post_plan_workspace_edit
        and not last_planner_tool_calls
        and (
            last_planner_requested_feedback
            or bool(re.search(r"/approve|\bProceed\b", last_planner_text))
        )
    ):
        return "NEEDS_ALLOW", "Plan artifact ready — waiting on Proceed or /approve"

    if elapsed <= ACTIVE_MTIME_WINDOW_SECS and last_planner_tool_calls:
        return "RUNNING", "Recent transcript activity"

    return "IDLE", "Completed / idle"
