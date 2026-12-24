import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


UPGRADE_MOD = _load_module("upgrade_foundry", REPO_ROOT / "scripts" / "upgrade-foundry.py")
INIT_SCRIPT = REPO_ROOT / "scripts" / "init-render.py"
UPGRADE_SCRIPT = REPO_ROOT / "scripts" / "upgrade-foundry.py"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _write_wrapped_zip(zip_path: Path, wrapper: str, files: dict[str, str], include_manifest: bool = True, version: str = "0.1.4") -> None:
    manifest_files = {rel: _sha(content) for rel, content in sorted(files.items()) if rel != "registry/ecosystem.md"}
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, content in sorted(files.items()):
            zf.writestr(f"{wrapper}/{rel}", content.encode("utf-8"))
        if include_manifest:
            payload = {"schema": 1, "version": version, "files": manifest_files}
            zf.writestr(f"{wrapper}/.foundry-manifest.json", json.dumps(payload, indent=2).encode("utf-8"))


class TestUpgradeFoundry(unittest.TestCase):
    def _seed_foundry(self, root: Path, python_cmd: str = "python3") -> None:
        (root / "scripts").mkdir(parents=True, exist_ok=True)
        (root / "standards" / "template" / "rules").mkdir(parents=True, exist_ok=True)
        (root / "templates").mkdir(parents=True, exist_ok=True)
        (root / "profiles").mkdir(parents=True, exist_ok=True)
        (root / "archetypes").mkdir(parents=True, exist_ok=True)
        (root / "registry").mkdir(parents=True, exist_ok=True)
        (root / ".agents").mkdir(parents=True, exist_ok=True)
        (root / ".Development").mkdir(parents=True, exist_ok=True)

        base_files = {
            "scripts/init-render.py": "# stub init v0.1.3\n",
            "standards/template/rules/AGENTS.md.tmpl": "# Template v0.1.3\n",
            "templates/README.md": "# Templates v0.1.3\n",
            "profiles/ide-profiles.md": "# Profiles v0.1.3\n",
            "CHANGELOG.md": "## [0.1.3] - 2026-12-23\n",
            ".agents/hooks.json": json.dumps(
                {"hooks": {"PreToolUse": [{"command": "python3 ./hooks/dangerous-git.py"}]}}
            ),
        }
        for rel, content in base_files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")

        manifest = {
            "schema": 1,
            "version": "0.1.3",
            "files": {rel: _sha(content) for rel, content in sorted(base_files.items())},
        }
        (root / ".foundry-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        cfg = {
            "studio_name": "Acme",
            "standards_plugin_name": "acme-standards",
            "standards_scope": "projects-only",
            "host": {"python_cmd": python_cmd},
        }
        (root / "foundry.config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        (root / "registry" / "ecosystem.md").write_text("# My Custom Projects\n- SecretApp\n", encoding="utf-8")
        (root / ".Development" / "TODO.md").write_text("- [ ] My personal task\n", encoding="utf-8")
        (root / "archetypes" / "elixir-phoenix.md").write_text("# User-added archetype\n", encoding="utf-8")

    def test_upgrade_protects_all_four_buckets_and_creates_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Foundry"
            self._seed_foundry(root)
            # User customizes an engine file
            (root / "profiles" / "ide-profiles.md").write_text("# My Customized Profiles\n", encoding="utf-8")

            zip_path = Path(tmp) / "v0.1.4.zip"
            incoming = {
                "scripts/init-render.py": "# stub init v0.1.4\n",
                "standards/template/rules/AGENTS.md.tmpl": "# Template v0.1.4\n",
                "templates/README.md": "# Templates v0.1.4\n",
                "profiles/ide-profiles.md": "# Profiles v0.1.4 upstream\n",
                "archetypes/zig.md": "# New upstream archetype\n",
                "registry/ecosystem.md": "# UPSTREAM BLANK REGISTRY SHOULD NOT OVERWRITE\n",
                "CHANGELOG.md": "## [0.1.4] - 2026-12-24\n",
                ".agents/hooks.json": json.dumps(
                    {"hooks": {"PreToolUse": [{"command": "python3 ./hooks/dangerous-git.py"}]}}
                ),
            }
            _write_wrapped_zip(zip_path, "example-Antigravity-Foundry-abc1234", incoming, version="0.1.4")

            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(UPGRADE_SCRIPT),
                    "--foundry-root",
                    str(root),
                    "--apply",
                    "--zip",
                    str(zip_path),
                    "--no-render",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)

            self.assertEqual(res["from_version"], "0.1.3")
            self.assertEqual(res["to_version"], "0.1.4")
            self.assertIn("templates/README.md", res["updated"])
            self.assertIn("archetypes/zig.md", res["added"])
            self.assertEqual(res["conflicts"], ["profiles/ide-profiles.md"])

            # Unmodified updated + new file added
            self.assertEqual((root / "templates" / "README.md").read_text(encoding="utf-8"), "# Templates v0.1.4\n")
            self.assertTrue((root / "archetypes" / "zig.md").is_file())

            # Customized file left untouched AND incoming staged
            self.assertEqual((root / "profiles" / "ide-profiles.md").read_text(encoding="utf-8"), "# My Customized Profiles\n")
            staged = root / ".Development" / "03-Planning" / "upgrade-v0.1.4" / "profiles" / "ide-profiles.md"
            self.assertEqual(staged.read_text(encoding="utf-8"), "# Profiles v0.1.4 upstream\n")

            # Sacred user files untouched
            self.assertIn("SecretApp", (root / "registry" / "ecosystem.md").read_text(encoding="utf-8"))
            self.assertIn("My personal task", (root / ".Development" / "TODO.md").read_text(encoding="utf-8"))
            self.assertTrue((root / "foundry.config.json").is_file())

            # User-added extra preserved
            self.assertTrue((root / "archetypes" / "elixir-phoenix.md").is_file())

            # Rollback backup created
            self.assertIsNotNone(res["backup_zip"])
            self.assertTrue(Path(res["backup_zip"]).is_file())

    def test_crlf_line_endings_do_not_trigger_false_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Foundry"
            self._seed_foundry(root)
            # Simulate Windows core.autocrlf checkout rewriting local engine file to CRLF
            (root / "templates" / "README.md").write_bytes(b"# Templates v0.1.3\r\n")

            zip_path = Path(tmp) / "v0.1.4.zip"
            incoming = {
                "scripts/init-render.py": "# stub init v0.1.3\n",
                "standards/template/rules/AGENTS.md.tmpl": "# Template v0.1.3\n",
                "templates/README.md": "# Templates v0.1.4\n",
                "profiles/ide-profiles.md": "# Profiles v0.1.3\n",
                "CHANGELOG.md": "## [0.1.4] - 2026-12-24\n",
                ".agents/hooks.json": json.dumps(
                    {"hooks": {"PreToolUse": [{"command": "python3 ./hooks/dangerous-git.py"}]}}
                ),
            }
            _write_wrapped_zip(zip_path, "wrapper", incoming, version="0.1.4")

            with tempfile.TemporaryDirectory() as ex:
                extracted = UPGRADE_MOD.safe_extract_zip(zip_path, Path(ex))
                plan = UPGRADE_MOD.classify_upgrade(root, extracted)
                self.assertIn("templates/README.md", plan["updated"])
                self.assertNotIn("templates/README.md", plan["conflicts"])

    def test_windows_python_cmd_hook_normalization_avoids_false_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Foundry"
            self._seed_foundry(root, python_cmd="py -3")
            # Simulate /init stamping "py -3" into hooks.json on Windows
            (root / ".agents" / "hooks.json").write_text(
                json.dumps({"hooks": {"PreToolUse": [{"command": "py -3 ./hooks/dangerous-git.py"}]}}),
                encoding="utf-8",
            )

            zip_path = Path(tmp) / "v0.1.4.zip"
            incoming = {
                "scripts/init-render.py": "# stub init v0.1.3\n",
                "standards/template/rules/AGENTS.md.tmpl": "# Template v0.1.3\n",
                "templates/README.md": "# Templates v0.1.3\n",
                "profiles/ide-profiles.md": "# Profiles v0.1.3\n",
                "CHANGELOG.md": "## [0.1.4] - 2026-12-24\n",
                ".agents/hooks.json": json.dumps(
                    {"hooks": {"PreToolUse": [{"command": "python3 ./hooks/dangerous-git.py --v2"}]}}
                ),
            }
            _write_wrapped_zip(zip_path, "wrapper", incoming, version="0.1.4")

            with tempfile.TemporaryDirectory() as ex:
                extracted = UPGRADE_MOD.safe_extract_zip(zip_path, Path(ex))
                plan = UPGRADE_MOD.classify_upgrade(root, extracted)
                self.assertIn(".agents/hooks.json", plan["updated"])
                self.assertNotIn(".agents/hooks.json", plan["conflicts"])

    def test_missing_manifest_refuses_silent_overwrite_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Foundry"
            self._seed_foundry(root)
            (root / ".foundry-manifest.json").unlink()

            zip_path = Path(tmp) / "v0.1.4.zip"
            incoming = {
                "scripts/init-render.py": "# stub init v0.1.4\n",
                "standards/template/rules/AGENTS.md.tmpl": "# Template v0.1.4\n",
                "templates/README.md": "# Templates v0.1.4\n",
                "registry/ecosystem.md": "# UPSTREAM BLANK\n",
                "CHANGELOG.md": "## [0.1.4] - 2026-12-24\n",
            }
            _write_wrapped_zip(zip_path, "wrapper", incoming, version="0.1.4")

            with tempfile.TemporaryDirectory() as ex:
                extracted = UPGRADE_MOD.safe_extract_zip(zip_path, Path(ex))
                safe_res = UPGRADE_MOD.apply_upgrade(root, extracted, run_render=False)
                self.assertIn("templates/README.md", safe_res["conflicts"])
                self.assertEqual((root / "templates" / "README.md").read_text(encoding="utf-8"), "# Templates v0.1.3\n")

                forced_res = UPGRADE_MOD.apply_upgrade(root, extracted, force_engine=True, run_render=False)
                self.assertIn("templates/README.md", forced_res["updated"])
                self.assertEqual((root / "templates" / "README.md").read_text(encoding="utf-8"), "# Templates v0.1.4\n")
                # Sacred files stay protected even with --force-engine
                self.assertIn("SecretApp", (root / "registry" / "ecosystem.md").read_text(encoding="utf-8"))

    def test_rejects_zip_slip_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_zip = Path(tmp) / "evil.zip"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("../../escape.txt", "boom")
            with self.assertRaises(ValueError):
                UPGRADE_MOD.safe_extract_zip(bad_zip, Path(tmp) / "out")

    def test_apply_runs_init_render_and_preserves_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            shutil.copytree(
                REPO_ROOT,
                foundry,
                ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".Development"),
            )
            answers = Path(tmp) / "answers.json"
            answers.write_text(
                json.dumps(
                    {
                        "studio_name": "Acme Labs",
                        "author_name": "Alex",
                        "default_license": "MIT",
                        "guardrail_mode": "structured",
                        "standards_scope": "projects-only",
                        "experience_level": "guided",
                        "visual_style": "native-clean",
                        "surfaces": ["App", "IDE"],
                        "projects_root": str(Path(tmp) / "Projects"),
                    }
                ),
                encoding="utf-8",
            )
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(foundry / "scripts" / "init-render.py"),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--answers-json",
                    str(answers),
                    "--no-install",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )

            # Record current manifest so upgrade sees template as unmodified
            tmpl_rel = "standards/template/rules/AGENTS.md.tmpl"
            orig_tmpl = (foundry / tmpl_rel).read_text(encoding="utf-8")
            (foundry / ".foundry-manifest.json").write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "version": "0.1.3",
                        "files": {
                            tmpl_rel: _sha(orig_tmpl),
                            "CHANGELOG.md": _sha((foundry / "CHANGELOG.md").read_text(encoding="utf-8")),
                        },
                    }
                ),
                encoding="utf-8",
            )
            (foundry / "registry" / "ecosystem.md").write_text("# Acme Registry\n- KeepMe\n", encoding="utf-8")

            zip_path = Path(tmp) / "v9.9.9.zip"
            new_tmpl = orig_tmpl + "\n<!-- UPGRADE_MARKER_999 -->\n"
            incoming = {
                "scripts/init-render.py": (foundry / "scripts" / "init-render.py").read_text(encoding="utf-8"),
                tmpl_rel: new_tmpl,
                "CHANGELOG.md": "## [9.9.9] - 2026-12-30\n",
            }
            _write_wrapped_zip(zip_path, "wrapper", incoming, version="9.9.9")

            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(UPGRADE_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--zip",
                    str(zip_path),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)
            self.assertEqual(res["to_version"], "9.9.9")
            self.assertTrue(res["render"]["ok"], msg=res["render"])

            rendered_agents = (foundry / "standards" / "acme-labs-standards" / "rules" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("UPGRADE_MARKER_999", rendered_agents)
            self.assertIn("KeepMe", (foundry / "registry" / "ecosystem.md").read_text(encoding="utf-8"))

    def test_upgrade_retires_unmodified_obsolete_skill_and_keeps_customized(self) -> None:
        retired_rel = next(iter(UPGRADE_MOD.RETIRED_ENGINE_PATHS))
        incoming = {
            "scripts/init-render.py": "# stub init v1.0.0\n",
            "standards/template/rules/AGENTS.md.tmpl": "# Template v1.0.0\n",
            "CHANGELOG.md": "## [1.0.0] - 2026-12-24\n",
        }
        # 1. Unmodified retired file is backed up and removed cleanly
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Foundry"
            self._seed_foundry(root)
            orig_retired = "# Legacy unmodified skill\n"
            retired_file = root / retired_rel
            retired_file.parent.mkdir(parents=True, exist_ok=True)
            retired_file.write_text(orig_retired, encoding="utf-8")

            manifest = json.loads((root / ".foundry-manifest.json").read_text(encoding="utf-8"))
            manifest["files"][retired_rel] = _sha(orig_retired)
            (root / ".foundry-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

            zip_path = Path(tmp) / "v1.0.0.zip"
            _write_wrapped_zip(zip_path, "wrapper", incoming, version="1.0.0")

            proc = subprocess.run(
                [sys.executable, "-B", str(UPGRADE_SCRIPT), "--foundry-root", str(root), "--apply", "--zip", str(zip_path), "--no-render", "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)
            self.assertEqual(res["retired"], [retired_rel])
            self.assertFalse(retired_file.exists())
            self.assertFalse(retired_file.parent.exists())

        # 2. User-customized copy is preserved untouched
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Foundry"
            self._seed_foundry(root)
            retired_file = root / retired_rel
            retired_file.parent.mkdir(parents=True, exist_ok=True)
            retired_file.write_text("# User customized this skill!\n", encoding="utf-8")

            manifest = json.loads((root / ".foundry-manifest.json").read_text(encoding="utf-8"))
            manifest["files"][retired_rel] = _sha("# Original upstream\n")
            (root / ".foundry-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

            zip_path = Path(tmp) / "v1.0.0.zip"
            _write_wrapped_zip(zip_path, "wrapper", incoming, version="1.0.0")

            proc = subprocess.run(
                [sys.executable, "-B", str(UPGRADE_SCRIPT), "--foundry-root", str(root), "--apply", "--zip", str(zip_path), "--no-render", "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)
            self.assertEqual(res["retired"], [])
            self.assertIn(retired_rel, res["preserved_extras"])
            self.assertTrue(retired_file.is_file())


if __name__ == "__main__":
    unittest.main()
