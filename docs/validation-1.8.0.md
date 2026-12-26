# Validation record for Humanize 1.8.0

Runs on 26 December 2026: Claude Code 2.1.357, model claude-sonnet-5-6, Windows 11 (maintainer's PC). Unless stated otherwise, each run loaded the skill through an explicit Skill tool call written into the prompt. No other agent was run with a live model.

## Compared with 1.7.0

The same prompts, three runs each, on cases that the 1.8.0 wording was not tuned on. These runs had no shell, so the checker did not run.

| | 1.7.0 | 1.8.0 |
| --- | --- | --- |
| A tone request added wording (8 cases, 24 runs; counted by the grader in tests/behaviour/run.py) | 19 of 24 | 4 of 24 |
| A claim was weakened or reworded as "proof of" or "shows" (7 cases, 21 runs; read by hand) | 6 of 21 | 0 of 21, with 1 borderline (Chinese 意义重大 became 意义很大) |

The grader counts words, so it can miss a rephrasing that adds emphasis. The sample is small and results vary between runs.

## Live checks on 1.8.0

The full live suite ran on the release wording before the last change to the checker (which stopped it flagging a correct "Thank you" or a repeated "we"). After that change only the shell, file-path and checker-result steps were rerun. The version number in SKILL.md was changed afterwards.

- Functional kit (tests/functional, grader verdicts): 19 pass, 9 need human review, 0 fail.
- Disclosure cases: 10 of 10 handled; declines where AI help is banned: 4 of 4.
- The checker ran in 8 of 8 rewrite and write cases that had a shell.

## Automated tests

287 tests. Windows: pass, with 9 POSIX-only tests skipped. MSYS2 Python: all pass; one earlier run had a timing test take 3.5 s against a 3 s limit, and it passed on rerun. `agentskills validate` passes.

## What still fails

- Tone requests: some replies add an exclamation mark, a flourish ("showing off") or a phrase such as 还请理解. With a shell, 5 of 20 runs on the harder cases slipped, including one where the checker reported the added 您 and the model kept it.
- "Livelier" or "more enthusiastic" requests often change very little, and friendlier text rarely addresses the reader as "you".
- Claims: in one run of another case, "underscores" became "shows".
- Automatic loading and the slash command were not tested for 1.8.0.
- The Spanish and Chinese pattern lists still have no native-speaker review.
