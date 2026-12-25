"""Cross-OS project audit orchestrator, release pre-flight, host truth, and report formatting."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any

from foundry_lib import detect_toolchains, run_cmd

from . import count_unchecked
from .desk_gov import check_compiler_lints, check_governance_and_storefront, check_hooks_json
from .git_privacy import (
    check_github_private_remote,
    check_tracked_privacy_portability,
    parse_manifest_info,
    scan_project_files,
)


def is_documented_suppression(code_part: str) -> bool:
    if "#[allow(" in code_part:
        m = re.search(r"//(.*)$", code_part)
        return bool(m and len(m.group(1).strip()) >= 3)
    m_ts = re.search(r"@ts-(?:ignore|nocheck)\b(.*)$", code_part)
    if m_ts:
        return len(m_ts.group(1).strip(" :-\t*/")) >= 3
    m_es = re.search(r"eslint-disable(?:-next-line|-line)?\b(.*)$", code_part)
    if m_es:
        tail = m_es.group(1)
        return "--" in tail and len(tail.split("--", 1)[1].strip(" \t*/")) >= 3
    m_go = re.search(r"//\s*nolint(?::[^\s/]+)?(.*)$", code_part)
    if m_go:
        tail = m_go.group(1).strip()
        if "//" in tail:
            return len(tail.split("//", 1)[1].strip()) >= 3
        return len(tail) >= 3
    return False


def audit_project(
    name: str,
    projects_root: Path,
    private_projects: set[str],
    username: str,
    deep_governance: bool = False,
    hostname: str | None = None,
) -> dict[str, Any]:
    d = projects_root / name
    is_private = name in private_projects
    res: dict[str, Any] = {"name": name, "path": str(d), "is_private": is_private, "issues": [], "warnings": []}
    if not d.is_dir():
        res["issues"].append("missing project directory")
        res["status"] = "FAIL"
        return res

    has_git = (d / ".git").exists()
    if has_git:
        rc_sb, sb, err_sb = run_cmd(["git", "-C", str(d), "status", "-sb"])
        sb_lines = sb.splitlines() if rc_sb == 0 else []
        branch_hdr = sb_lines[0] if sb_lines else f"ERR:{err_sb}"
        dirty_lines = sb_lines[1:]
        rc_c, commit, _ = run_cmd(["git", "-C", str(d), "log", "-1", "--format=%h %cs %s"])
        rc_t, tag, _ = run_cmd(["git", "-C", str(d), "describe", "--tags", "--abbrev=0"])
        rc_r, remote, _ = run_cmd(["git", "-C", str(d), "remote", "get-url", "origin"])
        res["git"] = {
            "branch_header": branch_hdr,
            "dirty_count": len(dirty_lines),
            "dirty_sample": dirty_lines[:6],
            "latest_commit": commit if rc_c == 0 else "(no commits)",
            "latest_tag": tag if rc_t == 0 else None,
            "origin": remote if rc_r == 0 else None,
        }
        if len(dirty_lines) > 0:
            res["warnings"].append(f"{len(dirty_lines)} uncommitted file(s)")
        if is_private and rc_r == 0 and remote:
            priv_ok, priv_msg = check_github_private_remote(remote)
            res["git"]["remote_private_verified"] = priv_ok
            if priv_ok is False:
                res["issues"].append(priv_msg)
            elif priv_ok is None:
                res["warnings"].append(priv_msg)

        rc_ls, tracked, _ = run_cmd(["git", "-C", str(d), "ls-files"])
        tracked_list = tracked.splitlines() if rc_ls == 0 else []
    else:
        res["git"] = {
            "branch_header": "(no git repo)",
            "dirty_count": 0,
            "dirty_sample": [],
            "latest_commit": "(no git repo)",
            "latest_tag": None,
            "origin": None,
        }
        res["warnings"].append("not a git repository")
        tracked_list = []

    secret_hits = [
        f
        for f in tracked_list
        if re.search(r"(^|/)\.env($|\.(?!example|sample|template))|\.pem$|\.key$|\.sqlite$|\.db$", f, re.I)
    ]
    res["tracked_secrets"] = secret_hits
    if secret_hits:
        res["issues"].append(f"tracked secret-like files: {secret_hits}")

    dev = d / ".Development"
    ledgers: dict[str, Any] = {}
    for fn in ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md"):
        cnt, items, dups = count_unchecked(dev / fn)
        ledgers[fn] = {"open": cnt, "top": [x[:110] for x in items[:2]], "dups": dups}
        if dups:
            res["warnings"].append(f"duplicate TODO titles: {dups}")
    res["ledgers"] = ledgers

    agent_md = d / ".agents" / "rules" / "agent.md"
    if agent_md.is_file():
        txt = agent_md.read_text(encoding="utf-8", errors="replace")
        has_port = bool(re.search(r"portability", txt, re.I))
        has_always_on = bool(re.match(r"\A---\r?\n.*?\btrigger:\s*always_on\b.*?\r?\n---(?:\r?\n|$)", txt, re.S))
        res["agent_md"] = {"bytes": len(txt), "portability": has_port, "always_on": has_always_on}
        if not has_port:
            res["warnings"].append("missing Portability declaration in .agents/rules/agent.md")
        if not has_always_on:
            res["warnings"].append("missing 'trigger: always_on' frontmatter in .agents/rules/agent.md")
    else:
        res["agent_md"] = {"missing": True}
        res["issues"].append("missing .agents/rules/agent.md")

    hooks = check_hooks_json(d)
    res["hooks"] = hooks
    if not hooks["ok"]:
        res["issues"].extend([f"hooks: {i}" for i in hooks["issues"]])

    priv_hits = check_tracked_privacy_portability(d, username, projects_root, hostname) if has_git else []
    res["privacy_portability_hits"] = priv_hits
    if priv_hits:
        res["warnings"].extend(priv_hits[:5])

    scanned = scan_project_files(d)
    lic_files = [f for f in os.listdir(d) if f.upper().startswith(("LICENSE", "COPYING"))]
    manifest = parse_manifest_info(d, metadata_paths=scanned["metadata"])
    res["license_files"] = lic_files
    res["manifest"] = manifest
    res["issues"].extend(manifest.get("manifest_errors", []))
    if is_private:
        if lic_files:
            res["issues"].append(f"private project MUST NOT have OSS license files: {lic_files}")
        if manifest.get("license") not in (None, "UNLICENSED", "Proprietary"):
            res["issues"].append(f"private project has OSS license metadata: {manifest.get('license')}")
    elif not lic_files:
        res["warnings"].append("missing root LICENSE file")

    changelog = d / "CHANGELOG.md"
    cl_sections: list[str] = []
    if changelog.is_file():
        cl_sections = [
            ln.strip()
            for ln in changelog.read_text(encoding="utf-8", errors="replace").splitlines()
            if ln.strip().startswith("## ")
        ][:4]
    metainfo = scanned["metainfo"]
    desktop = scanned["desktop"]
    diag_files = scanned["diag"]
    res["changelog"] = {"present": changelog.is_file(), "sections": cl_sections}
    res["desktop"] = desktop
    res["diag_files"] = diag_files

    appstream_results: dict[str, Any] = {}
    has_appstream = shutil.which("appstreamcli") is not None
    for mi in metainfo:
        if has_appstream:
            rc_a, out_a, err_a = run_cmd(["appstreamcli", "validate", "--no-net", str(d / mi)])
            last = out_a.splitlines()[-1] if out_a else err_a
            appstream_results[mi] = {"ok": rc_a == 0, "output": last}
            if rc_a != 0:
                res["issues"].append(f"appstreamcli failed on {mi}: {last}")
        else:
            appstream_results[mi] = {"ok": None, "output": "appstreamcli not installed"}
    res["metainfo"] = appstream_results

    if not changelog.is_file():
        res["warnings"].append("missing CHANGELOG.md")

    todo_text = (dev / "TODO.md").read_text(encoding="utf-8", errors="replace") if (dev / "TODO.md").is_file() else ""
    diag_queued = bool(re.search(r"^\s*-\s*\[\s\].*diag", todo_text, re.I | re.M))
    if not diag_files and not diag_queued:
        res["warnings"].append("no diagnostics module found or queued in TODO.md")

    if deep_governance:
        gov = check_governance_and_storefront(d, is_private)
        res["governance"] = gov
        res["issues"].extend(gov["issues"])
        res["warnings"].extend(gov["warnings"])

    lints = check_compiler_lints(d)
    res["lints"] = lints
    res["warnings"].extend(lints["warnings"])

    res["status"] = "FAIL" if res["issues"] else ("WARN" if res["warnings"] else "PASS")
    return res


def print_portfolio_report(
    plugin_name: str,
    plugin: dict[str, Any],
    results: list[dict[str, Any]],
    unregistered: list[str],
    projects_root: Path,
) -> None:
    if plugin.get("skipped"):
        headroom_note = " [LOW HEADROOM]" if plugin.get("low_headroom") else ""
        print(
            f"{plugin_name}: SKIPPED (projects-only) | source={plugin.get('source_bytes')}B "
            f"| cap={plugin.get('max_bytes')}B | headroom={plugin.get('headroom_bytes')}B{headroom_note}"
        )
    else:
        sync_flag = "OK" if plugin.get("ok") else "DRIFT"
        headroom_note = " [LOW HEADROOM]" if plugin.get("low_headroom") else ""
        print(
            f"{plugin_name}: {sync_flag} | source={plugin.get('source_bytes')}B ({plugin.get('source_sha256')}) "
            f"| installed={plugin.get('installed_bytes')}B ({plugin.get('installed_sha256')}) "
            f"| cap={plugin.get('max_bytes')}B | headroom={plugin.get('headroom_bytes')}B{headroom_note}"
        )
        if plugin.get("mismatches"):
            print(f"WARN {plugin_name} mismatches: {plugin['mismatches']}")
    if unregistered:
        print(f"WARN unregistered folders under {projects_root}: {unregistered}")
    print()
    print("| Project | Status | Sync | Git | Open (T/B/F/D) | Hooks | Lints | Diag | Release |")
    print("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for r in results:
        if "git" not in r:
            print(f"| {r['name']} | {r['status']} | - | missing | - | - | - | - | - |")
            continue
        sync_info = r.get("sync") or {}
        cur_ver = str(sync_info.get("standards_version") or "unversioned")
        sync_lbl = cur_ver if cur_ver == "unversioned" else f"v{cur_ver}"
        pending_cnt = len(sync_info.get("pending_handoffs") or [])
        if pending_cnt:
            sync_lbl = f"{sync_lbl} (+{pending_cnt})"
        g = r["git"]
        dirty = "clean" if g["dirty_count"] == 0 else f"{g['dirty_count']} dirty"
        tag = g["latest_tag"] or "no-tag"
        ld = r["ledgers"]
        counts = "/".join(
            str(ld[k]["open"] if ld[k]["open"] is not None else "-")
            for k in ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md")
        )
        hooks_ok = "ok" if r["hooks"]["ok"] else "ERR"
        lint_info = r.get("lints", {})
        lints_ok = "-" if not lint_info.get("checked") else ("ok" if lint_info.get("ok") else "warn")
        diag = "yes" if r["diag_files"] else "todo"
        rel_bits = ["private" if r["is_private"] else ("LIC" if r["license_files"] else "no-LIC")]
        rel_bits.append("CL" if r["changelog"]["present"] else "no-CL")
        print(
            f"| {r['name']} | {r['status']} | {sync_lbl} | {dirty} ({tag}) | {counts} | "
            f"{hooks_ok} | {lints_ok} | {diag} | {' '.join(rel_bits)} |"
        )

    any_notes = False
    for r in results:
        polish_hints = (r.get("governance") or {}).get("readme_polish_hints") or []
        if r.get("issues") or r.get("warnings") or polish_hints:
            if not any_notes:
                print("\nDetails:")
                any_notes = True
            for i in r.get("issues", []):
                print(f"  [FAIL] {r['name']}: {i}")
            for w in r.get("warnings", []):
                print(f"  [WARN] {r['name']}: {w}")
            if polish_hints:
                print(f"  [INFO] {r['name']}: README.md storefront polish suggestion: {', '.join(polish_hints)}")


def run_release_preflight(
    project_name: str,
    projects_root: Path,
    private_projects: set[str],
    username: str,
    hostname: str | None = None,
) -> int:
    r = audit_project(project_name, projects_root, private_projects, username, hostname=hostname)
    if "git" not in r:
        print(f"FAIL: Project directory not found: {r['path']}")
        return 1

    checks: list[tuple[str, str, str]] = []

    def add_check(label: str, ok: bool, detail: str) -> None:
        checks.append((label, "PASS" if ok else "FAIL", detail))

    if r["is_private"]:
        add_check("Public release airlock", False, f"{project_name} is marked private/closed-source")
    else:
        add_check("Public release airlock", True, "open-source project eligible")

    g = r["git"]
    bh = g["branch_header"]
    in_sync = ("ahead" not in bh) and ("behind" not in bh)
    add_check("Clean working tree", g["dirty_count"] == 0, f"dirty={g['dirty_count']}")
    add_check("Origin remote synced", bool(g["origin"]) and in_sync, bh)

    manifest_ver = r["manifest"].get("version")
    d = Path(r["path"])
    cl_ok = False
    if r["changelog"]["present"] and manifest_ver:
        cl_txt = (d / "CHANGELOG.md").read_text(encoding="utf-8", errors="replace")
        cl_ok = bool(re.search(rf"(?m)^##\s*\[?v?{re.escape(manifest_ver)}\]?", cl_txt))
    add_check("Manifest + CHANGELOG version", bool(manifest_ver) and cl_ok, f"version={manifest_ver} changelog_match={cl_ok}")

    for mi in r["metainfo"]:
        mi_txt = (d / mi).read_text(encoding="utf-8", errors="replace")
        mi_match = bool(manifest_ver) and f'version="{manifest_ver}"' in mi_txt
        add_check(f"Metainfo version ({mi})", mi_match, f"expected={manifest_ver}")
        if r["metainfo"][mi]["ok"] is not None:
            add_check(f"appstreamcli ({mi})", r["metainfo"][mi]["ok"] is True, r["metainfo"][mi]["output"])

    has_dfv = shutil.which("desktop-file-validate") is not None
    for df in r["desktop"]:
        if has_dfv:
            rc_d, out_d, err_d = run_cmd(["desktop-file-validate", str(d / df)])
            add_check(f"desktop-file-validate ({df})", rc_d == 0, out_d or err_d or "OK")

    add_check("Root LICENSE present", bool(r["license_files"]), str(r["license_files"]))
    add_check("Diagnostics module present", bool(r["diag_files"]), str(r["diag_files"][:3]))
    add_check("Zero tracked secrets", not r["tracked_secrets"], str(r["tracked_secrets"]))
    add_check("Zero privacy/portability hits", not r["privacy_portability_hits"], f"hits={len(r['privacy_portability_hits'])}")

    bugs_path = d / ".Development" / "Bug-Ledger.md"
    high_bugs: list[str] = []
    if bugs_path.is_file():
        for ln in bugs_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.match(r"^\s*-\s*\[\s\]", ln) and re.search(r"\[(High|Critical)\]", ln, re.I):
                high_bugs.append(ln.strip()[:80])
    add_check("Zero open High/Critical bugs", not high_bugs, str(high_bugs))

    rc_sup, out_sup, _ = run_cmd(
        [
            "git",
            "-C",
            str(d),
            "grep",
            "-n",
            "-E",
            r"(#\[allow\(|@ts-ignore|@ts-nocheck|eslint-disable|//\s*nolint)",
            "--",
            "*.rs",
            "*.ts",
            "*.tsx",
            "*.js",
            "*.svelte",
            "*.go",
            ":(exclude).agents",
            ":(exclude).Development",
            ":(exclude)*test*",
        ]
    )
    undoc_sup: list[str] = []
    if rc_sup == 0 and out_sup:
        for ln in out_sup.splitlines():
            parts = ln.split(":", 2)
            code_part = parts[2] if len(parts) == 3 else ln
            if not is_documented_suppression(code_part):
                undoc_sup.append(ln[:100])
    if undoc_sup:
        checks.append(("Pillar F warning suppressions", "WARN", f"{len(undoc_sup)} undocumented: {undoc_sup[:3]}"))
    else:
        checks.append(("Pillar F warning suppressions", "PASS", "0 undocumented"))

    print(f"Release Pre-Flight: {project_name} (v{manifest_ver or '?'})")
    failed = 0
    for label, status, detail in checks:
        if status == "FAIL":
            failed += 1
        print(f"  [{status}] {label}: {detail}")

    if failed == 0 and manifest_ver and not r["is_private"]:
        print(
            f'\nReady to tag:\n  cd "{d}" && git tag -a v{manifest_ver} -m "Release v{manifest_ver}" && git push origin v{manifest_ver}'
        )
    return 0 if failed == 0 else 1


def check_host_truth(src_agents_md: Path) -> int:
    if not src_agents_md.is_file():
        print(f"FAIL: Missing {src_agents_md}")
        return 1
    txt = src_agents_md.read_text(encoding="utf-8", errors="replace")
    sec1 = txt.split("## 🔍 2.", 1)[0]
    live = detect_toolchains()
    drifts = 0
    for label, ver in sorted(live.items()):
        if not re.search(rf"(?<![A-Za-z0-9_-]){re.escape(label)}(?![A-Za-z0-9_-])", sec1):
            continue
        if re.search(rf"(?<![0-9.]){re.escape(ver)}(?![0-9.])", sec1):
            print(f"  [PASS] {label}: {ver}")
        else:
            drifts += 1
            print(f"  [DRIFT] {label}: live={ver} not found in Section 1 of AGENTS.md")
    return 0 if drifts == 0 else 1
