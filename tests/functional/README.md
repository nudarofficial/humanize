# Functional tests

The unit tests check the checker and the files. These tests check the skill itself: an agent's own CLI gets a real task, and the answer is graded.

## Cases

Ten tasks in `cases/`, each an `input.txt` and a `prompt.txt`. The prompts never mention the skill; named mode adds the request (see Modes).

| Case | Language | What it tests |
| --- | --- | --- |
| en-rewrite-formal | English | Rewrite keeps every fact and number |
| en-review-ai | English | Review finds known AI phrases (false negatives) |
| en-review-human | English | Review of human text doesn't cry wolf (false positives) |
| es-rewrite-social | Spanish | Rewrite keeps facts; Spanish punctuation |
| es-review-ai | Spanish | Review finds known AI phrases |
| es-review-human | Spanish | False positives on plain Spanish (control text written in a plain style for this test, not a published human sample) |
| zh-rewrite-social | Chinese | Rewrite keeps facts; Chinese punctuation |
| zh-review-ai | Chinese | Review finds known AI phrases |
| zh-review-human | Chinese | False positives on plain Chinese |
| edge-en-email-code | English | Rewrite leaves a code block untouched and keeps dates and names |

## Run

1. Build the kit: `python3 tools/build_functional_kit.py`, then copy `dist/functional-kit/` to the test machine (Windows; Python 3 needed).
2. Install and sign in to each agent you want to test. Agents that aren't installed are listed as "not installed" for every case.
3. Double-click `run-tests.cmd` (automatic mode) or `run-tests-named.cmd` (named mode). Options can be added on a command line: `--agents claude,codex`, `--cases en-review-ai,zh-review-ai`, `--skip-install`, `--timeout 420`, and `--dry-run`, which prints every command it would run and writes nothing.
4. Each run gets its own folder `runs/<date-time>-<mode>/` and zip `runs/<date-time>-<mode>.zip`. A folder name that already exists gets `-2`, `-3` and so on; earlier runs are never changed. The folder holds:
   - `run.json`: mode, skill version, Python, Node and npm versions, each agent's version, launch command, how Humanize was asked for, its permissions, and which skills were installed in each skill folder.
   - `summary.csv`: one row per agent and case with status, blocking error, exit code, seconds, whether an answer was saved, load status and its evidence, the model where the log names one, permission denials seen in the log, whether the installed skill folder changed, and how many secrets were redacted.
   - one folder per agent and case with `input.txt`, `prompt-sent.txt`, `output.md`, `log.txt`, `status.txt` and `case.json`.
   - `review-sheet.csv` for reading the answers by hand.
5. Grade: `python3 tests/functional/grade.py path/to/runs/<run>`. It exits with 1 unless every case passes (a case that needs human review is not a pass).
6. Read every answer and fill in `review-sheet.csv`: facts kept, meaning changed, naturalness from 1 (stiff, still reads as AI) to 5 (reads as a person wrote it), false alarms, missed signs, and whether the format follows the skill.

## Modes

- `auto`: the case prompt is sent as it is. The prompts never mention the skill, so the agent has to pick Humanize by itself.
- `named`: Humanize is asked for in the prompt, using each agent's documented syntax: `/humanize:humanize` in Claude Code (where the kit loads Humanize as a plugin), `/humanize` in Copilot CLI, `$humanize` in Codex, `@humanize` in OpenCode. Gemini CLI documents no way to call a skill by name, so its prompt starts with the plain request "Use the humanize skill for this task." and its results say so.
- `skill-tool` (Claude Code only): the prompt asks Claude, in numbered steps, to read `input.txt`, call the Skill tool for exactly `humanize:humanize`, follow the instructions it returns, and save only the result to `output.md`, and to stop without writing anything if the tool fails. Unlike `/humanize:humanize`, a Skill tool call leaves the skill's text in the log, so loading can be proven. There is no double-click launcher for it; run `py run_tests.py --mode skill-tool --agents claude`.

The mode and the exact way Humanize was asked for are recorded in `run.json`, `summary.csv` and each `case.json`.

## Did Humanize load?

Each case gets `loaded`, `not loaded` or `unknown`, from the log only. A good answer is never taken as evidence.

- `loaded`: the skill's own instructions appear in the log (its first sentence, which isn't part of the description agents list), or, in Claude Code, a Skill tool call for humanize.
- In `skill-tool` mode Claude Code is held to more: `loaded` needs a Skill tool call naming exactly `humanize:humanize`, a successful result for that call, and the skill's instructions in the message that follows. Anything less in a finished log is `not loaded`. Grading then also requires the instructions to come from the run's own plugin copy (the "Base directory for this skill" line) and `output.md` to be written only after they arrived; otherwise the case is `not loaded` or `execution failed`. The details are in each `case.json` under `skill_tool_evidence`.
- `not loaded`: only for agents whose logs have been checked (Claude Code so far): a finished log with neither.
- `unknown`: everything else, including an agent asking for the skill when the log doesn't show it arrived, a blocked run, an empty log, and every agent whose detection hasn't been checked against real logs yet (Codex, Copilot CLI, Gemini CLI, OpenCode).

Grading keeps loading, running and quality apart: a case is `not loaded` or `load unknown` whatever its answer, `execution failed` when Humanize loaded but no answer came back, `quality failed` when Humanize loaded and an automatic check failed or a claim of the author's was lost, `needs human review` when Humanize loaded and nothing failed but a claim could not be verified by script (see Claims and human review), and `pass` only when Humanize loaded, the case finished, every check passed and every claim was verified. Facts are judged by meaning, not wording: numbers, names, single words and protected strings (commands, paths, identifiers) must appear exactly, while a descriptive English phrase may be reworded if one sentence still carries every word that holds the fact (in any form, such as visitors and visiting), drops no qualifier such as "up to", and adds no negation. Each case's `fact_checks` says which way every fact was kept. New numbers and, in English, new capitalised names also fail a rewrite. Usage limits and sign-in errors are reported as `blocked`; after one, the agent's remaining cases in that run are recorded as not run.

## Claims and human review

The checker flags some stock phrasing ("a turning point", "a testament to") that can be the author's own claim, and a rewrite must keep a claim at full strength. The four rewrite cases (`en-rewrite-formal`, `es-rewrite-social`, `zh-rewrite-social`, `edge-en-email-code`) list their claims in `cases/claims.json`. `grade.py` declares which cases those are (`CLAIM_CASES`; `NO_CLAIM_CASES` would list rewrite cases left to the plain rule on purpose) and refuses to load when `claims.json` is missing, is not valid, does not match that declaration or `cases.json`, or holds a malformed definition. A case cannot lose its claim check by accident. Each claim gets one of three results:

- verified (counts toward `pass`): an accepted wording matched whole, in one sentence, with the subject, the relation, the claim and the scope as listed; no negation, added hedge, contrast, condition, attribution, quotation, question or "or" alternative around it; no framing ("Imagine this", "suppose") or denial ("That is false", "Nobody believes it") in the sentence before or after it; and any pronoun subject traced to a listed antecedent.
- lost (`quality failed`): the claim is missing, negated, hedged, or reworded to a listed weaker wording.
- cannot be verified (`needs human review`): the wording is there but the script cannot tell whether it still says the same thing, for example another subject or scope, a borderline wording ("stands for", "represents", "proof of"), a question, an alternative, a neighbouring sentence that frames or denies it, or a pronoun with no verifiable antecedent. It is never counted as a pass and is never turned into a failure without a lost claim. `claims` and `claims_review` in the row say why, and a person decides.

Only a verified claim can excuse a checker hit, and only the hit for the exact wording and checker tag listed for that claim, on that wording's own line, when the hit disappears with the wording masked. A hit from any other trigger, tag or line, or from the whole text (a cluster), is never excused. Hits that would be excused if a person approved a claim in review are listed under `hits_pending_review`. Every rewrite row has `claims_checked`, the number of claims graded; 0 means the case was graded with the plain rule (every fix-level checker hit fails).

## What the script changes and allows

- It installs the skill into `~/.agents/skills/humanize` for Codex, Copilot CLI, Gemini CLI and OpenCode. Any older copy in those agents' skill folders is moved into `backup/<run>/`, not deleted. `--skip-install` leaves them alone. `~/.claude` is never touched: Claude Code gets a copy inside the run folder.
- It reads no keys or passwords. Each agent uses its own existing sign-in, and each run counts against that account's usage. Anything in a log that looks like a key, token or e-mail address is replaced with `[REDACTED]` before it is saved.
- Each agent runs in its case folder with the narrowest settings its CLI offers (details in `kit.json`). Only Claude Code has been run on a real account (6 and 7 December 2026, see `docs/functional-results/`; the 1.7.0 rounds of 19 and 20 December are in `docs/validation-1.7.0.md`); the Codex, Copilot CLI, Gemini CLI and OpenCode settings below have never been run:
  - Claude Code: `--restricted` (only managed settings and `--settings` load, so no personal settings, hooks, skills or plugins; command-running tools and WebFetch removed; file tools confined to the working directories), `--strict-mcp-config` (no MCP servers), `--no-session-persistence` (no transcript under `~/.claude`), `dontAsk`, and only Skill, Read, Glob, Grep, Write and Edit. Nothing is pre-approved except Skill and writes to `./output.md`. Humanize is loaded as a plugin from the run's own folder, `runs/<run>/plugin` (`.claude-plugin/plugin.json` and `skills/humanize`, nothing else), with `--plugin-dir`, and called as `/humanize:humanize`; the same folder is added with `--add-dir` so the skill's reference files can be read. If Claude Code's init event doesn't list `humanize:humanize`, the runner stops that case at once and records it as not discovered. `claude-settings.json` also blocks reads and writes outside the working directories, denies Bash, PowerShell, WebFetch and WebSearch, and turns hooks and auto memory off. No shell, so the optional checker doesn't run.
  - Codex: `workspace-write` sandbox in the case folder, no network, temp folders not writable.
  - Copilot CLI: shell, URL and memory tools denied; file access limited to the case folder and the installed skill folder; writes only to `output.md` in the case folder.
  - Gemini CLI: default approval mode plus `gemini-policy.toml` (skills and reading allowed, writing only to `output.md`, shell and web denied).
  - OpenCode: `OPENCODE_PERMISSION` allows reading and skills, edits only to `output.md`, and denies shell, subagents, web and other folders.
- After each case the script checks whether the installed skill folder changed and records it.
- Logs stay on the test machine. They include local paths (and so the Windows user name) and the list of skills and tools each agent has; don't publish them without reading them first.
