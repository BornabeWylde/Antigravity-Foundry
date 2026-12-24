import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DANGEROUS_GIT = REPO_ROOT / ".agents" / "hooks" / "dangerous-git.py"
SCAN_SECRETS = REPO_ROOT / ".agents" / "hooks" / "scan-secrets-edit.py"


def _run_hook(script: Path, payload: dict[str, Any]) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, "-B", str(script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout.strip())


class TestHooks(unittest.TestCase):
    def test_dangerous_git_blocks_catastrophic_deletes(self) -> None:
        for cmd in (
            "rm -rf /",
            "rm -r -f ~",
            "Remove-Item -Recurse -Force C:\\",
            "rd /s /q C:\\",
        ):
            res = _run_hook(DANGEROUS_GIT, {"toolCall": {"args": {"CommandLine": cmd}}})
            self.assertEqual(res["decision"], "deny", msg=cmd)

    def test_dangerous_git_allows_safe_subdir_deletes(self) -> None:
        for cmd in ("rm -rf ./dist", "Remove-Item -Recurse -Force ./build", "rd /s /q dist"):
            res = _run_hook(DANGEROUS_GIT, {"toolCall": {"args": {"CommandLine": cmd}}})
            self.assertEqual(res["decision"], "allow", msg=cmd)

    def test_dangerous_git_blocks_env_reads_and_allows_example(self) -> None:
        for cmd in ("cat .env", "type C:\\app\\.env", "Get-Content .env"):
            res = _run_hook(DANGEROUS_GIT, {"toolCall": {"args": {"CommandLine": cmd}}})
            self.assertEqual(res["decision"], "deny", msg=cmd)
        ok = _run_hook(DANGEROUS_GIT, {"toolCall": {"args": {"CommandLine": "cat .env.example"}}})
        self.assertEqual(ok["decision"], "allow")

    def test_dangerous_git_agents_staging_only_in_public_foundry(self) -> None:
        with tempfile.TemporaryDirectory() as child_tmp, tempfile.TemporaryDirectory() as pub_tmp:
            (Path(pub_tmp) / "foundry.config.example.json").write_text("{}\n", encoding="utf-8")
            child_res = _run_hook(
                DANGEROUS_GIT,
                {"cwd": child_tmp, "toolCall": {"args": {"CommandLine": "git add .agents/rules/agent.md"}}},
            )
            self.assertEqual(child_res["decision"], "deny")

            pub_res = _run_hook(
                DANGEROUS_GIT,
                {"cwd": pub_tmp, "toolCall": {"args": {"CommandLine": "git add .agents/rules/agent.md"}}},
            )
            self.assertEqual(pub_res["decision"], "allow")

            still_blocked = _run_hook(
                DANGEROUS_GIT,
                {"cwd": pub_tmp, "toolCall": {"args": {"CommandLine": "git add foundry.config.json"}}},
            )
            self.assertEqual(still_blocked["decision"], "deny")

    def test_dangerous_git_blocks_git_dash_c_add_bypasses(self) -> None:
        with tempfile.TemporaryDirectory() as child_tmp, tempfile.TemporaryDirectory() as pub_tmp:
            (Path(pub_tmp) / "foundry.config.example.json").write_text("{}\n", encoding="utf-8")
            for cmd in (
                "git -C /tmp/repo add .env",
                "git -C /tmp/repo add .Development/TODO.md",
                f"git -C {child_tmp} add .agents/rules/agent.md",
            ):
                res = _run_hook(DANGEROUS_GIT, {"cwd": pub_tmp, "toolCall": {"args": {"CommandLine": cmd}}})
                self.assertEqual(res["decision"], "deny", msg=cmd)

            force_res = _run_hook(
                DANGEROUS_GIT,
                {"cwd": pub_tmp, "toolCall": {"args": {"CommandLine": "git -C /tmp/repo add -f foo.txt"}}},
            )
            self.assertEqual(force_res["decision"], "force_ask")

            msg_ok = _run_hook(
                DANGEROUS_GIT,
                {"cwd": pub_tmp, "toolCall": {"args": {"CommandLine": 'git commit -m "add .env docs"'}}},
            )
            self.assertEqual(msg_ok["decision"], "allow")

    def test_dangerous_git_force_ask_and_bypass_sandbox(self) -> None:
        force_res = _run_hook(DANGEROUS_GIT, {"toolCall": {"args": {"CommandLine": "git push --force origin main"}}})
        self.assertEqual(force_res["decision"], "force_ask")

        ask_res = _run_hook(
            DANGEROUS_GIT,
            {"toolCall": {"args": {"CommandLine": "git status", "BypassSandbox": True}}},
        )
        self.assertEqual(ask_res["decision"], "ask")

    def test_scan_secrets_detects_tokens_and_handles_windows_paths(self) -> None:
        fake_sk = "sk-" + "x" * 24
        hit = _run_hook(
            SCAN_SECRETS,
            {
                "toolCall": {
                    "args": {
                        "Path": "C:\\repo\\src\\config.ts",
                        "Edits": [{"Replacement": f'const key = "{fake_sk}";'}],
                    }
                }
            },
        )
        self.assertEqual(hit["decision"], "force_ask")

        env_allow = _run_hook(
            SCAN_SECRETS,
            {
                "toolCall": {
                    "args": {
                        "Path": "C:\\repo\\.env",
                        "Content": f"API_KEY={fake_sk}\n",
                    }
                }
            },
        )
        self.assertEqual(env_allow["decision"], "allow")


if __name__ == "__main__":
    unittest.main()
