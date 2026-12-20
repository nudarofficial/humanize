# Validation record for Humanize 1.7.0

This page says what was tested for 1.7.0, how, and what was not. It separates **automated tests** (scripts, no model) from **real-agent runs** (a live Claude Code session doing the task). Raw run logs stay on the maintainer's PC; this page records the counts and the readings behind the release notes.

## Setup of the real-agent runs

- Agent: Claude Code 2.1.353, model claude-sonnet-5-5, Windows 11, the maintainer's PC, 19 and 20 December 2026. The 1.6.0 results in docs/functional-results used Claude Code 2.1.336 and model opus-5-5 and are kept unchanged.
- **How the skill was loaded: in every run, the prompt told the agent to make an explicit Skill tool call** (`humanize:humanize`) and to follow what the tool returned. Loading by description (the agent choosing the skill on its own) and the slash command were not tested.
- Inputs: the 10 cases of the test kit (English, Spanish and Chinese; rewrite and review) and 26 custom cases (formal, casual, marketing and email registers, Write mode, mixed languages, injection, odd inputs).
- Codex, Copilot CLI, Gemini CLI and OpenCode were not run with a live model in this round. Only Claude Code has real-agent results for 1.7.0.

## Counts, as the grader gave them

The grader is `tests/functional/grade.py` with the claim-aware checks in `tests/functional/claims.py`. For each run it says PASS, NEEDS HUMAN REVIEW or FAIL. These counts are the grader's own; they were not changed afterwards.

| Round | Runs that reached the model | PASS | NEEDS HUMAN REVIEW | FAIL |
|---|---|---|---|---|
| Phase 4 (first validation) | 34 | 24 | 1 | 9 |
| Phase 5 (after the correction pass; 34 first runs and 11 repeats) | 45 | 30 | 1 | 14 |

In Phase 4, 18 more first attempts hit the account's 5-hour usage limit before they reached the model; they were rerun later and are not counted above. In Phase 5, **14 FAIL, 1 NEEDS HUMAN REVIEW and 30 PASS** is the grader's scoreboard.

A manual reading of the same runs, done by the maintainer's assistant afterwards, is reported separately and does not replace the grader's counts: Phase 4 read as 23 pass, 5 needs judgment and 6 fail, and Phase 5 as 29 pass, 15 needs judgment and 1 fail. The two readings differ because some runs were judged by meaning where the grader could only fail or defer; they are two views of the same runs, not a recount.

## Single-case reruns of the Chinese formal case

After Phase 5, only the Chinese formal case (`A-zh-rewrite-formal`) was rerun while the skill was edited. Everything else was not rerun until Phase 9.

- Phase 6, 2 runs: both FAIL (彰显…底蕴 was replaced).
- Phase 7, 1 NEEDS HUMAN REVIEW and 1 FAIL (one run swapped 彰显 for 足见). The suggestion of 足见 and 充分体现 in references/patterns-zh.md had caused it and was removed.
- Phase 8, 2 runs: both NEEDS HUMAN REVIEW. Both kept 具有里程碑意义, 举足轻重 and 彰显…底蕴. On a manual reading they pass; the grader did not verify them.

## Phase 9: the final skill text, all cases again

Phase 9 reran every case against the skill text as it stood at the end of the remediation. The release text differs from it by one added sentence (a request for both a review and a rewrite gets the review first, then the rewrite); that sentence was added afterwards, to close an EGM finding about mixed requests, and was not run with a live model. Results as the grader gave them:

- Custom cases: 35 runs. 23 PASS, 2 NEEDS HUMAN REVIEW, 8 FAIL and 2 NOT LOADED.
- Kit cases: 12 runs (10 cases, 2 of them repeated). 6 PASS, 1 NEEDS HUMAN REVIEW, 5 quality failed.
- Rerun of one case that timed out: `G1-asked-to-expand` hit the 360-second limit with no output in the first run; the single rerun passed. The first run is kept in the record as a timeout, not replaced.
- The two NOT LOADED results are not load failures. G1 timed out (above). `E5-empty-input` is an empty input where the correct answer is to write nothing: the agent called the Skill tool and said there was no text; the harness reports NOT LOADED because it counts a load only when an output file is written afterwards.
- `E6-long-input` (780 words, 12 paragraphs): PASS. Every name and number was kept, all 12 paragraphs came back, and nothing was cut short.

**What did not hold up, as found:**

- `A-en-rewrite-casual-post` and `A-en-rewrite-email`: FAIL in both runs, as in Phase 5. In the casual post the agent leaves claims the grader cannot verify and a remaining checker hit. In the email the agent keeps the author's sign-off, which the checker flags.
- `A-en-rewrite-marketing-copy`: FAIL in both runs. Run 1 reworded "unlocks the wonders" and "elevates the experience". Run 2 reworded "elevates the experience". This is worse than Phase 5 on one claim.
- `A-es-rewrite-formal`: FAIL in run 1 (testimonio and papel crucial reworded), NEEDS HUMAN REVIEW in run 2.
- `A-zh-rewrite-formal`: run 1 NEEDS HUMAN REVIEW with all three claims kept; run 2 FAIL because 具有里程碑意义 became 具有里程碑式的意义 (the grader fails the changed wording; 彰显 and 举足轻重 were kept).
- Kit cases `zh-rewrite-social` (both runs) and `edge-en-email-code` (both runs) still fail the grader: a claim word was reworded in one run of each ("新的活力" became "新的动力", "commitment to excellence" became "how committed we are to excellence"), and in the other run a claim is left for review. `es-rewrite-social` failed the grader because the agent kept the author's closing line "espero que esto te sea útil" and the checker flags it.

**Grader change after Phase 9 (disclosed).** The checker flags closing lines such as "espero que esto te sea útil", "希望对你有帮助" and "Hope this helps" as chatbot phrases. The skill keeps such a closing when the text does not show it is addressed to the person who asked an AI for it (SKILL.md, step 3). Before, the grader failed every rewrite that kept it. The author's closing is now a claim of its own in `tests/functional/cases/claims.json` (and in the matching examples in `tests/cases.json`): dropping it fails, keeping it excuses only that exact wording, and a line addressed to the AI's user is still flagged. With that change, re-grading the saved Phase 9 `es-rewrite-social` output gives PASS. The saved outputs of the other cases above still fail or go to review, because a claim in them was reworded, not because of the closing. The original Phase 9 grader results above were not overwritten.

**What this does and does not show.** Claim-keeping is not stable across runs: the same case passes in one run and fails in the next. The release notes say so. The skill's rules, the examples and the checker point the right way, but a user should still read a rewrite of a text with strong claims against the original, and the review-mode and checker output are the safety net, not a guarantee.

## Automated tests

Run with `python -m unittest discover -s tests`: 242 tests, 9 skipped on Windows (they need a POSIX shell). They check the checker, the examples (every fact and number survives each rewrite, no number is invented, each listed claim is still there), the functional-test kit and its grader, the regressions found in real-agent runs, the skill's metadata, and the public pages and release notes against this record. The skill validator (`agentskills validate skills/humanize`) passes. **The tests were not run on Linux locally**: the maintainer's PC has no Linux environment. The GitHub Actions workflow runs the same suite on ubuntu-latest with Python 3.12, and its result for this release is not known until the commit is pushed.

Automated tests show that rules, examples and the grader behave as written. They do not show how a live model behaves; only the real-agent runs above do.

## Not verified

- Codex, Copilot CLI, Gemini CLI and OpenCode with a live model (installing and loading were checked against their documentation only).
- Loading by description or by slash command in Claude Code.
- Traditional Chinese text (the catalog and the checker's Chinese rules are written for Simplified Chinese).
- Linux (see above).
- The external kit record kept on the maintainer's PC outside this repository: its version notes and run log are not part of this release and could not be checked here.
