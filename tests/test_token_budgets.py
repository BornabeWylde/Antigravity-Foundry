import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INIT_SCRIPT = REPO_ROOT / "scripts" / "init-render.py"
AGENTS_DIR = REPO_ROOT / ".agents" if (REPO_ROOT / ".agents").is_dir() else (REPO_ROOT / "agents")


def _parse_yaml_description(text: str) -> str:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", text, re.S)
    if not match:
        return ""
    lines = match.group(1).splitlines()
    for idx, line in enumerate(lines):
        if line.startswith("description:"):
            val = line[len("description:") :].strip()
            if val in (">-", ">", "|", "|-"):
                parts: list[str] = []
                for sub in lines[idx + 1 :]:
                    if sub.startswith("  ") or sub == "":
                        parts.append(sub.strip())
                    else:
                        break
                joiner = " " if val.startswith(">") else "\n"
                return joiner.join(p for p in parts if p).strip()
            return val.strip("\"'")
    return ""


class TestPhase7TokenBudgetsAndContracts(unittest.TestCase):
    def test_manage_retired_and_mission_control_present(self) -> None:
        self.assertFalse((AGENTS_DIR / "skills" / "manage").exists())
        mc_skill = AGENTS_DIR / "skills" / "mission-control" / "SKILL.md"
        mc_ref = AGENTS_DIR / "skills" / "mission-control" / "references" / "portfolio-and-pulse.md"
        self.assertTrue(mc_skill.is_file())
        self.assertTrue(mc_ref.is_file())

        banned_re = re.compile(r"(/manage\b|skills/manage|📊\s*Studio\s*PM)")
        for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
            dirnames[:] = [
                d
                for d in dirnames
                if d not in {".git", "__pycache__", ".Development", "tests"}
            ]
            for fname in filenames:
                fpath = Path(dirpath) / fname
                if fpath.suffix not in {".md", ".tmpl", ".py", ".json", ".html"}:
                    continue
                if fname == "upgrade-foundry.py":
                    continue
                txt = fpath.read_text(encoding="utf-8", errors="replace")
                self.assertIsNone(
                    banned_re.search(txt),
                    msg=f"Stale /manage or Studio PM reference in {fpath.relative_to(REPO_ROOT)}",
                )

        mcp_html = REPO_ROOT / "standards" / "template" / "mcp" / "mission_control_app.html"
        if mcp_html.is_file():
            self.assertIn(
                "Off (Right Side Panel only) · opt in via /mission-control or foundry.config.json",
                mcp_html.read_text(encoding="utf-8"),
            )

    def test_hard_meta_airlock_and_progressive_autospawn_contracts(self) -> None:
        init_txt = (AGENTS_DIR / "skills" / "init" / "SKILL.md").read_text(encoding="utf-8")
        bs_txt = (AGENTS_DIR / "skills" / "brainstorm" / "SKILL.md").read_text(encoding="utf-8")
        mc_txt = (AGENTS_DIR / "skills" / "mission-control" / "SKILL.md").read_text(encoding="utf-8")
        meta_txt = (AGENTS_DIR / "skills" / "meta" / "SKILL.md").read_text(encoding="utf-8")
        hub_txt = (REPO_ROOT / "standards" / "template" / "skills" / "hub" / "SKILL.md.tmpl").read_text(encoding="utf-8")

        self.assertIn("💡 Brainstorming", init_txt)
        self.assertIn("Do NOT spawn `🛰️ Mission Control` yet", init_txt)

        for token in (
            "📐 Forge: <ProjectName>",
            "transcript.jsonl",
            "archive",
            "delete",
            "🛰️ Mission Control",
            "/hub",
            "Ideas.md",
            "✅ Brainstorm — <ProjectName>",
            "very last line",
        ):
            self.assertIn(token, bs_txt, msg=f"Missing progressive lifecycle token in brainstorm: {token}")

        for label, txt in (("brainstorm", bs_txt), ("mission-control", mc_txt), ("hub", hub_txt), ("meta", meta_txt)):
            self.assertIn("NEVER", txt, msg=f"Missing Hard /meta Airlock in {label}")
            self.assertIn("🛠️ Meta", txt, msg=f"Missing disposable 🛠️ Meta worker in {label}")

        for label, txt in (("mission-control", mc_txt), ("hub", hub_txt)):
            self.assertIn("Advance & Archive Rhythm", txt, msg=f"Missing Advance & Archive Rhythm in {label}")
            self.assertIn("very last line", txt, msg=f"Missing Trailing Slash-Command Rule in {label}")

        # Plan-agnostic model spawning (--model auto, zero hardcoded gemini-4-* IDs in skills/templates)
        for label, txt in (
            ("init", init_txt),
            ("brainstorm", bs_txt),
            ("mission-control", mc_txt),
            ("meta", meta_txt),
            ("hub", hub_txt),
        ):
            self.assertIn("--model auto", txt, msg=f"Missing plan-agnostic --model auto in {label}")
            self.assertIsNone(re.search(r"gemini-4-", txt, re.I), msg=f"Hardcoded gemini-4-* ID in {label}")

        # Shared-Kit Rule-of-Two & /hub boundary guardrail
        np_txt = (AGENTS_DIR / "skills" / "newproject" / "SKILL.md").read_text(encoding="utf-8")
        for label, txt in (("brainstorm", bs_txt), ("newproject", np_txt), ("hub", hub_txt)):
            self.assertIn("Rule-of-Two", txt, msg=f"Missing Shared-Kit Rule-of-Two in {label}")
            self.assertIn("-kit-", txt, msg=f"Missing <studio_slug>-kit-<lang> pattern in {label}")

    def test_always_on_token_budgets_and_visual_joy_preserved(self) -> None:
        agent_md = AGENTS_DIR / "rules" / "agent.md"
        self.assertLessEqual(len(agent_md.read_bytes()), 3500, msg="Foundry agent.md exceeds 3,500 B budget")

        # Every SKILL.md and SKILL.md.tmpl must have description <= 200 B and total <= 10,500 B
        skill_paths = sorted(
            list((AGENTS_DIR / "skills").glob("*/SKILL.md"))
            + list((REPO_ROOT / "standards" / "template" / "skills").glob("*/SKILL.md.tmpl"))
            + list((REPO_ROOT / "templates" / "common" / "skills").glob("*/SKILL.md"))
            + list((REPO_ROOT / "templates" / "stacks").glob("*/SKILL.md"))
        )
        self.assertGreaterEqual(len(skill_paths), 20)
        for sp in skill_paths:
            raw = sp.read_bytes()
            self.assertLessEqual(len(raw), 10500, msg=f"{sp.relative_to(REPO_ROOT)} exceeds 10,500 B body cap")
            desc = _parse_yaml_description(raw.decode("utf-8"))
            self.assertTrue(desc, msg=f"Missing YAML description in {sp.relative_to(REPO_ROOT)}")
            expanded = desc.replace("{{STUDIO_NAME}}", "Northstar Studio").replace("{{PROJECT_NAME}}", "SampleApp")
            self.assertLessEqual(
                len(expanded.encode("utf-8")),
                200,
                msg=f"Description > 200 B ({len(expanded.encode('utf-8'))} B) in {sp.relative_to(REPO_ROOT)}",
            )

        # Verify on-demand references/ sub-files exist for split skills
        self.assertTrue((AGENTS_DIR / "skills" / "newproject" / "references" / "reforge-and-unknown-stacks.md").is_file())
        self.assertTrue((AGENTS_DIR / "skills" / "newproject" / "references" / "scaffold-and-handoff.md").is_file())

        # Render public AGENTS.md across guided/senior x structured/vibe and enforce <= 16,000 B + visual joy
        for exp in ("guided", "senior"):
            for guard in ("structured", "vibe"):
                with tempfile.TemporaryDirectory() as tmp:
                    foundry = Path(tmp) / "Foundry"
                    for rel in ("registry/ecosystem.md",):
                        src = REPO_ROOT / rel
                        dst = foundry / rel
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(src, dst)
                    hooks_src = AGENTS_DIR / "hooks.json"
                    (foundry / ".agents").mkdir(parents=True, exist_ok=True)
                    shutil.copy2(hooks_src, foundry / ".agents" / "hooks.json")
                    if (REPO_ROOT / "templates" / "common" / "hooks" / "hooks.json.tmpl").is_file():
                        (foundry / "templates" / "common" / "hooks").mkdir(parents=True, exist_ok=True)
                        shutil.copy2(
                            REPO_ROOT / "templates" / "common" / "hooks" / "hooks.json.tmpl",
                            foundry / "templates" / "common" / "hooks" / "hooks.json.tmpl",
                        )
                    shutil.copytree(REPO_ROOT / "standards" / "template", foundry / "standards" / "template")

                    answers = Path(tmp) / "answers.json"
                    answers.write_text(
                        json.dumps(
                            {
                                "studio_name": "Northstar Studio",
                                "author_name": "Alex",
                                "projects_root": str(Path(tmp) / "Projects"),
                                "guardrail_style": guard,
                                "experience_level": exp,
                                "visual_style": "native-clean",
                                "python_cmd": "py -3",
                                "import_projects": [
                                    {"name": "AlphaApp", "archetype": "web-ts", "stack": "TypeScript", "license": "MIT"},
                                    {"name": "BetaDaemon", "archetype": "rust-cli-daemon", "stack": "Rust", "license": "GPLv3"},
                                ],
                            }
                        ),
                        encoding="utf-8",
                    )
                    subprocess.run(
                        [
                            sys.executable,
                            "-B",
                            str(INIT_SCRIPT),
                            "--foundry-root",
                            str(foundry),
                            "--apply",
                            "--answers-json",
                            str(answers),
                            "--no-install",
                        ],
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    pdir = foundry / "standards" / "northstar-studio-standards"
                    agents_bytes = (pdir / "rules" / "AGENTS.md").read_bytes()
                    self.assertLessEqual(
                        len(agents_bytes),
                        16000,
                        msg=f"Rendered public AGENTS.md ({exp}/{guard}) is {len(agents_bytes)} B (> 16,000 B cap)",
                    )
                    agents_txt = agents_bytes.decode("utf-8")
                    for visual_token in (
                        "## 💻",
                        "## 🔍",
                        "## 🧱",
                        "## 🗺️",
                        "[Stage:",
                        "[!IMPORTANT]",
                        "[!TIP]",
                        "generative_ui",
                        "Co-Designer Elevation",
                        "Smart-Defaults",
                        "analogies",
                        "very last line",
                    ):
                        self.assertIn(visual_token, agents_txt, msg=f"Stripped visual/human token: {visual_token}")

                    if (pdir / "mcp_config.json").is_file():
                        mcp_cfg = json.loads((pdir / "mcp_config.json").read_text(encoding="utf-8"))
                        srv = mcp_cfg["mcpServers"]["mission-control"]
                        self.assertEqual(srv["command"], "py")
                        self.assertEqual(srv["args"][0], "-3")

    def test_honest_disclaimers_and_v1_defaults(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        for required in (
            "What This Is (and Isn't)",
            "Opinionated & Not for Everyone",
            "Human-in-the-Loop",
            "/uninstall",
            "16,000 B",
            "200 B",
            "3,500 B",
            "not affiliated with, endorsed by, or sponsored by Google",
            "foundry.config.json",
            "registry/ecosystem.md",
            ".Development/",
        ):
            self.assertIn(required, readme, msg=f"Missing README disclaimer/migration token: {required}")

        cfg_ex = json.loads((REPO_ROOT / "foundry.config.example.json").read_text(encoding="utf-8"))
        self.assertIs(cfg_ex.get("sidebar_dashboard_shortcut"), False)
        self.assertIn("_Legacy", cfg_ex.get("ignored_project_dirs", []))

        changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [1.0.0]", changelog)
        self.assertNotIn("## [0.2.0]", changelog)
        self.assertNotIn("## [0.1.", changelog)

        ptmpl = json.loads((REPO_ROOT / "standards" / "template" / "plugin.json.tmpl").read_text(encoding="utf-8"))
        self.assertEqual(ptmpl["version"], "1.0.0")


if __name__ == "__main__":
    unittest.main()
