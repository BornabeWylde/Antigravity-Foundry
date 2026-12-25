"""Foundry HQ `📥 Studio Inbox` 2-way portfolio signals with strict closed-source redaction."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from . import IGNORED_PROJECT_DIRS, LICENSE_LINE_RE, is_private_agent_charter, read_json_dict
from .ledgers import read_handoff_summary
from .scrub import scrub_sensitive_text, truncate

CRIT_HIGH_BUG_RE = re.compile(r"(\[(?:Critical|High)\]|🔴|🟠)", re.I)
DETAILS_BLOCK_RE = re.compile(r"<details\b.*?</details>", re.I | re.S)
DONE_HEADING_RE = re.compile(r"(?im)^##\s+.*?Done\b.*$")
SEMVER_RE = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")


def collect_studio_inbox(
    *,
    plugin_root: Path,
    foundry_root: Path | None,
    projects_root: Path | None,
    projects: list[dict[str, Any]],
    private_names: set[str],
) -> list[dict[str, Any]]:
    """Collect read-only 2-way portfolio signals waiting on Foundry HQ (`0` LLM tokens)."""
    if foundry_root is None:
        return []

    signals: list[dict[str, Any]] = []
    private_low = {n.lower() for n in private_names}
    foundry_low = foundry_root.name.lower()

    # 1. Unharvested Standard-Candidates.md items (non-private projects only)
    harvested_norm = _load_harvested_corpus(foundry_root)
    if projects_root is not None and projects_root.is_dir():
        for proj in sorted(projects, key=lambda p: str(p.get("name") or "").lower()):
            pname = str(proj.get("name") or "")
            if not pname or pname.lower() == foundry_low or proj.get("is_private") or pname.lower() in private_low:
                continue
            cand_file = projects_root / pname / ".Development" / "01-References" / "Standard-Candidates.md"
            unharvested = _scan_unharvested_candidates(cand_file, harvested_norm)
            if unharvested:
                sample = unharvested[0]
                extra = f" (+{len(unharvested) - 1} more)" if len(unharvested) > 1 else ""
                signals.append(
                    {
                        "kind": "standard_candidate",
                        "severity": "info",
                        "project": pname,
                        "is_private": False,
                        "title": f"{len(unharvested)} unharvested Standard Candidate{'s' if len(unharvested) != 1 else ''}",
                        "detail": f"{sample}{extra}",
                        "cue": "/mission-control",
                    }
                )

    # 2. Newer shared-kit git tag / manifest version vs bundle/manifest.json
    signals.extend(
        _scan_shared_kit_drift(
            plugin_root=plugin_root,
            projects_root=projects_root,
            private_low=private_low,
        )
    )

    # 3. agent.md / disk repos vs registry/ecosystem.md drift
    signals.extend(
        _scan_ecosystem_drift(
            foundry_root=foundry_root,
            projects_root=projects_root,
            private_low=private_low,
        )
    )

    # 4. Fleet active HANDOFF.md & Critical/High bugs (strict 🔒 redaction for private repos)
    if projects_root is not None and projects_root.is_dir():
        for proj in sorted(projects, key=lambda p: str(p.get("name") or "").lower()):
            pname = str(proj.get("name") or "")
            if not pname or pname.lower() == foundry_low:
                continue
            is_priv = bool(proj.get("is_private")) or (pname.lower() in private_low)
            pdir = projects_root / pname

            crit_high_cnt, crit_high_sample = _scan_crit_high_bugs(pdir / ".Development" / "Bug-Ledger.md")
            if crit_high_cnt > 0:
                detail = (
                    "Closed-source privacy airlock — count only"
                    if is_priv
                    else crit_high_sample
                )
                signals.append(
                    {
                        "kind": "crit_high_bug",
                        "severity": "danger",
                        "project": pname,
                        "is_private": is_priv,
                        "title": f"{crit_high_cnt} open Crit/High bug{'s' if crit_high_cnt != 1 else ''}",
                        "detail": detail,
                        "cue": "/triage",
                    }
                )

            handoff_path = pdir / ".Development" / "03-Planning" / "HANDOFF.md"
            if handoff_path.is_file():
                h_detail = (
                    "Closed-source privacy airlock — checkpoint active"
                    if is_priv
                    else read_handoff_summary(handoff_path)
                )
                signals.append(
                    {
                        "kind": "active_handoff",
                        "severity": "warn",
                        "project": pname,
                        "is_private": is_priv,
                        "title": "Active HANDOFF.md checkpoint",
                        "detail": h_detail,
                        "cue": "/hub",
                    }
                )

    return signals


# --- Helpers ---


def _normalize_candidate_key(text: str) -> str:
    """Normalize a candidate title for sibling-write-free harvested matching."""
    cleaned = re.sub(r"^\d{4}-\d{2}-\d{2}\s*[—–\-:]+\s*", "", text.strip())
    cleaned = re.sub(r"`+", "", cleaned)
    cleaned = re.sub(r"[^\w\s]", " ", cleaned.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _load_harvested_corpus(foundry_root: Path) -> str:
    """Build normalized corpus from Foundry's `## ✅ Done` section and optional Harvested-Candidates.md."""
    chunks: list[str] = []
    todo_path = foundry_root / ".Development" / "TODO.md"
    if todo_path.is_file():
        try:
            todo_raw = todo_path.read_text(encoding="utf-8", errors="replace")
            done_m = DONE_HEADING_RE.search(todo_raw)
            if done_m:
                chunks.append(todo_raw[done_m.start() :])
        except OSError:
            pass
    harvested_path = foundry_root / ".Development" / "01-References" / "Harvested-Candidates.md"
    if harvested_path.is_file():
        try:
            chunks.append(harvested_path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            pass
    if not chunks:
        return ""
    combined = "\n".join(chunks)
    combined = re.sub(r"`+", "", combined)
    combined = re.sub(r"[^\w\s]", " ", combined.lower())
    return re.sub(r"\s+", " ", combined).strip()


def _scan_unharvested_candidates(cand_path: Path, harvested_norm: str = "") -> list[str]:
    if not cand_path.is_file():
        return []
    try:
        raw = cand_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []

    headings: list[str] = []
    bullets: list[str] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(">") or stripped.startswith("<!--"):
            continue
        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            low = heading.lower()
            if re.search(r"\b(?:harvested|archived)\b", low) or heading.startswith("✅") or "[x]" in low:
                continue
            key = _normalize_candidate_key(heading)
            if harvested_norm and key and len(key) >= 6 and key in harvested_norm:
                continue
            headings.append(truncate(scrub_sensitive_text(heading), 96))
        elif re.match(r"^-\s*\[\s\]\s+", stripped):
            item = re.sub(r"^-\s*\[\s\]\s+", "", stripped).strip()
            if item:
                key = _normalize_candidate_key(item)
                if harvested_norm and key and len(key) >= 6 and key in harvested_norm:
                    continue
                bullets.append(truncate(scrub_sensitive_text(item), 96))

    return headings if headings else bullets


def _parse_semver(raw: str | None) -> tuple[int, int, int] | None:
    if not raw:
        return None
    m = SEMVER_RE.search(raw.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def _read_kit_live_version_and_tag(kit_dir: Path) -> tuple[str, str]:
    version = ""
    cargo = kit_dir / "Cargo.toml"
    if cargo.is_file():
        try:
            txt = cargo.read_text(encoding="utf-8", errors="replace")
        except OSError:
            txt = ""
        ws_pkg = re.search(r"(?ms)^\[workspace\.package\]\s*(.*?)(?=^\[|\Z)", txt)
        target_block = ws_pkg.group(1) if ws_pkg else txt
        ver_m = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', target_block)
        if ver_m:
            version = ver_m.group(1).strip()
    elif (kit_dir / "package.json").is_file():
        pkg = read_json_dict(kit_dir / "package.json")
        version = str(pkg.get("version") or "").strip()
    elif (kit_dir / "pyproject.toml").is_file():
        try:
            ptxt = (kit_dir / "pyproject.toml").read_text(encoding="utf-8", errors="replace")
        except OSError:
            ptxt = ""
        ver_m = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', ptxt)
        if ver_m:
            version = ver_m.group(1).strip()

    latest_tag = ""
    if (kit_dir / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "-C", str(kit_dir), "describe", "--tags", "--abbrev=0"],
                capture_output=True,
                text=True,
                timeout=2,
                encoding="utf-8",
                errors="replace",
            )
            if proc.returncode == 0 and proc.stdout.strip():
                latest_tag = proc.stdout.strip().splitlines()[0].strip()
        except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
            latest_tag = ""
    return version, latest_tag


def _scan_shared_kit_drift(
    *,
    plugin_root: Path,
    projects_root: Path | None,
    private_low: set[str],
) -> list[dict[str, Any]]:
    if projects_root is None or not projects_root.is_dir():
        return []

    manifest = read_json_dict(plugin_root / "skills" / "upgrade-project" / "bundle" / "manifest.json")
    raw_deps = manifest.get("shared_dependencies")
    dep_by_name: dict[str, dict[str, Any]] = {}
    if isinstance(raw_deps, list):
        for dep in raw_deps:
            if isinstance(dep, dict) and isinstance(dep.get("name"), str) and dep["name"].strip():
                dep_by_name[dep["name"].strip()] = dep

    candidate_names = set(dep_by_name.keys())
    try:
        for entry in projects_root.iterdir():
            if entry.is_dir() and "-kit" in entry.name.lower() and entry.name not in IGNORED_PROJECT_DIRS:
                candidate_names.add(entry.name)
    except OSError:
        pass

    out: list[dict[str, Any]] = []
    for kname in sorted(candidate_names, key=lambda s: s.lower()):
        if kname.lower() in private_low:
            continue
        kdir = projects_root / kname
        if not kdir.is_dir():
            continue
        live_ver, live_tag = _read_kit_live_version_and_tag(kdir)
        live_best = live_tag or (f"v{live_ver}" if live_ver else "")
        if not live_best:
            continue

        dep = dep_by_name.get(kname)
        if dep is None:
            out.append(
                {
                    "kind": "shared_kit_tag",
                    "severity": "warn",
                    "project": kname,
                    "is_private": False,
                    "title": f"Shared kit {live_best} not pinned in upgrade bundle",
                    "detail": "Rebuild & sync global standards bundle so consuming repos see the latest tag.",
                    "cue": "/meta",
                }
            )
            continue

        bundled_raw = str(
            dep.get("latest_tag") or dep.get("pinned_tag") or dep.get("latest_version") or ""
        ).strip()
        live_sv = _parse_semver(live_best)
        bundled_sv = _parse_semver(bundled_raw)
        is_newer = (
            (live_sv is not None and (bundled_sv is None or live_sv > bundled_sv))
            or (live_sv is None and live_best != bundled_raw)
        )
        if is_newer:
            bundled_lbl = bundled_raw or "unpinned"
            out.append(
                {
                    "kind": "shared_kit_tag",
                    "severity": "warn",
                    "project": kname,
                    "is_private": False,
                    "title": f"Newer shared-kit release {live_best} (bundle pins {bundled_lbl})",
                    "detail": f"Sync standards bundle to pin {kname} {live_best} for /upgrade-project.",
                    "cue": "/meta",
                }
            )
    return out


def _scan_ecosystem_drift(
    *,
    foundry_root: Path,
    projects_root: Path | None,
    private_low: set[str],
) -> list[dict[str, Any]]:
    reg_path = foundry_root / "registry" / "ecosystem.md"
    if not reg_path.is_file() or projects_root is None or not projects_root.is_dir():
        return []

    reg_rows: dict[str, dict[str, str]] = {}
    in_active = False
    try:
        lines = reg_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            in_active = "Active Projects" in stripped
            continue
        if in_active and stripped.startswith("| **`"):
            cols = [c.strip() for c in stripped.strip("|").split("|")]
            m_name = re.match(r"^\*\*`([^`]+)`\*\*", cols[0]) if cols else None
            if m_name:
                pname = m_name.group(1).strip()
                if pname.lower() != foundry_root.name.lower():
                    reg_rows[pname] = {
                        "stack": cols[1] if len(cols) > 1 else "",
                        "license": cols[2] if len(cols) > 2 else "",
                    }

    reg_low = {k.lower(): k for k in reg_rows}
    out: list[dict[str, Any]] = []

    for pname in sorted(reg_rows.keys(), key=lambda s: s.lower()):
        pdir = projects_root / pname
        is_priv = pname.lower() in private_low
        if not pdir.is_dir():
            out.append(
                {
                    "kind": "ecosystem_drift",
                    "severity": "warn",
                    "project": pname,
                    "is_private": is_priv,
                    "title": "Registered in ecosystem.md but missing on disk",
                    "detail": "Prune or update registry/ecosystem.md if archived to _Legacy/.",
                    "cue": "/mission-control",
                }
            )
            continue

        agent_md = pdir / ".agents" / "rules" / "agent.md"
        if agent_md.is_file():
            try:
                atxt = agent_md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                atxt = ""
            charter_priv = is_private_agent_charter(atxt)
            reg_lic = reg_rows[pname]["license"]
            reg_priv = bool(
                not re.search(r"\binternal\b", reg_lic, re.I)
                and re.search(r"\b(?:private|proprietary)\b|closed-source", reg_lic, re.I)
            )
            if charter_priv != reg_priv:
                out.append(
                    {
                        "kind": "ecosystem_drift",
                        "severity": "warn",
                        "project": pname,
                        "is_private": is_priv or charter_priv,
                        "title": "License privacy drift vs registry/ecosystem.md",
                        "detail": "agent.md License policy differs from ecosystem.md table.",
                        "cue": "/mission-control",
                    }
                )
            elif not is_priv and not charter_priv:
                lic_m = LICENSE_LINE_RE.search(atxt)
                if lic_m:
                    short_lic = (
                        lic_m.group(1).split("—", 1)[0].split("(", 1)[0].replace("*", "").replace("`", "").strip()
                    )
                    clean_reg_lic = reg_lic.replace("*", "").replace("`", "").strip()
                    if short_lic and clean_reg_lic and short_lic.lower() not in clean_reg_lic.lower():
                        out.append(
                            {
                                "kind": "ecosystem_drift",
                                "severity": "info",
                                "project": pname,
                                "is_private": False,
                                "title": "agent.md License differs from ecosystem.md",
                                "detail": f"agent.md={truncate(short_lic, 24)} vs ecosystem.md={truncate(clean_reg_lic, 24)}",
                                "cue": "/mission-control",
                            }
                        )

    try:
        disk_dirs = sorted(
            (p for p in projects_root.iterdir() if p.is_dir() and not p.name.startswith(".")),
            key=lambda p: p.name.lower(),
        )
    except OSError:
        disk_dirs = []

    for pdir in disk_dirs:
        if (
            pdir.name in IGNORED_PROJECT_DIRS
            or pdir.name.lower() == foundry_root.name.lower()
            or pdir.name.lower() in reg_low
        ):
            continue
        if (pdir / ".agents").is_dir() or (pdir / ".Development").is_dir():
            is_priv = pdir.name.lower() in private_low
            out.append(
                {
                    "kind": "ecosystem_drift",
                    "severity": "info",
                    "project": pdir.name,
                    "is_private": is_priv,
                    "title": "Unregistered workspace folder",
                    "detail": "Present under Projects root with .agents/.Development but absent from ecosystem.md.",
                    "cue": "/mission-control",
                }
            )
    return out


def _scan_crit_high_bugs(bug_ledger: Path) -> tuple[int, str]:
    if not bug_ledger.is_file():
        return 0, ""
    try:
        raw = bug_ledger.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0, ""
    stripped = DETAILS_BLOCK_RE.sub("", raw)
    done_m = DONE_HEADING_RE.search(stripped)
    active = stripped[: done_m.start()] if done_m else stripped

    count = 0
    sample = ""
    for line in active.splitlines():
        if re.match(r"^\s*-\s*\[\s\]", line) and CRIT_HIGH_BUG_RE.search(line):
            count += 1
            if not sample:
                m_bold = re.search(r"\*\*([^*]+)\*\*", line)
                raw_t = m_bold.group(1).strip() if m_bold else re.sub(r"^\s*-\s*\[\s\]\s*", "", line).strip()
                sample = truncate(scrub_sensitive_text(raw_t), 96)
    return count, sample
