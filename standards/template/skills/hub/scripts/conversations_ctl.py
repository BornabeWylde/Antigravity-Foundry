#!/usr/bin/env python3
"""Studio-agnostic Antigravity ConversationService & local brain inspection helper.

Pure Python 3 stdlib (zero external dependencies, zero studio-specific tokens).
Wraps local Connect HTTP+JSON calls to `product.v1.ConversationService` and
provides read-only inspection of `~/.gemini/antigravity/brain/<id>/` transcripts
and artifacts.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# --- Constants ---

SERVICE_PREFIX = "/product.v1.ConversationService"
DEFAULT_TIMEOUT_SECS = 15
DEFAULT_MODEL = "auto"
FALLBACK_MODEL_CHAIN: tuple[str | None, ...] = ("pro", "flash", None)
MODEL_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{1,63}")
RADAR_CACHE_SCHEMA = 1
MAX_RADAR_CACHE_ENTRIES = 500

VERIFIED_MODELS: dict[str, str] = {
    "gemini-4-neon-high": "Default worker — balanced coding, planning, and execution",
    "gemini-4-carbon-high": "Heavy architecture, security/schema design, flagship art, audit Passes 3-5",
    "gemini-4-neon-xhigh": "Deep root-cause debugging escalation if Carbon stalls",
    "gemini-4-hydrogen-high": "Fast lightweight triage or mechanical worker",
}

MODEL_ALIASES: dict[str, str] = {
    "default": "gemini-4-neon-high",
    "neon": "gemini-4-neon-high",
    "carbon": "gemini-4-carbon-high",
    "neon-xhigh": "gemini-4-neon-xhigh",
    "xhigh": "gemini-4-neon-xhigh",
    "hydrogen": "gemini-4-hydrogen-high",
    "fast": "gemini-4-hydrogen-high",
}

TIER_ALIASES = frozenset({"flash_lite", "flash", "pro"})

PERMANENT_HUB_PREFIXES: tuple[str, ...] = (
    "🛰️",
    "🛰",
    "💡",
    "🎛️",
    "🎛",
)

WORKER_PREFIXES: tuple[str, ...] = (
    "📐",
    "🚀",
    "🩺",
    "🔍",
    "🧭",
    "🔄",
    "🛠️",
    "🛠",
    "⚙️",
    "⚙",
    "🧪",
)

DONE_PREFIX = "✅"
VERSIONED_PROJECT_HUB_RE = re.compile(r"^([^\w\s]+)\s*([A-Za-z0-9][A-Za-z0-9._ -]*?):\s*(v\d+\.\d+(?:\.\d+)?[^\s]*)$")
VERSIONED_FOUNDRY_META_RE = re.compile(r"^🛠\ufe0f?\s*(Meta:\s*Foundry\s+v\d+\.\d+(?:\.\d+)?[^\s]*)$", re.I)

RUN_STATE_MAP: dict[str, str] = {
    "running": "RUN_STATE_RUNNING",
    "idle": "RUN_STATE_IDLE",
    "cancelling": "RUN_STATE_CANCELLING",
    "RUN_STATE_RUNNING": "RUN_STATE_RUNNING",
    "RUN_STATE_IDLE": "RUN_STATE_IDLE",
    "RUN_STATE_CANCELLING": "RUN_STATE_CANCELLING",
}


# --- Helpers ---


class ConversationApiError(RuntimeError):
    """Raised when a ConversationService call fails or cannot connect."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_body: str = "",
        is_network_error: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_body = error_body
        self.is_network_error = is_network_error


def _is_orchestrator_model(value: str) -> bool:
    lowered = value.strip().lower()
    return lowered.startswith("orchestrator") or "orchestrator" in lowered


def _normalize_explicit_model_id(cleaned: str) -> str:
    """Validate and resolve a non-auto direct model ID or friendly alias."""
    lowered = cleaned.lower()
    if _is_orchestrator_model(cleaned):
        raise ValueError(
            f"Unsupported model ID '{cleaned}': ConversationService CreateConversation accepts "
            f"direct model IDs only ({', '.join(VERIFIED_MODELS)} or tier aliases {', '.join(sorted(TIER_ALIASES))}). "
            "Toggle Orchestrator in the UI dropdown if needed."
        )
    if lowered in MODEL_ALIASES:
        return MODEL_ALIASES[lowered]
    if lowered in TIER_ALIASES:
        return lowered
    if cleaned in VERIFIED_MODELS:
        return cleaned
    if MODEL_ID_PATTERN.fullmatch(cleaned):
        return cleaned
    raise ValueError(
        f"Invalid model identifier '{cleaned}'. Use 'auto', a tier alias ({', '.join(sorted(TIER_ALIASES))}), "
        f"a verified ID ({', '.join(VERIFIED_MODELS)}), or alias ({', '.join(sorted(MODEL_ALIASES))})."
    )


def _infer_caller_transcript_model(
    brain_root: Path | None = None,
    conversation_id: str | None = None,
) -> str | None:
    """Inspect the caller's own transcript.jsonl read-only for the latest non-orchestrator model ID."""
    cid = (
        conversation_id
        if conversation_id is not None
        else os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "")
    ).strip()
    if not cid or "/" in cid or "\\" in cid or ".." in cid:
        return None
    transcript_path = resolve_brain_root(brain_root) / cid / ".system_generated" / "logs" / "transcript.jsonl"
    if not transcript_path.is_file():
        return None
    try:
        lines = transcript_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for raw_line in reversed(lines):
        if not raw_line.strip():
            continue
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        raw_model = obj.get("model")
        if not isinstance(raw_model, str) or not raw_model.strip():
            continue
        cand = raw_model.strip()
        if cand.lower() == "auto" or _is_orchestrator_model(cand):
            continue
        try:
            return _normalize_explicit_model_id(cand)
        except ValueError:
            continue
    return None


def resolve_model_id(
    raw_model: str | None = None,
    *,
    brain_root: Path | None = None,
    conversation_id: str | None = None,
) -> str | None:
    """Resolve 'auto', a friendly alias, or a direct model ID, rejecting orchestrator-* IDs.

    In 'auto' mode (or when `raw_model` is omitted):
      1. Checks `FOUNDRY_DEFAULT_MODEL` env var first;
      2. Else inspects `<appDataDir>/brain/$ANTIGRAVITY_CONVERSATION_ID/.system_generated/logs/transcript.jsonl`
         read-only for the latest non-orchestrator `"model"` string;
      3. Else returns `None` so `CreateConversation` omits `"model"` and uses Antigravity's plan-safe default.
    """
    if not raw_model or not raw_model.strip() or raw_model.strip().lower() == "auto":
        env_default = os.environ.get("FOUNDRY_DEFAULT_MODEL", "").strip()
        if env_default and env_default.lower() != "auto" and not _is_orchestrator_model(env_default):
            try:
                return _normalize_explicit_model_id(env_default)
            except ValueError:
                pass
        inferred = _infer_caller_transcript_model(brain_root=brain_root, conversation_id=conversation_id)
        if inferred:
            return inferred
        return None
    return _normalize_explicit_model_id(raw_model.strip())


def is_permanent_hub_title(title: str) -> bool:
    """Return True when title denotes a protected HQ room, Project Hub, or versioned Foundry Meta Hub."""
    stripped = title.strip()
    if not stripped or stripped.startswith(DONE_PREFIX):
        return False
    if any(stripped.startswith(prefix) for prefix in PERMANENT_HUB_PREFIXES):
        return True
    if VERSIONED_FOUNDRY_META_RE.match(stripped):
        return True
    if any(stripped.startswith(w_prefix) for w_prefix in WORKER_PREFIXES):
        return False
    return bool(VERSIONED_PROJECT_HUB_RE.match(stripped))


def mark_title_done(title: str, *, force: bool = False) -> tuple[str, bool]:
    """Convert a worker or rotated hub title to a leading '✅ ...' completed title idempotently.

    Raises ValueError for protected active hub titles unless `force=True`.
    Returns `(new_title, changed)`.
    """
    stripped = title.strip()
    if not stripped:
        return f"{DONE_PREFIX} Completed", True
    if is_permanent_hub_title(stripped) and not force:
        raise ValueError(
            f"Refusing to rename permanent control chat '{stripped}' to done without --force."
        )
    if stripped.startswith(DONE_PREFIX):
        return stripped, False
    m_meta = VERSIONED_FOUNDRY_META_RE.match(stripped)
    if m_meta:
        new_title = f"{DONE_PREFIX} {m_meta.group(1)}"
        return new_title, new_title != stripped
    m_proj_hub = VERSIONED_PROJECT_HUB_RE.match(stripped)
    if m_proj_hub and not any(stripped.startswith(wp) for wp in WORKER_PREFIXES):
        new_title = f"{DONE_PREFIX} {m_proj_hub.group(2).strip()}: {m_proj_hub.group(3).strip()}"
        return new_title, new_title != stripped
    for prefix in (*WORKER_PREFIXES, *PERMANENT_HUB_PREFIXES):
        if stripped.startswith(prefix):
            remainder = stripped[len(prefix) :].lstrip(" \t\ufe0f")
            new_title = f"{DONE_PREFIX} {remainder}" if remainder else DONE_PREFIX
            return new_title, new_title != stripped
    return f"{DONE_PREFIX} {stripped}", True


MC_ROTATION_NUM_RE = re.compile(r"^✅\s+MC\s+#(\d+)\b", re.I)


def format_rotation_title(
    role: str,
    topic: str,
    existing_titles: list[str] | set[str] | tuple[str, ...] | None = None,
    *,
    date_str: str | None = None,
) -> str:
    """Format date-free `✅ MC #NN: <Topic>` (`max_existing + 1`) or `✅ Brainstorm: <Project>` titles."""
    _ = date_str  # Kept as an optional backwards-compatible keyword argument (date-free policy).
    raw_role = role.strip().lower()
    clean_topic = " ".join(topic.strip().split()) or "Session"
    existing_clean = [t.strip() for t in (existing_titles or ()) if isinstance(t, str) and t.strip()]
    existing_low = {t.lower() for t in existing_clean}

    if raw_role in {"mc", "mission-control", "mission control"} or "🛰" in raw_role:
        max_num = 0
        for title in existing_clean:
            match = MC_ROTATION_NUM_RE.match(title)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num
        next_num = max_num + 1
        candidate = f"{DONE_PREFIX} MC #{next_num:02d}: {clean_topic}"
        while candidate.lower() in existing_low:
            next_num += 1
            candidate = f"{DONE_PREFIX} MC #{next_num:02d}: {clean_topic}"
        return candidate

    if raw_role in {"ideas", "brainstorm", "brainstorming"} or "💡" in raw_role:
        base = f"{DONE_PREFIX} Brainstorm: {clean_topic}"
        if base.lower() not in existing_low:
            return base
        seq = 2
        while f"{base} #{seq}".lower() in existing_low:
            seq += 1
        return f"{base} #{seq}"

    prefix_label = role.strip() or "MC"
    base = f"{DONE_PREFIX} {prefix_label}: {clean_topic}"
    if base.lower() not in existing_low:
        return base
    seq = 2
    while f"{base} #{seq}".lower() in existing_low:
        seq += 1
    return f"{base} #{seq}"


def format_dated_archive_title(
    role: str,
    topic: str,
    existing_titles: list[str] | set[str] | tuple[str, ...] | None = None,
    *,
    date_str: str | None = None,
) -> str:
    """Backwards-compatible alias for `format_rotation_title` (date-free sidebar rotation titles)."""
    return format_rotation_title(role, topic, existing_titles, date_str=date_str)


def format_conversation_link(conversation_id: str, title: str | None = None) -> str:
    """Return a clickable Antigravity markdown conversation link."""
    label = (title or conversation_id).strip() or conversation_id
    return f"[{label}](conversation://{conversation_id})"


def conversation_display_title(conv: dict[str, Any]) -> str:
    """Extract the user-visible title from a Conversation payload."""
    ann = conv.get("annotations") if isinstance(conv.get("annotations"), dict) else {}
    state = conv.get("state") if isinstance(conv.get("state"), dict) else {}
    title = str(ann.get("title") or "").strip()
    if title:
        return title
    summary = str(state.get("summary") or "").strip()
    if summary:
        return summary
    return str(conv.get("id") or "(untitled)")


def _unwrap_conversation(payload: dict[str, Any]) -> dict[str, Any]:
    nested = payload.get("conversation")
    if isinstance(nested, dict):
        return nested
    return payload


def resolve_radar_cache_path(cache_path: Path | None = None) -> Path:
    """Resolve the local sidebar-title & archive cache path (overridable via FOUNDRY_RADAR_CACHE_PATH)."""
    if cache_path is not None:
        return cache_path.expanduser()
    env_override = os.environ.get("FOUNDRY_RADAR_CACHE_PATH", "").strip()
    if env_override:
        return Path(env_override).expanduser()
    return Path.home() / ".cache" / "foundry-radar-titles.json"


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _extract_radar_cache_entry(
    conv: dict[str, Any],
    *,
    conversation_id: str | None = None,
    fallback_title: str | None = None,
    fallback_archived: bool | None = None,
    fallback_pinned: bool | None = None,
    fallback_project_id: str | None = None,
) -> tuple[str, dict[str, Any]] | None:
    """Build a minimal, secret-free sidebar metadata record for foundry-radar-titles.json."""
    cid = str(conv.get("id") or conversation_id or "").strip()
    if not cid:
        return None
    ann = conv.get("annotations") if isinstance(conv.get("annotations"), dict) else {}
    meta = conv.get("metadata") if isinstance(conv.get("metadata"), dict) else {}
    state = conv.get("state") if isinstance(conv.get("state"), dict) else {}

    raw_title = str(ann.get("title") or "").strip()
    if not raw_title and fallback_title:
        raw_title = str(fallback_title).strip()
    if not raw_title:
        raw_title = str(state.get("summary") or "").strip()
    title = _snippet(raw_title, 120) if raw_title else ""

    archived: bool | None
    if "archived" in ann and isinstance(ann.get("archived"), bool):
        archived = ann["archived"]
    elif fallback_archived is not None:
        archived = bool(fallback_archived)
    else:
        archived = None

    pinned: bool | None
    if "pinned" in ann and isinstance(ann.get("pinned"), bool):
        pinned = ann["pinned"]
    elif fallback_pinned is not None:
        pinned = bool(fallback_pinned)
    else:
        pinned = None

    project_id = str(meta.get("projectId") or fallback_project_id or "").strip()
    updated_at = str(state.get("updateTime") or _now_utc_iso()).strip()

    return (
        cid,
        {
            "title": title,
            "archived": archived,
            "pinned": pinned,
            "project_id": project_id,
            "updated_at": updated_at,
        },
    )


def _update_radar_cache(
    updates: list[tuple[str, dict[str, Any]]] | None = None,
    *,
    remove_ids: list[str] | None = None,
    cache_path: Path | None = None,
) -> None:
    """Atomically and fail-openly merge sidebar metadata into foundry-radar-titles.json."""
    if not updates and not remove_ids:
        return
    target = resolve_radar_cache_path(cache_path)
    try:
        existing: dict[str, dict[str, Any]] = {}
        if target.is_file():
            try:
                loaded = json.loads(target.read_text(encoding="utf-8"))
                raw_convs = loaded.get("conversations") if isinstance(loaded, dict) else None
                if isinstance(raw_convs, dict):
                    for k, v in raw_convs.items():
                        if isinstance(k, str) and isinstance(v, dict):
                            existing[k] = dict(v)
            except (OSError, json.JSONDecodeError):
                existing = {}

        for cid, rec in updates or []:
            prev = existing.get(cid, {})
            merged = {
                "title": rec["title"] or str(prev.get("title") or ""),
                "archived": (
                    bool(rec["archived"])
                    if rec["archived"] is not None
                    else bool(prev.get("archived", False))
                ),
                "pinned": (
                    bool(rec["pinned"])
                    if rec["pinned"] is not None
                    else bool(prev.get("pinned", False))
                ),
                "project_id": rec["project_id"] or str(prev.get("project_id") or ""),
                "updated_at": rec["updated_at"] or str(prev.get("updated_at") or _now_utc_iso()),
            }
            existing[cid] = merged

        for rid in remove_ids or []:
            existing.pop(rid, None)

        if len(existing) > MAX_RADAR_CACHE_ENTRIES:
            ordered = sorted(
                existing.items(),
                key=lambda kv: (
                    1 if kv[1].get("pinned") else 0,
                    str(kv[1].get("updated_at") or ""),
                ),
                reverse=True,
            )[:MAX_RADAR_CACHE_ENTRIES]
            existing = dict(ordered)

        payload = {
            "schema": RADAR_CACHE_SCHEMA,
            "updated_at": _now_utc_iso(),
            "conversations": existing,
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".foundry-radar-", suffix=".tmp", dir=str(target.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            os.replace(tmp_name, target)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
    except OSError:
        return


def _resolve_connection(address: str | None = None, csrf_token: str | None = None) -> tuple[str, str]:
    addr = (address or os.environ.get("ANTIGRAVITY_LS_ADDRESS") or "").strip()
    token = (csrf_token or os.environ.get("ANTIGRAVITY_CSRF_TOKEN") or "").strip()
    if not addr:
        raise ConversationApiError(
            "ANTIGRAVITY_LS_ADDRESS is not set. Run inside an Antigravity agent shell or pass --address."
        )
    if not token:
        raise ConversationApiError(
            "ANTIGRAVITY_CSRF_TOKEN is not set. Run inside an Antigravity agent shell or pass --csrf-token."
        )
    return addr, token


def call_service(
    method: str,
    body: dict[str, Any],
    *,
    address: str | None = None,
    csrf_token: str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECS,
) -> dict[str, Any]:
    """Invoke a ConversationService Connect HTTP+JSON RPC method."""
    addr, token = _resolve_connection(address, csrf_token)
    scheme_addr = addr if addr.startswith(("http://", "https://")) else f"http://{addr}"
    url = f"{scheme_addr.rstrip('/')}{SERVICE_PREFIX}/{method}"
    raw_body = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=raw_body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": token,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace").strip()
            return json.loads(text) if text else {}
    except urllib.error.HTTPError as exc:
        err_body = ""
        try:
            err_body = exc.read().decode("utf-8", errors="replace").strip()
        except Exception:
            pass
        sandbox_hint = ""
        if exc.code == 403 or "not allowed for HTTP" in err_body:
            sandbox_hint = " (Hint: terminal sandbox blocks localhost LS HTTP — retry with BypassSandbox: true.)"
        raise ConversationApiError(
            f"ConversationService/{method} failed with HTTP {exc.code}: {err_body or exc.reason}{sandbox_hint}",
            status_code=exc.code,
            error_body=err_body,
        ) from exc
    except urllib.error.URLError as exc:
        raise ConversationApiError(
            f"ConversationService/{method} could not connect to {url}: {exc.reason} "
            "(Hint: retry this standalone command with BypassSandbox: true if blocked by sandbox.)",
            is_network_error=True,
        ) from exc
    except json.JSONDecodeError as exc:
        raise ConversationApiError(f"ConversationService/{method} returned invalid JSON: {exc}") from exc


# --- High-Level API ---


def list_conversations(
    *,
    project_id: str | None = None,
    parent_id: str | None = None,
    tags: list[str] | None = None,
    include_archived: bool = False,
    page_size: int = 20,
    all_pages: bool = False,
    run_state: str | None = None,
    address: str | None = None,
    csrf_token: str | None = None,
) -> dict[str, Any]:
    """List conversations via ListConversations with optional pagination and runState filter."""
    clamped_size = max(1, min(int(page_size), 100))
    base_req: dict[str, Any] = {
        "pageSize": clamped_size,
        "includeArchived": bool(include_archived),
    }
    if project_id:
        base_req["projectId"] = project_id
    if parent_id is not None:
        base_req["parentConversationId"] = parent_id
    if tags:
        base_req["tags"] = list(tags)

    conversations: list[dict[str, Any]] = []
    next_token = ""
    seen_tokens: set[str] = set()
    while True:
        req = dict(base_req)
        if next_token:
            req["pageToken"] = next_token
        resp = call_service("ListConversations", req, address=address, csrf_token=csrf_token)
        batch = resp.get("conversations")
        if isinstance(batch, list):
            conversations.extend(item for item in batch if isinstance(item, dict))
        next_token = str(resp.get("nextPageToken") or "").strip()
        if not all_pages or not next_token or next_token in seen_tokens:
            break
        seen_tokens.add(next_token)

    if run_state:
        target_state = RUN_STATE_MAP.get(run_state) or RUN_STATE_MAP.get(run_state.lower())
        if not target_state:
            raise ValueError(f"Unknown run-state filter '{run_state}'. Use running, idle, or cancelling.")
        conversations = [
            c
            for c in conversations
            if str((c.get("state") or {}).get("runState") or "") == target_state
        ]

    cache_entries = [
        entry
        for item in conversations
        if (entry := _extract_radar_cache_entry(item)) is not None
    ]
    _update_radar_cache(cache_entries)

    return {"conversations": conversations, "nextPageToken": next_token}


def get_conversation(
    conversation_id: str,
    *,
    address: str | None = None,
    csrf_token: str | None = None,
) -> dict[str, Any]:
    """Fetch a single conversation by ID."""
    resp = call_service(
        "GetConversation",
        {"conversationId": conversation_id},
        address=address,
        csrf_token=csrf_token,
    )
    conv = _unwrap_conversation(resp)
    entry = _extract_radar_cache_entry(conv, conversation_id=conversation_id)
    if entry is not None:
        _update_radar_cache([entry])
    return conv


def _is_model_rejection_error(exc: ConversationApiError) -> bool:
    """Return True when CreateConversation rejected a requested model ID/tier.

    Never retries localhost sandbox HTTP 403 ('not allowed for HTTP'), CSRF errors, or network errors.
    """
    if exc.is_network_error:
        return False
    haystack = f"{exc.error_body} {exc}".lower()
    if "not allowed for http" in haystack or "csrf" in haystack:
        return False
    model_signals = (
        "model",
        "entitlement",
        "plan",
        "tier",
        "not available",
        "unavailable",
        "unsupported",
        "unknown model",
        "invalid_argument",
        "not_found",
    )
    has_model_signal = any(sig in haystack for sig in model_signals)
    if exc.status_code == 403:
        return has_model_signal and "model" in haystack
    if exc.status_code in (400, 404, 412, 422):
        non_model_fields = ("projectid", "environmentid", "parentconversationid")
        if any(field in haystack for field in non_model_fields) and "model" not in haystack:
            return False
        return True
    return has_model_signal and "model" in haystack


def create_conversation(
    *,
    title: str | None = None,
    model: str | None = None,
    project_id: str | None = None,
    environment_id: str | None = None,
    tags: list[str] | None = None,
    prompt_text: str | None = None,
    pin: bool = False,
    star: bool = False,
    brain_root: Path | None = None,
    caller_conversation_id: str | None = None,
    address: str | None = None,
    csrf_token: str | None = None,
) -> dict[str, Any]:
    """Create a new conversation (with automatic plan-safe fallback if a model ID is rejected)."""
    resolved_model = resolve_model_id(
        model,
        brain_root=brain_root,
        conversation_id=caller_conversation_id,
    )
    base_body: dict[str, Any] = {}
    if project_id:
        base_body["projectId"] = project_id
    if environment_id:
        if not project_id:
            raise ValueError("--environment-id requires --project-id or --current-project.")
        base_body["environmentId"] = environment_id
    if title:
        base_body["title"] = title
    if tags:
        base_body["tags"] = list(tags)
    if prompt_text:
        base_body["prompt"] = [{"text": prompt_text}]

    candidates: list[str | None] = [resolved_model]
    if resolved_model is not None:
        for fb in FALLBACK_MODEL_CHAIN:
            if fb not in candidates:
                candidates.append(fb)

    resp: dict[str, Any] = {}
    effective_model: str | None = resolved_model
    fallback_from: str | None = None
    for idx, candidate in enumerate(candidates):
        req_body = dict(base_body)
        if candidate is not None:
            req_body["model"] = candidate
        try:
            resp = call_service("CreateConversation", req_body, address=address, csrf_token=csrf_token)
            effective_model = candidate
            if idx > 0:
                fallback_from = resolved_model
                label = f"'{candidate}'" if candidate is not None else "server default (omitted)"
                sys.stderr.write(
                    f"Notice: model '{resolved_model}' rejected by CreateConversation; fell back to {label}.\n"
                )
            break
        except ConversationApiError as exc:
            is_last = idx >= len(candidates) - 1
            if is_last or candidate is None or not _is_model_rejection_error(exc):
                raise

    conv = dict(_unwrap_conversation(resp))
    conv_id = str(conv.get("id") or "").strip()
    if conv_id and (pin or star):
        ann: dict[str, Any] = {}
        if pin:
            ann["pinned"] = True
        if star:
            ann["starred"] = True
        conv = dict(update_conversation(conv_id, ann, address=address, csrf_token=csrf_token))
    entry = _extract_radar_cache_entry(
        conv,
        conversation_id=conv_id or None,
        fallback_title=title,
        fallback_archived=False,
        fallback_pinned=pin,
        fallback_project_id=project_id,
    )
    if entry is not None:
        _update_radar_cache([entry])
    conv["effective_model"] = effective_model
    conv["fallback_from"] = fallback_from
    return conv


def update_conversation(
    conversation_id: str,
    annotations: dict[str, Any],
    *,
    address: str | None = None,
    csrf_token: str | None = None,
) -> dict[str, Any]:
    """Update user-editable annotations on a conversation."""
    if not annotations:
        raise ValueError("No annotation fields specified to update.")
    resp = call_service(
        "UpdateConversation",
        {"conversationId": conversation_id, "annotations": annotations},
        address=address,
        csrf_token=csrf_token,
    )
    conv = _unwrap_conversation(resp)
    entry = _extract_radar_cache_entry(
        conv,
        conversation_id=conversation_id,
        fallback_title=str(annotations["title"]) if isinstance(annotations.get("title"), str) else None,
        fallback_archived=annotations["archived"] if isinstance(annotations.get("archived"), bool) else None,
        fallback_pinned=annotations["pinned"] if isinstance(annotations.get("pinned"), bool) else None,
    )
    if entry is not None:
        _update_radar_cache([entry])
    return conv


def complete_conversation(
    conversation_id: str,
    *,
    archive: bool = False,
    force: bool = False,
    title_override: str | None = None,
    address: str | None = None,
    csrf_token: str | None = None,
) -> dict[str, Any]:
    """Flip a completed worker conversation's title to '✅ ...' (and optionally archive it)."""
    current = get_conversation(conversation_id, address=address, csrf_token=csrf_token)
    base_title = title_override if title_override is not None else conversation_display_title(current)
    new_title, changed = mark_title_done(base_title, force=force)
    annotations: dict[str, Any] = {}
    if changed or title_override is not None:
        annotations["title"] = new_title
    if archive:
        annotations["archived"] = True
    if not annotations:
        entry = _extract_radar_cache_entry(current, conversation_id=conversation_id)
        if entry is not None:
            _update_radar_cache([entry])
        return current
    return update_conversation(conversation_id, annotations, address=address, csrf_token=csrf_token)


def delete_conversation(
    conversation_id: str,
    *,
    address: str | None = None,
    csrf_token: str | None = None,
) -> dict[str, Any]:
    """Permanently delete a conversation."""
    res = call_service(
        "DeleteConversation",
        {"conversationId": conversation_id},
        address=address,
        csrf_token=csrf_token,
    )
    _update_radar_cache(remove_ids=[conversation_id.strip()])
    return res


def resolve_brain_root(brain_root: Path | None = None) -> Path:
    """Resolve Antigravity's local brain directory."""
    if brain_root is not None:
        return brain_root
    app_data = os.environ.get("ANTIGRAVITY_APP_DATA_DIR", "").strip()
    if app_data:
        return Path(app_data).expanduser() / "brain"
    return Path.home() / ".gemini" / "antigravity" / "brain"


def _snippet(text: Any, limit: int = 160) -> str:
    if not isinstance(text, str):
        return ""
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    return flat[: limit - 1] + "…"


def inspect_brain(
    conversation_id: str,
    *,
    brain_root: Path | None = None,
    tail: int = 5,
    artifacts_only: bool = False,
) -> dict[str, Any]:
    """Strictly read-only inspection of a conversation's local brain artifacts and transcript.jsonl."""
    cid = conversation_id.strip()
    if not cid or "/" in cid or "\\" in cid or ".." in cid:
        raise ValueError(f"Invalid conversation ID for local brain inspection: '{conversation_id}'")

    root = resolve_brain_root(brain_root)
    conv_dir = root / cid
    exists = conv_dir.is_dir()
    artifacts: list[dict[str, Any]] = []
    if exists:
        for entry in sorted(conv_dir.iterdir(), key=lambda p: p.name):
            if entry.name.startswith(".") or entry.name == "scratch" or not entry.is_file():
                continue
            try:
                st = entry.stat()
                size_bytes = st.st_size
            except OSError:
                size_bytes = 0
            artifacts.append(
                {
                    "name": entry.name,
                    "path": str(entry),
                    "bytes": size_bytes,
                }
            )

    transcript_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
    result: dict[str, Any] = {
        "conversation_id": cid,
        "link": format_conversation_link(cid),
        "brain_dir": str(conv_dir),
        "exists": exists,
        "artifacts": artifacts,
        "transcript_path": str(transcript_path),
        "transcript_exists": transcript_path.is_file(),
    }
    if artifacts_only or not transcript_path.is_file():
        return result

    step_count = 0
    step_types: dict[str, int] = {}
    models_seen: list[str] = []
    tokens = {"input": 0, "output": 0, "cache_read": 0}
    error_steps = 0
    last_user_input = ""
    last_planner_response = ""
    recent: list[dict[str, Any]] = []
    tail_n = max(0, int(tail))

    for raw_line in transcript_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not raw_line.strip():
            continue
        try:
            obj = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        step_count += 1
        stype = str(obj.get("type") or "UNKNOWN")
        step_types[stype] = step_types.get(stype, 0) + 1

        model_name = obj.get("model")
        if isinstance(model_name, str) and model_name.strip() and model_name not in models_seen:
            models_seen.append(model_name)

        for src_key, dst_key in (
            ("input_tokens", "input"),
            ("output_tokens", "output"),
            ("cache_read_tokens", "cache_read"),
        ):
            val = obj.get(src_key)
            if isinstance(val, int):
                tokens[dst_key] += val

        exit_code = obj.get("exit_code")
        status = str(obj.get("status") or "")
        if (isinstance(exit_code, int) and exit_code != 0) or ("ERROR" in status.upper()):
            error_steps += 1

        content_text = obj.get("content") or obj.get("response") or obj.get("text") or ""
        if stype == "USER_INPUT" and isinstance(content_text, str) and content_text.strip():
            last_user_input = _snippet(content_text, 200)
        elif stype == "PLANNER_RESPONSE" and isinstance(content_text, str) and content_text.strip():
            last_planner_response = _snippet(content_text, 200)

        if tail_n > 0:
            summary_entry: dict[str, Any] = {
                "step_index": obj.get("step_index"),
                "type": stype,
                "status": status,
                "created_at": obj.get("created_at"),
            }
            if isinstance(content_text, str) and content_text.strip():
                summary_entry["snippet"] = _snippet(content_text, 120)
            if isinstance(obj.get("tool_calls"), list) and obj["tool_calls"]:
                summary_entry["tool_call_count"] = len(obj["tool_calls"])
            if isinstance(exit_code, int) and exit_code != 0:
                summary_entry["exit_code"] = exit_code
            recent.append(summary_entry)
            if len(recent) > tail_n:
                recent.pop(0)

    result.update(
        {
            "step_count": step_count,
            "step_types": step_types,
            "models": models_seen,
            "tokens": tokens,
            "error_steps": error_steps,
            "last_user_input": last_user_input,
            "last_planner_response": last_planner_response,
            "recent_steps": recent,
        }
    )
    return result


# --- CLI Formatting ---


def _resolve_target_id(conv_id: str | None, use_current: bool) -> str:
    if use_current:
        cid = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "").strip()
        if not cid:
            raise ValueError("ANTIGRAVITY_CONVERSATION_ID is not set; pass an explicit conversation ID.")
        return cid
    if not conv_id or not conv_id.strip():
        raise ValueError("Specify a conversation ID or pass --current.")
    return conv_id.strip()


def _resolve_project_id(project_id: str | None, use_current_project: bool) -> str | None:
    if use_current_project:
        pid = os.environ.get("ANTIGRAVITY_PROJECT_ID", "").strip()
        if not pid:
            raise ValueError("ANTIGRAVITY_PROJECT_ID is not set; pass --project-id explicitly.")
        return pid
    return project_id.strip() if project_id and project_id.strip() else None


def _print_json(data: Any) -> None:
    sys.stdout.write(json.dumps(data, indent=2) + "\n")


def _print_list_table(payload: dict[str, Any]) -> None:
    convs = payload.get("conversations") or []
    if not convs:
        print("No conversations found.")
        return
    print("| State | Flags | Title | Updated | Link |")
    print("| :--- | :--- | :--- | :--- | :--- |")
    for conv in convs:
        cid = str(conv.get("id") or "")
        ann = conv.get("annotations") if isinstance(conv.get("annotations"), dict) else {}
        state = conv.get("state") if isinstance(conv.get("state"), dict) else {}
        raw_state = str(state.get("runState") or "UNKNOWN").replace("RUN_STATE_", "")
        flags = "".join(
            ch
            for flag, ch in (("pinned", "📌"), ("starred", "⭐"), ("archived", "📦"))
            if ann.get(flag)
        ) or "-"
        title = conversation_display_title(conv).replace("|", "\\|")
        updated = str(state.get("updateTime") or "")[:19].replace("T", " ")
        print(f"| {raw_state} | {flags} | {title} | {updated} | {format_conversation_link(cid, cid[:8])} |")
    if payload.get("nextPageToken"):
        print(f"\n(More results available; re-run with --all-pages.)")


def _print_single_conv(conv: dict[str, Any]) -> None:
    cid = str(conv.get("id") or "")
    title = conversation_display_title(conv)
    state = conv.get("state") if isinstance(conv.get("state"), dict) else {}
    meta = conv.get("metadata") if isinstance(conv.get("metadata"), dict) else {}
    ann = conv.get("annotations") if isinstance(conv.get("annotations"), dict) else {}
    run_state = str(state.get("runState") or "UNKNOWN")
    print(f"ID:      {cid}")
    print(f"Title:   {title}")
    print(f"State:   {run_state}")
    if meta.get("projectId"):
        print(f"Project: {meta['projectId']}")
    print(
        f"Flags:   pinned={bool(ann.get('pinned'))} starred={bool(ann.get('starred'))} "
        f"archived={bool(ann.get('archived'))}"
    )
    print(f"Link:    {format_conversation_link(cid, title)}")


def _print_inspect(rep: dict[str, Any]) -> None:
    print(f"Conversation: {rep['conversation_id']} ({rep['link']})")
    print(f"Brain dir:    {rep['brain_dir']} (exists={rep['exists']})")
    artifacts = rep.get("artifacts") or []
    print(f"Artifacts:    {len(artifacts)}")
    for art in artifacts:
        print(f"  - {art['name']} ({art['bytes']} B)")
    if rep.get("transcript_exists") and "step_count" in rep:
        toks = rep["tokens"]
        print(
            f"Transcript:   {rep['step_count']} steps | errors={rep['error_steps']} "
            f"| models={', '.join(rep['models']) or '-'} "
            f"| tokens(in={toks['input']}, out={toks['output']}, cache={toks['cache_read']})"
        )
        if rep.get("last_user_input"):
            print(f"Last user:    {rep['last_user_input']}")
        if rep.get("last_planner_response"):
            print(f"Last reply:   {rep['last_planner_response']}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage Antigravity conversations via ConversationService and inspect local brain artifacts."
    )
    parser.add_argument("--address", help="Override ANTIGRAVITY_LS_ADDRESS (host:port)")
    parser.add_argument("--csrf-token", help="Override ANTIGRAVITY_CSRF_TOKEN")
    sub = parser.add_subparsers(dest="command", required=True)

    p_models = sub.add_parser("models", help="Show verified direct model IDs and aliases")
    p_models.add_argument("--json", action="store_true")

    p_list = sub.add_parser("list", help="List conversations")
    p_list.add_argument("--project-id", help="Filter by explicit projectId")
    p_list.add_argument("--current-project", action="store_true", help="Filter to $ANTIGRAVITY_PROJECT_ID")
    p_list.add_argument("--parent-id", help="Filter by parentConversationId (use '' for top-level)")
    p_list.add_argument("--tag", action="append", default=[], help="Filter by metadata tag (repeatable)")
    p_list.add_argument("--include-archived", action="store_true")
    p_list.add_argument("--page-size", type=int, default=20)
    p_list.add_argument("--all-pages", action="store_true")
    p_list.add_argument("--run-state", choices=["running", "idle", "cancelling"])
    p_list.add_argument("--json", action="store_true")

    p_get = sub.add_parser("get", help="Get metadata and run state for a conversation")
    p_get.add_argument("conversation_id", nargs="?")
    p_get.add_argument("--current", action="store_true", help="Target $ANTIGRAVITY_CONVERSATION_ID")
    p_get.add_argument("--json", action="store_true")

    p_create = sub.add_parser("create", help="Create a new conversation (optionally submitting an initial prompt)")
    p_create.add_argument("--title", help="Custom sidebar title")
    p_create.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="Model ID, tier alias ('pro'/'flash'), or 'auto' (inherits FOUNDRY_DEFAULT_MODEL or caller transcript)",
    )
    p_create.add_argument("--project-id", help="Explicit projectId")
    p_create.add_argument("--current-project", action="store_true", help="Create inside $ANTIGRAVITY_PROJECT_ID")
    p_create.add_argument("--environment-id", help="Execution environmentId within projectId")
    p_create.add_argument("--tag", action="append", default=[], help="Record metadata tag (repeatable)")
    p_create.add_argument("--prompt", help="Initial prompt text")
    p_create.add_argument("--prompt-file", help="Read initial prompt text from a file")
    p_create.add_argument("--prompt-stdin", action="store_true", help="Read initial prompt text from stdin")
    p_create.add_argument("--pin", action="store_true", help="Pin the created conversation")
    p_create.add_argument("--star", action="store_true", help="Star the created conversation")
    p_create.add_argument("--json", action="store_true")

    p_rename = sub.add_parser("rename", help="Rename a conversation")
    p_rename.add_argument("conversation_id", nargs="?")
    p_rename.add_argument("--current", action="store_true")
    p_rename.add_argument("--title", help="New title")
    p_rename.add_argument("--mark-done", action="store_true", help="Flip leading worker icon to ✅")
    p_rename.add_argument("--force", action="store_true", help="Allow renaming a permanent pinned control chat")
    p_rename.add_argument("--json", action="store_true")

    p_complete = sub.add_parser("complete", help="Flip a finished worker chat to '✅ ...' (and optionally archive)")
    p_complete.add_argument("conversation_id", nargs="?")
    p_complete.add_argument("--current", action="store_true")
    p_complete.add_argument("--title", help="Optional explicit base title before prefixing ✅")
    p_complete.add_argument("--archive", action="store_true", help="Also archive the completed worker chat")
    p_complete.add_argument("--force", action="store_true", help="Allow completing a permanent pinned control chat")
    p_complete.add_argument("--json", action="store_true")

    p_arch = sub.add_parser("archive", help="Archive a conversation")
    p_arch.add_argument("conversation_id", nargs="?")
    p_arch.add_argument("--current", action="store_true")
    p_arch.add_argument("--json", action="store_true")

    p_unarch = sub.add_parser("unarchive", help="Unarchive a conversation")
    p_unarch.add_argument("conversation_id", nargs="?")
    p_unarch.add_argument("--current", action="store_true")
    p_unarch.add_argument("--json", action="store_true")

    p_upd = sub.add_parser("update", help="Update arbitrary user annotations on a conversation")
    p_upd.add_argument("conversation_id", nargs="?")
    p_upd.add_argument("--current", action="store_true")
    p_upd.add_argument("--title")
    p_upd.add_argument("--archive", dest="archived", action="store_true", default=None)
    p_upd.add_argument("--unarchive", dest="archived", action="store_false")
    p_upd.add_argument("--pin", dest="pinned", action="store_true", default=None)
    p_upd.add_argument("--unpin", dest="pinned", action="store_false")
    p_upd.add_argument("--star", dest="starred", action="store_true", default=None)
    p_upd.add_argument("--unstar", dest="starred", action="store_false")
    p_upd.add_argument("--tag", action="append", default=None)
    p_upd.add_argument("--group-id", default=None)
    p_upd.add_argument("--json", action="store_true")

    p_del = sub.add_parser("delete", help="Permanently delete a conversation (requires --yes)")
    p_del.add_argument("conversation_id")
    p_del.add_argument("--yes", action="store_true", help="Confirm irreversible permanent deletion")
    p_del.add_argument("--json", action="store_true")

    p_insp = sub.add_parser("inspect", help="Read-only local brain transcript & artifact inspection (sandboxed)")
    p_insp.add_argument("conversation_id", nargs="?")
    p_insp.add_argument("--current", action="store_true")
    p_insp.add_argument("--brain-root", help="Override local brain directory root")
    p_insp.add_argument("--tail", type=int, default=5, help="Number of recent transcript steps to include")
    p_insp.add_argument("--artifacts-only", action="store_true")
    p_insp.add_argument("--json", action="store_true")

    p_rot_title = sub.add_parser(
        "propose-archive-title",
        help="Compute date-free '✅ MC #NN: <Topic>' or '✅ Brainstorm: <Project>' rotation title",
    )
    p_rot_title.add_argument(
        "--role",
        required=True,
        choices=["mc", "ideas", "brainstorm"],
        help="HQ room role (mc, brainstorm, or legacy alias ideas)",
    )
    p_rot_title.add_argument("--topic", required=True, help="Confirmed topic or project name")
    p_rot_title.add_argument("--date", help="Deprecated no-op kept for backwards compatibility")
    p_rot_title.add_argument("--project-id", help="Optional projectId to scan for existing rotation titles")
    p_rot_title.add_argument("--current-project", action="store_true", help="Scan $ANTIGRAVITY_PROJECT_ID for existing rotation titles")
    p_rot_title.add_argument("--json", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "models":
            payload = {
                "default": DEFAULT_MODEL,
                "fallback_chain": list(FALLBACK_MODEL_CHAIN),
                "verified_models": VERIFIED_MODELS,
                "aliases": MODEL_ALIASES,
                "tier_aliases": sorted(TIER_ALIASES),
            }
            if args.json:
                _print_json(payload)
            else:
                print("| Model ID / Mode | Purpose |")
                print("| :--- | :--- |")
                print("| `auto` *(default)* | Inherits `FOUNDRY_DEFAULT_MODEL` or caller `transcript.jsonl` model, else omits `model` |")
                for mid, desc in VERIFIED_MODELS.items():
                    print(f"| `{mid}` | {desc} |")
                print(f"\nTier aliases: {', '.join(sorted(TIER_ALIASES))}")
                print(f"Aliases: {', '.join(f'{k}={v}' for k, v in sorted(MODEL_ALIASES.items()))}")
            return 0

        if args.command == "list":
            pid = _resolve_project_id(args.project_id, args.current_project)
            res = list_conversations(
                project_id=pid,
                parent_id=args.parent_id,
                tags=args.tag or None,
                include_archived=args.include_archived,
                page_size=args.page_size,
                all_pages=args.all_pages,
                run_state=args.run_state,
                address=args.address,
                csrf_token=args.csrf_token,
            )
            if args.json:
                _print_json(res)
            else:
                _print_list_table(res)
            return 0

        if args.command == "get":
            cid = _resolve_target_id(args.conversation_id, args.current)
            conv = get_conversation(cid, address=args.address, csrf_token=args.csrf_token)
            if args.json:
                _print_json(conv)
            else:
                _print_single_conv(conv)
            return 0

        if args.command == "create":
            pid = _resolve_project_id(args.project_id, args.current_project)
            prompt_text = args.prompt
            if args.prompt_file:
                prompt_text = Path(args.prompt_file).read_text(encoding="utf-8")
            elif args.prompt_stdin:
                prompt_text = sys.stdin.read()
            conv = create_conversation(
                title=args.title,
                model=args.model,
                project_id=pid,
                environment_id=args.environment_id,
                tags=args.tag or None,
                prompt_text=prompt_text,
                pin=args.pin,
                star=args.star,
                address=args.address,
                csrf_token=args.csrf_token,
            )
            if args.json:
                _print_json(conv)
            else:
                _print_single_conv(conv)
            return 0

        if args.command == "rename":
            cid = _resolve_target_id(args.conversation_id, args.current)
            if args.mark_done:
                conv = complete_conversation(
                    cid,
                    archive=False,
                    force=args.force,
                    title_override=args.title,
                    address=args.address,
                    csrf_token=args.csrf_token,
                )
            else:
                if not args.title or not args.title.strip():
                    raise ValueError("rename requires --title or --mark-done.")
                conv = update_conversation(
                    cid,
                    {"title": args.title.strip()},
                    address=args.address,
                    csrf_token=args.csrf_token,
                )
            if args.json:
                _print_json(conv)
            else:
                _print_single_conv(conv)
            return 0

        if args.command == "complete":
            cid = _resolve_target_id(args.conversation_id, args.current)
            conv = complete_conversation(
                cid,
                archive=args.archive,
                force=args.force,
                title_override=args.title,
                address=args.address,
                csrf_token=args.csrf_token,
            )
            if args.json:
                _print_json(conv)
            else:
                _print_single_conv(conv)
            return 0

        if args.command in ("archive", "unarchive"):
            cid = _resolve_target_id(args.conversation_id, args.current)
            conv = update_conversation(
                cid,
                {"archived": args.command == "archive"},
                address=args.address,
                csrf_token=args.csrf_token,
            )
            if args.json:
                _print_json(conv)
            else:
                _print_single_conv(conv)
            return 0

        if args.command == "update":
            cid = _resolve_target_id(args.conversation_id, args.current)
            ann: dict[str, Any] = {}
            if args.title is not None:
                ann["title"] = args.title
            if args.archived is not None:
                ann["archived"] = args.archived
            if args.pinned is not None:
                ann["pinned"] = args.pinned
            if args.starred is not None:
                ann["starred"] = args.starred
            if args.tag is not None:
                ann["tags"] = list(args.tag)
            if args.group_id is not None:
                ann["conversationGroupId"] = args.group_id
            conv = update_conversation(cid, ann, address=args.address, csrf_token=args.csrf_token)
            if args.json:
                _print_json(conv)
            else:
                _print_single_conv(conv)
            return 0

        if args.command == "delete":
            if not args.yes:
                raise ValueError("Refusing irreversible DeleteConversation without --yes.")
            res = delete_conversation(
                args.conversation_id.strip(),
                address=args.address,
                csrf_token=args.csrf_token,
            )
            if args.json:
                _print_json(res)
            else:
                print(f"Deleted conversation {args.conversation_id.strip()}.")
            return 0

        if args.command == "inspect":
            cid = _resolve_target_id(args.conversation_id, args.current)
            broot = Path(args.brain_root).expanduser() if args.brain_root else None
            rep = inspect_brain(cid, brain_root=broot, tail=args.tail, artifacts_only=args.artifacts_only)
            if args.json:
                _print_json(rep)
            else:
                _print_inspect(rep)
            return 0

        if args.command == "propose-archive-title":
            existing_titles: list[str] = []
            if args.project_id or args.current_project:
                try:
                    pid = _resolve_project_id(args.project_id, args.current_project)
                    listed = list_conversations(
                        project_id=pid,
                        include_archived=True,
                        all_pages=True,
                        address=args.address,
                        csrf_token=args.csrf_token,
                    )
                    for item in listed.get("conversations") or []:
                        if isinstance(item, dict):
                            existing_titles.append(conversation_display_title(item))
                except (ConversationApiError, ValueError):
                    existing_titles = []
            proposed = format_dated_archive_title(
                args.role,
                args.topic,
                existing_titles,
                date_str=args.date,
            )
            if args.json:
                _print_json({"title": proposed, "role": args.role, "existing_checked": len(existing_titles)})
            else:
                print(proposed)
            return 0

    except (ConversationApiError, ValueError, OSError) as exc:
        sys.stderr.write(f"ERROR: {exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
