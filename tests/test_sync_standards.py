import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SYNC_SCRIPT = REPO_ROOT / "scripts" / "sync-global-standards.py"


class TestSyncStandards(unittest.TestCase):
    def _setup_plugin(self, foundry: Path, plugins_dir: Path, agents_text: str) -> None:
        plugin_name = "demo-standards"
        foundry.mkdir(parents=True, exist_ok=True)
        (foundry / "foundry.config.json").write_text(
            json.dumps(
                {
                    "standards_plugin_name": plugin_name,
                    "plugins_dir": str(plugins_dir),
                }
            ),
            encoding="utf-8",
        )
        src = foundry / "standards" / plugin_name
        (src / "rules").mkdir(parents=True)
        (src / "skills" / "kickoff").mkdir(parents=True)
        (src / "plugin.json").write_text(
            json.dumps({"name": plugin_name, "version": "0.1.0"}),
            encoding="utf-8",
        )
        (src / "rules" / "AGENTS.md").write_text(agents_text, encoding="utf-8")
        (src / "skills" / "kickoff" / "SKILL.md").write_text("---\nname: kickoff\ndescription: test\n---\n", encoding="utf-8")

    def test_sync_parity_check_and_stale_skill_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            self._setup_plugin(foundry, plugins, "# Demo Standards\n")

            proc = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("OK: Synced demo-standards", proc.stdout)

            stale = plugins / "demo-standards" / "skills" / "obsolete" / "SKILL.md"
            stale.parent.mkdir(parents=True)
            stale.write_text("stale", encoding="utf-8")

            drift = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry), "--check"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(drift.returncode, 1)

            subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertFalse(stale.exists())

            ok = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry), "--check"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(ok.returncode, 0)

    def test_rejects_oversized_agents_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            self._setup_plugin(foundry, plugins, "x" * 24001)
            proc = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("24000", proc.stderr)

    def test_refreshes_ecosystem_matrix_from_registry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            initial_agents = (
                "# Demo Standards\n\n"
                "## 🗺️ 4. Studio Ecosystem & Compatibility Matrix\n\n"
                "| Project | Role | License | Shared Touchpoints |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| *(none yet)* | Run `/newproject` | — | — |\n"
            )
            self._setup_plugin(foundry, plugins, initial_agents)
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text(
                "## 🏛️ Active Projects\n\n"
                "| Project | Archetype & Stack | License | Target Platforms | Distribution | Role |\n"
                "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
                "| **`DemoApp`** | `python-app` (Python) | **MIT** | Cross-OS | GH | CLI tool |\n",
                encoding="utf-8",
            )

            subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )

            src_agents = (foundry / "standards" / "demo-standards" / "rules" / "AGENTS.md").read_text(encoding="utf-8")
            dst_agents = (plugins / "demo-standards" / "rules" / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("DemoApp", src_agents)
            self.assertIn("DemoApp", dst_agents)
            self.assertEqual(src_agents, dst_agents)

    def test_removed_source_skills_detected_and_cleaned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            self._setup_plugin(foundry, plugins, "# Demo Standards\n")
            subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )
            dst = plugins / "demo-standards"
            self.assertTrue((dst / "skills" / "kickoff" / "SKILL.md").is_file())

            shutil.rmtree(foundry / "standards" / "demo-standards" / "skills")
            check = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry), "--check"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(check.returncode, 1)
            self.assertIn("extra:skills/kickoff/SKILL.md", check.stderr)

            subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertFalse((dst / "skills").exists())
            self.assertFalse((dst / ".skills.staging").exists())
            self.assertFalse((dst / ".skills.old").exists())

    def test_preserves_crlf_bytes_across_atomic_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            self._setup_plugin(foundry, plugins, "# Demo\n")
            crlf_bytes = b"# Demo Standards\r\nLine 2\r\n"
            (foundry / "standards" / "demo-standards" / "rules" / "AGENTS.md").write_bytes(crlf_bytes)

            subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )
            dst_agents = plugins / "demo-standards" / "rules" / "AGENTS.md"
            self.assertEqual(dst_agents.read_bytes(), crlf_bytes)

            check = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry), "--check"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(check.returncode, 0, msg=check.stderr)

    def test_skips_sync_when_scope_is_projects_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            self._setup_plugin(foundry, plugins, "# Demo Standards\n")
            cfg_path = foundry / "foundry.config.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["standards_scope"] = "projects-only"
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("SKIPPED: demo-standards", proc.stdout)
            self.assertFalse((plugins / "demo-standards").exists())

    def test_uninstall_removes_only_own_plugin_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            foundry = Path(tmp) / "Foundry"
            plugins = Path(tmp) / "plugins"
            self._setup_plugin(foundry, plugins, "# Demo Standards\n")
            sibling = plugins / "other-plugin"
            sibling.mkdir(parents=True)
            sibling_manifest = sibling / "plugin.json"
            sibling_manifest.write_text('{"name":"other-plugin"}\n', encoding="utf-8")

            subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry)],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue((plugins / "demo-standards").is_dir())

            rm1 = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry), "--uninstall"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("OK: Uninstalled demo-standards", rm1.stdout)
            self.assertFalse((plugins / "demo-standards").exists())
            self.assertTrue(sibling_manifest.is_file())
            self.assertEqual(sibling_manifest.read_text(encoding="utf-8"), '{"name":"other-plugin"}\n')

            rm2 = subprocess.run(
                [sys.executable, "-B", str(SYNC_SCRIPT), "--foundry-root", str(foundry), "--uninstall"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("nothing to remove", rm2.stdout)


if __name__ == "__main__":
    unittest.main()
