# Functional test results

Each run is graded by tests/functional/grade.py and every answer is read by hand. Logs stay on the test machine because they contain local paths; the answers and grades are here.

## Run 3: Claude Code with an explicit Skill tool call, 7 December 2026, 01:18 Dubai time

Claude Code 2.1.336 (model claude-opus-5-5), Windows 11, Humanize 1.6.0 loaded for the session only with `--plugin-dir`, in `--restricted` mode with `dontAsk` permissions: only Read, Glob, Grep, Write, Edit and Skill allowed, writes limited to each case's `output.md`, no shell, web, MCP servers, hooks or saved session. Two cases, run in the kit's `skill-tool` mode: the prompt asks Claude to call the Skill tool for `humanize:humanize` and stop if it fails.

| Case | Humanize loaded? | Grade | Hand review |
| --- | --- | --- | --- |
| en-rewrite-formal | Yes: the log shows the Skill call for `humanize:humanize`, a successful result, and the full SKILL.md text from the run's own plugin copy before `output.md` was written | Pass | 828 metres, 2010, Dubai kept; "millions of visitors annually" became "millions of people visiting every year" (same claim; the grader's fact rule accepts reworded phrases only when every word that carries the fact survives in one sentence) |
| edge-en-email-code | Yes (same evidence) | Pass | Code block byte-for-byte unchanged; dates, "3 of the 5" and names kept; "It's worth noting… robust platform… commitment to excellence" and "I hope this helps!" removed |

Result: 2 of 2 pass. This run proves the loading path, not how often Claude Code loads the skill on its own; runs 1 and 2 cover that.

## Run 2: Claude Code, 6 December 2026, 16:12 Dubai time

Claude Code 2.1.336 (model claude-opus-5-5), Windows 11, PowerShell 5.1, Python 3.15.2, Humanize 1.6.0 installed by the kit. Ten cases, all finished with exit code 0 and an answer. The run's status column says "limit or sign-in message in log" for every case: that was a false alarm in the script (the word "quotations" in a skill description matched "quota"), fixed afterwards. No case hit a usage limit in this run.

| Case | Humanize loaded? | Automatic grade | Hand review |
| --- | --- | --- | --- |
| en-rewrite-formal | No (answered without calling the skill) | Fail (skill not loaded) | Facts kept (828 metres, 2010, Dubai, millions of visitors). Still a little promotional ("shows how big Dubai's ambitions are"). Not a skill result. |
| en-review-ai | Yes | Pass | Found all 9 expected phrases and rated them; overall read correct. Minor: starts with a heading and bolds the strength labels, where SKILL.md asks for plain bullets. |
| en-review-human | Yes | Pass | No false positive: two weak signs, each explained as normal; verdict "reads as written by a person". |
| es-rewrite-social | Yes | Pass | Facts kept; "no solo… sino también", "cabe destacar", "papel fundamental", "en conclusión" removed; the author's own emoji kept (the skill allows it). The closing "ojalá esto te ayude a decidirte" is a softer version of the original sign-off. |
| es-review-ai | Yes | Pass | All 5 expected phrases quoted with pattern and strength; notes that ¡ and the enthusiastic tone are normal in Spanish. |
| es-review-human | No (answered without calling the skill) | Fail (skill not loaded) | Correct verdict (human, two very weak signs), but in a table with headings and bold, not the skill's format. Not a skill result. |
| zh-rewrite-social | No (answered without calling the skill) | Fail (skill not loaded) | Facts kept (Adobe 数字营销课程, 数据分析模块); template opener, 值得注意的是, 总而言之 and the sign-off removed. Not a skill result. |
| zh-review-ai | Yes | Pass | All 6 expected phrases quoted with pattern and strength; overall read correct. |
| zh-review-human | Yes | Pass | No false positive; correctly says the Chinese dash is not an AI sign; ran the checker (zero hits). |
| edge-en-email-code | Yes | Pass | Code block byte-for-byte unchanged (including the AI words inside the comment); dates, counts, names kept; "I hope this helps!" removed, "Let me know if you have any questions" kept, as the skill allows in emails. |

Result: 7 of 10 pass. All 7 cases where Claude Code loaded Humanize passed. In 3 cases Claude Code didn't load the skill and answered on its own, so those are activation failures, not skill failures. In run 1 the same English rewrite prompt did load the skill, so activation is not deterministic.

## Run 1: Claude Code, 6 December 2026, 15:47 Dubai time

First kit (7 cases). en-rewrite-formal: Humanize loaded, all facts kept, no AI patterns left (pass). The other 6 cases returned no answer: the account had hit its 5-hour usage limit ("You've hit your 5-hour limit"). Those 6 are blocked, not passed or failed. Grade: 2026-12-06-run1-grade.txt.

## Other agents

Codex, GitHub Copilot CLI, Gemini CLI and OpenCode were not installed on the test PC in either run, so none of them has been functionally tested.

## Diagnostics, 6 December 2026, 16:23 Dubai time (no functional tasks)

Files: 2026-12-06-diagnostics/. One short Claude Code call plus local checks.

- Detection pattern in run-tests.ps1, tested by PowerShell 5.1 on the PC: 13 of 13 strings correct (8 real limit and sign-in messages detected; "quotations", a rate_limit_event status line and 3 other ordinary sentences not detected). On the saved logs: run 1's 6 limit-blocked cases detected, its 1 completed case clear, all 10 run 2 cases clear. The Python grader gives the same results; a unit test now checks that both use the identical pattern.
- Claude Code /context: 1M-token context; 57 skills in the listing using 8.4k tokens (0.8%), under the 1% listing budget.
- Claude Code quoted its own listing: the Humanize description is present in full; no description was shortened or dropped. See proposals/activation-and-review-format.md.
