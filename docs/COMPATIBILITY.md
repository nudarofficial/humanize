# Compatibility

Humanize is a plain [Agent Skills](https://agentskills.io/specification) folder: `SKILL.md` with only the spec's frontmatter fields (`name`, `description`, `license`, `compatibility`, `metadata`), plus `references/`, `examples/` and an optional Python 3 checker with no dependencies. It has no agent-specific fields, hooks or tools, so it should run unchanged in any agent that reads `SKILL.md`. That is an expectation from the format, not a result: only Claude Code has been run with a live model (see below).

This page separates what was tested from what was only checked against documentation. Last checked: 14 December 2026, Humanize 1.6.1 (functional runs used 1.6.0; 1.6.1 changes one sentence of review formatting and adds a checker flag). The Claude Code runs of Humanize 1.7.0 on 19 and 20 December 2026 are recorded in the last row of the functional table and in validation-1.7.0.md.

## Install and loading tests

Each agent's own CLI was installed from npm in a clean home folder, the skill was installed, and the agent was asked to list its skills (or render its skill prompt). No agent was signed in, so these tests cover discovery and loading, not a live model run.

| Agent | Version tested | Install used | Result |
| --- | --- | --- | --- |
| Claude Code | 2.1.337 | `claude plugin validate .` on the repository; `npx skills add` linked into `~/.claude/skills` | Plugin and marketplace manifests pass with no warnings; skill exposed as `humanize:humanize` |
| OpenAI Codex CLI | 0.174.0 | `npx skills add nudarofficial/humanize -g -a codex` (from GitHub) | `codex debug prompt-input` lists `humanize` with its description and SKILL.md path |
| GitHub Copilot CLI | 1.0.121 | `npx skills add` into `~/.agents/skills` | `copilot skill list` shows `humanize` under personal skills |
| Gemini CLI | 0.72.0 | `gemini skills install https://github.com/nudarofficial/humanize --path skills/humanize` | Installs to `~/.gemini/skills/humanize`; `gemini skills list` shows it enabled |
| OpenCode | 1.19.6 | `npx skills add nudarofficial/humanize -g -a opencode` (from GitHub) | `opencode debug skill` returns the skill with its full content |
| skills CLI | 1.10.1 | `npx skills add nudarofficial/humanize` | Installs for Claude Code, Codex, Copilot, Grok Build (Cursor), Gemini CLI and OpenCode in one step |

The checker was also run from a copy of the skill in each documented folder, and under a cp1252 console encoding (as on many Windows setups), in `tests/test_compat.py`.

## Functional tests (real tasks)

The kit in tests/functional runs ten tasks in each agent's own CLI: rewrites in English, Spanish and Chinese, reviews of AI-written text (false negatives) and of plain text (false positives) in each language, and an email with a code block. tests/functional/grade.py checks facts kept, invented numbers, AI patterns left, code left untouched and quoted phrases; every answer is also read by hand. The hand reading found answers that departed from the skill's review format (a heading, bold labels, a table), and the grader does not check that format.

| Agent | Version | Machine | Result |
| --- | --- | --- | --- |
| Claude Code | 2.1.336, model claude-opus-5-5 | Windows 11 (maintainer's PC) | Run 2 (10 cases): 7 pass, 3 fail. Every case where Claude Code loaded Humanize passed (rewrites kept all facts, reviews found the AI phrases, no false positives on plain English or Chinese, code block untouched). In 3 cases Claude Code answered without loading the skill. Run 3 (7 December, 2 cases, explicit Skill tool call): 2 pass, with the skill's full text shown in the log before the answer was written. The hand reading also found review answers that departed from the skill's review format (a heading, bold labels, a table); the grader does not check that format. Details: [functional-results](functional-results/README.md). |
| Claude Code | 2.1.353, model claude-sonnet-5-5 | Windows 11 (maintainer's PC) | Humanize 1.7.0 working tree, 19 and 20 December 2026. Every run loaded the skill through an explicit Skill tool call written into the prompt; automatic loading and the slash command were not tested. The grader's own counts, the cases it failed and the manual readings are in [validation-1.7.0.md](validation-1.7.0.md). |
| Claude Code | 2.1.357 | Windows 11 (maintainer's PC) | Automatic loading, 24 December 2026, round 20 skill, no Skill call written into the prompt: a Spanish and a Chinese request to make text sound less like AI loaded Humanize 3 of 3 times each; three unrelated requests, 3 times each, loaded nothing. |
| Claude Code | 2.1.357, model claude-sonnet-5-6 | Windows 11 (maintainer's PC) | Humanize 1.8.0, 26 December 2026, explicit Skill tool call. Functional kit: 19 pass, 9 need human review, 0 fail. What still fails is in [validation-1.8.0.md](validation-1.8.0.md). |
| OpenAI Codex | not installed on the test PC | | Not functionally tested |
| GitHub Copilot CLI | not installed on the test PC | | Not functionally tested |
| Gemini CLI | not installed on the test PC | | Not functionally tested |
| OpenCode | not installed on the test PC | | Not functionally tested |

An agent counts as functionally tested only when its own CLI completed the tasks and the answers were graded. Install and loading tests (above) are a weaker claim.

## Documented, not tested here

| Agent | Where it reads skills (official docs) | Why not tested |
| --- | --- | --- |
| Claude apps (claude.ai, desktop, mobile) | ZIP upload under Customize > Skills | Needs a signed-in account; the same ZIP has been accepted since 1.0 |
| Grok Build (Cursor until 30 November 2026) | `.agents/skills`, `.cursor/skills`, `~/.agents/skills`, `~/.cursor/skills`; also `.claude/skills` and `.codex/skills` | Its CLI installs from a site this workspace can't reach |
| GitHub Copilot cloud agent and VS Code | `.github/skills`, `.claude/skills`, `.agents/skills`; `~/.copilot/skills`, `~/.agents/skills` | Same folders as the CLI, which was tested |
| `gh skill install` | Installs from a GitHub repository; preview, needs GitHub CLI 2.90 or later | The workspace has GitHub CLI 2.89 |
| Other Agent Skills clients | See the [client showcase](https://agentskills.io/clients) | Not checked one by one |

## Official sources

- Agent Skills specification: https://agentskills.io/specification
- Claude Code skills: https://code.claude.com/docs/en/skills
- OpenAI Codex skills: https://learn.chatgpt.com/docs/build-skills
- GitHub Copilot agent skills: https://docs.github.com/en/copilot/concepts/agents/about-agent-skills
- VS Code skill locations: https://code.visualstudio.com/docs/agents/reference/agent-skills-reference
- Grok Build skills: https://docs.grok.com/build/agents-window/skills
- Cursor is now Grok Build (announcement, 30 November 2026): https://forum.cursor.com/t/cursor-is-now-grok-build/179623
- Gemini CLI skills: https://geminicli.com/docs/cli/using-agent-skills/
- OpenCode skills: https://opencode.ai/docs/skills

## Notes for each agent

- Claude Code also reads Claude-only frontmatter fields; Humanize uses none of them, so the same file uploads to the Claude apps.
- Codex scans `.agents/skills` from the working folder up to the repository root, and `~/.agents/skills` for the user. It picks up changes on its own; restart it if a new skill doesn't appear.
- Gemini CLI reads `~/.gemini/skills` or the `~/.agents/skills` alias, and asks before it activates a skill.
- OpenCode reads `.opencode/skills`, `~/.config/opencode/skills`, and the `.claude/skills` and `.agents/skills` folders; it loads config at start, so restart it after installing.
- `copilot skill add <url>` fetches a single SKILL.md only, which would leave out the pattern catalogs. Install the whole folder instead.
