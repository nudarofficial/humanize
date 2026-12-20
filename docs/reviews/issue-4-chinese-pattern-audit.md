# Issue #4: Chinese (Simplified) pattern list, preliminary technical audit

Status: **not a native-speaker review.** This is a technical and consistency audit prepared by an AI assistant (Claude) on 20 December 2026, against commit `60ca4b3`. It does not say whether any phrase is a real sign of "AI味", and it must not be quoted as approval of the list. Issue #4 stays open until a native speaker of Simplified Chinese has done the review the issue describes.

Files audited: `skills/humanize/references/patterns-zh.md` and `skills/humanize/scripts/check_patterns.py`, `ZH_PHRASES` (lines 159-178), `ZH_PATTERNS` (lines 180-191), `is_chinese_line`, `zh_norm`.

## How the findings were produced

- Read the whole list and the checker tables and compared them entry by entry.
- Counted entries: 108 phrases in 11 tags, plus 10 regular-expression rules. Six tags are review-level, five are fix-level.
- Ran the checker on about 20 short sentences written by the assistant. They are **synthetic probes**, made up to test a rule. They are not human-written samples and say nothing about a real false-positive rate.
- Ran the existing suite before and after (242 tests before; 252 after adding `tests/test_pattern_tables.py`; all pass).

Finding types: **[T]** confirmed technical fact, reproducible from the code. **[L]** linguistic question only a native speaker can answer. Severity: High = a fix-level rule fires on ordinary text, or docs and code contradict each other; Medium = likely noise; Low = cosmetic, or review-level only.

## A. Confirmed technical findings

| ID | Sev | Location | Finding | Evidence (synthetic probe) | Recommended action |
|---|---|---|---|---|---|
| ZH-T1 | High | `zh-chatbot` (line 166) and the regex at line 182; patterns-zh.md "Chatbot leftovers" | `希望对你有帮助`, `如有其他问题`, `如果你/您还有其他问题`, `当然可以!`, `好问题!` are fix-level. The list puts `以下是`, `让我们一起` and others at review level "because people write them too"; the same reason applies to these. `希望对你有帮助` is a closing line people write by hand. | "希望对你有帮助，我昨天也遇到了同样的问题，重启路由器就好了", "如有其他问题，请拨打客服电话", "当然可以！明天下午三点我在办公室等你", "好问题！我也不知道答案" all flagged `zh-chatbot`. | Native reviewer decides which become review-level. The change touches the checker, so it needs a separate approved change. |
| ZH-T2 | High | regex line 181 (`扮演...角色`) | The rule matches an actor playing a role, not only the "plays a role" translationese the list describes. | "他在这部电影里扮演了一个重要的角色，拍了整整三个月" gives `zh-significance`. | Native reviewer to confirm. Possible narrowing needs a checker change. |
| ZH-T3 | High | `zh-weasel` (line 163) vs patterns-zh.md lines 23-27 | The list says "研究表明 followed by a real citation is fine". The code flags `有研究表明` and `有研究显示` at fix level whether or not a citation follows, because it cannot see one. List and code contradict each other. | "有研究表明，每天步行三十分钟可以降低血压[1]" flagged `zh-weasel`. | At minimum fix the list text to say the checker flags it either way. A review-level move needs the native reviewer. |
| ZH-T4 | Medium | `zh-source-hedge` (line 169) | `根据现有资料`, `不应被视为`, `并不足以证明`, `未被广泛报道` are fix-level but are standard careful wording in scholarship and news. The list files them under "Chatbot leftovers" as "source hedges". | "根据现有资料，这座桥建于1956年" and "这笔钱不应被视为奖金，而是对加班的补偿" flagged `zh-source-hedge`. | Native reviewer to rate each. |
| ZH-T5 | Medium | regex line 188 | The second alternative `不仅[^。!?;]{1,24}更是` matches the ordinary construction "不仅……更是……" anywhere, which is broader than the list's `不仅仅是……更是……`. The first alternative is nearly redundant: it adds a match only when the gap is 23 or 24 characters. | "不仅仅是价格便宜，更是服务态度好" flagged `zh-parallelism`. Gap test: a 23-character gap matches only the first alternative. | Native reviewer to say whether bare `不仅...更是` should be a sign at all. |
| ZH-T6 | Low | `zh-common` (line 177) and `zh-significance` (line 160) | Overlapping entries. `具有重要意义` contains `重要意义` (same tag, redundant). `起着举足轻重的作用` and `发挥着举足轻重的作用` contain `举足轻重` (a different tag), so one phrase gets a fix-level and a review-level hit at once. `扮演着至关重要的角色` and `扮演着关键角色` are already covered by the regex at line 181. | "这项政策起着举足轻重的作用" gives both `zh-significance` and `zh-common (review)`. | Optional cleanup. No behavior change if the redundant entries are removed. |
| ZH-T7 | Low | `zh-sci-metaphor` (line 175) | `坍缩` and `拓扑` fire on literal technical use. The list says "fine in a physics or maths text", but the checker cannot tell. Review-level, so the harm is small. `坍缩` is not in the list at all. | "网络拓扑如图2所示" and "建筑坍缩范围不大" flagged `zh-sci-metaphor (review)`. | Keep review-level. Document `坍缩`. |
| ZH-T8 | Low | `zh-hype` (line 173) | Newswords such as `全方位`, `重塑`, `颠覆`, `无缝`, `助力` fire in ordinary reporting and speech. Review-level. `一场革命`, `新范式` and `无缝` are not in the list. | "我们社区开通了全方位的免费班车" flagged `zh-hype (review)`. | Document the missing entries. |
| ZH-T9 | Low | regex lines 181, 184 | `注入了?...动力` also fires on literal use. | "她给发动机注入了新的动力" gives `zh-significance`. | Native reviewer to confirm; the example is a sense the list does not discuss. |
| ZH-T10 | Low | patterns-zh.md vs `ZH_PHRASES` | 47 of 108 phrases do not appear verbatim in the list (the first version of this audit said 49; that was a miscount, corrected by the snippet below). Most are variants of a listed phrase (`有专家表示`, `业内人士指出`, `如有其他问题`). These have no listed counterpart: `坍缩`, `无缝`, `一场革命`, `新范式`, `不可否认的是`, `需要注意的是`, `简而言之`, `归根结底`, `在数字化时代`, `不可磨灭的贡献`, `书写了传奇`. | Reproducible: the snippet under "Reproducing the counts" prints 47. The eleven phrases named here are all in that set. | Add the variants to the list so the documentation matches the code. Text-only. |
| ZH-T11 | Low | "three-item list" rule (check_patterns.py, Chinese branch) | The rule that flags a list of three items joined by `、` is not described in patterns-zh.md. It fires on ordinary enumerations. Review-level. | "带了水、面包和香蕉" flagged `three-item list (review)`. | Document it, or leave it to the reviewer to judge. |
| ZH-T12 | Info | `is_chinese_line` | Chinese rules run only on lines that are at least half Han characters, with no kana. Mixed Chinese-English lines, and Traditional Chinese (whose phrases are not in the table), are not checked. This matches the issue's scope (Simplified only). | Not a defect. | None. |
| ZH-T13 | Medium | tests | The Chinese set has two cases for a list of 108 phrases, so most rules have no test. `zh-review-human-paragraph` covers only one short paragraph. | `tests/cases.json`. | More labelled human text (roadmap section 6). |

What checked out: no phrase appears twice in the table, every phrase is a valid string after `zh_norm`, every review tag exists, every table entry is reachable through `check()`, and every regex tag is known. `tests/test_pattern_tables.py` pins these. The punctuation rules match the list: a lone `—` is marked for review, `——` is accepted, curly quotes are not flagged in Chinese lines, and half-width punctuation and straight quotes are marked for review.

## B. Linguistic questions for a native speaker [L]

The "technical note" column says what the code does. It does not say whether a phrase is a sign of "AI味". Please say which regional background you write in (mainland, Singapore, other) if it matters to your answers.

| Section of patterns-zh.md | Entries to rate | Technical note | Questions |
|---|---|---|---|
| Inflated significance | `起着/发挥着至关重要的作用`, `举足轻重的作用`, `扮演着重要的角色`, `具有里程碑意义`, `有力见证`, `不可磨灭的印记`, `浓墨重彩的一笔`, `彰显了`, `深刻诠释了`, `开启/谱写了……新篇章`, `为……注入了新的活力/动能`; review-level: `发挥重要作用`, `具有重要意义`, `不可或缺` | Fix-level except the three review ones. `彰显了` and `具有里程碑意义` are also normal in official and news writing. | Which are ordinary in 公文, news and school essays? Should `彰显了` or `里程碑` be review-level? Is the "plays a role" claim about `扮演` accurate when the sentence is about an actor? |
| Vague sources | `有专家指出`, `业内人士认为`, `有研究表明`, `不少专家认为` and variants | Fix-level, with or without a citation (ZH-T3). | Is `有研究表明[1]` ordinary in academic or popular science writing? Should a citation make it fine, as the list says? |
| Filler and false logic | `值得注意的是`, `需要指出的是`, `值得一提的是`, `毋庸置疑`, `不言而喻`; review: `首先……其次……最后`, `一方面……另一方面`, `在当今……的时代`, `随着……的不断发展`, `总而言之`, `综上所述`, `总的来说`, `由此可见`, `不难看出` | Mixed. `首先……其次……最后` is a document-level rule (check_patterns.py:381; it needs `首先` and `其次` plus `最后`, `再次` or `此外` anywhere in the text) and is review-level. `一方面……另一方面` has no code rule. The template openers and wrap-ups are review-level. | Are `毋庸置疑` and `不言而喻` ordinary in commentary? Is `由此可见` a normal inference marker in essays? Is a whole-text `首先/其次/最后` check too blunt for a how-to list? |
| Contrast and parallel frames | `不是……而是……` (review), `不仅仅是……更是……`, `这不是……这是……`, `与其说……不如说……`, stacked 对偶 and 排比 | Regex rules, with the breadth issue in ZH-T5. Stacked 对偶 and 排比 are described in the list but have no rule of their own; the nearest code is a review-level check that flags text whose sentences are all of similar length (check_patterns.py:384). | Is `不仅……更是……` or `与其说……不如说……` ordinary in essays? Is the 对偶 count claim (about four per AI essay against 0.67 for students) from the cited study enough to flag, or only a note? |
| Buzzwords and borrowed metaphors | `赋能`, `助力`, `抓手`, `闭环`, `底层逻辑`, `颗粒度`, `深度融合`, `全方位`, `多维度`, `深度剖析`, `深入探讨`, `重塑`, `颠覆`, `解锁`; `量子纠缠`, `熵增`, `拓扑`, `克莱因瓶`, `赛博`, `时间的褶皱` | Review-level. | Which are workplace jargon rather than AI? Is `赛博` or `拓扑` ever neutral outside technical text? |
| Chatbot leftovers | `希望以上内容对您有所帮助`, `如果你还有其他问题`, `欢迎随时提问`, `作为一个人工智能`, `这是一个很好的问题`, `当然可以!`; review: `以下是`, `让我们一起`, `你的观察很敏锐`, `我能理解你的感受`; hedges `公开资料有限`, `根据现有资料`, `相关信息并未公开`, `不应被视为` | Fix-level except the four review ones (ZH-T1, ZH-T4). | Which of the fix-level lines do people write by hand? Are the source hedges really "chatbot" lines or just careful writing? |
| Punctuation and typography | `——` as the dash, `“”` and `「」`, full-width `，。？！：；`, spaces between Chinese and Latin text, no title case | Code matches the list (see "What checked out"). | Are the claims about the dash and the spacing right for current mainland style guides? |
| Rewriting Chinese | keep register, concrete verbs (`提高了一倍` for `实现了显著提升`), vary rhythm, keep numbers, Simplified only | Advice only, no code. | Are the examples natural? Is "don't line up three balanced clauses" good advice for 公文? |

## C. Recommended actions, in order

1. **Native review** (needs a person). Use the worksheet below.
2. **Text-only fixes, safe to prepare now:** correct the "研究表明 followed by a citation is fine" sentence so it says what the checker does (ZH-T3); add the variants and the undocumented entries (ZH-T10, ZH-T7, ZH-T8); document the three-item rule (ZH-T11) and the similar-sentence-length rule; say that stacked 对偶 and 排比 and `一方面……另一方面` have no rule of their own. These edit `patterns-zh.md` only. I did not make them, because the list should change together with the native review, and the file ships inside the release package.
3. **After the native review, a separate approved change** to move rules between fix-level and review-level and remove redundant entries (ZH-T1 to T6, T9).
4. **Optional separate false-positive issues** for ZH-T1 and ZH-T2, using the repository template.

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
- It does not say the list is wrong. It says where the list and the code disagree, where rules fire on invented ordinary sentences, and what a native reviewer should decide.
- The probe sentences are not evidence of a false-positive rate.
- It does not review Traditional Chinese, which the issue puts out of scope.

## Reproducing the counts

Run from the repository root. It reads only repository files. The sentence probes quoted in section A are not scripted; you can reproduce each by passing the quoted sentence to `skills/humanize/scripts/check_patterns.py`.

```
python3 - <<'PY'
import sys
sys.path.insert(0, 'skills/humanize/scripts')
import check_patterns as cp
doc = cp.zh_norm(open('skills/humanize/references/patterns-zh.md', encoding='utf-8').read())
zh = [(t, cp.zh_norm(p)) for t, b in cp.ZH_PHRASES.items() for p in cp.split(b)]
print(len(zh), 'phrases;', sum(p not in doc for _, p in zh), 'not verbatim in patterns-zh.md')
PY
```

Expected output: `108 phrases; 47 not verbatim in patterns-zh.md`.
