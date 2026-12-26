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
            mcp_html_txt = mcp_html.read_text(encoding="utf-8")
            self.assertIn(
                "Off (Right Side Panel only) · opt in via /mission-control or foundry.config.json",
                mcp_html_txt,
            )
            self.assertIn("color-scheme: dark;", mcp_html_txt)
            self.assertIn("select option, select optgroup", mcp_html_txt)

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
            "Rename-Only",
            "delete",
            "🛰️ Mission Control",
            "/hub",
            "Ideas.md",
            "✅ Brainstorm: <Project>",
            "very last line",
            "<ProjectEmoji>",
            "3-Room Strict Redirect Contract",
            "One-Decision-Per-Turn",
            "zero existing features",
        ):
            self.assertIn(token, bs_txt, msg=f"Missing progressive lifecycle token in brainstorm: {token}")

        pin_cmd_re = re.compile(r"\b(?:create|update)\b[^`\n]*\s--pin\b")
        for label, txt in (
            ("init", init_txt),
            ("brainstorm", bs_txt),
            ("mission-control", mc_txt),
            ("meta", meta_txt),
            ("hub", hub_txt),
        ):
            self.assertIsNone(pin_cmd_re.search(txt), msg=f"Stale --pin CLI flag in {label}")

        for tok in ("hub_layer_builder", "invoke_subagent", "send_message", "<ProjectEmoji> <Project>: vX.Y.Z"):
            self.assertIn(tok, hub_txt, msg=f"Missing Single-Chat Hub token in hub: {tok}")
        self.assertIn("touchpoints_ctl.py", mc_txt)
        self.assertIn("🛠️ Meta: Foundry vX.Y", meta_txt)
        self.assertIn("Auto Pin: Off", init_txt)

        for label, txt in (("brainstorm", bs_txt), ("mission-control", mc_txt), ("hub", hub_txt), ("meta", meta_txt)):
            self.assertIn("NEVER", txt, msg=f"Missing Hard /meta Airlock in {label}")
            self.assertIn("🛠️ Meta", txt, msg=f"Missing disposable 🛠️ Meta worker in {label}")

        for label, txt in (("mission-control", mc_txt), ("hub", hub_txt)):
            self.assertIn("Advance & Rename Rhythm", txt, msg=f"Missing Advance & Rename Rhythm in {label}")
            self.assertIn("very last line", txt, msg=f"Missing Trailing Slash-Command Rule in {label}")

        # Rename-Only No-Archive Sidebar Policy: zero agent --archive invocations across workflow skills
        archive_cmd_re = re.compile(r"\b(?:update|complete)\b[^`\n]*\s--archive\b")
        for label, txt in (
            ("brainstorm", bs_txt),
            ("mission-control", mc_txt),
            ("meta", meta_txt),
            ("hub", hub_txt),
        ):
            self.assertIsNone(archive_cmd_re.search(txt), msg=f"Stale --archive CLI flag in {label}")
            self.assertIn("auto-archive", txt.lower(), msg=f"Missing Rename-Only no-archive guard in {label}")
            self.assertIn("rename-only", txt.lower(), msg=f"Missing Rename-Only sidebar label in {label}")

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

        # Shared-Kit Rule-of-Two, App #1 migration handoff & /hub boundary guardrail
        np_txt = (AGENTS_DIR / "skills" / "newproject" / "SKILL.md").read_text(encoding="utf-8")
        for label, txt in (("brainstorm", bs_txt), ("newproject", np_txt), ("hub", hub_txt)):
            self.assertIn("Rule-of-Two", txt, msg=f"Missing Shared-Kit Rule-of-Two in {label}")
            self.assertIn("-kit-", txt, msg=f"Missing <studio_slug>-kit-<lang> pattern in {label}")
            self.assertIn("App #1 migration handoff", txt, msg=f"Missing App #1 migration handoff in {label}")
            self.assertIn("Shared Dependencies", txt, msg=f"Missing Shared Dependencies in {label}")
            self.assertIn("/upgrade-project", txt, msg=f"Missing /upgrade-project in {label}")

        # Zero-waste on-demand inspection, opt-in Auto-Watch & sandbox read_file note
        for label, txt in (("brainstorm", bs_txt), ("mission-control", mc_txt), ("hub", hub_txt)):
            self.assertNotIn("DurationSeconds: 30", txt, msg=f"Stale 30s Auto-Watch polling in {label}")
            self.assertNotIn("*/2 * * * *", txt, msg=f"Stale 2m Auto-Watch polling in {label}")
            self.assertIn("read_file(..., StartLine=N)", txt, msg=f"Missing read_file StartLine guidance in {label}")
            self.assertIn("exists=False", txt, msg=f"Missing sandbox isolation note in {label}")
            self.assertIn("BypassSandbox: true", txt, msg=f"Missing BypassSandbox inspect note in {label}")

        # Fail-open RefreshMcpServers RPC hint + version-agnostic init + Foundry Mission Control title
        up_txt = (AGENTS_DIR / "skills" / "upgrade" / "SKILL.md").read_text(encoding="utf-8")
        for label, txt in (("init", init_txt), ("upgrade", up_txt)):
            self.assertIn("RefreshMcpServers", txt, msg=f"Missing RefreshMcpServers hint in {label}")
            self.assertIn("x-codeium-csrf-token", txt, msg=f"Missing CSRF header in {label}")
            self.assertIn("MCP Servers → Refresh", txt, msg=f"Missing UI fallback in {label}")
        self.assertNotIn("v1.0.0", init_txt)
        self.assertIn("# 🛰️ Workflow: Foundry Mission Control (`/mission-control`)", mc_txt)
        self.assertNotIn("# 🛰️ Workflow: Studio Mission Control", mc_txt)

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

                    rendered_plugin = json.loads((pdir / "plugin.json").read_text(encoding="utf-8"))
                    self.assertEqual(rendered_plugin["version"], "1.1.6")
                    self.assertIn("7 Studio Engineering Principles", agents_txt)
                    self.assertIn("Fail-Safe by Default", agents_txt)
                    self.assertIn("Verifiable Before Live", agents_txt)
                    self.assertIn("One-Decision-Per-Turn", agents_txt)
                    self.assertIn("Zero Skips (Consider Every Thought)", agents_txt)
                    self.assertIn("Focus Anchor & Anti-Drift Brake", agents_txt)
                    self.assertIn("On-Demand Only Side Panel", agents_txt)
                    self.assertIn("Public ↔ Public", agents_txt)
                    self.assertIn("zero cross-repo writes", agents_txt)
                    self.assertNotIn("tlog", agents_txt)

                    qs_txt = (foundry / "QUICKSTART.md").read_text(encoding="utf-8")
                    for tab_tok in ("🏠 Overview", "📄 Plans", "📡 Live Radar", "🏥 Host & Standards", "🧭 Guide & Commands"):
                        self.assertIn(tab_tok, qs_txt, msg=f"Missing QUICKSTART 5-tab cockpit intro token: {tab_tok}")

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
            "> [!TIP]",
            "⚡ Quick Start",
            "flowchart LR",
            "Fast / Vibe Mode",
            "Structured Mode",
            "<details>",
            "GPLv3",
            "Scaffold Output Exception",
            "full in-pane rendered plans + Plan History (`/approve` + `Open Raw File`)",
        ):
            self.assertIn(required, readme, msg=f"Missing README disclaimer/front-door token: {required}")
        self.assertNotIn("in-pane plan previews (`Open Plan` + `/approve`)", readme)

        # Quick Start must appear above technical disclaimers for first-10-seconds clarity
        self.assertLess(readme.index("## ⚡ Get Started in 60 Seconds"), readme.index("## 💬 What This Is (and Isn't)"))

        lic_txt = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", lic_txt)
        self.assertIn("Version 3, 29 June 2007", lic_txt)
        self.assertNotIn("Permission is hereby granted, free of charge", lic_txt)

        gif_path = REPO_ROOT / "assets" / "foundry-tour.gif"
        self.assertTrue(gif_path.is_file(), msg="Missing assets/foundry-tour.gif")
        self.assertLess(gif_path.stat().st_size, 409600, msg="assets/foundry-tour.gif exceeds 400 KB budget")

        cfg_ex = json.loads((REPO_ROOT / "foundry.config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg_ex.get("hub_title"), "Studio Hub")
        self.assertIs(cfg_ex.get("sidebar_dashboard_shortcut"), False)
        self.assertIs(cfg_ex.get("auto_open_side_pane"), False)
        self.assertIn("_Legacy", cfg_ex.get("ignored_project_dirs", []))

        mc_skill_pub = (AGENTS_DIR / "skills" / "mission-control" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("auto_open_side_pane", mc_skill_pub)
        self.assertIn("NEVER auto-call `studio_dashboard`", mc_skill_pub)
        self.assertIn("✅ MC #01: <Topic>", mc_skill_pub)
        agents_tmpl = (REPO_ROOT / "standards" / "template" / "rules" / "AGENTS.md.tmpl").read_text(encoding="utf-8")
        self.assertIn("auto-triggers a skill pill", agents_tmpl)
        uiux_tmpl = (REPO_ROOT / "standards" / "template" / "skills" / "ui-ux" / "SKILL.md.tmpl").read_text(encoding="utf-8")
        self.assertIn("UI Copy & Casing Standard", uiux_tmpl)
        self.assertIn("Ctrl+Shift+B", uiux_tmpl)
        hub_tmpl = (REPO_ROOT / "standards" / "template" / "skills" / "hub" / "SKILL.md.tmpl").read_text(encoding="utf-8")
        self.assertIn("NEVER auto-call `studio_dashboard`", hub_tmpl)
        self.assertIn("Crisp 1-Line Layer Close-Out", hub_tmpl)
        np_pub = (AGENTS_DIR / "skills" / "newproject" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`/hub` alone on the very last line", np_pub)
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        try:
            import foundry_lib as pub_foundry_lib
        finally:
            sys.path.pop(0)
        self.assertNotIn("bierner.markdown-preview-github-styles", pub_foundry_lib.UNIVERSAL_VSCODE_EXTENSIONS)

        changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## [1.1.6]", changelog)
        self.assertIn("## [1.1.5]", changelog)
        self.assertIn("## [1.1.4]", changelog)
        self.assertIn("## [1.1.3]", changelog)
        self.assertIn("## [1.1.2]", changelog)
        self.assertIn("## [1.1.1]", changelog)
        self.assertIn("## [1.1.0]", changelog)
        self.assertIn("## [1.0.2]", changelog)
        self.assertIn("## [1.0.1]", changelog)
        self.assertIn("Scaffold Output Exception", changelog)
        self.assertIn("## [1.0.0]", changelog)
        self.assertNotIn("## [0.2.0]", changelog)
        self.assertNotIn("## [0.1.", changelog)

        ptmpl = json.loads((REPO_ROOT / "standards" / "template" / "plugin.json.tmpl").read_text(encoding="utf-8"))
        self.assertEqual(ptmpl["version"], "1.1.6")

        # v1.1.6 public safety-rail & clarity-polish contracts
        for rel in (
            "standards/template/skills/stack-rust-core/SKILL.md.tmpl",
            "standards/template/skills/build-install/SKILL.md.tmpl",
            "standards/template/skills/verify/SKILL.md.tmpl",
        ):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("EVIOCGRAB", txt)
            self.assertIn("_AUTORELEASE_SECS=10", txt)
            self.assertIn("Recovery Command", txt)
            self.assertNotIn("tlog", txt)
        self.assertIn("Pass 4 + Pass 5 `/audit`", hub_tmpl)
        self.assertIn("🛠️ Meta (<Project>):", hub_tmpl)
        up_tmpl = (REPO_ROOT / "standards" / "template" / "skills" / "upgrade-project" / "SKILL.md.tmpl").read_text(
            encoding="utf-8"
        )
        self.assertIn("🛠️ Meta (<Project>): vX.Y.Z Upgrade", up_tmpl)

        # Slice C public contracts: few-shot references, load_or_recover, and 4 native-first upgrades
        self.assertTrue((AGENTS_DIR / "skills" / "init" / "references" / "few-shot-examples.md").is_file())
        self.assertTrue((AGENTS_DIR / "skills" / "brainstorm" / "references" / "few-shot-examples.md").is_file())
        rust_tmpl = (REPO_ROOT / "standards" / "template" / "skills" / "stack-rust-core" / "SKILL.md.tmpl").read_text(
            encoding="utf-8"
        )
        web_tmpl = (REPO_ROOT / "standards" / "template" / "skills" / "stack-web-ts" / "SKILL.md.tmpl").read_text(
            encoding="utf-8"
        )
        kick_tmpl = (REPO_ROOT / "standards" / "template" / "skills" / "kickoff" / "SKILL.md.tmpl").read_text(
            encoding="utf-8"
        )
        self.assertIn("load_or_recover", rust_tmpl)
        self.assertIn("concat!(", rust_tmpl)
        self.assertIn('TypeName="browser"', web_tmpl)
        self.assertIn("a11y-debugging", web_tmpl)
        self.assertIn('TypeName="research"', kick_tmpl)

    def test_v101_cockpit_and_storefront_contracts(self) -> None:
        import importlib.util

        audit_skill = (REPO_ROOT / "standards" / "template" / "skills" / "audit" / "SKILL.md.tmpl").read_text(encoding="utf-8")
        self.assertIn("Quick-Jump nav", audit_skill)
        self.assertIn("<details>", audit_skill)

        # Public audit-portfolio.py non-breaking README polish hints
        audit_script = REPO_ROOT / "scripts" / "audit-portfolio.py"
        spec_a = importlib.util.spec_from_file_location("pub_audit_v101", audit_script)
        assert spec_a is not None and spec_a.loader is not None
        audit_mod = importlib.util.module_from_spec(spec_a)
        spec_a.loader.exec_module(audit_mod)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "SampleApp"
            (proj / ".agents" / "rules").mkdir(parents=True)
            (proj / ".agents" / "rules" / "agent.md").write_text("# Agent\n", encoding="utf-8")
            (proj / ".agents" / "rules" / "architecture.md").write_text("# Arch\n", encoding="utf-8")
            (proj / ".agents" / ".foundry-sync.json").write_text(
                json.dumps({"sync_schema": 2, "agent_schema": 2, "standards_scope": "global", "standards_version": "1.0.1"}),
                encoding="utf-8",
            )
            for sub in ("01-References", "02-Assets", "03-Planning", "04-QA-Triage", "05-Archive"):
                (proj / ".Development" / sub).mkdir(parents=True)
            for led in ("TODO.md", "Bug-Ledger.md", "Friction-Log.md", "Technical-Debt.md"):
                (proj / ".Development" / led).write_text("*(empty)*\n", encoding="utf-8")
            (proj / "README.md").write_text("![CI](flat-square)\n## Diagnostics\n", encoding="utf-8")
            gov = audit_mod.check_governance_and_storefront(proj, is_private=False)
            self.assertTrue(gov["ok"], msg=gov)
            self.assertEqual(len(gov["readme_polish_hints"]), 2)
            (proj / "README.md").write_text(
                "![CI](flat-square)\n> [!TIP]\n> Welcome!\n## Diagnostics\n<details><summary>Build</summary></details>\n",
                encoding="utf-8",
            )
            gov_clean = audit_mod.check_governance_and_storefront(proj, is_private=False)
            self.assertTrue(gov_clean["ok"], msg=gov_clean)
            self.assertEqual(gov_clean["readme_polish_hints"], [])

        # When running in staged/exported repo, test live Mission Control server & radar cache
        mcp_srv_path = REPO_ROOT / "standards" / "template" / "mcp" / "mission_control_server.py"
        if not mcp_srv_path.is_file():
            return

        spec_m = importlib.util.spec_from_file_location("pub_mc_v101", mcp_srv_path)
        assert spec_m is not None and spec_m.loader is not None
        mc_mod = importlib.util.module_from_spec(spec_m)
        spec_m.loader.exec_module(mc_mod)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            projects_root = root / "Projects"
            foundry = projects_root / "Foundry"
            plugin = foundry / "standards" / "studio-standards"
            (plugin / "rules").mkdir(parents=True)
            (plugin / "mcp").mkdir(parents=True)
            (plugin / "plugin.json").write_text(json.dumps({"name": "studio-standards", "version": "1.0.1"}), encoding="utf-8")
            (plugin / "rules" / "AGENTS.md").write_text(f"Maintained in `{foundry}/standards/studio-standards/`.\n", encoding="utf-8")
            (foundry / "registry").mkdir(parents=True)
            (foundry / "registry" / "ecosystem.md").write_text(
                "# Ecosystem\n\n## Active Projects\n"
                "| **`SecretApp`** | Closed | **Private** | App |\n"
                "| **`Foundry`** | Hub | Internal | Host |\n",
                encoding="utf-8",
            )
            (foundry / ".Development").mkdir(parents=True)
            (foundry / ".Development" / "TODO.md").write_text(
                "## 🚀 Now\n- [ ] **Polish UI** — v1.0.1\n## ✅ Done\n- [x] **Bootstrap** — ok\n## 🅿️ Parked\n- [ ] **Later** — cut\n",
                encoding="utf-8",
            )
            (foundry / ".Development" / "Bug-Ledger.md").write_text(
                "- [ ] **Sample bug** — mail alice@example.com\n",
                encoding="utf-8",
            )
            (foundry / ".Development" / "Friction-Log.md").write_text(
                "- [ ] **Sample friction** — minor\n",
                encoding="utf-8",
            )
            (foundry / ".Development" / "Technical-Debt.md").write_text(
                "- [ ] **Sample debt** — minor\n",
                encoding="utf-8",
            )
            sec = projects_root / "SecretApp"
            (sec / ".agents" / "rules").mkdir(parents=True)
            (sec / ".agents" / "rules" / "agent.md").write_text(
                "---\ntrigger: always_on\n---\n- **License:** Strictly Proprietary / Closed-Source\n",
                encoding="utf-8",
            )
            (sec / ".Development").mkdir(parents=True)
            (sec / ".Development" / "TODO.md").write_text(
                "## 🚀 Now\n- [ ] **Private Roadmap Item** — hidden\n## ✅ Done\n- [x] **Done** — ok\n",
                encoding="utf-8",
            )
            (sec / ".Development" / "Bug-Ledger.md").write_text(
                "- [ ] **Private Bug Secret** — hidden\n",
                encoding="utf-8",
            )

            cache_path = root / "foundry-radar-titles.json"
            uid_fnd = "11111111-1111-4111-8111-111111111111"
            uid_sec = "22222222-2222-4222-8222-222222222222"
            cache_path.write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "conversations": {
                            uid_fnd: {"title": "🛰️ Mission Control", "archived": False, "pinned": True, "project_id": "Foundry"},
                            uid_sec: {"title": "🎛️ Hub — SecretApp", "archived": True, "pinned": False, "project_id": ""},
                        },
                    }
                ),
                encoding="utf-8",
            )

            brain = root / "brain"
            for cid, line_txt, plan_body in (
                (uid_fnd, f"Checked {foundry}/README.md and {sec}", "# Public Plan\n- Step 1\n"),
                (uid_sec, "/hub", "# Confidential Plan\n- Secret Step\n"),
            ):
                cdir = brain / cid
                (cdir / ".system_generated" / "logs").mkdir(parents=True)
                (cdir / "implementation_plan_demo.md").write_text(plan_body, encoding="utf-8")
                if cid == uid_fnd:
                    prev_plan = cdir / "implementation_plan_prev.md"
                    prev_plan.write_text("# Earlier Public Plan\n- Old step\n", encoding="utf-8")
                    os.utime(prev_plan, (1700000000.0, 1700000000.0))
                (cdir / ".system_generated" / "logs" / "transcript.jsonl").write_text(
                    json.dumps({"step_index": 0, "type": "PLANNER_RESPONSE", "status": "DONE", "content": line_txt}) + "\n",
                    encoding="utf-8",
                )

            snap = mc_mod.collect_dashboard_snapshot(
                plugin_root=plugin,
                foundry_root=foundry,
                projects_root=projects_root,
                brain_root=brain,
                radar_cache_path=cache_path,
                conversation_id=uid_fnd,
                ls_conversations=None,
            )
            by_id = {c["conversation_id"]: c for c in snap["conversations"]}
            self.assertEqual(by_id[uid_fnd]["title"], "🛰️ Mission Control")
            self.assertFalse(by_id[uid_fnd]["is_private"])
            self.assertIsNotNone(by_id[uid_fnd]["plan_preview"])
            self.assertTrue(by_id[uid_sec]["is_private"])
            self.assertTrue(by_id[uid_sec]["archived"])
            self.assertIsNone(by_id[uid_sec]["plan_preview"])
            self.assertEqual(len(snap["plans"]), 2)
            self.assertEqual(snap["active_plan"]["filename"], "implementation_plan_demo.md")
            self.assertIn("# Public Plan", snap["active_plan"]["content"])
            dumped = json.dumps(snap)
            for secret_tok in ("Confidential Plan", "Private Roadmap Item", "Private Bug Secret", "alice@example.com"):
                self.assertNotIn(secret_tok, dumped)
            by_proj = {p["name"]: p for p in snap["projects"]}
            self.assertEqual(by_proj["Foundry"]["milestones"], {"shipped": 1, "open": 1, "total": 2, "progress_pct": 50.0})
            self.assertIn("[REDACTED_EMAIL]", by_proj["Foundry"]["ledgers"]["bugs"])
            self.assertIn("Sample friction", by_proj["Foundry"]["ledgers"]["friction"])
            self.assertIn("Sample debt", by_proj["Foundry"]["ledgers"]["debt"])
            self.assertEqual(by_proj["SecretApp"]["milestones"], {"shipped": 1, "open": 1, "total": 2, "progress_pct": 50.0})
            self.assertEqual(
                by_proj["SecretApp"]["ledgers"],
                {"todo": "", "bugs": "", "friction": "", "debt": "", "handoff": ""},
            )
            self.assertGreaterEqual(mc_mod.LEDGER_CHAR_CAP, 20000)
            self.assertIn("guide", mc_mod.VALID_TABS)
            self.assertEqual(snap["identity"]["hub_title"], "Studio Hub")
            self.assertEqual(snap["identity"]["mode"], "foundry")


if __name__ == "__main__":
    unittest.main()
