import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INIT_SCRIPT = REPO_ROOT / "scripts" / "init-render.py"


def _copy_minimal_foundry(dest: Path) -> None:
    for rel in (
        ".agents/hooks.json",
        "templates/common/hooks/hooks.json.tmpl",
        "registry/ecosystem.md",
    ):
        src = REPO_ROOT / rel
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
    shutil.copytree(REPO_ROOT / "standards" / "template", dest / "standards" / "template")


class TestInitRender(unittest.TestCase):
    def test_detect_json_outputs_required_fields(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-B", str(INIT_SCRIPT), "--detect", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        for key in ("os", "shell", "python_cmd", "python_version", "plugins_dir", "default_projects_root"):
            self.assertIn(key, data)

    def test_apply_structured_and_vibe_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            projects = Path(tmp) / "Projects"
            (projects / "SampleApp").mkdir(parents=True)
            (projects / "SampleApp" / "pyproject.toml").write_text('[project]\nname="sample"\nversion="0.1.0"\n', encoding="utf-8")
            (projects / "SecretApp").mkdir(parents=True)
            (projects / "SecretApp" / "package.json").write_text('{"name":"secret","version":"1.0.0"}\n', encoding="utf-8")
            _copy_minimal_foundry(foundry)

            scan_proc = subprocess.run(
                [sys.executable, "-B", str(INIT_SCRIPT), "--foundry-root", str(foundry), "--scan-projects", str(projects), "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            scanned = json.loads(scan_proc.stdout)
            self.assertEqual([p["name"] for p in scanned], ["SampleApp", "SecretApp"])

            answers_path = Path(tmp) / "answers.json"
            answers_path.write_text(
                json.dumps(
                    {
                        "studio_name": "Acme Labs",
                        "author_name": "Alex",
                        "github_handle": "",
                        "projects_root": str(projects),
                        "default_license": "MIT",
                        "guardrail_style": "structured",
                        "antigravity_surfaces": ["app", "ide"],
                        "python_cmd": "py -3",
                        "plugins_dir": str(Path(tmp) / "plugins"),
                        "import_projects": scanned,
                        "private_projects": ["SecretApp"],
                    }
                ),
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, "-B", str(INIT_SCRIPT), "--foundry-root", str(foundry), "--apply", "--answers-json", str(answers_path), "--no-install"],
                capture_output=True,
                text=True,
                check=True,
            )

            plugin_dir = foundry / "standards" / "acme-labs-standards"
            plugin_json = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(plugin_json["name"], "acme-labs-standards")
            self.assertNotIn("url", plugin_json["author"])

            for skill_name in ("kickoff", "audit", "review", "ui-ux", "art-direction", "upgrade-project"):
                skill_path = plugin_dir / "skills" / skill_name / "SKILL.md"
                self.assertTrue(skill_path.is_file(), msg=f"Missing rendered skill: {skill_name}")
                self.assertNotIn("{{", skill_path.read_text(encoding="utf-8"))

            tmpl_inspect = (
                REPO_ROOT / "standards" / "template" / "skills" / "upgrade-project" / "scripts" / "inspect-project.py"
            )
            if tmpl_inspect.is_file():
                rendered_inspect = plugin_dir / "skills" / "upgrade-project" / "scripts" / "inspect-project.py"
                self.assertTrue(rendered_inspect.is_file(), msg="Missing copied inspect-project.py helper")
                help_proc = subprocess.run(
                    [sys.executable, "-B", str(rendered_inspect), "--help"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(help_proc.returncode, 0, msg=help_proc.stderr)
                bundle_dir = plugin_dir / "skills" / "upgrade-project" / "bundle"
                self.assertTrue((bundle_dir / "manifest.json").is_file(), msg="Missing upgrade bundle manifest.json")
                inner_skill_mds = list(bundle_dir.rglob("SKILL.md"))
                self.assertEqual(inner_skill_mds, [], msg=f"Inner SKILL.md leaked into bundle: {inner_skill_mds}")

            tmpl_helper = (
                REPO_ROOT / "standards" / "template" / "skills" / "art-direction" / "scripts" / "render-contact-sheet.py"
            )
            if tmpl_helper.is_file():
                rendered_helper = plugin_dir / "skills" / "art-direction" / "scripts" / "render-contact-sheet.py"
                self.assertTrue(rendered_helper.is_file(), msg="Missing copied render-contact-sheet.py helper")
                help_proc = subprocess.run(
                    [sys.executable, "-B", str(rendered_helper), "--help"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(help_proc.returncode, 0, msg=help_proc.stderr)

            agents_bytes = (plugin_dir / "rules" / "AGENTS.md").read_bytes()
            self.assertLessEqual(len(agents_bytes), 24000)
            agents_text = agents_bytes.decode("utf-8")
            self.assertIn("/approve", agents_text)
            self.assertIn("SampleApp", agents_text)

            hooks_json = (foundry / ".agents" / "hooks.json").read_text(encoding="utf-8")
            self.assertIn("py -3 ./hooks/dangerous-git.py", hooks_json)
            tmpl_hooks = (foundry / "templates" / "common" / "hooks" / "hooks.json.tmpl").read_text(encoding="utf-8")
            self.assertIn("py -3 ./hooks/dangerous-git.py", tmpl_hooks)

            qs_ide = (foundry / "QUICKSTART.md").read_text(encoding="utf-8")
            self.assertIn("IDE Profile Tips", qs_ide)

            # Re-run in vibe mode without IDE surface and with python3
            answers_path.write_text(
                json.dumps(
                    {
                        "studio_name": "Acme Labs",
                        "author_name": "Alex",
                        "projects_root": str(projects),
                        "default_license": "MIT",
                        "guardrail_style": "vibe",
                        "antigravity_surfaces": ["cli"],
                        "python_cmd": "python3",
                        "plugins_dir": str(Path(tmp) / "plugins"),
                        "private_projects": ["SecretApp"],
                    }
                ),
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, "-B", str(INIT_SCRIPT), "--foundry-root", str(foundry), "--apply", "--answers-json", str(answers_path), "--no-install"],
                capture_output=True,
                text=True,
                check=True,
            )

            agents_vibe = (plugin_dir / "rules" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("Fast / Vibe Mode", agents_vibe)
            self.assertIn("SampleApp", agents_vibe)
            self.assertIn("python3 ./hooks/dangerous-git.py", (foundry / ".agents" / "hooks.json").read_text(encoding="utf-8"))
            self.assertNotIn("IDE Profile Tips", (foundry / "QUICKSTART.md").read_text(encoding="utf-8"))

    def test_rerun_apply_without_flags_preserves_existing_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            projects = Path(tmp) / "Projects"
            projects.mkdir(parents=True)
            _copy_minimal_foundry(foundry)

            answers_path = Path(tmp) / "answers.json"
            answers_path.write_text(
                json.dumps(
                    {
                        "studio_name": "Northstar Studio",
                        "author_name": "Taylor",
                        "github_handle": "taylor-dev",
                        "projects_root": str(projects),
                        "default_license": "GPLv3",
                        "guardrail_style": "vibe",
                        "antigravity_surfaces": ["app", "cli"],
                        "python_cmd": "python3",
                        "plugins_dir": str(Path(tmp) / "plugins"),
                        "private_projects": ["InternalApp"],
                    }
                ),
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, "-B", str(INIT_SCRIPT), "--foundry-root", str(foundry), "--apply", "--answers-json", str(answers_path), "--no-install"],
                capture_output=True,
                text=True,
                check=True,
            )

            subprocess.run(
                [sys.executable, "-B", str(INIT_SCRIPT), "--foundry-root", str(foundry), "--apply", "--no-install"],
                capture_output=True,
                text=True,
                check=True,
            )

            cfg = json.loads((foundry / "foundry.config.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg["studio_name"], "Northstar Studio")
            self.assertEqual(cfg["author_name"], "Taylor")
            self.assertEqual(cfg["github_handle"], "taylor-dev")
            self.assertEqual(cfg["projects_root"], str(projects))
            self.assertEqual(cfg["default_license"], "GPLv3")
            self.assertEqual(cfg["guardrail_style"], "vibe")
            self.assertEqual(cfg["private_projects"], ["InternalApp"])

    def test_apply_refuses_to_overwrite_corrupt_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            _copy_minimal_foundry(foundry)
            cfg_path = foundry / "foundry.config.json"
            cfg_path.write_text("{not-valid-json", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-B", str(INIT_SCRIPT), "--foundry-root", str(foundry), "--apply", "--no-install"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Corrupt foundry.config.json", proc.stderr)
            self.assertEqual(cfg_path.read_text(encoding="utf-8"), "{not-valid-json")

    def test_detect_existing_agy_setup_adapts_recommendation(self) -> None:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        try:
            import foundry_lib
        finally:
            sys.path.pop(0)

        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            foundry.mkdir()
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()

            fresh = foundry_lib.detect_host_environment(foundry, home_dir=fake_home)
            self.assertFalse(fresh["has_existing_agy_setup"])
            self.assertEqual(fresh["recommended_standards_scope"], "global")

            # Existing own plugin alone should NOT count as an external existing setup
            (foundry / "foundry.config.json").write_text(
                json.dumps({"standards_plugin_name": "my-studio-standards"}),
                encoding="utf-8",
            )
            own_plugin = fake_home / ".gemini" / "config" / "plugins" / "my-studio-standards"
            own_plugin.mkdir(parents=True)
            only_own = foundry_lib.detect_host_environment(foundry, home_dir=fake_home)
            self.assertFalse(only_own["has_existing_agy_setup"])
            self.assertEqual(only_own["other_existing_plugins"], [])
            self.assertEqual(only_own["recommended_standards_scope"], "global")

            # Another plugin triggers existing-setup detection
            (fake_home / ".gemini" / "config" / "plugins" / "other-plugin").mkdir(parents=True)
            with_other = foundry_lib.detect_host_environment(foundry, home_dir=fake_home)
            self.assertTrue(with_other["has_existing_agy_setup"])
            self.assertEqual(with_other["other_existing_plugins"], ["other-plugin"])
            self.assertEqual(with_other["recommended_standards_scope"], "projects-only")

            # GEMINI.md also triggers existing-setup detection
            home2 = Path(tmp) / "home2"
            (home2 / ".gemini").mkdir(parents=True)
            (home2 / ".gemini" / "GEMINI.md").write_text("# Custom rules\n", encoding="utf-8")
            with_gemini_md = foundry_lib.detect_host_environment(foundry, home_dir=home2)
            self.assertTrue(with_gemini_md["has_existing_agy_setup"])
            self.assertTrue(with_gemini_md["global_gemini_md_exists"])
            self.assertEqual(with_gemini_md["recommended_standards_scope"], "projects-only")

    def test_apply_projects_only_skips_global_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            _copy_minimal_foundry(foundry)
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(INIT_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--studio-name",
                    "Local Only",
                    "--standards-scope",
                    "projects-only",
                    "--plugins-dir",
                    str(plugins),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            result = json.loads(proc.stdout)
            self.assertEqual(result["standards_scope"], "projects-only")
            self.assertFalse(result["installed"])
            self.assertFalse((plugins / "local-only-standards").exists())
            self.assertTrue((foundry / "standards" / "local-only-standards" / "rules" / "AGENTS.md").is_file())
            cfg = json.loads((foundry / "foundry.config.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg["standards_scope"], "projects-only")
            qs = (foundry / "QUICKSTART.md").read_text(encoding="utf-8")
            self.assertIn("Foundry-forged projects only", qs)
            self.assertIn("--uninstall", qs)

    def test_experience_levels_and_visual_styles(self) -> None:
        for exp in ("guided", "intermediate", "senior"):
            for style in ("native-clean", "per-project", "tactile-craft", "bold-expressive"):
                with tempfile.TemporaryDirectory() as tmp:
                    foundry = Path(tmp) / "Foundry"
                    _copy_minimal_foundry(foundry)
                    proc = subprocess.run(
                        [
                            sys.executable,
                            "-B",
                            str(INIT_SCRIPT),
                            "--foundry-root",
                            str(foundry),
                            "--apply",
                            "--studio-name",
                            "Neutral Studio",
                            "--experience-level",
                            exp,
                            "--visual-style",
                            style,
                            "--no-install",
                            "--json",
                        ],
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    res = json.loads(proc.stdout)
                    self.assertEqual(res["experience_level"], exp)
                    self.assertEqual(res["visual_style"], style)
                    plugin_dir = foundry / "standards" / "neutral-studio-standards"
                    agents_bytes = (plugin_dir / "rules" / "AGENTS.md").read_bytes()
                    self.assertLessEqual(len(agents_bytes), 24000)
                    agents_txt = agents_bytes.decode("utf-8")
                    self.assertNotIn("{{", agents_txt)
                    art_txt = (plugin_dir / "skills" / "art-direction" / "SKILL.md").read_text(encoding="utf-8")
                    ui_txt = (plugin_dir / "skills" / "ui-ux" / "SKILL.md").read_text(encoding="utf-8")
                    self.assertNotIn("{{", art_txt)
                    self.assertNotIn("{{", ui_txt)

                    qs = (foundry / "QUICKSTART.md").read_text(encoding="utf-8")
                    if exp == "guided":
                        self.assertIn("Your First 2 Minutes", qs)
                        self.assertIn("plain English", agents_txt)
                    else:
                        self.assertNotIn("Your First 2 Minutes", qs)

                    if style in ("native-clean", "per-project"):
                        for banned in ("Tactile Craft", "315°", "walnut", "wood clack"):
                            self.assertNotIn(banned, art_txt)
                            self.assertNotIn(banned, ui_txt)

        # Invalid values exit non-zero cleanly
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            _copy_minimal_foundry(foundry)
            for flag, bad_val in (("--experience-level", "wizard"), ("--visual-style", "neon-slop")):
                bad = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(INIT_SCRIPT),
                        "--foundry-root",
                        str(foundry),
                        "--apply",
                        flag,
                        bad_val,
                        "--no-install",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(bad.returncode, 0)

    def test_apply_bootstraps_development_desk_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            _copy_minimal_foundry(foundry)
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(INIT_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--studio-name",
                    "Acme Labs",
                    "--no-install",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            res = json.loads(proc.stdout)
            expected_created = {
                ".Development/01-References/.gitkeep",
                ".Development/02-Assets/.gitkeep",
                ".Development/03-Planning/.gitkeep",
                ".Development/04-QA-Triage/.gitkeep",
                ".Development/05-Archive/.gitkeep",
                ".Development/TODO.md",
                ".Development/Bug-Ledger.md",
                ".Development/Friction-Log.md",
                ".Development/Technical-Debt.md",
            }
            self.assertEqual(set(res["development_created"]), expected_created)

            for fname in ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md"):
                path = foundry / ".Development" / fname
                self.assertTrue(path.is_file(), msg=f"Missing {fname}")
                txt = path.read_text(encoding="utf-8")
                self.assertNotIn("{{", txt)
                self.assertIn("*(empty)*", txt)
                self.assertIn("| Updated |", txt)
                self.assertIn("<details>", txt)
            todo_path = foundry / ".Development" / "TODO.md"
            todo_txt = todo_path.read_text(encoding="utf-8")
            self.assertIn("Acme Labs", todo_txt)
            self.assertIn("[🐛 Bugs](./Bug-Ledger.md)", todo_txt)
            self.assertIn("## 🅿️ Parked", todo_txt)

            bugs_txt = (foundry / ".Development" / "Bug-Ledger.md").read_text(encoding="utf-8")
            self.assertIn("[📋 TODO](./TODO.md)", bugs_txt)
            self.assertIn("🔴 [Critical]", bugs_txt)

            friction_txt = (foundry / ".Development" / "Friction-Log.md").read_text(encoding="utf-8")
            self.assertIn("[📋 TODO](./TODO.md)", friction_txt)
            self.assertIn("🛑 [Blocks work]", friction_txt)

            debt_txt = (foundry / ".Development" / "Technical-Debt.md").read_text(encoding="utf-8")
            self.assertIn("[📋 TODO](./TODO.md)", debt_txt)
            self.assertIn("🔴 [Critical]", debt_txt)

            todo_path.write_text(todo_path.read_text(encoding="utf-8") + "\n- [ ] Custom user spark\n", encoding="utf-8")
            proc2 = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(INIT_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--no-install",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            res2 = json.loads(proc2.stdout)
            self.assertEqual(res2["development_created"], [])
            self.assertIn("Custom user spark", todo_path.read_text(encoding="utf-8"))

            chk = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(REPO_ROOT / "scripts" / "check-sanitized.py"),
                    "--root",
                    str(foundry),
                    "--user-mode",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(chk.returncode, 0, msg=chk.stderr)

    def test_hub_title_customization_and_v10x_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            _copy_minimal_foundry(foundry)

            # 1. Default derives "<StudioShort> Hub" ("Northstar Hub")
            proc1 = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(INIT_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--studio-name",
                    "Northstar Studio",
                    "--no-install",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            res1 = json.loads(proc1.stdout)
            self.assertEqual(res1["hub_title"], "Northstar Hub")
            cfg1 = json.loads((foundry / "foundry.config.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg1["hub_title"], "Northstar Hub")
            self.assertIs(cfg1["auto_open_side_pane"], False)
            qs1 = (foundry / "QUICKSTART.md").read_text(encoding="utf-8")
            self.assertIn("Side-Pane Cockpit (`Northstar Hub`):", qs1)
            self.assertIn("🧭 Guide & Commands", qs1)

            # 2. Simulate v1.0.x config lacking hub_title -> re-apply preserves explicit auto_open_side_pane override
            cfg1.pop("hub_title", None)
            cfg1["auto_open_side_pane"] = True
            (foundry / "foundry.config.json").write_text(json.dumps(cfg1, indent=2) + "\n", encoding="utf-8")
            proc2 = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(INIT_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--no-install",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc2.stdout)["hub_title"], "Northstar Hub")
            cfg2 = json.loads((foundry / "foundry.config.json").read_text(encoding="utf-8"))
            self.assertIs(cfg2["auto_open_side_pane"], True)

            # 3. Custom --hub-title is saved and preserved across re-runs
            proc3 = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(INIT_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--hub-title",
                    "Northstar Deck",
                    "--no-install",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc3.stdout)["hub_title"], "Northstar Deck")
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(INIT_SCRIPT),
                    "--foundry-root",
                    str(foundry),
                    "--apply",
                    "--no-install",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            cfg_final = json.loads((foundry / "foundry.config.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg_final["hub_title"], "Northstar Deck")


if __name__ == "__main__":
    unittest.main()
