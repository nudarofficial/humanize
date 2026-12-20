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
- `test_review_cases` (tests/test_humanize.py:277-291) reads the fixture, runs the checker and, when `expected_tags` is empty, asserts the checker finds nothing at all (review-level hits included).
- The English fixture is also checked by `test_human_paragraph_is_clean` (tests/test_humanize.py:98). The Chinese one is not.
- Spanish cases today: `es-rewrite-social-post`, `es-rewrite-formal` and `es-review-social-post`. None is a human paragraph, so no test asserts that ordinary Spanish passes clean.
- Provenance of the existing fixtures is **not established**. Neither file nor case states an author or source. Git history (checked with `git log --follow`) shows each file was added once and never changed: `en_human_paragraph.md` in `aef651c` (22 Nov 2026, "Release humanize 1.0.0") and `zh_human_paragraph.md` in `44f7251` (6 Dec 2026, "1.4.0: Chinese support..."). Both commits are authored by the `nudarofficial` account and carry a `Co-Authored-By: Claude Opus 5.5` trailer; neither message nor any repository document says who wrote the paragraphs. So the repository cannot show that they were written by a person, and they may have been drafted by an AI assistant. The issue's statement that these cases cover "a plain, human-written paragraph" is therefore unverified. The maintainer is the only one who can say; this should be settled before the new Spanish fixture is described as following the same standard.

## Why nothing was added

- A fixture named and labelled "human-written" must be written by a human. I (an AI assistant) will not write one, and no sentence I produced is offered as a replacement.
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
| Clean run | The paragraph should be detected as Spanish. The checker only applies Spanish rules when `is_spanish` returns true; with fewer than 5 words, or too few common Spanish words, the test would pass without testing anything. Run `python3 -c "import sys; sys.path.insert(0,'skills/humanize/scripts'); import check_patterns as c; print(c.is_spanish(open('tests/fixtures/es_human_paragraph.md',encoding='utf-8').read()))"` and expect `True`. |
| Honest result | Run the checker (below) and report every hit. If it flags something, do not edit the text to dodge the checker; report the hit as a false positive. A fixture reworded until it passes no longer measures false positives. |

## Exact changes once the paragraph exists

1. Create `tests/fixtures/es_human_paragraph.md` with the contributor's text.
2. Add this case to `tests/cases.json`, after `es-review-social-post` (JSON position is not significant, but keeping each language's cases together matches the file):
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

## Commands

```
python3 skills/humanize/scripts/check_patterns.py tests/fixtures/es_human_paragraph.md
python3 -m unittest discover -s tests -v
```

Expected for a clean paragraph: the first prints nothing and exits 0; the second ends with `OK`.

## Verified so far

- Baseline suite on `60ca4b3` before any change: 242 tests, OK, 9 skipped.
- After adding `tests/test_pattern_tables.py` (an unrelated consistency test described in the Issue #3 and #4 audits): 252 tests, OK, 9 skipped.
- The checker accepts Spanish text through the command above (it printed rule hits on the synthetic probes in the Issue #3 audit and nothing on sentences without a pattern), so the workflow in the issue is runnable as described.
- No fixture or case was added, so no claim is made about how the checker treats real human Spanish. The synthetic probes in the audit are not a substitute.

## Roadmap link

The roadmap (docs/RESEARCH_AND_ROADMAP.md, section 6) asks for more labelled human text per language so false-positive rates can be measured. One paragraph gives a regression check, not a rate. A rate needs many paragraphs from several Spanish varieties and registers (messages, reviews, reports, formal letters).
