import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CHECK_MOD = _load_module("check_sanitized", REPO_ROOT / "scripts" / "check-sanitized.py")


class TestCheckSanitized(unittest.TestCase):
    def test_repo_passes_default_checks(self) -> None:
        findings = CHECK_MOD.scan_tree(REPO_ROOT)
        self.assertEqual(findings, [], msg="\n".join(findings))

    def test_detects_policy_and_allowed_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as ptmp:
            root = Path(tmp)
            (root / "LICENSE").write_text("MIT License\nAuthor: SampleAuthor\n", encoding="utf-8")
            (root / "README.md").write_text("Hello world\n", encoding="utf-8")
            (root / "notes.md").write_text("Leaked SampleAuthor reference\n", encoding="utf-8")
            policy = Path(ptmp) / "policy.json"
            policy.write_text(
                json.dumps(
                    {
                        "rules": [
                            {
                                "label": "author-only-root",
                                "pattern": r"sampleauthor",
                                "allowed_paths": ["LICENSE", "README.md"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            findings = CHECK_MOD.scan_tree(root, policy_path=policy)
            self.assertEqual(len(findings), 1)
            self.assertIn("notes.md", findings[0])

    def test_detects_deny_term_and_personal_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_linux = "/ho" + "me/jdoe/file"
            bad_mac = "/Us" + "ers/jdoe/file"
            bad_win = "C:\\Us" + "ers\\jdoe\\file"
            (root / "bad.txt").write_text(
                f"secret-codename\n{bad_linux}\n{bad_mac}\n{bad_win}\n",
                encoding="utf-8",
            )
            (root / "ok.txt").write_text(
                "/home/<user>/file\n/Users/alice/file\nC:\\Users\\<user>\\file\n",
                encoding="utf-8",
            )
            findings = CHECK_MOD.scan_tree(root, deny_terms=["secret-codename"])
            self.assertEqual(len(findings), 4, msg="\n".join(findings))

    def test_detects_forbidden_files_secrets_and_bad_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("FOO=bar\n", encoding="utf-8")
            (root / "foundry.config.json").write_text("{}\n", encoding="utf-8")
            (root / "broken.json").write_text("{bad json", encoding="utf-8")
            fake_tok = "ghp_" + "A" * 24
            (root / "leak.txt").write_text(f"token={fake_tok}\n", encoding="utf-8")
            findings = CHECK_MOD.scan_tree(root)
            self.assertTrue(any(".env" in f for f in findings))
            self.assertTrue(any("foundry.config.json" in f for f in findings))
            self.assertTrue(any("invalid JSON" in f for f in findings))
            self.assertTrue(any("possible secret" in f for f in findings))

    def test_user_mode_allows_initialized_local_files_but_catches_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "foundry.config.json").write_text("{}\n", encoding="utf-8")
            (root / "QUICKSTART.md").write_text("# Quickstart\n", encoding="utf-8")
            (root / ".Development").mkdir()
            (root / ".Development" / "TODO.md").write_text("- [ ] item\n", encoding="utf-8")
            rendered = root / "standards" / "acme-standards" / "rules" / "AGENTS.md"
            rendered.parent.mkdir(parents=True)
            user_home = "/ho" + "me/jdoe/Projects"
            rendered.write_text(f"# Acme\nProjects: {user_home}\n", encoding="utf-8")

            ok_findings = CHECK_MOD.scan_tree(root, user_mode=True)
            self.assertEqual(ok_findings, [], msg="\n".join(ok_findings))

            (root / ".env").write_text("SECRET=1\n", encoding="utf-8")
            fake_tok = "ghp_" + "B" * 24
            (root / "notes.md").write_text(f"token={fake_tok}\n", encoding="utf-8")
            bad_findings = CHECK_MOD.scan_tree(root, user_mode=True)
            self.assertTrue(any(".env" in f for f in bad_findings))
            self.assertTrue(any("possible secret" in f for f in bad_findings))


if __name__ == "__main__":
    unittest.main()
