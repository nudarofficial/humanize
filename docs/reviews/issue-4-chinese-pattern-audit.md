# Issue #4: Chinese (Simplified) pattern list, preliminary technical audit

Status: **not a native-speaker review.** This is a technical and consistency audit prepared by an AI assistant (Claude) on 20 December 2026, against commit `60ca4b3`. It does not say whether any phrase is a real sign of "AI味", and it must not be quoted as approval of the list. Issue #4 stays open until a native speaker of Simplified Chinese has done the review the issue describes.

Files audited: `skills/humanize/references/patterns-zh.md` and `skills/humanize/scripts/check_patterns.py`: `ZH_PHRASES` (lines 159-178), `ZH_REVIEW` (line 179), `ZH_PATTERNS` (lines 180-191), `is_chinese_line` (line 199), `zh_norm` (line 205). Line numbers refer to commit `60ca4b3`; the branch changes none of these files.

## How the findings were produced

- Read the whole list and the checker tables and compared them entry by entry.
- Counted entries: 108 phrases in 11 tags, plus 10 regular-expression rules (lines 181-190). Six tags are review-level, five are fix-level. The counts and the comparison of the list with the tables are reproducible with the commands in Appendix B.
- Ran the checker on the **synthetic probe sentences** in Appendix A (26 probes). A probe is a plain, everyday-style sentence that the assistant made up to test one rule. Whether a probe reads as natural Chinese is a [L] question that this audit does not answer. **Probes are not human-written text** and say nothing about real-world false-positive rates. Appendix B re-runs every probe and compares the result with the table.
- Ran the existing suite before and after: 242 tests before; 252 after adding `tests/test_pattern_tables.py`; all pass.

Finding types: **[T]** a directly reproducible technical observation (a count, a line reference, what the checker does with a given input). **[L]** a linguistic judgment or interpretation that only a native speaker can validate. Every finding in section A is labelled [T]. Where a finding raises a linguistic question, that part is written as an explicit [L] question and is not asserted. Section B is [L]. Severity describes the technical observation, not how often real text triggers it. High = the main observation is that a fix-level (non-review) rule fires on a synthetic probe sentence. Medium = the code and the list disagree, the code misses variants the list says it covers, or there is a documentation or test coverage gap. Low = review-level rules only, redundancy, or an informational note. Precedence: a finding that concerns review-level rules only is Low even if it also notes a documentation gap; a finding that is mainly a disagreement between the code and the list is Medium even if a fix-level rule also fires on a probe.

## A. Confirmed technical findings

| ID | Sev | Location | Finding | Evidence (Appendix A) | Recommended action |
|---|---|---|---|---|---|
| ZH-T1 [T] | High | `zh-chatbot` (check_patterns.py:166) and the regex at line 182; patterns-zh.md "Chatbot leftovers" (lines 48-52) | `希望对你有帮助`, `如有其他问题`, `如果你/您还有其他问题`, `当然可以!` and `好问题!` are fix-level, and the four probed ones (`希望对你有帮助`, `如有其他问题`, `当然可以!`, `好问题!`) fire on synthetic probes. The list gives review-level status to `以下是`, `让我们一起` and others, and says why: people write them too (line 51). [L] Whether that reason also applies to the fix-level phrases is for the native reviewer. | ZH-P01 to ZH-P04: `zh-chatbot`. | Native reviewer decides which become review-level. The change touches the checker, so it needs a separate approved change. |
| ZH-T2 [T] | High | regex at check_patterns.py:181 (`扮演...角色`) | The regex needs `扮演` followed by `着` or `了`, then up to six characters, then `重要`, `关键`, `核心`, `举足轻重`, `至关重要` or `不可或缺`, then an optional `的` and `角色`. It does not distinguish figurative from literal acting. ZH-P05 (`扮演了一个重要的角色`, describing a film role) is flagged. ZH-P06, a plain acting sentence with neither `着/了` nor a qualifier, is not, and an existing test pins that (`tests/test_humanize.py:444`). The list describes the rule as catching the translationese "plays a role" (patterns-zh.md line 18). | ZH-P05: `zh-significance`. ZH-P06: no hit. | Candidate false positive for the literal sense, pending native-speaker review. Narrowing needs a checker change. |
| ZH-T3 [T] | High | `zh-weasel` (check_patterns.py:163) vs patterns-zh.md lines 25-27 | The list names `有研究表明` as a flagged phrase (line 25) and says `研究表明` followed by a real citation is fine (line 27). The code never flags `研究表明` alone. It flags `有研究表明` and `有研究显示` at fix level whether or not a citation follows, because it cannot see one. The list names the phrase but does not say whether a citation changes the verdict, so this is neither a documented exception nor a contradiction of line 27. A cited sentence that begins `有研究表明` is still a fix-level hit. [L] Whether the `有` form should be review-level when a citation follows is for the native reviewer. | ZH-P07 (`有研究表明`, with `[1]`): `zh-weasel`. ZH-P08 (`研究表明`, with `[1]`): no hit. | Clarify in the list whether the `有` form is flagged when a citation follows. |
| ZH-T4 [T] | High | `zh-source-hedge` (check_patterns.py:169); patterns-zh.md line 52 | `根据现有资料`, `不应被视为`, `并不足以证明` and `未被广泛报道` are fix-level. The list names `根据现有资料` and `不应被视为` under "Chatbot leftovers" as "Source hedges" (line 52); `并不足以证明` and `未被广泛报道` do not appear in the list. ZH-P09 and ZH-P10 are flagged. [L] Whether source hedges belong with chatbot leftovers, and whether they should be fix-level, is for the native reviewer. | ZH-P09, ZH-P10: `zh-source-hedge`. | Native reviewer to rate each. |
| ZH-T5 [T] | Medium | regex at check_patterns.py:188 | The second alternative, `不仅[^。!?;]{1,24}更是`, matches `不仅` followed by 1 to 24 characters, none of them `。`, `!`, `?` or `;`, then `更是`. Commas are not excluded, so a match can span clauses but not a sentence end (full-width `！？；` are converted to half-width by `zh_norm` before matching). This is broader than the list's `不仅仅是……更是……` (line 39). The first alternative adds a match only when the gap after `不仅仅是` is 23 or 24 characters, because the second alternative already covers shorter gaps. | ZH-P11 (`不仅仅是`) and ZH-P12 (plain `不仅`): both `zh-parallelism: 不仅…更是`. Appendix B, command B3, prints the gap test (gap 22: both alternatives match; gap 23: only the first). | [L] Native reviewer to say whether bare `不仅...更是` should be a sign at all. |
| ZH-T6 [T] | Low | `zh-common` (check_patterns.py:177) and `zh-significance` (line 160) | Overlapping entries. `具有重要意义` contains `重要意义` (same tag, redundant). `起着举足轻重的作用` and `发挥着举足轻重的作用` contain `举足轻重` (a different tag), so one phrase gets a fix-level and a review-level hit. `扮演着至关重要的角色` and `扮演着关键角色` are also matched by the regex at line 181. | ZH-P13: `zh-significance; zh-common (review)`. Appendix B, commands B2 and B3, list the containments and the regex matches. | Optional cleanup. Removing the redundant entries should not change which tags are reported; this was not tested because it needs a code change. |
| ZH-T7 [T] | Low | `zh-sci-metaphor` (check_patterns.py:175) | `坍缩` and `拓扑` fire on literal technical use. The list says the metaphors are fine "in a physics or maths text" (line 45), but the checker cannot tell. The tag is review-level. `坍缩` is not in the list. | ZH-P14, ZH-P15: `zh-sci-metaphor (review)`. | Keep review-level. Document `坍缩`. |
| ZH-T8 [T] | Low | `zh-hype` (check_patterns.py:173) | `全方位`, `重塑`, `颠覆`, `无缝` and `助力` are review-level entries. `一场革命`, `新范式` and `无缝` are in the table but not in the list. | ZH-P16 (`全方位`): `zh-hype (review)`. | Document the missing entries. |
| ZH-T9 [T] | Medium | regex at check_patterns.py:184 | The regex `注入了?[^,。!?;]{0,8}(活力\|动能\|动力)` fires on a sentence about a literal engine. The list names `为……注入了新的活力/动能` (patterns-zh.md line 20) and does not name `动力`, so the code is broader than the list. | ZH-P17: `zh-significance`. | [L] Native reviewer to say whether the `动力` alternative should stay. |
| ZH-T10 [T] | Medium | patterns-zh.md vs `ZH_PHRASES` | 47 of the 108 phrases do not appear verbatim in the list (compared after `zh_norm`). The comparison is verbatim only. One example whose wording differs from a listed phrase: `如有其他问题` (the "Chatbot leftovers" section lists `如果你还有其他问题`). These eleven do not appear in the list verbatim: `坍缩`, `无缝`, `一场革命`, `新范式`, `不可否认的是`, `需要注意的是`, `简而言之`, `归根结底`, `在数字化时代`, `不可磨灭的贡献`, `书写了传奇`. [L] Whether any of them counts as a variant of a listed phrase (for example `不可磨灭的贡献` next to the listed `不可磨灭的印记`, or `需要注意的是` next to `值得注意的是`) is for the reviewer. | Appendix B, command B2, prints 47 and confirms the eleven named phrases. | Add these phrases to the list, or remove them from the table, after native-speaker review. |
| ZH-T11 [T] | Low | three-item rule (check_patterns.py:360-361) | The rule that flags three items joined by `、` is not described in patterns-zh.md. It is review-level. | ZH-P18: `three-item list (review)`. | Document it, or leave it to the reviewer to judge. |
| ZH-T12 [T] | Low | `is_chinese_line` (check_patterns.py:199) | Chinese rules run on lines that have at least four Han characters, no kana, and Han characters making up at least half of the letters. A Traditional Chinese line is treated as Chinese, so rules that do not depend on the phrase tables apply to it, but the phrase tables are Simplified, so Traditional spellings do not match them. Mixed Chinese-English lines can fall below the half-Han threshold and are then skipped. Traditional Chinese is outside the issue's scope. Informational. | ZH-P19: a Traditional line with half-width punctuation gets the half-width review hit. ZH-P20: a Traditional `綜上所述` gets no hit. | None. |
| ZH-T13 [T] | Medium | tests | The repository has four Chinese cases in `tests/cases.json`: `zh-rewrite-social-post`, `zh-rewrite-formal`, `zh-review-social-post` (five expected tags) and `zh-review-human-paragraph`. `tests/test_humanize.py` also has Chinese tests: `test_chinese_patterns` (line 434, which includes the plain acting sentence at line 444), `test_chinese_clean_text_and_punctuation` (line 446), `test_chinese_everyday_phrases_are_review_only` (line 452) and `test_japanese_is_not_checked_as_chinese` (line 457). Of these, the only paragraph that is labelled human is `zh-review-human-paragraph`, and its provenance is unknown (see the Issue #5 document). With 108 phrases and 10 regexes, a handful of hand-made strings cannot show a false-positive rate. | `tests/cases.json`, `tests/test_humanize.py`. | More labelled human text (roadmap section 6). |

What checked out: no phrase appears twice in the table, every phrase is valid after `zh_norm`, every review tag exists, every table entry is reachable through `check()`, and every regex tag is known. `tests/test_pattern_tables.py` pins these. The punctuation rules match the list: `——` gives no hit (ZH-P23), a lone `—` is marked for review (ZH-P24, check_patterns.py:300-302), curly quotes in a Chinese line give no hit (ZH-P25, line 306), straight quotes are marked for review (ZH-P26, line 359), and half-width punctuation is marked for review (ZH-P19, lines 357-358).

## B. Linguistic questions for a native speaker [L]

The "technical note" column says what the code does. It does not say whether a phrase is a sign of "AI味". Please say which regional background you write in (mainland, Singapore, other) if it matters to your answers.

| Section of patterns-zh.md [L] | Entries to rate | Technical note | Questions |
|---|---|---|---|
| Inflated significance (line 14) | `起着/发挥着至关重要的作用`, `举足轻重的作用`, `扮演着重要的角色`, `具有里程碑意义`, `有力见证`, `不可磨灭的印记`, `浓墨重彩的一笔`, `彰显了`, `深刻诠释了`, `开启/谱写了……新篇章`, `为……注入了新的活力/动能`; review-level: `发挥重要作用`, `具有重要意义`, `不可或缺` | Fix-level except the review-level entries of `zh-common`. `彰显了` and `具有里程碑意义` are in the fix-level table. | Which are ordinary in 公文, news and school essays? Should `彰显了` or `里程碑` be review-level? Is the "plays a role" claim about `扮演` right when the sentence is about an actor (ZH-T2)? |
| Vague sources (line 23) | `有专家指出`, `业内人士认为`, `有研究表明`, `不少专家认为` and variants | Fix-level, with or without a citation (ZH-T3). | Is `有研究表明[1]` ordinary in academic or popular-science writing? Should a citation make it fine, as the list says of `研究表明`? |
| Filler and false logic (line 29) | `值得注意的是`, `需要指出的是`, `值得一提的是`, `毋庸置疑`, `不言而喻`; review: `首先……其次……最后`, `一方面……另一方面`, `在当今……的时代`, `随着……的不断发展`, `总而言之`, `综上所述`, `总的来说`, `由此可见`, `不难看出` | Mixed. `首先……其次……最后` is a document-level rule (check_patterns.py:381-382; it needs `首先` and `其次` plus `最后`, `再次` or `此外` anywhere in the text) and is review-level (ZH-P21). `一方面……另一方面` has no code rule (ZH-P22). The template openers and wrap-ups are review-level. | Are `毋庸置疑` and `不言而喻` ordinary in commentary, or a sign? Is `由此可见` a normal inference marker in essays? Is a whole-text `首先/其次/最后` check too blunt for a how-to list? |
| Contrast and parallel frames (line 36) | `不是……而是……` (review), `不仅仅是……更是……`, `这不是……这是……`, `与其说……不如说……`, stacked 对偶 and 排比 | Regex rules, with the breadth issue in ZH-T5. Stacked 对偶 and 排比 have no rule of their own; the nearest code is a review-level check that flags text whose sentences are all of similar length (check_patterns.py:383-385). | Is `不仅……更是……` or `与其说……不如说……` ordinary in essays? Is the 对偶 count claim (about four per AI essay against 0.67 for students) from the cited study enough to flag, or only a note? |
| Buzzwords and borrowed metaphors (line 42) | `赋能`, `助力`, `抓手`, `闭环`, `底层逻辑`, `颗粒度`, `深度融合`, `全方位`, `多维度`, `深度剖析`, `深入探讨`, `重塑`, `颠覆`, `解锁`; `量子纠缠`, `熵增`, `拓扑`, `克莱因瓶`, `赛博`, `时间的褶皱` | Review-level. | Which are workplace jargon rather than AI? Is `赛博` or `拓扑` ever neutral outside technical text? |
| Chatbot leftovers (line 48) | `希望以上内容对您有所帮助`, `如果你还有其他问题`, `欢迎随时提问`, `作为一个人工智能`, `这是一个很好的问题`, `当然可以!`; the review-level `以下是`, `让我们一起`, `你的观察很敏锐`, `我能理解你的感受`; hedges `公开资料有限`, `根据现有资料`, `相关信息并未公开`, `不应被视为` | Fix-level except `zh-chatbot-soft`. The list names four entries as review level; the table has six (it adds `一起来看看` and `我来为你`). The hedges are fix-level (ZH-T4); the fix-level chatbot lines are in ZH-T1. | Which of the fix-level lines do people write by hand? Do the source hedges belong with chatbot leftovers? |
| Punctuation and typography (line 54) | `——` as the dash, `“”` and `「」`, full-width `，。？！：；`, spaces between Chinese and Latin text, no title case | The probed rules agree with the list: the double dash, the single dash, curly quotes, straight quotes and half-width punctuation (see "What checked out"). The statements about spacing between Chinese and Latin text and about Title Case headings were not probed. | Are the claims about the dash and the spacing right for current mainland style guides? |
| Rewriting Chinese (line 64) | keep register, concrete verbs (`提高了一倍` for `实现了显著提升`), vary rhythm, keep numbers, Simplified only | Advice only, no code. | Are the examples natural? Is "don't line up three balanced clauses" good advice for 公文? |

## C. Recommended actions, in order

1. **Native review** (needs a person). Use the worksheet below.
2. **List edits wait for the native review.** Pattern-list edits are not prepared or applied before it; any list changes should be made together with that review, and the file ships inside the release package. Candidates to consider then: clarify whether the `有` form of `研究表明` is flagged when a citation follows (ZH-T3); add the undocumented phrases and entries to the list, or remove them from the table (ZH-T10, ZH-T7, ZH-T8); document the three-item rule (ZH-T11) and the similar-sentence-length rule; say that stacked 对偶 and 排比 and `一方面……另一方面` have no rule of their own.
3. **After the native review, a separate approved change** to move rules between fix-level and review-level and remove redundant entries (ZH-T1 to T6, T9).
4. **Candidate false-positive issues** for ZH-T1 and ZH-T2: to be opened with the repository template only if the native reviewer judges the flagged probe sentences to be ordinary Chinese.

## D. Reviewer worksheet

Copy this into a comment on Issue #4 or a pull request description.

```
Reviewer: <name or handle>
Written Chinese background: <e.g. mainland, Singapore, ...>

Section: <name from patterns-zh.md>
Entry | Real AI味 / Normal in everyday or formal Chinese / Needs a better example | Suggested change (keep, review-only, remove, rewrite) | One ordinary human sentence that shows why
```

Per the issue's "done when": every section reviewed with a short reason for each suggested change, and one ordinary human sentence for each suggested removal or review-only change. The reviewer supplies those sentences.

## E. What this audit does not claim

- It does not say any phrase is a real sign of AI-written Chinese.
- It does not say the list is wrong. It says where the list and the code disagree, where rules fire on synthetic probe sentences, and what a native reviewer should decide.
- The probes are not evidence of a false-positive rate.
- It does not review Traditional Chinese, which the issue puts out of scope.

## Appendix A. Synthetic probe sentences

Most sentences below were written by the assistant for this audit. Five reuse text from existing tests, whose authorship is not documented: ZH-P06 is the plain acting sentence at `tests/test_humanize.py:444`; ZH-P23 and ZH-P24 reuse the clause `英语作文还是得老师自己看——系统给的分数她不太信` (ZH-P24 with a single dash) from the string at line 447; ZH-P25 and ZH-P26 reuse `他说：“明天见。”然后就走了` and `我们等到九点才散` (ZH-P26 with straight quotes) from line 449. **All probes are synthetic. None is offered as human-written text** and none may be used as a human sample. "Expected tags" are the tags `check()` returns, in order, with `(review)` where the checker marks a hit review-level.

| Probe | Finding | Expected tags | Sentence (synthetic) |
|---|---|---|---|
| ZH-P01 | ZH-T1 | zh-chatbot | 希望对你有帮助，我昨天也遇到了同样的问题，重启路由器就好了。 |
| ZH-P02 | ZH-T1 | zh-chatbot | 如有其他问题，请拨打客服电话，我们工作日九点到六点在线。 |
| ZH-P03 | ZH-T1 | zh-chatbot | 当然可以！明天下午三点我在办公室等你。 |
| ZH-P04 | ZH-T1 | zh-chatbot | 好问题！我也不知道答案，晚点去问一下老师。 |
| ZH-P05 | ZH-T2 | zh-significance | 他在这部电影里扮演了一个重要的角色，拍了整整三个月。 |
| ZH-P06 | ZH-T2 | (none) | 他在话剧里扮演哈姆雷特的角色，演了三场。 |
| ZH-P07 | ZH-T3 | zh-weasel | 有研究表明，每天步行三十分钟可以降低血压[1]。 |
| ZH-P08 | ZH-T3 | (none) | 研究表明，每天步行三十分钟可以降低血压[1]。 |
| ZH-P09 | ZH-T4 | zh-source-hedge | 根据现有资料，这座桥建于1956年，具体的施工记录已经找不到了。 |
| ZH-P10 | ZH-T4 | zh-source-hedge | 这笔钱不应被视为奖金，而是对加班的补偿。 |
| ZH-P11 | ZH-T5 | zh-parallelism: 不仅…更是 | 不仅仅是价格便宜，更是服务态度好，所以我常去这家店。 |
| ZH-P12 | ZH-T5 | zh-parallelism: 不仅…更是 | 不仅价格便宜，更是服务态度好，所以我常去这家店。 |
| ZH-P13 | ZH-T6 | zh-significance; zh-common (review) | 这项政策起着举足轻重的作用，大家都知道。 |
| ZH-P14 | ZH-T7 | zh-sci-metaphor (review) | 网络拓扑如图2所示，交换机之间使用双链路连接。 |
| ZH-P15 | ZH-T7 | zh-sci-metaphor (review) | 这次地震造成的建筑坍缩范围不大，大部分房屋只是出现了裂缝。 |
| ZH-P16 | ZH-T8 | zh-hype (review) | 我们社区开通了全方位的免费班车，早晚各四班。 |
| ZH-P17 | ZH-T9 | zh-significance | 她给发动机注入了新的动力，车子终于能发动了。 |
| ZH-P18 | ZH-T11 | three-item list (review) | 这个周末我们去爬山，带了水、面包和香蕉，傍晚才回来。 |
| ZH-P19 | ZH-T12 | half-width punctuation in Chinese (review: use ，。？！) | 我們昨天去公園散步,然後回家吃晚飯。 |
| ZH-P20 | ZH-T12 | (none) | 我們昨天一起去公園散步，綜上所述，天氣很好，然後一起回家吃了晚飯。 |
| ZH-P21 | Section B | zh-enumeration: 首先…其次…最后 (review) | 首先，我们要检查水电。其次，我们要看门锁。最后，我们要拍照留证据。 |
| ZH-P22 | Section B | (none) | 一方面天气很冷，另一方面路也很滑，所以我们早点回家了。 |
| ZH-P23 | What checked out | (none) | 英语作文还是得老师自己看——系统给的分数她不太信，所以我们下周再讨论。 |
| ZH-P24 | What checked out | single dash (review: Chinese uses —— as the dash) | 英语作文还是得老师自己看—系统给的分数她不太信，所以我们下周再讨论。 |
| ZH-P25 | What checked out | (none) | 他说：“明天见。”然后就走了，我们等到九点才散，大家都回家了。 |
| ZH-P26 | What checked out | straight quotes in Chinese (review: use “” or 「」) | 他说："明天见。"然后就走了，我们等到九点才散，大家都回家了。 |

## Appendix B. Commands

Run all commands from the repository root. They read only repository files and change nothing.

**B1. Re-run every probe and compare with the table above.** Expected output: `26 probes, 0 mismatches`.

```
python3 - <<'PY'
import re, sys
sys.path.insert(0, 'skills/humanize/scripts')
import check_patterns as cp
rows, bad = 0, 0
for line in open('docs/reviews/issue-4-chinese-pattern-audit.md', encoding='utf-8'):
    m = re.match(r'\| (ZH-P\d+) \| [^|]+ \| ([^|]+) \| (.+) \|$', line.rstrip('\n'))
    if not m:
        continue
    pid, expected, text = m.groups()
    got = [tag for _, tag, _ in cp.check(text)]
    want = [] if expected.strip() == '(none)' else [e.strip() for e in expected.split(';')]
    rows += 1
    if got != want:
        bad += 1
        print('MISMATCH', pid, got)
print(rows, 'probes,', bad, 'mismatches')
PY
```

**B2. Counts, list-versus-table comparison, containments and tag totals.** Expected output: `108 phrases; 47 not verbatim in patterns-zh.md`; `named phrases all missing from the list: True`; three `contains:` lines (`起着举足轻重的作用` and `发挥着举足轻重的作用`, each containing `举足轻重`, and `具有重要意义` containing `重要意义`); `review tags: 6 fix tags: 5 regex rules: 10`; `zh-chatbot-soft entries: 6`.

```
python3 - <<'PY'
import sys
sys.path.insert(0, 'skills/humanize/scripts')
import check_patterns as cp
doc = cp.zh_norm(open('skills/humanize/references/patterns-zh.md', encoding='utf-8').read())
zh = [(t, cp.zh_norm(p)) for t, b in cp.ZH_PHRASES.items() for p in cp.split(b)]
print(len(zh), 'phrases;', sum(p not in doc for _, p in zh), 'not verbatim in patterns-zh.md')
named = ['坍缩', '无缝', '一场革命', '新范式', '不可否认的是', '需要注意的是', '简而言之',
         '归根结底', '在数字化时代', '不可磨灭的贡献', '书写了传奇']
print('named phrases all missing from the list:', all(n in {p for _, p in zh} and n not in doc for n in named))
for ta, a in zh:
    for tb, b in zh:
        if a != b and b in a:
            print('contains:', a, '[' + ta + ']', '<-', b, '[' + tb + ']')
print('review tags:', len(cp.ZH_REVIEW), 'fix tags:', len(set(cp.ZH_PHRASES) - cp.ZH_REVIEW), 'regex rules:', len(cp.ZH_PATTERNS))
print('zh-chatbot-soft entries:', len(cp.split(cp.ZH_PHRASES['zh-chatbot-soft'])))
PY
```

**B3. Regex checks for ZH-T5 and ZH-T6.** Expected output: `gap 22 alt1 True alt2 True`, `gap 23 alt1 True alt2 False`, then the two `扮演` phrases with `True`.

```
python3 - <<'PY'
import re, sys
sys.path.insert(0, 'skills/humanize/scripts')
import check_patterns as cp
alt1, alt2 = [re.compile(a) for a in cp.ZH_PATTERNS[7][0].pattern.split('|')]
for gap in (22, 23):
    s = '不仅仅是' + '好' * gap + '更是'
    print('gap', gap, 'alt1', bool(alt1.search(s)), 'alt2', bool(alt2.search(s)))
for p in ('扮演着至关重要的角色', '扮演着关键角色'):
    print(p, 'matched by the line-181 regex:', bool(cp.ZH_PATTERNS[0][0].search(p)))
PY
```

**B4. Run one sentence through the command-line checker** (the sentence is read from standard input). Exit status is 1 when a hit is reported and 0 when there is none. For ZH-P01 the output is a line starting `L1    [zh-chatbot]` followed by `1 hit: 1 to fix, 0 to judge in context.`

```
echo "希望对你有帮助，我昨天也遇到了同样的问题，重启路由器就好了。" | python3 skills/humanize/scripts/check_patterns.py
echo "exit status: $?"
```
