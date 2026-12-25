#!/usr/bin/env python3
"""Cross-OS read-only portfolio auditor, release pre-flight, and host drift checker.

Thin CLI & re-export facade backed by `scripts/audit_checks/`.
"""

from __future__ import annotations

import argparse
import getpass
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from audit_checks import (  # noqa: E402
    CANONICAL_SKILLS,
    DEV_LEDGERS,
    DEV_SUBDIRS,
    GENERIC_HOSTNAMES,
    HEADROOM_WARN_BYTES,
    SCAN_SKIP_DIRS,
    count_unchecked,
    detect_personal_hostname,
    extract_cmd_strings,
)
from audit_checks.desk_gov import (  # noqa: E402
    check_compiler_lints,
    check_governance_and_storefront,
    check_hooks_json,
)
from audit_checks.git_privacy import (  # noqa: E402
    check_github_private_remote,
    check_tracked_privacy_portability,
    parse_manifest_info,
    scan_project_files,
)
from audit_checks.release_host import (  # noqa: E402
    audit_project,
    check_host_truth,
    is_documented_suppression as _is_documented_suppression,
    print_portfolio_report,
    run_release_preflight,
)
from audit_checks.standards_sync import (  # noqa: E402
    check_plugin_sync,
    check_project_sync_state,
    queue_audit_handoffs,
    target_standards_version as _target_standards_version,
)
from foundry_lib import (  # noqa: E402
    MAX_RULE_BYTES,
    expand_path,
    get_foundry_root,
    load_config,
    parse_registry_projects,
    run_cmd,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-OS read-only portfolio auditor for Antigravity-Foundry.")
    parser.add_argument("--foundry-root", help="Override Foundry root directory")
    parser.add_argument("--config", help="Override foundry.config.json path")
    parser.add_argument("--project", help="Audit a single project under projects_root")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--release", help="Run single-source release pre-flight for a project")
    parser.add_argument("--check-host", action="store_true", help="Check live host tool versions against AGENTS.md")
    parser.add_argument(
        "--governance",
        action="store_true",
        help="Include deep .agents/, base skills, .Development/ desk, and public README storefront checks",
    )
    parser.add_argument(
        "--queue-handoffs",
        action="store_true",
        help="Write auto-audit-<Project>.md PM handoffs in Foundry .Development/handoffs/ and clear resolved ones",
    )
    args = parser.parse_args()

    foundry_root = get_foundry_root(args.foundry_root)
    config_path = Path(args.config) if args.config else None
    try:
        config = load_config(foundry_root, config_path)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    plugin_name = str(config["standards_plugin_name"])
    projects_root = expand_path(str(config["projects_root"]))
    plugins_dir = expand_path(str(config["plugins_dir"]))
    private_projects = set(config.get("private_projects") or [])
    ignored_dirs = set(config.get("ignored_project_dirs") or []) | {foundry_root.name}
    src_agents_md = foundry_root / "standards" / plugin_name / "rules" / "AGENTS.md"
    installed_agents_md = plugins_dir / plugin_name / "rules" / "AGENTS.md"

    if args.check_host:
        return check_host_truth(src_agents_md)

    username = getpass.getuser()
    hostname = detect_personal_hostname()
    if args.release:
        return run_release_preflight(args.release, projects_root, private_projects, username, hostname=hostname)

    registry_projects = [row["name"] for row in parse_registry_projects(foundry_root / "registry" / "ecosystem.md")]
    all_dirs = (
        sorted(
            p.name
            for p in projects_root.iterdir()
            if p.is_dir() and p.name not in ignored_dirs and not p.name.startswith(".")
        )
        if projects_root.is_dir()
        else []
    )
    unregistered = [p for p in all_dirs if p not in registry_projects]
    targets = [args.project] if args.project else (registry_projects or all_dirs)
    standards_scope = str(config.get("standards_scope") or "global")
    plugin = check_plugin_sync(src_agents_md, installed_agents_md, standards_scope=standards_scope)
    target_version = _target_standards_version(foundry_root, plugin_name)
    results = [
        audit_project(
            name,
            projects_root,
            private_projects,
            username,
            deep_governance=args.governance,
            hostname=hostname,
        )
        for name in targets
    ]
    for r in results:
        if "git" in r:
            r["sync"] = check_project_sync_state(r["name"], Path(r["path"]), foundry_root, target_version)

    queued_handoffs: dict[str, list[str]] | None = None
    if args.queue_handoffs:
        queued_handoffs = queue_audit_handoffs(foundry_root, results)
        for r in results:
            if "git" in r:
                r["sync"] = check_project_sync_state(r["name"], Path(r["path"]), foundry_root, target_version)

    if args.json:
        payload: dict[str, Any] = {"plugin_sync": plugin, "unregistered_dirs": unregistered, "projects": results}
        if queued_handoffs is not None:
            payload["queued_handoffs"] = queued_handoffs
        print(json.dumps(payload, indent=2))
    else:
        print_portfolio_report(plugin_name, plugin, results, unregistered, projects_root)
        if queued_handoffs is not None:
            print(
                f"\nHandoffs queued: written={queued_handoffs['written']} "
                f"cleared={queued_handoffs['cleared']} skipped_applied={queued_handoffs['skipped_applied']}"
            )
            print("Run sync-global-standards.py to refresh the /upgrade-project bundle.")

    has_failures = (not plugin.get("ok")) or any(r["status"] == "FAIL" for r in results)
    return 1 if has_failures else 0


if __name__ == "__main__":
    sys.exit(main())
