import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDIT_SCRIPT = REPO_ROOT / "scripts" / "audit-portfolio.py"


def _load_audit_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("public_audit_portfolio", AUDIT_SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git_init_and_commit(repo: Path) -> None:
    subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], capture_output=True, check=True)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True, check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-m",
            "init",
        ],
        capture_output=True,
        check=True,
    )


class TestAuditPortfolio(unittest.TestCase):
    def test_missing_config_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", tmp],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertIn("/init", proc.stderr)

    def test_audit_and_release_airlocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foundry = root / "Foundry"
            projects = root / "Projects"
            plugins = root / "plugins"
            plugin_name = "test-standards"

            (foundry / "standards" / plugin_name / "rules").mkdir(parents=True)
            (plugins / plugin_name / "rules").mkdir(parents=True)
            agents_txt = "# Test Standards\n"
            (foundry / "standards" / plugin_name / "rules" / "AGENTS.md").write_text(agents_txt, encoding="utf-8")
            (plugins / plugin_name / "rules" / "AGENTS.md").write_text(agents_txt, encoding="utf-8")
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text(
                "## 🏛️ Active Projects\n\n"
                "| **`OpenApp`** | `python-app` | **MIT** | Cross-OS | GH | test |\n"
                "| **`ClosedApp`** | `web-ts` | **Private** | Web | Cloud | test |\n",
                encoding="utf-8",
            )
            (foundry / "foundry.config.json").write_text(
                json.dumps(
                    {
                        "projects_root": str(projects),
                        "plugins_dir": str(plugins),
                        "standards_plugin_name": plugin_name,
                        "private_projects": ["ClosedApp"],
                        "ignored_project_dirs": ["Foundry"],
                    }
                ),
                encoding="utf-8",
            )

            open_app = projects / "OpenApp"
            (open_app / ".agents" / "hooks").mkdir(parents=True)
            (open_app / ".agents" / "rules").mkdir(parents=True)
            (open_app / ".agents" / "hooks" / "dangerous-git.py").write_text("# ok\n", encoding="utf-8")
            (open_app / ".agents" / "hooks.json").write_text(
                json.dumps(
                    {
                        "dangerous-git": {
                            "PreToolUse": [
                                {
                                    "matcher": "run_command",
                                    "hooks": [{"type": "command", "command": "py -3 ./hooks/dangerous-git.py"}],
                                }
                            ]
                        }
                    }
                ),
                encoding="utf-8",
            )
            (open_app / ".agents" / "rules" / "agent.md").write_text(
                "---\ntrigger: always_on\n---\nPortability Profile: Cross-OS\n",
                encoding="utf-8",
            )
            (open_app / ".gitignore").write_text(".agents/\n.Development/\n", encoding="utf-8")
            (open_app / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            (open_app / "CHANGELOG.md").write_text("## [0.1.0]\n- Initial\n", encoding="utf-8")
            (open_app / "pyproject.toml").write_text('[project]\nname = "openapp"\nversion = "0.1.0"\n', encoding="utf-8")
            (open_app / "diagnostics.py").write_text("# diag\n", encoding="utf-8")
            _git_init_and_commit(open_app)

            closed_app = projects / "ClosedApp"
            (closed_app / ".agents" / "rules").mkdir(parents=True)
            (closed_app / ".agents" / "hooks.json").write_text("{}\n", encoding="utf-8")
            (closed_app / ".agents" / "rules" / "agent.md").write_text(
                "---\ntrigger: always_on\n---\nPortability Profile: Web\n",
                encoding="utf-8",
            )
            (closed_app / ".gitignore").write_text(".agents/\n", encoding="utf-8")
            (closed_app / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            _git_init_and_commit(closed_app)

            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--json"],
                capture_output=True,
                text=True,
            )
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["plugin_sync"]["ok"])
            by_name = {p["name"]: p for p in payload["projects"]}
            self.assertEqual(by_name["OpenApp"]["status"], "PASS")
            self.assertEqual(by_name["ClosedApp"]["status"], "FAIL")

            rel_priv = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--release", "ClosedApp"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(rel_priv.returncode, 1)
            self.assertIn("private/closed-source", rel_priv.stdout)

    def test_handles_non_git_project_directory_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foundry = root / "Foundry"
            projects = root / "Projects"
            plugins = root / "plugins"
            plugin_name = "test-standards"

            (foundry / "standards" / plugin_name / "rules").mkdir(parents=True)
            (plugins / plugin_name / "rules").mkdir(parents=True)
            agents_txt = "# Test Standards\n"
            (foundry / "standards" / plugin_name / "rules" / "AGENTS.md").write_text(agents_txt, encoding="utf-8")
            (plugins / plugin_name / "rules" / "AGENTS.md").write_text(agents_txt, encoding="utf-8")
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text(
                "## 🏛️ Active Projects\n\n"
                "| **`PlainDir`** | `python-app` | **MIT** | Cross-OS | GH | test |\n",
                encoding="utf-8",
            )
            (foundry / "foundry.config.json").write_text(
                json.dumps(
                    {
                        "projects_root": str(projects),
                        "plugins_dir": str(plugins),
                        "standards_plugin_name": plugin_name,
                        "private_projects": [],
                        "ignored_project_dirs": ["Foundry"],
                    }
                ),
                encoding="utf-8",
            )

            plain = projects / "PlainDir"
            (plain / ".agents" / "rules").mkdir(parents=True)
            (plain / ".agents" / "hooks.json").write_text("{}\n", encoding="utf-8")
            (plain / ".agents" / "rules" / "agent.md").write_text(
                "---\ntrigger: always_on\n---\nPortability Profile: Cross-OS\n",
                encoding="utf-8",
            )
            (plain / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            (plain / "CHANGELOG.md").write_text("## [0.1.0]\n", encoding="utf-8")
            (plain / "diagnostics.py").write_text("# diag\n", encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--json"],
                capture_output=True,
                text=True,
            )
            payload = json.loads(proc.stdout)
            entry = payload["projects"][0]
            self.assertEqual(entry["git"]["branch_header"], "(no git repo)")
            self.assertIn("not a git repository", entry["warnings"])
            self.assertEqual(entry["status"], "WARN")

    def test_governance_and_storefront_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foundry = root / "Foundry"
            projects = root / "Projects"
            plugins = root / "plugins"
            plugin_name = "test-standards"

            (foundry / "standards" / plugin_name / "rules").mkdir(parents=True)
            (plugins / plugin_name / "rules").mkdir(parents=True)
            agents_txt = "# Test Standards\n"
            (foundry / "standards" / plugin_name / "rules" / "AGENTS.md").write_text(agents_txt, encoding="utf-8")
            (plugins / plugin_name / "rules" / "AGENTS.md").write_text(agents_txt, encoding="utf-8")
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text(
                "## 🏛️ Active Projects\n\n"
                "| **`AlignedApp`** | `python-app` | **MIT** | Cross-OS | GH | test |\n"
                "| **`DriftApp`** | `python-app` | **MIT** | Cross-OS | GH | test |\n",
                encoding="utf-8",
            )
            (foundry / "foundry.config.json").write_text(
                json.dumps(
                    {
                        "projects_root": str(projects),
                        "plugins_dir": str(plugins),
                        "standards_plugin_name": plugin_name,
                        "private_projects": [],
                        "ignored_project_dirs": ["Foundry"],
                    }
                ),
                encoding="utf-8",
            )

            aligned = projects / "AlignedApp"
            (aligned / ".agents" / "rules").mkdir(parents=True)
            (aligned / ".agents" / "hooks").mkdir(parents=True)
            (aligned / ".agents" / "hooks" / "dangerous-git.py").write_text("# ok\n", encoding="utf-8")
            (aligned / ".agents" / "hooks.json").write_text(
                json.dumps(
                    {
                        "dangerous-git": {
                            "PreToolUse": [
                                {"matcher": "run_command", "hooks": [{"type": "command", "command": "python3 ./hooks/dangerous-git.py"}]}
                            ]
                        }
                    }
                ),
                encoding="utf-8",
            )
            (aligned / ".agents" / "rules" / "agent.md").write_text(
                "---\ntrigger: always_on\n---\nPortability Profile: Cross-OS\n",
                encoding="utf-8",
            )
            (aligned / ".agents" / "rules" / "architecture.md").write_text("# Arch\n", encoding="utf-8")
            for sk in ("approve", "build-install", "meta", "new-feature", "triage", "verify", "wrapup"):
                sk_dir = aligned / ".agents" / "skills" / sk
                sk_dir.mkdir(parents=True)
                if sk == "verify":
                    body = "Pillar F hygiene and Zero-Leak scrub_sensitive_text\n"
                elif sk == "triage":
                    body = "Inspect --diagnostics and last-crash.log\n"
                elif sk == "wrapup":
                    body = "Public Storefront 5-Tab check\n"
                else:
                    body = "ok\n"
                (sk_dir / "SKILL.md").write_text(body, encoding="utf-8")
            for sub in ("01-References", "02-Assets", "03-Planning", "04-QA-Triage", "05-Archive"):
                (aligned / ".Development" / sub).mkdir(parents=True)
            for ld in ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md"):
                (aligned / ".Development" / ld).write_text("*(empty)*\n", encoding="utf-8")
            (aligned / ".gitignore").write_text(".agents/\n.Development/\n", encoding="utf-8")
            (aligned / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            (aligned / "CHANGELOG.md").write_text("## [0.1.0]\n", encoding="utf-8")
            (aligned / "README.md").write_text("![CI](flat-square)\n## Diagnostics\n", encoding="utf-8")
            (aligned / "diagnostics.py").write_text("# diag\n", encoding="utf-8")
            _git_init_and_commit(aligned)

            drift = projects / "DriftApp"
            (drift / ".agents" / "rules").mkdir(parents=True)
            (drift / ".agents" / "hooks.json").write_text("{}\n", encoding="utf-8")
            (drift / ".agents" / "rules" / "agent.md").write_text("Portability Profile: Cross-OS\n", encoding="utf-8")
            (drift / ".gitignore").write_text(".agents/\n", encoding="utf-8")
            (drift / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            (drift / "CHANGELOG.md").write_text("## [0.1.0]\n", encoding="utf-8")
            (drift / "diagnostics.py").write_text("# diag\n", encoding="utf-8")
            _git_init_and_commit(drift)

            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--governance", "--json"],
                capture_output=True,
                text=True,
            )
            by_name = {p["name"]: p for p in json.loads(proc.stdout)["projects"]}
            self.assertEqual(by_name["AlignedApp"]["status"], "PASS")
            self.assertTrue(by_name["AlignedApp"]["governance"]["ok"])
            self.assertFalse(by_name["DriftApp"]["governance"]["ok"])
            self.assertIn("missing .agents/rules/architecture.md", by_name["DriftApp"]["warnings"])
            self.assertTrue(any("missing base skill(s)" in w for w in by_name["DriftApp"]["warnings"]))
            self.assertTrue(any("missing README.md" in w for w in by_name["DriftApp"]["warnings"]))
            self.assertTrue(any("trigger: always_on" in w for w in by_name["DriftApp"]["warnings"]))

    def test_corrupt_package_json_and_ts_suppression_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foundry = root / "Foundry"
            projects = root / "Projects"
            plugins = root / "plugins"
            plugin_name = "test-standards"

            (foundry / "standards" / plugin_name / "rules").mkdir(parents=True)
            (plugins / plugin_name / "rules").mkdir(parents=True)
            (foundry / "standards" / plugin_name / "rules" / "AGENTS.md").write_text("# S\n", encoding="utf-8")
            (plugins / plugin_name / "rules" / "AGENTS.md").write_text("# S\n", encoding="utf-8")
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text(
                "## 🏛️ Active Projects\n\n"
                "| **`BadPkg`** | `web-ts` | **MIT** | Cross-OS | GH | test |\n"
                "| **`TsApp`** | `web-ts` | **MIT** | Cross-OS | GH | test |\n",
                encoding="utf-8",
            )
            (foundry / "foundry.config.json").write_text(
                json.dumps(
                    {
                        "projects_root": str(projects),
                        "plugins_dir": str(plugins),
                        "standards_plugin_name": plugin_name,
                        "private_projects": [],
                        "ignored_project_dirs": ["Foundry"],
                    }
                ),
                encoding="utf-8",
            )

            bad = projects / "BadPkg"
            (bad / ".agents" / "rules").mkdir(parents=True)
            (bad / ".agents" / "hooks.json").write_text("{}\n", encoding="utf-8")
            (bad / ".agents" / "rules" / "agent.md").write_text("Portability Profile: Cross-OS\n", encoding="utf-8")
            (bad / ".gitignore").write_text(".agents/\n", encoding="utf-8")
            (bad / "LICENSE").write_text("MIT\n", encoding="utf-8")
            (bad / "package.json").write_text("{invalid json", encoding="utf-8")
            _git_init_and_commit(bad)

            ts_app = projects / "TsApp"
            (ts_app / ".agents" / "rules").mkdir(parents=True)
            (ts_app / ".agents" / "hooks.json").write_text("{}\n", encoding="utf-8")
            (ts_app / ".agents" / "rules" / "agent.md").write_text("Portability Profile: Cross-OS\n", encoding="utf-8")
            (ts_app / ".gitignore").write_text(".agents/\n", encoding="utf-8")
            (ts_app / "LICENSE").write_text("MIT\n", encoding="utf-8")
            (ts_app / "CHANGELOG.md").write_text("## [0.1.0]\n", encoding="utf-8")
            (ts_app / "package.json").write_text(json.dumps({"name": "tsapp", "version": "0.1.0"}), encoding="utf-8")
            (ts_app / "diagnostics.ts").write_text("export {};\n", encoding="utf-8")
            (ts_app / "index.ts").write_text(
                "// @ts-ignore\nconst a = 1;\n// @ts-ignore: upstream type gap\nconst b = 2;\n",
                encoding="utf-8",
            )
            _git_init_and_commit(ts_app)

            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--json"],
                capture_output=True,
                text=True,
            )
            by_name = {p["name"]: p for p in json.loads(proc.stdout)["projects"]}
            self.assertEqual(by_name["BadPkg"]["status"], "FAIL")
            self.assertTrue(any("invalid package.json" in i for i in by_name["BadPkg"]["issues"]))

            rel_proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--release", "TsApp"],
                capture_output=True,
                text=True,
            )
            self.assertIn("[WARN] Pillar F warning suppressions: 1 undocumented", rel_proc.stdout)

    def test_compiler_lints_rust_and_typescript(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foundry = root / "Foundry"
            projects = root / "Projects"
            plugins = root / "plugins"
            plugin_name = "test-standards"

            (foundry / "standards" / plugin_name / "rules").mkdir(parents=True)
            (plugins / plugin_name / "rules").mkdir(parents=True)
            (foundry / "standards" / plugin_name / "rules" / "AGENTS.md").write_text("# S\n", encoding="utf-8")
            (plugins / plugin_name / "rules" / "AGENTS.md").write_text("# S\n", encoding="utf-8")
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text(
                "## 🏛️ Active Projects\n\n"
                "| **`RustOk`** | `rust-gtk4` | **MIT** | Cross-OS | GH | test |\n"
                "| **`RustBad`** | `rust-gtk4` | **MIT** | Cross-OS | GH | test |\n"
                "| **`TsOk`** | `web-ts` | **MIT** | Cross-OS | GH | test |\n"
                "| **`TsBad`** | `web-ts` | **MIT** | Cross-OS | GH | test |\n",
                encoding="utf-8",
            )
            (foundry / "foundry.config.json").write_text(
                json.dumps(
                    {
                        "projects_root": str(projects),
                        "plugins_dir": str(plugins),
                        "standards_plugin_name": plugin_name,
                        "private_projects": [],
                        "ignored_project_dirs": ["Foundry"],
                    }
                ),
                encoding="utf-8",
            )

            def _base(name: str) -> Path:
                d = projects / name
                (d / ".agents" / "rules").mkdir(parents=True)
                (d / ".agents" / "hooks.json").write_text("{}\n", encoding="utf-8")
                (d / ".agents" / "rules" / "agent.md").write_text(
                    "---\ntrigger: always_on\n---\nPortability Profile: Cross-OS\n",
                    encoding="utf-8",
                )
                (d / ".gitignore").write_text(".agents/\n", encoding="utf-8")
                (d / "LICENSE").write_text("MIT\n", encoding="utf-8")
                (d / "CHANGELOG.md").write_text("## [0.1.0]\n", encoding="utf-8")
                (d / "diagnostics.py").write_text("# d\n", encoding="utf-8")
                return d

            r_ok = _base("RustOk")
            (r_ok / "Cargo.toml").write_text(
                '[workspace]\nmembers = ["a"]\n[workspace.lints.clippy]\nunwrap_used = "warn"\n',
                encoding="utf-8",
            )
            _git_init_and_commit(r_ok)

            r_bad = _base("RustBad")
            (r_bad / "Cargo.toml").write_text('[package]\nname = "bad"\nversion = "0.1.0"\n', encoding="utf-8")
            _git_init_and_commit(r_bad)

            t_ok = _base("TsOk")
            (t_ok / "tsconfig.json").write_text(
                '{\n  // JSONC comment\n  "compilerOptions": {\n'
                '    "strict": true,\n    "noUncheckedIndexedAccess": true\n  }\n}\n',
                encoding="utf-8",
            )
            _git_init_and_commit(t_ok)

            t_bad = _base("TsBad")
            (t_bad / "tsconfig.json").write_text(
                '{\n  "compilerOptions": {\n    "strict": true\n'
                '    // "noUncheckedIndexedAccess": true\n  }\n}\n',
                encoding="utf-8",
            )
            _git_init_and_commit(t_bad)

            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--json"],
                capture_output=True,
                text=True,
            )
            by_name = {p["name"]: p for p in json.loads(proc.stdout)["projects"]}
            self.assertTrue(by_name["RustOk"]["lints"]["ok"])
            self.assertFalse(by_name["RustBad"]["lints"]["ok"])
            self.assertTrue(any("unwrap_used" in w for w in by_name["RustBad"]["warnings"]))
            self.assertTrue(by_name["TsOk"]["lints"]["ok"])
            self.assertFalse(by_name["TsBad"]["lints"]["ok"])
            self.assertTrue(any("noUncheckedIndexedAccess" in w for w in by_name["TsBad"]["warnings"]))

    def test_projects_only_scope_skips_installed_plugin_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foundry = root / "Foundry"
            projects = root / "Projects"
            plugins = root / "plugins"
            plugin_name = "local-standards"
            (foundry / "standards" / plugin_name / "rules").mkdir(parents=True)
            (foundry / "standards" / plugin_name / "rules" / "AGENTS.md").write_text("# Local\n", encoding="utf-8")
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text("## 🏛️ Active Projects\n\n", encoding="utf-8")
            projects.mkdir(parents=True)
            (foundry / "foundry.config.json").write_text(
                json.dumps(
                    {
                        "projects_root": str(projects),
                        "plugins_dir": str(plugins),
                        "standards_plugin_name": plugin_name,
                        "standards_scope": "projects-only",
                        "private_projects": [],
                        "ignored_project_dirs": ["Foundry"],
                    }
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, "-B", str(AUDIT_SCRIPT), "--foundry-root", str(foundry), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["plugin_sync"]["skipped"])
            self.assertTrue(payload["plugin_sync"]["ok"])

    def test_plugin_sync_detects_skill_drift_and_reports_headroom(self) -> None:
        mod = _load_audit_module()
        with tempfile.TemporaryDirectory() as tmp:
            src_root = Path(tmp) / "src"
            dst_root = Path(tmp) / "dst"
            for r in (src_root, dst_root):
                (r / "rules").mkdir(parents=True)
                (r / "skills" / "art-direction" / "scripts").mkdir(parents=True)
                (r / "plugin.json").write_text('{"name":"demo"}\n', encoding="utf-8")
                (r / "rules" / "AGENTS.md").write_text("x" * 23500, encoding="utf-8")
                (r / "skills" / "art-direction" / "SKILL.md").write_text("# art\n", encoding="utf-8")
                (r / "skills" / "art-direction" / "scripts" / "render-contact-sheet.py").write_text(
                    "# ok\n", encoding="utf-8"
                )
            ok = mod.check_plugin_sync(src_root / "rules" / "AGENTS.md", dst_root / "rules" / "AGENTS.md")
            self.assertTrue(ok["ok"])
            self.assertEqual(ok["headroom_bytes"], 500)
            self.assertTrue(ok["low_headroom"])
            self.assertEqual(ok["skill_count"], 1)

            (dst_root / "skills" / "art-direction" / "scripts" / "render-contact-sheet.py").write_text(
                "# drift\n", encoding="utf-8"
            )
            bad = mod.check_plugin_sync(src_root / "rules" / "AGENTS.md", dst_root / "rules" / "AGENTS.md")
            self.assertFalse(bad["ok"])
            self.assertIn("skills/art-direction/scripts/render-contact-sheet.py", bad["mismatches"])

    def test_personal_hostname_and_arch_only_detection(self) -> None:
        mod = _load_audit_module()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "Repo"
            (repo / "src").mkdir(parents=True)
            (repo / "src" / "clean.py").write_text(
                'p = "/home/alice/cfg"\nh = "localhost"\nc = "sandbox"\n'
                'pm = "sudo pacman -S tool; sudo apt install tool"\n',
                encoding="utf-8",
            )
            _git_init_and_commit(repo)
            self.assertEqual(
                mod.check_tracked_privacy_portability(
                    repo, "realdevuser", Path(tmp) / "Projects", hostname="mybox-real-42"
                ),
                [],
            )

            (repo / "src" / "leak.py").write_text('host = "MYBOX-REAL-42"\n', encoding="utf-8")
            (repo / "src" / "arch_only.py").write_text('cmd = "sudo pacman -S foo"\n', encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True, check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(repo),
                    "-c",
                    "user.name=Test",
                    "-c",
                    "user.email=test@example.com",
                    "commit",
                    "-m",
                    "add leak fixtures",
                ],
                capture_output=True,
                check=True,
            )
            hits = mod.check_tracked_privacy_portability(
                repo, "realdevuser", Path(tmp) / "Projects", hostname="mybox-real-42"
            )
            self.assertEqual(len(hits), 2, msg=f"unexpected hits: {hits}")
            self.assertTrue(any("MYBOX-REAL-42" in h for h in hits))
            self.assertTrue(any("arch_only:" in h for h in hits))

    def test_missing_zero_leak_and_diagnostics_governance_warnings(self) -> None:
        mod = _load_audit_module()
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "Proj"
            (proj / ".agents" / "skills" / "verify").mkdir(parents=True)
            (proj / ".agents" / "skills" / "triage").mkdir(parents=True)
            (proj / ".agents" / "skills" / "verify" / "SKILL.md").write_text("Pillar F only\n", encoding="utf-8")
            (proj / ".agents" / "skills" / "triage" / "SKILL.md").write_text("Read logs manually\n", encoding="utf-8")
            gov = mod.check_governance_and_storefront(proj, is_private=True)
            self.assertFalse(gov["ok"])
            self.assertTrue(any("Zero-Leak" in w for w in gov["warnings"]))
            self.assertTrue(any("Full-Loop diagnostics" in w for w in gov["warnings"]))

    def test_desk_v2_hygiene_and_queue_handoffs(self) -> None:
        mod = _load_audit_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            foundry = root / "Foundry"
            proj = root / "Projects" / "DemoApp"
            triage = proj / ".Development" / "04-QA-Triage"
            triage.mkdir(parents=True)
            (triage / "stale-capture.md").write_text("# old\n", encoding="utf-8")
            done_lines = "\n".join(f"- [x] Item {i}" for i in range(10))
            (proj / ".Development" / "TODO.md").write_text(f"# TODO\n\n## ✅ Done\n\n{done_lines}\n", encoding="utf-8")

            gov = mod.check_governance_and_storefront(proj, is_private=True)
            self.assertTrue(any("unfolded Done items" in w for w in gov["warnings"]))
            self.assertTrue(any("04-QA-Triage/" in w for w in gov["warnings"]))

            handoffs_dir = foundry / ".Development" / "handoffs"
            handoffs_dir.mkdir(parents=True)
            manual = handoffs_dir / "DemoApp.md"
            manual.write_text("# Manual directive\n", encoding="utf-8")

            res_warn = [{"name": "DemoApp", "issues": [], "warnings": ["missing CHANGELOG.md", "2 uncommitted file(s)"], "sync": {"applied_handoffs": []}}]
            q1 = mod.queue_audit_handoffs(foundry, res_warn)
            self.assertEqual(q1["written"], ["DemoApp"])
            auto_path = handoffs_dir / "auto-audit-DemoApp.md"
            self.assertTrue(auto_path.is_file())
            self.assertIn("missing CHANGELOG.md", auto_path.read_text(encoding="utf-8"))
            self.assertNotIn("uncommitted file(s)", auto_path.read_text(encoding="utf-8"))
            self.assertTrue(manual.is_file())

            res_clean = [{"name": "DemoApp", "issues": [], "warnings": [], "sync": {"applied_handoffs": []}}]
            q2 = mod.queue_audit_handoffs(foundry, res_clean)
            self.assertEqual(q2["cleared"], ["DemoApp"])
            self.assertFalse(auto_path.exists())
            self.assertTrue(manual.is_file())


if __name__ == "__main__":
    unittest.main()
