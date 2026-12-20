# Issue #5: Spanish human-written paragraph as a false-positive test

Status: **blocked on a human author.** Everything that can be prepared without writing the paragraph is prepared below. The fixture and the test case are **not** added, on purpose (see "Why nothing was added"). Issue #5 stays open.

Prepared by an AI assistant (Claude) on 20 December 2026, against commit `60ca4b3`.

## What the issue requires

1. One paragraph, about 60 to 120 words, of ordinary Spanish that a person wrote (for example a message about a weekend trip), either their own text or text they have the right to share under the repository's license.
2. Saved as `tests/fixtures/es_human_paragraph.md`.
3. A case `es-review-human-paragraph` in `tests/cases.json`, shaped like `zh-review-human-paragraph`.
4. The checker run on the fixture; any hits reported as false positives or not in the pull request.
5. Done when: both files exist, `python3 -m unittest discover -s tests -v` passes, and CHANGELOG.md has a line for the change.
6. Scope: no changes to `patterns-es.md` or the checker. A wrongly flagged phrase becomes a separate False positive issue.

## What exists today

- `tests/fixtures/en_human_paragraph.md` and `tests/fixtures/zh_human_paragraph.md`, with cases `en-review-human-paragraph` and `zh-review-human-paragraph`:
  ```json
  {
    "id": "zh-review-human-paragraph",
    "mode": "review",
    "language": "zh",
    "style": "plain human paragraph",
    "fixture": "zh_human_paragraph.md",
    "expected_tags": []
  }
  ```
- `test_review_cases` (tests/test_humanize.py:277-290) reads the fixture, runs the checker and, when `expected_tags` is empty, asserts the checker finds nothing at all (review-level hits included).
- The English fixture is also checked by `test_human_paragraph_is_clean` (tests/test_humanize.py:98). The Chinese fixture has no equivalent test.
- Spanish cases today: `es-rewrite-social-post`, `es-rewrite-formal` and `es-review-social-post` (which expects five tags). None is a human paragraph. Spanish does have a short constructed clean sentence that must give no hits (`test_spanish_patterns`, tests/test_humanize.py:421-422) and a test that everyday phrases are review-only (line 428), but that text is not labelled human-written and has no documented source. What is missing from the unit-test suite is a paragraph-length Spanish text with a documented human author, checked as a whole.
- A paragraph-length Spanish control text does exist in the functional test kit: `tests/functional/cases/es-review-human/input.txt` (91 words, two short paragraphs about a hike; added in commit `b6d4f23`, 6 Dec 2026, which carries the same `Claude-Session` trailer as the other commits discussed below). `tests/functional/README.md` line 16 describes it as "control text written in a plain style for this test, not a published human sample". The repository therefore does not present it as human-written, and it cannot stand in for the fixture Issue #5 asks for. It is used by the functional kit (a model is asked to review it), not by `unittest` or `tests/cases.json`. With the current checker, `is_spanish` returns True for it and `check()` finds no hits (reproduce with the command under "Clean run" below, pointed at that file). That result is a useful regression observation, not evidence about real human Spanish. Its author is not recorded; the README says only that it was written for the test.

## Provenance of the existing English and Chinese paragraphs: unknown

The issue describes the English and Chinese cases as tests of a "human-written" paragraph. The repository cannot confirm that. What can and cannot be established:

**Established from the repository** (commands run from the repository root):

| Fact | Command |
|---|---|
| Each fixture was added in exactly one commit and has never changed. English: `aef651cfc34534572d45ea35afd07899b25af776` (22 Nov 2026, "Release humanize 1.0.0..."). Chinese: `44f725137f01c1abc25f8efffb2a2d21ac1562a8` (6 Dec 2026, "1.4.0: Chinese support and context-aware checking"). | `git log --all --follow --format='%H %an %aI %s' -- tests/fixtures/en_human_paragraph.md` (same for the Chinese file); `git diff <commit> HEAD -- <file>` prints nothing. |
| Both commits name `nudarofficial` as author and committer. That is an account name; it does not say who wrote the text of a file inside the commit. | `git cat-file -p <commit>` |
| Both commits carry the trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and the same `Claude-Session: https://claude.ai/code/session_01Mcqf83H8xtkje4LsxPQB7a`. The trailer shows an AI assistant took part in producing the commit. It does not say which text the assistant wrote, so it is neither proof that the assistant wrote these paragraphs nor proof that it did not. | `git show -s --format='%(trailers)' <commit>` |
| Both commits are SSH-signed, but the signatures cannot be verified here (no `gpg.ssh.allowedSignersFile` is configured). A verified signature would show who signed the commit, not who wrote the paragraph. | `git verify-commit <commit>` |
| No file, commit message, changelog entry or document that was searched or read records an author or source for either paragraph. The paragraphs are described as human text only by labels: `"style": "plain human paragraph"` in `tests/cases.json`, "Review of human text doesn't cry wolf" (English) in `tests/functional/README.md`, and the wording of Issue #5 itself. The labels and Issue #5 assert that the text is human-written, but none of them names an author or a source. The 1.4.0 commit message says only "false-positive tests in all four languages". | `git grep -n -i "human_paragraph\|human paragraph\|human-written\|human text" HEAD -- . ':!docs/reviews' ':!docs/functional-results'` (the exclusions leave out these audit documents and the stored functional-test results; the remaining matches in `SKILL.md` and `references/patterns.md` are general guidance about weighing signs and about Wikipedia's list of constructions common in human text, not statements about these fixtures) |

**Circumstantial observations, not conclusions:**

- The English paragraph mentions Al Qudra, and a first-person example prompt in the same 1.0.0 release (`tests/cases.json:461`, `skills/humanize/examples/examples.md:67`) also mentions Al Qudra. This shows the location was used in more than one place in that release; it does not show who wrote either text.
- The functional kit holds byte-identical copies of both fixtures as `tests/functional/cases/en-review-human/input.txt` and `tests/functional/cases/zh-review-human/input.txt` (checked with `cmp`). Each copy was added in the same commit as its fixture (`aef651c` and `44f7251`). Copies add no provenance. The kit README labels the English case "Review of human text doesn't cry wolf" and the Chinese case "False positives on plain Chinese", without the "not a published human sample" caveat that it gives the Spanish case.
- A web search for the English paragraph's distinctive phrases found no external source. No query or date is recorded in the repository, so this check is not reproducible from it, and not finding a source proves nothing about authorship.
- A search of the Claude Code transcripts stored on the machine used for this audit found no session in which either paragraph was drafted. The only matches were copies of the paragraphs in functional-test runs and in the session that produced this audit. The session named in the `Claude-Session` trailers is not stored there, so this search cannot rule anything in or out. The check depends on files outside the repository and is not reproducible from it.

**Not established:** who wrote either paragraph; whether any AI-generated text was involved; whether a person edited AI text or an AI edited a person's text. **The provenance of both paragraphs is therefore unknown.** They should be treated as neither confirmed human-written nor confirmed AI-written.

**How it could be resolved:** the repository owner's recollection, or the private session record behind the `Claude-Session` link, which only the account holder can open. If the answer is recorded (for example as a short note next to the fixtures), the new Spanish fixture can be held to the same documented standard. Until then, describing the English and Chinese cases as measuring false positives on human-written text is unsupported.

## Why nothing was added

- A fixture named and labelled "human-written" must be written by a human. No Spanish paragraph was written for this branch, and none of the audit's synthetic probe sentences is offered as a replacement.
- Adding the case to `cases.json` without the fixture file would make `test_review_cases` fail, because it opens the file.
- Adding a placeholder text would put AI-written Spanish in a file whose purpose is to be human-written, which is the exact mislabeling the issue is meant to avoid.

## What the contributor must supply

| Item | Requirement |
|---|---|
| Text | 60 to 120 words of ordinary Spanish, written by the contributor, on an everyday subject. No pasted chatbot text, no edited chatbot text. |
| Rights | The contributor wrote it or may share it. CONTRIBUTING.md ("License of contributions") says code in `scripts/`, `tests/` and `tools/` is MIT, while the skill text, pattern catalogs and documentation are CC BY-SA 4.0, and that contributing means agreeing to the matching license. A fixture under `tests/` therefore falls under MIT. The contributor should say in the pull request that they agree to that. |
| Variety | The Spanish variety the author writes in (Peninsular, Mexican, Rioplatense, ...). Put it in the pull request, not in the fixture, so the fixture stays a plain paragraph. |
| Format | UTF-8, no byte order mark, one paragraph or a few short ones, plain text (no headings, bullets, bold, emoji or table, which would test other rules). Natural accents and `¿ ¡` as the author writes them. |
| Provenance | One sentence in the pull request: "I wrote this myself on <date>" (or the source and license if it is not the contributor's own). |
| Clean run | The paragraph should be detected as Spanish. The checker applies Spanish rules only when `is_spanish` returns true; with fewer than 5 words, or too few common Spanish words, the test would pass without testing anything. Run `python3 -c "import sys; sys.path.insert(0,'skills/humanize/scripts'); import check_patterns as c; print(c.is_spanish(open('tests/fixtures/es_human_paragraph.md',encoding='utf-8').read()))"` and expect `True`. |
| Honest result | Run the checker (below) and report every hit. If it flags something, do not edit the text to dodge the checker; report the hit as a false positive. A fixture reworded until it passes no longer measures false positives. |

## Exact changes once the paragraph exists

1. Create `tests/fixtures/es_human_paragraph.md` with the contributor's text.
2. Add this case to `tests/cases.json`, after `es-review-social-post` (the order does not matter to the tests, but keeping each language's cases together matches the file):
   ```json
   {
     "id": "es-review-human-paragraph",
     "mode": "review",
     "language": "es",
     "style": "plain human paragraph",
     "fixture": "es_human_paragraph.md",
     "expected_tags": []
   }
   ```
   If the checker flags the paragraph, do not leave `expected_tags` empty with a failing test: either open the False positive issue first and mark the test accordingly with the maintainer's agreement, or keep the case out until the checker is fixed.
3. Optional, outside the issue's stated scope: a one-line assertion in `tests/test_humanize.py` beside `test_human_paragraph_is_clean` that the fixture is detected as Spanish, so the case cannot pass vacuously.
4. Add a line to `CHANGELOG.md`. There is no `## Unreleased` section at the moment (the top entry is `## 1.7.0`), so the contributor or maintainer will need to add one.

## Commands, with the actual output

Run from the repository root.

```
python3 skills/humanize/scripts/check_patterns.py tests/fixtures/es_human_paragraph.md
python3 -m unittest discover -s tests -v
```

What the first command does (observed on scratch input with this checker; the same behavior applies to a file path or to standard input):

| Input | Output | Exit status |
|---|---|---|
| No hits | a blank line, then `No hits. Reread for inflated significance, vague claims and synonym cycling.` | 0 |
| Only review-level hits | one line per hit, then `N hit(s): 0 to fix, N to judge in context.` | 1 |
| Any fix-level hit | one line per hit, then `N hit(s): M to fix, K to judge in context.` | 1 |
| The same inputs with `--fix-only` | same output | 0 for review-level hits only; 1 when at least one hit is fix-level |
| A path that cannot be read | `Cannot read <path>: ...` on standard error | 2 |

So a clean paragraph prints the `No hits.` line and exits 0. It does not print nothing. The second command ends with `OK` when all tests pass (currently `Ran 252 tests ... OK (skipped=9)` on this branch).

## Verified so far

- Baseline suite on `60ca4b3` before any change: 242 tests, OK, 9 skipped. With the new `tests/test_pattern_tables.py` (described in the Issue #3 and #4 audits): 252 tests, OK, 9 skipped.
- The table in "Commands" was observed by running the checker on four inputs in the assistant's scratch folder, not in the repository: the constructed clean sentence from `test_spanish_patterns` (no hits, exit 0), the review-level sentence ES-P14 from the Issue #3 appendix (exit 1, and exit 0 with `--fix-only`), the fix-level sentence ES-P01 (exit 1 with and without `--fix-only`), and a missing path (exit 2). The Issue #3 appendix, command B3, reproduces the fix-level case.
- No fixture or case was added, so no claim is made about how the checker treats real human Spanish. The synthetic probes in the audits are not a substitute.

## Roadmap link

The roadmap (docs/RESEARCH_AND_ROADMAP.md, section 6) asks for more labelled human text per language so false-positive rates can be measured. One paragraph gives a regression check, not a rate. A rate needs many paragraphs from several Spanish varieties and registers (messages, reviews, reports, formal letters), each with documented provenance.
