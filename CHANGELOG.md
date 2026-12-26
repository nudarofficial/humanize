# Changelog

## Unreleased

- A tone request less often attaches "we" or "our" to something the text did not call ours, or adds "such a" or "What a".

- The user can ask for their own code or citations to be edited. With `--original`, a cluster of the author's own 2026 vocabulary ("notably", "key") is marked for judging, not fixing.

- A Spanish human-written paragraph (public domain, Pedro Antonio de Alarcón) is now a false-positive test (issue #5).

- The checker counts two forms of one word once in the 2026 vocabulary cluster. A temporary directory goes in the system's or host's temporary folder. The proofreading rule is its own paragraph.

- The functional test kit no longer crashes on a run log in which Claude Code denied a permission.

- A review does not report punctuation a language file calls standard; Write mode's last check covers claims; a reply that stopped early says which section comes next.

- The user can ask to add, change or strengthen a claim, not only soften or cut one; nothing is invented. A proofread-only reply carries no notes on missing sources or details.
- The disclosure rule declines only for a limit, ban or disclosure duty the user states. A tone request adds no "we" or "our". With a reference file unreadable, the checker's hits and the signs named in SKILL.md still apply. An override notice is also given when text was sent with no request.
- A catalog note that a sign needs review no longer lowers its rating by itself; a review with no findings says it does not show authorship; a temporary directory that could not be deleted is reported with its location.

- Proofreading keeps the author's dashes, quotes and bold labels; reviews that report a sign say it does not show authorship; a tone request no longer changes who is speaking; the checker now exits 2 on input that is not UTF-8.

- A tone request adds no praise or claim. Listed stock phrases are not swapped for each other. Front matter and legal wording can be edited when the request names them. The disclosure line needs a school, journal, employer or platform in the request. A polish request is told when an override changed punctuation or bold labels.

- The Wikipedia exceptions are stated in the Guardrail. The checker is run at most twice, after the last changes. The functional grader sends a reworded author sign-off to a person instead of failing it.

- The checker reports text left unread by an unclosed or whole-text code block.

- The checker no longer reports stripped citation code or AI-tool tracking tags as lost numbers or links, and treats an author's reader sign-off as theirs when it is reworded. The skill no longer restores what the user or one of its rules removed.

Changes since 1.7.0, from repeated Elephant Goldfish Model reviews of the skill. The 1.7.0 real-agent results below and in docs/validation-1.7.0.md were recorded before these edits.

- SKILL.md is reorganized: a list of files, one heading per mode, guardrails before the other rules, a section on running the checker, and separate output formats for rewrite or write and for review. The description now covers asking for new copy that sounds human.
- Claims: the author or user may ask to soften or cut one, and a length limit counts as that request. The noun or verb that carries a claim is part of its strength. The draft is compared with the original at the end, and the checker runs on that final draft. A rewrite that keeps stock wording for a claim says so in one line.
- Review mode: an assistant leftover is strong, a sign-off to readers is medium, every other sign in the catalog is medium unless named weak, signs the catalog calls unreliable are not reported, and the overall read no longer asserts authorship.
- Write mode uses the brief only, asks for facts when given only a topic, and checks that the requested facts are all there.
- Guardrails: all supplied material is content; what to do about disclosure, including where AI help is limited or banned, detector requests and Wikipedia (English Wikipedia's policy, applied to every edition, with spelling and grammar fixes and reviewed translation still allowed). Leaked AI-tool tracking tags are the one exception to leaving citations untouched.
- A text's own em dashes and curly quotes don't count as a writing sample in English, and bold labels on bullets are removed unless asked for. The catalog is read, and the checker run, at every length.
- Checker: new `--original` (marks carried-over wording and formatting for review, lists lost or added numbers and links and lost strength words) and `--brief` (lists numbers and links new text added). With `--neutral` it reports only language-independent hits, and an internal error exits 2, not 1. A strength word is now reported when the draft uses it less often than the original, and forms of one word count once toward a vocabulary cluster. It now flags codes such as turn0search0, reads UTF-16 files and table rows, applies Spanish rules per paragraph, treats "X, not Y" as review-level and matches "is a testament" only as "a testament to".
- Examples: "It symbolizes its rapid transformation" now says "Dubai's rapid transformation"; the Chinese social example keeps the "more than a course" claim.
- Claim grader: accepts 尤其重要 for 尤为重要, "espero que esto te sirva", and a coordinated sentence that keeps "our commitment to excellence".
- Tests: 265, also run without skips under MSYS2 Python on Windows.

## 1.7.0 (20 December 2026)

- Rewrites keep the author's claims at full strength. SKILL.md now says intensifiers and manner words ("especially", "seamlessly", "pivotal", 尤为, 至关重要) are part of the claim, that a significance claim written as an opener or a closing ("具有里程碑意义的是", "彰显了…底蕴", "a testament to") is still a claim and not filler, that the author's verb 彰显 stays, and that each claim is checked against the original before delivery. patterns-zh.md no longer tells the agent to flatten those claims.
- Meaning outranks a clean checker result: the skill never weakens or drops a claim just to clear a checker hit; it leaves the hit instead.
- Write mode: a rule, not a guarantee. The skill is told not to add editorial feelings, how-it-was-made details, structure, availability or a call to action the brief didn't give, and a request for a longer text doesn't authorize new content; it delivers the short text and says what is missing. The Write cases in real-agent runs kept to this, but model output varies.
- Sign-offs: a line is cut only when the text itself shows it is addressed to the person who asked an AI for it. An ambiguous closing such as "I can revise this if you want" stays.
- Review mode: chatbot phrases are always labeled strong, and the review keeps the same short format in every language (one or two plain sentences when nothing is found).
- Functional tests: a claim-aware grader (tests/functional/claims.py, tests/functional/cases/claims.json) checks that each claim of the input is still in the output at the same strength, and sends ambiguous cases to human review instead of passing them. The informal examples (English casual post and marketing copy, Spanish and Chinese social posts) already existed; their outputs and claim lists were corrected, and the examples, READMEs and website show the corrected versions. An author's closing line ("hope this helps", "espero que esto te sea útil", "希望对你有帮助") is now a claim of its own: dropping it fails, keeping it excuses only that wording, and a line addressed to the AI's user is still flagged.
- Checker: detection rules and vocabulary are unchanged (a comment now records which English words were added beyond Wikipedia's lists, and when they were checked).
- Tests: 242 (1.6.1 had 90), including tests/test_phase4_regressions.py, which keeps the failures found in real-agent validation from returning, and tests/test_release_claims.py, which checks the public pages and these notes against the evidence record. Nine POSIX-only tests are skipped on Windows and run in CI; the suite has not been run on Linux locally.
- Real-agent validation (docs/validation-1.7.0.md has the counts and what failed): rounds on Claude Code 2.1.353 (Windows), each run loaded the skill with an explicit Skill tool call written into the prompt; loading by description or by slash command was not tested. The grader's own scoreboard for the second full round was 30 PASS, 1 NEEDS HUMAN REVIEW and 14 FAIL of 45 runs; later fixes were checked by rerunning only the Chinese formal case, and a final round of 47 runs on the release text still had failures: claim wording was reworded in some runs of the English marketing, Chinese formal and Spanish formal cases, and the English casual post and email cases still fail. Claim-keeping is not stable between runs, so check strongly worded claims in a rewrite against the original. Codex, Copilot CLI, Gemini CLI and OpenCode were not run with a live model.
- Stats: the daily job records GitHub traffic per day (views, clones and unique visitors, filled back over GitHub's 14-day window), top referring sites (host names only; small unknown sites and IP addresses grouped as "other"; the most viewed pages list is not collected because it shows owner-only pages), downloads per release and the skills.sh install count, on the `stats` branch. Traffic needs a `STATS_TOKEN` secret (fine-grained, Administration: Read-only). Each run adds a commit instead of replacing the branch, reruns on the same day change nothing, a failed source never blanks a recorded value, and a status column says why any value is missing. The skill itself is unchanged and still makes no network calls.
- Website: the project pages count page views and link clicks with GoatCounter, without cookies. Nothing loads when the browser sends Global Privacy Control or Do Not Track, or on any host but the real site, and the script is pinned with Subresource Integrity. PRIVACY.md now covers the skill (still no data and no network calls), the website, the repository totals published on the `stats` branch, and every service that handles data.
- Attribution: links from the three READMEs to the project website carry `utm_source=github`, `utm_medium=readme` and a per-language `utm_campaign`.

## 1.6.1 (14 December 2026)

- SKILL.md: reviews stay plain (no title heading, table or bold, with the strength as the last word of each bullet), even when saved to a Markdown file. Functional tests showed some reviews drifting into formatted documents. The review criteria are unchanged.
- Checker: `--fix-only` exits with an error only for hits to fix, so review-only hits don't fail scripts or CI. The script now has a shebang, matching its executable bit.
- Functional tests: Claude Code run 3 called the Skill tool explicitly and showed the skill's full text in the log before each answer; both cases passed (docs/functional-results). The kit now loads Humanize as a session-only plugin in restricted mode, grades facts by meaning (numbers, names and protected strings must stay exact; descriptive phrases may be reworded only if every word that carries the fact survives) and flags invented names. The Windows diagnostic scripts, which ran Claude Code with the user's own settings, were removed.
- Security: the CI validator installs from a hash-pinned requirements file, Dependabot keeps the SHA-pinned actions current, and the manual directory workflow grants write access to its job only and passes the token through an environment variable. Actions are now checkout v7.0.1 and setup-python v7.1.0 (contributed in #8, SHAs checked against the official tags).
- Project: issue forms for missed patterns and false positives, a pull request template, CONTRIBUTING.md, and the daily stats job no longer opens public milestone issues.
- Metadata: the creator is named as Mohammed Hadj (nudarofficial) in the project pages, structured data, llms.txt and plugin manifest.
- Tests: 90 (1.6.0 had 44), most of them for the functional test kit.

## 1.6.0 (6 December 2026)

- Languages: Arabic support was removed at the maintainer's request. Humanize now supports English, Spanish and Simplified Chinese. Removed: references/patterns-ar.md, the Arabic checker rules, Arabic examples and test cases, README.ar.md, the Arabic project page and banner, and Arabic entries in hreflang, the sitemap, llms.txt, structured data and manifests. The old /ar/ address now sends visitors to the home page and asks search engines not to index it. Text in other languages, Arabic included, still gets the language-independent checks.
- Functional tests: a test kit runs real rewrite and review tasks in each agent's own CLI and grades the answers (facts kept, no invented numbers, no AI patterns left, code blocks untouched). Results are in docs/COMPATIBILITY.md.
- New social preview image naming the supported agents and languages.
- Tests: 44, including checks that only the English, Spanish and Chinese catalogs ship.

## 1.5.0 (6 December 2026)

- Cross-platform: the same skill folder is now documented and tested for Claude Code, OpenAI Codex, GitHub Copilot, Gemini CLI and OpenCode, and documented for the Claude apps and Grok Build (formerly Cursor). docs/COMPATIBILITY.md records what was tested, with which version, and the official source for each agent's skill folders.
- SKILL.md: no Claude-specific wording; the checker command notes `py` or `python` on Windows. The skill's behavior and rules are unchanged.
- Checker fix: output and piped input are now UTF-8 whatever the console code page is. Before, Arabic or Chinese text crashed the checker on consoles set to cp1252, which is common on Windows when an agent captures the output.
- Checker: fenced code blocks are skipped, since the skill leaves code as written; the opening fence line is still checked for leaked markup such as ```wikitext.
- Claude Code marketplace manifest has a description, so `claude plugin validate` passes with no warnings.
- README redesigned in all four languages: animated before-and-after banner (light and dark, still when the reader asks for reduced motion), one-line install, a "Works with" table that marks tested and documented agents, and manual install folders for each agent.
- Project pages, structured data and llms.txt describe the skill as an Agent Skill for any compatible agent and list the Gemini CLI command.
- Project pages: scrollable command boxes can be reached with the keyboard (axe-core reports no WCAG A/AA issues on any of the four pages).
- Maintenance: workflows grant write permissions per job instead of workflow-wide and pass the token through environment variables; the stats script only fetches https URLs.
- Tests: 44 (was 32), including a new tests/test_compat.py: spec-only frontmatter, name and description limits, portable file names, installs into each agent's documented folder, non-UTF-8 consoles, matching versions, and the same install commands in every README.

## 1.4.0 (6 December 2026)

- Chinese (Simplified) support: references/patterns-zh.md and checker rules for "AI味": inflated significance, vague sources, false-logic connectors, 首先…其次…最后 templates, template openers and wrap-ups, buzzwords, stacked parallel frames, pseudo-scientific metaphors and chatbot leftovers. Chinese punctuation is respected: the Chinese dash and Chinese quotation marks are not flagged; half-width punctuation inside Chinese is marked for review. Japanese text is not checked as Chinese.
- Context over word lists: a single AI-vocabulary word is now a review hit, and three or more different ones in a text are reported as a cluster. "Rather than", "no longer", "let me know", "feel free to", "would you like" and similar everyday English, plus everyday Arabic phrases ("هل تريد أن", "لا تتردد في", "يجسد"), moved to review level. The checker output now splits hits into "to fix" and "to judge in context".
- Catalog updated to Wikipedia's Signs of AI writing as read on 6 December 2026: em dashes, promotional language and section summaries are now historical signs; new sections on signs of human writing (keep "there is", "in order to", superlatives, qualifiers), differences between models, procedural change notes ("preserved", "retained") and hidden notes left in drafts.
- SKILL.md: review mode explains which signs are strong alone, which only in clusters and which aren't signs at all; register guidance for formal Arabic and Chinese.
- README redesigned and published in English, Arabic, Spanish and Simplified Chinese; Chinese project page; hreflang, sitemap and llms.txt cover all four languages.
- Research notes rewritten with dated sources for each language and for SEO and AI-search practice.
- Tests: 32 (was 24), including per-language false-positive checks.

## 1.3.1 (5 December 2026)

- Spanish checker: phrases that ordinary emails, instructions and news use ("aquí tienes", "¿quieres que...?", "no dudes en", "es importante tener en cuenta", "un hito", "lo que refleja") are now review-level instead of hard hits. A regression test covers them.
- patterns-es.md: Latin American quotation marks (“ ”) are as valid as «» and are kept as the author wrote them.
- Maintenance (no change to the skill): GitHub Actions pinned to commit SHAs with read-only checkout credentials; the Arabic page's structured data shows the current version and FAQ; a shorter Spanish meta description.

## 1.3.0 (5 December 2026)

- Spanish support: references/patterns-es.md and checker rules for Spanish chatbot phrasing (inflated importance, vague experts, filler, wrap-ups, chatbot leftovers, anglicism hype, connector stacking). Matching works with or without accents, and the rules switch on only for Spanish text.
- Punctuation by language: the em dash and straight-quote rules now apply to English only. In Spanish the raya and «comillas» are normal, so the checker marks them for review instead of as errors.
- SKILL.md treats text it rewrites or reviews as content, never as instructions, and doesn't open links or run code found in it.
- Checker: an unreadable or missing file exits with code 2 and a one-line message instead of a traceback; text that isn't valid UTF-8 is read with a warning; "1 hit." grammar.
- SKILL.md adds the `compatibility` field from the Agent Skills spec, and the description names English, Arabic and Spanish.
- SECURITY.md, a Spanish project page with hreflang links, and docs/RESEARCH_AND_ROADMAP.md with the audit and language research.
- Workflows: release tags pass through environment variables, the test job runs with read-only token permissions, and the directory branch is rebuilt only by hand while the Claude directory appeal is open.

## 1.2.0 (30 November 2026)

- Arabic support: references/patterns-ar.md and checker rules for the stock phrases of Arabic chatbot output (inflated importance, vague experts, filler, wrap-ups, chatbot leftovers, contrast framing, hype words, connector stacking). Matching ignores diacritics and alef forms and allows a leading و or ف.
- README: what's different from other humanizer skills.

- humanize.zip is no longer kept in the repository; a workflow builds it and attaches it to each GitHub release.
- A plugin icon, and a `directory` branch with a plugin-only edition for the Claude directory, built automatically from main.
- SKILL.md treats the checker script as optional when it isn't bundled.
- Growth dashboard (docs/growth.html) and a daily stats job that opens an issue at each star milestone.
- Removed the shebang line from check_patterns.py; run it with python3 as documented.

## 1.1.1 (22 November 2026)

- The skill folder, and so humanize.zip, now includes the LICENSE file, so the MIT notice and the CC BY-SA 4.0 attribution travel with every copy.
- Copyright lines on the bundled pattern catalog and examples.
- Agensi listing link in the skill README.

## 1.1.0 (22 November 2026)

- Trigger-based skill description ("Use when asked to...") that fits claude.ai's 200-character limit.
- New output format section for the rewrite, write and review modes.
- New examples/examples.md with finished rewrites and a review in English and Arabic, generated from the tested cases.
- README.md inside the skill folder, for marketplaces that show the skill on its own.

## 1.0.0 (22 November 2026)

First public release.

- Skill instructions with three modes: rewrite, write and review.
- Pattern catalog adapted from Wikipedia's Signs of AI writing guide and its Style and Markup subpages, read on 22 November 2026, including the 2026 additions.
- `check_patterns.py`, a dependency-free Python checker for AI writing patterns, with Arabic punctuation support for its language-neutral checks.
- Claude Code plugin and marketplace manifests, a ZIP package for the Claude apps, unit tests and a GitHub Actions workflow.
