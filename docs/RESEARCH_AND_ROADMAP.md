# Humanize: research and roadmap

Section 7 updated 24 December 2026, for version 1.7.0; the rest was last updated 6 December 2026, for version 1.4.0. Earlier reviews: 5 December 2026 (1.3.0 and 1.3.1).

Every source below has the date I read it. Each claim is marked "measured" (a number from a study or from data I looked at), "reported" (a published description without its own measurement), "editorial" (my judgement from several sources) or "recommendation". Nothing here is a search-volume or traffic figure unless it says where the number came from.

## 1. What the skill is built on

### 1.1 Wikipedia's guide (primary source for English)

[Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), WikiProject AI Cleanup, read in full on 6 December 2026 (the page was last edited at 06:29 UTC that day; about 97,500 characters of body text). Every section was compared with `references/patterns.md`.

| Section on the page | Covered in | Change in 1.4.0 |
| --- | --- | --- |
| Caveats: detectors and human judgement | SKILL.md (Review), patterns.md intro | Added the 2025 findings the page cites |
| Content: significance and legacy, "shaped discussions", notability, identification by sources, online presence, superficial "-ing" analysis, vague connection, weasel attribution, challenges formula, "Awards and recognition" | patterns.md Content; checker tags significance, notability, identifies-as, online-presence, ing-tail, vague-link, weasel, challenges-formula | None needed |
| Language: AI vocabulary by era, copula avoidance, negative parallelisms (three forms), lists as proper nouns, rule of three | patterns.md Language; checker | A single vocabulary word is marked for review; three or more different ones count as a cluster, which is a hit to fix, as the page advises |
| Style: title case, bold, inline-header lists, heading levels, emoji, curly quotes | patterns.md Style; checker | None needed |
| Communication for the user: collaborative replies, source hedges (three eras), placeholders, date and URL placeholders | patterns.md; checker chatbot, source-hedge, placeholder | Added hidden notes left in drafts and "before publishing" |
| Markup and citations: Markdown, chatbot citation code, broken links, invalid DOIs and ISBNs, page-less book citations, utm_source, unused references | patterns.md Sources; checker chatbot-markup | Added fenced "wikitext" blocks |
| Comments and edit summaries | patterns.md Messages | Added procedural notes ("preserved", "retained", "avoided") and stress on sources |
| Miscellaneous: style shift, AfC statements, pre-placed templates, canned user pages, permissions gaming, differences between LLMs, bias | patterns.md Wikipedia-only and Differences between models | Added differences between models |
| Signs of human writing | patterns.md (new section), SKILL.md "Write it this way" (now "Writing defaults") | New: keep "there is", plain verbs, superlatives, qualifiers, "in order to" |
| Ineffective indicators | patterns.md Not reliable signs; SKILL.md Review | Unchanged |
| Historical indicators: promotion (2023 to 2025), knowledge cutoffs, section summaries, refusals, em dashes (2022 to September 2026), cut-offs, old access dates, elegant variation | patterns.md Older signs | Moved em dashes and promotion here, with dates |

What changed on the page between 22 November and 6 December 2026 (measured, by comparing the two readings): em dashes and promotional language became "historical"; the most common current signs are listed as Markdown, AI edit summaries, source hedges, vague association and identification by primary sources (October 2026); new sections on signs of human writing, differences between models, bias and permissions gaming.

### 1.2 Research the page cites, checked at the source (read 6 December 2026)

| Source | What it supports | Kind |
| --- | --- | --- |
| Reinhart et al., "Do LLMs write like humans? Variation in grammatical and rhetorical styles", PNAS, 25 Feb 2025, [doi:10.1073/pnas.2422455122](https://doi.org/10.1073/pnas.2422455122) | Instruction-tuned models use present-participle clauses at 2 to 5 times the human rate and nominalizations at 1.5 to 2 times; GPT-4o uses the agentless passive at about half the human rate; instruction tuning widens the gap. Supports the "-ing tail" and noun-heavy-style rules | measured |
| Kobak et al., "Delving into LLM-assisted writing in biomedical publications through excess vocabulary", Science Advances 11(27), 2 Jul 2025, [doi:10.1126/sciadv.adt3813](https://doi.org/10.1126/sciadv.adt3813) | Excess-vocabulary method on over 15 million PubMed abstracts; style words like "delves" rose abruptly after 2022. Supports tracking vocabulary by era and in aggregate, not per word | measured |
| Juzek and Ward, "Why Does ChatGPT 'Delve' So Much?", COLING 2025, pp. 6397 to 6411, [ACL Anthology](https://aclanthology.org/2025.coling-main.426/) | 21 focal words overused in scientific abstracts; mixed evidence that learning from human feedback causes it. Supports reading the vocabulary list literally (synonyms are not suspect) | measured |
| Russell, Karpinska and Iyyer, ACL 2025 (cited by the page) | People who often use ChatGPT for writing detect AI text well; others are near chance. Supports "never claim certainty" | measured (as reported by the page) |
| Dugan et al., RAID benchmark, ACL 2024 (cited by the page) | Detectors are fragile to paraphrasing and unseen models. Supports "no detector promises" | measured (as reported by the page) |

### 1.3 Chinese sources (read 6 December 2026)

| Source | What it supports | Kind |
| --- | --- | --- |
| Guo et al., "How Close is ChatGPT to Human Experts?", [arXiv:2301.07597](https://arxiv.org/abs/2301.07597), Jan 2023. HC3 corpus with 12,853 Chinese questions | ChatGPT answers are longer, organized, define concepts first, stay neutral and show little emotion | measured |
| 简圣宇 (Yangzhou University), 《智能写作的"AI味"问题》, 中国社会科学报, 3 July 2026, [cssn.cn](https://www.cssn.cn/skgz/bwyc/202607/t20260703_6057355.shtml) | Safe, bland vocabulary; sentences of too-even length; three- or four-part templates; fixed connectors (首先、其次、总之, 值得注意的是); empty closings (由此可见, 具有重要意义) | reported (expert essay) |
| RUC 新闻坊 (Renmin University journalism), 《"AI味"到底是什么味儿?》, Huxiu, 24 September 2025, [huxiu.com](https://www.huxiu.com/article/4784376.html) | 142 Xiaohongshu posts coded into 215 passages; AI essays from seven models vs student essays: 对偶 4 per essay vs 0.67, more 排比, 比喻, 引用; AI used fewer dashes (0.58% vs 0.85%); all seven models opened the same essay almost identically | measured (small sample, one genre) |
| 字母榜, 《DeepSeek式的AI味》, TMTPost, 30 June 2025, [tmtpost.com](https://www.tmtpost.com/7611506.html) | DeepSeek's pseudo-scientific metaphors (量子纠缠, 熵增, 拓扑, 赛博); ChatGPT's polite hedges (探索, 可能性, 值得注意的是) | reported |
| 王左中右, 《暂时不敢用deepseek写作了》, Huxiu, 18 March 2025 | Same DeepSeek metaphor habit, from a writer's experience | reported |

Decision taken from these: the Chinese dash is not flagged (the RUC measurement points the other way from English); Chinese quotation marks are not flagged; formal 公文 register is not treated as a sign. Thresholds for even sentence length in Chinese (12 to 40 characters for 90% of eight or more sentences) are editorial and marked for review.

### 1.4 Spanish sources

Spanish Wikipedia has no equivalent pattern page (checked 5 December 2026). The Spanish list rests on editorial judgement plus journalism that lists recurring Spanish phrasing ([Genbeta](https://www.genbeta.com/a-fondo/no-necesitas-detector-textos-para-ia-11-senales-para-descubrir-que-escrito-esta-hecho-inteligencia-artificial), [Infobae, 3 July 2024](https://www.infobae.com/tecno/2024/07/03/estas-son-las-palabras-que-revelan-que-un-texto-fue-escrito-con-inteligencia-artificial/)). I found no peer-reviewed study of Spanish chatbot phrasing. This is the weakest-sourced language and the first candidate for native-speaker review.

## 2. Problems found and fixed in 1.4.0

| # | Finding | Class | Fix |
| --- | --- | --- | --- |
| 1 | Every English AI-vocabulary word was a hard hit on its own, so "the landscape photo" or "our key concern" failed the check. Wikipedia says one or two words may be coincidence | Logic problem (blind word list) | Single words are review-level; three or more different ones are reported as a cluster |
| 2 | "Rather than", "no longer", "let me know", "feel free to", "would you like", "here's a" were hard hits, so an ordinary email failed | False positives | Moved to review-level tags (contrast, chatbot-soft) |
| 3 | Chinese text was split into sentences on Latin punctuation and spaces, so rhythm and list checks did nothing, and the em-dash and curly-quote rules would fire on correct Chinese punctuation | Missing language support | Chinese module: line detection (Han characters, no kana), NFKC normalization, Chinese sentence splitting, dash and quote rules per language |
| 4 | The catalog described em dashes and promotional prose as current signs; Wikipedia moved them to historical indicators | Outdated content | Catalog and SKILL.md updated |
| 5 | Signs of human writing were not in the catalog, so an over-zealous rewrite could remove them | Gap | New section; SKILL.md tells the agent to keep them |
| 6 | The checker printed one total, so agents could not tell what to fix | Usability | Output now says "N to fix, M to judge in context" |

Tests: 32 pass (24 before), including false-positive tests in each language and a test that Japanese is not checked as Chinese.

## 3. Search, AI answers and multilingual discoverability

### 3.1 Established practice (official documentation)

| Practice | Source (read 6 December 2026) | Applied |
| --- | --- | --- |
| Generative AI features in Google Search (AI Overviews, AI Mode) use normal indexing; no special files, AI text files, markup or Markdown are needed; AEO and GEO are SEO | Google Search Central, [Optimizing your website for generative AI features](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide), updated 2 Dec 2026 | Focus on crawlable pages with clear headings, unique content and accurate facts |
| Mass-produced pages for query variations can violate the scaled content abuse policy; "chunking" content and chasing inauthentic mentions don't work | Same page | No doorway or keyword-variant pages; one page per language |
| FAQ rich results are no longer shown | Google Search Central, [FAQPage documentation](https://developers.google.com/search/docs/appearance/structured-data/faqpage); history in the [August 2023 post](https://developers.google.com/search/blog/2023/08/howto-faq-changes) | FAQ markup kept only because the visible FAQ exists and the markup is harmless; no claim of rich results |
| Localized versions need reciprocal hreflang links including a self-reference, plus x-default | Google Search Central, [localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions) | All four pages list en, ar, es, zh-CN and x-default |
| Baidu does not use hreflang; it relies on the page language and Simplified Chinese content | Third-party Baidu guides (Chinafy, Liquid Light); no official Baidu page found | `<html lang="zh-CN">` and a content-language meta on the Chinese page |

### 3.2 Research and experimental practice

| Practice | Source | Status |
| --- | --- | --- |
| Adding credible citations, quotations and statistics raised a source's visibility in generated answers by up to 40% in a constructed test engine | Aggarwal et al., "GEO: Generative Engine Optimization", KDD 2024, [doi:10.1145/3637528.3671900](https://doi.org/10.1145/3637528.3671900) | Experimental: one setup (top-five Google results fed to GPT-3.5), measures share of the answer, not clicks. Applied only as "cite real sources", which is good practice anyway |
| llms.txt | Community proposal; Google says its search ignores such files | Kept, labelled as optional; harmless for other tools |

### 3.3 Observed data (not estimates)

- Google Search Console, 3 months to 5 December 2026: 133 impressions, 2 clicks, average position 11.3 across 46 countries; the largest were the United States (24 impressions), India (12), Egypt (8) and the United Kingdom (8). Too small to describe the audience.
- Spanish page: "unknown to Google" on 5 December; indexing requested that day. On 6 December Search Console reported "URL is on Google, page is indexed" (confirmed).
- Chinese page: "unknown to Google" on 6 December; indexing requested and IndexNow accepted the URL (HTTP 200). Not yet confirmed.
- The submitted sitemap showed "Couldn't fetch" after resubmission on 5 December while the file returned HTTP 200. Not yet resolved.
- Search volumes: none. The Semrush account returned "no API units" on 5 and 6 December.

## 4. Languages

The project supports exactly three languages: English, Spanish and Simplified Chinese. Arabic was removed in 1.6.0 at the maintainer's request.

Chinese was added at the maintainer's request. For the record, the open-source competition is strongest in Chinese: on 5 December 2026 the most-starred Chinese humanizer skill on GitHub, op7418/Humanizer-zh, had about 24,400 stars (measured, GitHub search). Humanize's angle in Chinese is the same as elsewhere: context-aware rules, Chinese punctuation respected, facts tested.

No other language will be added. The earlier note that Brazilian Portuguese was the next candidate is withdrawn.

## 5. Status of published copies

The current status of every listing is kept in docs/COMPATIBILITY.md and in each release's notes.

## 6. Remaining work

- Root robots.txt: GitHub Pages serves nudarofficial.github.io/ only from a repository named nudarofficial.github.io, which doesn't exist (the root returns 404). The file at /humanize/robots.txt is not read by crawlers as the site's robots.txt. With no root file, crawlers treat the whole host as allowed, which is what this project wants; a root file is only needed to add rules or point to the sitemap from the root.

1. Native-speaker review of the Spanish and Chinese lists (Spain and Latin America for Spanish).
2. A larger, labelled test set per language, so false-positive rates can be measured instead of spot-checked.
3. Resolve the Search Console sitemap fetch error and confirm indexing of /zh/.
4. Move GitHub Actions to their current majors (checkout v6, setup-python v6) in a separate tested change.
5. After the Claude directory appeal is decided, restore the directory workflow's push trigger.

### Language strategy (decided 2 January 2027)

English is primary; Spanish and Simplified Chinese are secondary (policy in CONTRIBUTING.md).

- Not English only: the most starred skill found (blader/humanizer, about 86,000 stars) describes itself as editing English prose. Spanish had little competition in GitHub searches (the Spanish-language skills found had about a dozen stars at most). Chinese has proven demand but strong dedicated skills, so it is not a differentiator by itself. From 30 September to 30 December 2026 the Spanish and Chinese pages had 5 of the site's 9 Google clicks. The sample is very small. Removing them was also not shown to bring contributors.
- Not equal support: neither secondary list has had a valid native-speaker review, and one maintainer can't promise parity.
- Review around 27 January 2027: clicks and impressions per language page, native reviews received, and outside issues or pull requests per language.

## 7. Non-goals, alternatives and risks

As of 1.7.0.

Non-goals: promising a detector result; hiding AI help where a school, journal, employer or platform requires disclosure; writing Wikipedia article text; languages beyond the three in section 4; Traditional Chinese rules.

Alternatives not taken: a list of banned words alone (flags ordinary writing, see section 2); a detector score (people and detectors both misjudge); a checker that rewrites text (it can't tell an author's claim from filler); separate skills per language or mode (the rules about keeping claims would be copied into each).

Risks: an agent can still weaken or drop a claim, and results vary between runs (docs/validation-1.7.0.md); the Spanish and Chinese lists are editorial and not reviewed by native speakers; the source page changes, so the catalog dates; only Claude Code has been run with a live model; supplied material can carry instructions aimed at the agent, which the guardrails tell it to treat as content; an agent may answer without loading the skill (docs/COMPATIBILITY.md), and then none of its rules apply (the description names the trigger phrases, and the functional runs record whether the skill loaded). A review can be taken as proof of authorship (the verdict wording says only that signs are common in AI text). The checker step writes the text to disk (a new temporary directory, deleted afterwards). Accepted for 1.7.0 without further mitigation: the Spanish and Chinese lists stay editorial until a native speaker reviews them, and hosts other than Claude Code are untested with a live model.

Release bar: a person reads every claim that the live functional runs grade as failed or for review, and none of them may be dropped or weaker than the input. The tests report counts; they set no percentage.

Editorial decisions, with their reasons:

- The decline covers a limit, ban or disclosure duty the user states, not one the agent assumes. In live samples of a round 20 draft without the words "the user says", the request that mentions no rule was declined in 10 of 10; with them, in 0 of 10, and a stated ban was still declined in 4 of 4. The same disclosure sentence in the round 19 skill declined 1 of 16, so other wording nearby moves this behaviour too: resample it after any edit to the Guardrails.
- On a host that can't run code the reply does not announce the manual check: the user can't change the host, and the line would appear on every reply.
- Proofreading still reads the catalog and runs the checker: the checker is its net for lost or added items.
- The two reply lists stay separate copies: each reply type is read on its own, and they differ in a few lines.
- Rating thresholds, a separate translation mode and the checker's strength-word list are not spelled out in SKILL.md; the script and catalog hold the detail.
- No new checker options in 1.7.0 (a language flag, a translation mode, parsing of quoted spans). Each adds a flag or parser with new ways to fail, no failing case has been seen, and SKILL.md says what to check by hand.
- A "(review)" or "fine once" note does not lower a review rating by itself, so the same phrase rates the same in every language.
- The proofread rule stays in "Which rule wins": moving it under Modes would rank it below the overrides it switches off.
- A user's file is still copied before checking: the copy avoids an encoding judgement and keeps an in-place edit from overwriting the original being compared.
- Review stays prose, not numbered steps, and "stock wording" is defined where rewriting uses it.
- The checker's temporary files are not pushed to a file-writing tool. A review asked for that; in a live run where the tool could not write to the temporary folder, the agent saved the user's text in their working folder instead.
- "notably", "moreover" and "furthermore" stay in the checker's cluster list. A review asked to remove them; an author's own words are instead marked for judging when `--original` shows they were already there.
- The checker runs at most twice. A third run was asked for; the hand comparison after the second covers the edits made then.
- Lines after the text are separated by a blank line only: no failure has been seen, and a horizontal rule is itself a listed sign.
- The "undetectable" rule stays before the decline rule and points to it.
- Traditional Chinese and other languages get a deliberate fallback (keep claims and punctuation, no word lists, `--neutral`): it limits harm on unsupported input and adds no language.
- The cleanup step stays step 4 of the checker procedure, and the sign-off rules stay a section of their own: reviewers have asked for both placements, and neither changes what an agent does.
- "Output format" has no introductory sentence: the one it had was cut as filler.
- The checker's summary-line test stays beside the exit code, because a launcher that fails to start the script can also exit 1.
- The two Wikipedia tasks stay spelled out, so their limits are kept.
- Strength words are not passed to the checker as arguments; the two-way match in Rewrite step 4 covers them without putting the user's words on a command line.
- A request only to proofread or to fix spelling, grammar or punctuation keeps the author's dashes, quotes and bold labels. Other rewrites still follow the house style below.
- In reviews that report a sign, the reply says the signs don't show who wrote the text.
- The checker does not treat a brief's wording as the author's: a brief mixes instructions with facts. SKILL.md tells the agent to keep it.
- The rerun and claim-keeping rules are repeated inside each mode's steps, so an agent following one mode meets them there.
- The never-invent list names overlapping categories (facts and details, numbers and statistics) so none reads as allowed.
- Section names in cross-references are written plain: hosts load the file as text, and each name matches a heading.
- English output has no em dashes or curly quotes, even where the input had them. The project chose one consistent punctuation style over keeping the input's habit; a writing sample or an instruction overrides it.
- Write mode uses the brief only and adds no general knowledge. A wider path would leave the agent to judge what is safe to add, which is the failure the guardrails exist to stop.
- The Wikipedia refusal applies to every language edition. The cited policy is English Wikipedia's; applying it everywhere is this project's own choice.
- The policy's two exceptions are stated in the SKILL.md Guardrail, not in the catalog, because the catalog ranks below the rules they suspend.
- Front matter and legal wording are edited only when the request names them; before, the Guardrail overruled such a request.
- The disclosure line is added when the request mentions a school, journal, employer or platform that may require disclosure, not for any text that might.
- A tone request such as "warmer" adds no praise, intensifier or claim.
- In reviews, an assistant leftover is a strong sign and a sign-off to readers is medium. Up to 1.7.0 both were strong, which marked ordinary emails as AI-written.
- When a rewrite keeps stock-sounding wording for an author's claim, one line after the text says so, so the author can supply a fact or allow softening.
- The catalog is read, and the checker run, at every length. A length threshold made short texts skip rules they needed, and reviewers found the cut-off unclear.

Limit of the evidence: the live test inputs overlap with `examples/examples.md`, so passing them does not show that the skill generalizes to other text. The rules about 变革, and about the noun that carries a claim, were added after the Chinese social case failed.

Decisions recorded after review run 9:

- The claim check is done by the writing agent, matching both ways. A second agent is not used: the skill has to work on hosts that have none, and it would send the user's text into another context.
- Naming a detector is not by itself an aim to hide AI help. The task is declined only when the user's stated aim is to hide it from a body that limits, bans or requires disclosing it.
- Release bar, not yet done: a person reads rewrites of inputs that are not in examples.md or the test kit and judges whether they read more human, as well as whether every claim is kept.

Decisions recorded after review run 8:

- The claim list stays in the agent's working notes; it is not saved to a file. Saving it would put more of the user's text on disk with no measured benefit. The last step matches each listed item to a sentence of the draft.
- Strength ratings stay under Common signs; a sign the catalog itself calls weak, or of little weight on its own, is weak.

Decisions recorded after review run 7, where reviewers asked for opposite things:

- Strength ratings live in SKILL.md only, under Common signs. One review asked for them there and a later one asked to move them into the catalog; one home in SKILL.md means Review mode reads them in one place.
- The lines allowed after a rewrite are a list. A shorter single principle was suggested; a list was also asked for, and it is what a format check can test.

## Appendix: 1.3.0 audit (5 December 2026)

Fixed in 1.3.0 and 1.3.1: checker crash and ambiguous exit code on unreadable files; a prompt-injection guardrail for pasted text; per-language punctuation rules (the English em-dash rule had contradicted Spanish norms); release tag passed through an environment variable; read-only token for tests; GitHub Actions pinned to commit SHAs with `persist-credentials: false`; the `compatibility` frontmatter field; Spanish everyday phrases moved to review level.

Copyright © 2026 nudarofficial, CC BY-SA 4.0.
