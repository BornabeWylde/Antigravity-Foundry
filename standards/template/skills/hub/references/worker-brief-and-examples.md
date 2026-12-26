# Canonical 4-Block Worker Brief & `/hub` Few-Shot Examples

Studio-neutral reference loaded on demand (`0` always-on tokens) by `/hub` and `/mission-control` to keep Project Hub pulses crisp and worker/subagent handoffs deterministic across all model tiers.

## 1. Project Hub Pulse Output (4-Line Shape)
```markdown
[Stage: Manage | Mode: hub]

**`<ProjectEmoji> <Project>: v0.2.0`** is clean on `main` (`0` running workers, `HANDOFF.md` clear — **Layer Gate: OPEN for Layer 2**).
| Open `TODO` | `Bugs` (`Crit/High`) | `Friction` | `Debt` | Recommended Next Vertical Slice |
| :---: | :---: | :---: | :---: | :--- |
| **2** | **0 (0)** | **0** | **1** | **Layer 2:** Wire atomic config recovery + unit tests before UI settings |
Shall we scope **Layer 2** right here in this Hub?
```
*(After Layer `N` verifies & Desk v2 ledgers sync, close with a crisp 1-line check-in — e.g. `Layer 1 is ✅ — reply "Start Layer 2" when ready.` — never a self-copy-paste prompt or stale standalone-Startup-chat rename notice.)*

## 2. Canonical 4-Block Worker / Subagent Brief Template
Use for `hub_layer_builder` subagents (omit trailing `/command`), disposable `🛠️ Meta (<Project>): <Scope>` sidebar chats (e.g., `🛠️ Meta (<Project>): vX.Y.Z Upgrade`), and `"check <Project>"` copy-paste prompts (place the executable `/command` **alone on the very last line** ONLY when intending to invoke that skill; for proposal-only or conversational follow-ups, use plain English like "hold for approval" so pasting never auto-triggers a skill pill):

```text
Goal: <1-2 sentence vertical-layer objective and user-visible outcome>.
Read First: .agents/rules/agent.md, declared `stack-*` skill(s), and <.Development/03-Planning/HANDOFF.md or Legacy-Lessons.md if present>.
Airlocks / Stop-Gate: Approved files ONLY (<exact paths>); zero `.agents/`/`.vscode/` edits; zero cross-repo writes or Foundry access; respect Shared-Kit Rule-of-Two and closed-source private-repo airlocks.
Done When: <Exact sandboxed Tier 1 fmt/lint/test + Tier 2 read-only `--diagnostics` commands pass with 0 warnings and zero unredacted leaks; return concise diff + verification summary without committing>.
/<command>
```

## 3. Archetype Emoji Fallback Table (When `agent.md` Omits `Emoji:`)
`🖥️` `rust-gtk4` · `🦀` `rust-cli-daemon` · `🧩` `gnome-shell-gjs` · `🌐` `web-ts` · `🧭` `browser-extension` · `🐍` `python-app` · `🐹` `go-app` · `🪟` `cross-platform-desktop` · `🤖` `android-kotlin` · `📱` `mobile-cross-platform` · `🎮` `godot-game` · `🌙` `lua-addon-mod` · `💠` `csharp-dotnet` · `⚙️` `cpp-native` · `☕` `java-mod-jvm` · `🏗️` `infra-iac` · `🔌` `agy-plugin-mcp` · `📦` default.

