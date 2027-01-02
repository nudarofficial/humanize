# Issue #3: Spanish pattern list, preliminary technical audit

Status: **not a native-speaker review.** This is a technical and consistency audit prepared by an AI assistant (Claude) on 20 December 2026, against commit `60ca4b3`. Nothing here confirms that any phrase is, or is not, a real sign of AI-written Spanish, in Spain or in Latin America. Issue #3 stays open until a native speaker has done the review described in the issue.

Files audited: `skills/humanize/references/patterns-es.md` (the list) and `skills/humanize/scripts/check_patterns.py`: `ES_PHRASES` (lines 98-124), `ES_REVIEW` (line 126), `es_norm` (line 134), `is_spanish` (line 142). Line numbers refer to commit `60ca4b3`; the branch changes none of these files.

## How the findings were produced

- Read the whole list and the checker tables, then compared them entry by entry.
- Counted entries: 115 phrases in 11 tags; 6 tags are review-level, 5 are fix-level. The counts, and the comparison of the list with the tables, are reproducible with the commands in Appendix B.
- Ran the checker on the **synthetic probe sentences** in Appendix A (38 probes). A probe is a plain, everyday-style sentence that the assistant made up to test one rule. Whether a probe reads as natural Spanish is a [L] question that this audit does not answer. **Probes are not human-written text** and say nothing about real-world false-positive rates. Appendix B re-runs every probe and compares the result with the table.
- Ran the existing suite before and after: 242 tests before; 252 after adding `tests/test_pattern_tables.py`; all pass.

Finding types: **[T]** a directly reproducible technical observation (a count, a line reference, what the checker does with a given input). **[L]** a linguistic judgment or interpretation that only a native speaker can validate. Every finding in section A is labelled [T]. Where a finding raises a linguistic question, that part is written as an explicit [L] question and is not asserted. Sections B and C are [L]. Severity describes the technical observation, not how often real text triggers it. High = the main observation is that a fix-level (non-review) rule fires on a synthetic probe sentence. Medium = the code and the list disagree, the code misses variants the list says it covers, or there is a documentation or test coverage gap. Low = review-level rules only, redundancy, or an informational note. Precedence: a finding that concerns review-level rules only is Low even if it also notes a documentation gap; a finding that is mainly a disagreement between the code and the list is Medium even if a fix-level rule also fires on a probe.

## A. Confirmed technical findings

| ID | Sev | Location | Finding | Evidence (Appendix A) | Recommended action |
|---|---|---|---|---|---|
| ES-T1 [T] | High | `es-chatbot` (check_patterns.py:115); patterns-es.md "Chatbot leftovers" (lines 45-49) | `espero que te sea útil`, `buena pregunta` and `excelente pregunta` are fix-level. The list gives review-level status to `aquí tienes`, `no dudes en` and `¿quieres que...?`, and says why: people write them in normal emails and support replies (line 49). [L] Whether that reason also applies to the three fix-level phrases is a question for the native reviewer. | ES-P01, ES-P02: `es-chatbot` (fix-level). | Candidate false positives, pending native-speaker review: the reviewer decides whether these phrases move to review-level. A change needs checker edits, so it is outside Issue #3's text-only scope. |
| ES-T2 [T] | High | `es-weasel`, `es-filler`, `es-significance`, `es-promotional` (check_patterns.py:99-112) | Fix-level tables contain `según los expertos`, `sin lugar a dudas`, `un antes y un después`, `vibrante`, `una joya` and `enclavado en`, and each of these fires on a synthetic probe. `sin duda alguna` and `huella imborrable` sit in the same fix-level tables and were not probed. [L] Whether these phrases are ordinary in real Spanish, and whether any should be review-level, is for the native reviewer; the probes do not show it. | ES-P03 to ES-P08: `es-filler`, `es-significance`, `es-promotional`, `es-weasel`. The tag of each probe hit (no `(review)` marker) is confirmed by command B1. | Native reviewer to rate each entry (section B). |
| ES-T3 [T] | Medium | `es-significance` (check_patterns.py:99) vs patterns-es.md line 11 | The code also matches the bare phrases `un papel crucial` and `un papel fundamental`. The list documents only `juega/desempeña un papel crucial / fundamental` (and `clave`, `vital` for `juega`). The code is broader than the list. | ES-P09 is an awkward sentence built to isolate the bare phrase: `es-significance` fires although no documented form is present. | Either document the bare forms or narrow the code. Maintainer decision. |
| ES-T4 [T] | High | `title-case heading` rule (check_patterns.py:332, and `SMALL` at line 214), which also runs on Spanish text | The rule skips only English small words. The list says Spanish headings use sentence case and that a Title Case heading is a stronger sign in Spanish (patterns-es.md line 78). ES-P10, `# Visita a Nueva York`, has a capital only on the first word and on the proper noun, which matches the sentence-case example the list gives ("Cómo empezar con el curso"), and is flagged as Title Case. [L] Whether this is a false positive is for the native reviewer. ES-P11, `# Guía de Buenos Aires`, is not flagged by this rule because `de` is not in `SMALL`. | ES-P10: `title-case heading`. ES-P11: only the review-level `title heading at top`. | Candidate false positive, pending native-speaker review. Outside Issue #3 (the heading rule is shared by all languages). If the reviewer agrees, report it with the False positive template. |
| ES-T5 [T] | Low | `es-hype` (check_patterns.py:118) vs patterns-es.md lines 57-63 | The list says `panorama` and `ecosistema` count "when they mean situation or group of things". The code cannot tell and flags every use. `transformador` also fires for the electrical device. The tag is review-level, so these are hits to judge, not hits to fix. | ES-P12 (`transformador`), ES-P13 (`panorama`, `ecosistema`): `es-hype (review)`. | Keep review-level. Add a note to the list that the checker cannot apply the condition. |
| ES-T6 [T] | Medium | `es-chatbot` (check_patterns.py:115) and `es-chatbot-soft` (line 121) | Several entries of these two tags contain a tú form (`espero que te sea útil`, `espero haberte ayudado`, `no dudes en`, `si tienes alguna pregunta`, `aquí tienes`, `quieres que`); others, such as `buena pregunta`, `excelente pregunta` and `como modelo de lenguaje`, contain no second-person form. In the probes, sentences with the same meaning in the vosotros, ustedes and usted forms, and in the voseo forms `querés` and `si tenés`, produce no hit, while the tú sentences do. The paired probes are not word-for-word identical: they differ in the pronoun and verb forms and, in places, in a noun (ES-P22 has `autobuses`, ES-P23 has `colectivos`). The list says it covers Spain and Latin America. Voseo is not missed everywhere: `no dudés en` matches through accent folding (ES-T9). [L] Which forms a chatbot produces in each region is for the native reviewer. | Flagged (tú): ES-P14, ES-P18, ES-P22, ES-P26. Not flagged, same meaning in another form: ES-P15 to P17 (`no dudéis/duden/dude en`), ES-P19 to P21 (`aquí tiene/tienen/tenéis`), ES-P23 to P25 (`¿querés/queréis/quieren que...?`), ES-P27, ES-P28 (`espero que les/os sea útil`), ES-P30 (`si tenés`). Flagged through folding: ES-P32 (`no dudés en`). All probes are full Spanish sentences. | Native reviewer to say which forms are worth adding. That changes detection, so it needs its own approved change. |
| ES-T7 [T] | Low | `ES_PHRASES` | Six entries are redundant: whenever the longer entry matches, a shorter entry of the same tag also matches. `juega un papel crucial`, `juega un papel fundamental`, `desempeña un papel crucial` and `desempeña un papel fundamental` each contain `un papel crucial` or `un papel fundamental`; `marca un antes y un después` contains `un antes y un después`; `claro, aquí tienes` contains `aquí tienes`. Matching is word-bounded, so `revolucionaria` and `transformadora` are **not** redundant with `revolucionar` and `transformador`. | Appendix B, command B2, prints the six pairs. | Optional cleanup. The long forms may be worth keeping to show intent. Removing them should not change which tags are reported; this was not tested because it needs a code change. |
| ES-T8 [T] | Low | `es-significance` plus `es-hype` | One phrase can produce two hits: `en el panorama actual` matches `es-significance` and, through `panorama`, `es-hype (review)`. | ES-P29. | Optional. Note in the list that double hits are expected. |
| ES-T9 [T] | Low | `es_norm` (check_patterns.py:134) | Accent folding makes different forms equal. The voseo imperative `dudés` folds to the tú form `dudes`, so `no dudés en` matches, while `si tenés` (which folds to `si tenes`, not `si tienes`) does not. The tables are stored without accents so that matching ignores them. | ES-P30 (`si tenés`, no `no dudés` clause): no hit. ES-P31 (tú form): flagged. ES-P32 (`no dudés en`): flagged. | Informational. |
| ES-T10 [T] | Low | `is_spanish` (check_patterns.py:142) | In the four probes below, a Catalan sentence (ES-P33) and a Portuguese sentence (ES-P35) are classified as Spanish, so Spanish rules run on them, and a Galician sentence (ES-P34) is not. ES-P36, a second Catalan sentence, is classified as Spanish and gets `es-hype (review)` because `panorama` and `ecosistema` are spelled the same in it. Four probes are too few to say how often this happens. | ES-P33 (Catalan, no hit), ES-P34 (Galician, not Spanish), ES-P35 (Portuguese, no hit), ES-P36 (Catalan with `panorama` and `ecosistema`): `es-hype (review)`. | Informational. Detecting other Iberian languages is out of scope. |
| ES-T11 [T] | Medium | patterns-es.md vs `ES_PHRASES` | 22 of the 115 table phrases do not appear verbatim in the list (compared after accent folding). The comparison is verbatim only. Examples whose wording differs from a listed phrase: `juega un papel clave` (the list writes `juega un papel crucial / fundamental / clave / vital`, line 11) and `es testimonio de` (the list has `un testimonio de`, line 13). `se considera ampliamente`, `si necesitas mas` and `cabe añadir` do not appear in the list at all (a text search for `ampliamente`, `necesitas` and `añadir` finds nothing). [L] Whether any of the 22 counts as a variant of a listed phrase is for the reviewer. `cabe añadir` is also matched without a trailing comma, unlike the six listed connectors. | Appendix B, command B2. ES-P38 shows `cabe añadir` firing as `es-connector (review)`. | Add these phrases to the list, or remove them from the table, after native-speaker review. |
| ES-T12 [T] | Medium | tests | Spanish has three cases in `tests/cases.json` (two rewrites and `es-review-social-post`, which expects five tags) and four dedicated tests in `tests/test_humanize.py`: `test_spanish_patterns` (line 414, including a short constructed clean sentence at lines 421-422), `test_spanish_raya_is_review_only` (line 424), `test_spanish_everyday_phrases_are_review_only` (line 428) and `test_spanish_rules_skip_english` (line 479). None of these uses a paragraph of text documented as human-written, and no case does what `en-review-human-paragraph` and `zh-review-human-paragraph` do. (The functional test kit has a 91-word Spanish control text, `tests/functional/cases/es-review-human/input.txt`; the checker finds no hits in it, but its README calls it text "written in a plain style for this test, not a published human sample", and no unit test uses it.) | `tests/cases.json`, `tests/test_humanize.py`, `tests/functional/README.md`. | Needs a human-written paragraph (Issue #5). |

What checked out: no phrase appears twice, every phrase is in the normal form the matcher uses (lowercase, no accents), every review tag exists, and every entry is reachable through `check()`. These four properties are now pinned by `tests/test_pattern_tables.py`.

## B. Linguistic questions for a native speaker [L]

Everything in this section is an open question. The "technical note" column says only what the code does. It does not say whether the phrase is an AI sign.

Please state which variety of Spanish you speak natively and, where you can, a second variety you know well.

| Section of patterns-es.md [L] | Entries to rate | Technical note | Questions |
|---|---|---|---|
| Inflated importance (line 7) | `piedra angular`, `un testimonio de`, `se erige como`, `marca un antes y un después`, `en el mundo actual`, `en la era digital`, `en el vertiginoso mundo de`, `lo que subraya`, `lo que pone de manifiesto`, `dejando una huella`, `huella imborrable`, `nuevos horizontes`, `redefinir la forma de` | All fix-level. `lo que refleja`, `lo que evidencia` and `un hito` are review-level. | Which of these are normal in news, reports or school essays in your variety? Which should move to review? Is `se erige como` or `en el vertiginoso mundo de` characteristic of machine text? |
| Promotional tone (line 18) | `en el corazón de`, `enclavado en`, `una joya (escondida)`, `una experiencia única`, `sin igual`, `rico patrimonio`, `rica herencia`, `fascinante mundo`, `vibrante` | All fix-level. | Are these normal in tourism writing and travel blogs? Is `vibrante` ordinary for a person or a place? |
| Vague sources (line 23) | `los expertos señalan/coinciden/afirman`, `según los expertos`, `muchos expertos`, `algunos expertos`, `diversos estudios`, `numerosos estudios`, `según algunas fuentes`, `muchos consideran`, `algunos críticos`, `se considera ampliamente` | All fix-level. | Do journalists in your variety use these as neutral attributions? Should any be review-only? |
| Filler and certainty markers (line 30) | `cabe destacar/señalar/mencionar/resaltar`, `es importante destacar/señalar/mencionar`, `vale la pena mencionar/destacar`, `sin lugar a dudas`, `no cabe duda de que`, `sin duda alguna` | Fix-level, except `es importante tener en cuenta` (review). | Is `cabe` + verb limited to formal writing, or is it also used in speech in some regions? Are the three "sin duda" forms ordinary in sport and opinion writing? |
| Wrap-up endings (line 39) | `en conclusión`, `en resumen`, `en definitiva`, `en síntesis`, `para concluir`, `en última instancia`, `a fin de cuentas` | Review-level. | Is `a fin de cuentas` or `en definitiva` more at home in one region? |
| Chatbot leftovers (line 45) | `espero que esto te sea útil`, `espero haberte ayudado`, `excelente pregunta`, `buena pregunta`, `como modelo de lenguaje`, `como inteligencia artificial,` and the review-level `aquí tienes`, `no dudes en`, `si tienes alguna pregunta`, `¿quieres que...?` | `espero que esto te sea útil`, `espero haberte ayudado`, `excelente pregunta`, `buena pregunta`, `como modelo de lenguaje` and `como inteligencia artificial,` are fix-level; `aquí tienes`, `no dudes en`, `si tienes alguna pregunta` and `¿quieres que...?` are review-level. Which entries contain a tú form, and what the probes show for other forms, is in ES-T6. | Which forms do chatbots produce for your variety (usted, ustedes, vosotros, voseo)? Is `buena pregunta` ordinary in conversation? |
| Contrast framing (line 51) | `no solo... sino también`, `no se trata solo de`, `no es solo`, `no se trata de... sino de...` | Review-level. The table has the bare entries `no solo`, `sino tambien` and `no se trata de`, each of which matches on its own. | Is `no se trata de` common in everyday advice? Does the rule need the second half to mean anything? |
| Hype words (line 57) | `sumergirse en`, `adentrarse en`, `adentrémonos`, `profundizar en`, `potenciar`, `revolucionar`, `transformador`, `desbloquear`, `llevar al siguiente nivel`, `sinergia`, `panorama`, `ecosistema` | Review-level. | Which are normal in business or journalism in Spain and which in Latin America? Is `potenciar` regional? Is `desbloquear` natural only for phones and doors, as the list says? |
| Connector stacking (line 65) | `Además,`, `Asimismo,`, `Por otro lado,`, `Por último,`, `En este sentido,`, `De igual manera,` | Review-level. The six listed connectors are matched only with their trailing comma; the table also has `cabe añadir` without one (ES-T11). | Is `Asimismo,` or `En este sentido,` marked as formal or regional? |
| Punctuation and typography (line 71) | raya, `¿ ¡`, `« »` versus `“ ”`, sentence-case headings, keeping `ustedes` and `vosotros` as written | The code marks a raya and curly quotes as review in Spanish text (check_patterns.py:300-307). | Are the quote and raya notes right for your variety? Is a Title Case heading really a stronger sign in Spanish? |
| Rewriting Spanish (line 81) | verb over noun (`decidimos` for `tomamos la decisión de`), drop `el mismo` as a pronoun, cut stacked gerunds, keep `usted` or `tú` | Advice only, no code. | Are the examples natural? Is the `el mismo` note true for your variety? |

## C. Regional questions the list does not answer [L]

These are questions, not claims. The list says it covers Spain and Latin America, yet it records no region for any entry.

1. Which entries are typical of Spain, of Mexico, of the River Plate, of the Andean countries, or of the Caribbean?
2. Does a chatbot's Spanish differ by the region of the prompt, or is it largely neutral? A reviewer who has seen both would know.
3. Vocabulary such as `platicar`, `ahorita`, `vale`, `chamba` and `coger`: do any need a "do not flag" note? `platicamos` and `ahorita` do not appear in any table entry. `vale` appears inside the listed phrases `vale la pena mencionar` and `vale la pena destacar`. Probe ES-P37, which contains `platicamos`, `ahorita` and `vale`, produced no hit; this single probe does not establish broader behavior. `chamba` and `coger` were not probed.
4. Does the list need a field for region, or is a note per entry enough?

## D. Recommended actions, in order

1. **Native review** (needs a person). Use the worksheet below.
2. **List edits wait for the native review.** Pattern-list edits are not prepared or applied before it; any list changes should be made together with that review. Candidates to consider then: add the table phrases that are not in the list, or remove them from the table (ES-T11); note that the `panorama` and `ecosistema` condition cannot be applied by the checker (ES-T5); note that the code also matches the bare `un papel crucial/fundamental` forms (ES-T3).
3. **After the native review, a separate approved change** to move rules between fix-level and review-level, add vosotros, ustedes, usted and voseo forms, and remove redundant entries (ES-T1, T2, T6, T7). These edit `check_patterns.py`, so each needs its own test and a decision about the release.
4. **Candidate false-positive issue** (ES-T4): if the native reviewer agrees that `# Visita a Nueva York` should not be flagged, open one issue from the False positive template. A hit on the paragraph for Issue #5 would be judged the same way, by a person who can say whether it is a false positive.

## E. Reviewer worksheet

Copy this into a comment on Issue #3 or into a pull request description.

```
Reviewer: <name or handle>
Native variety of Spanish: <e.g. Peninsular, Mexican, Rioplatense, Chilean, ...>
Other varieties I know well: <...>

Section: <name from patterns-es.md>
Entry | Real AI sign / Normal in everyday Spanish / Regional (which region?) | Suggested change (keep, review-only, remove) | One ordinary human sentence that uses it
```

Per the issue's "done when": every section reviewed with a short reason for each suggested change, and one ordinary human sentence for each suggested removal or review-only change. The reviewer, not the maintainer or an AI assistant, supplies those sentences.

## F. What this audit does not claim

- It does not say any phrase is a real sign of AI writing.
- It does not say the list is wrong. It says where the list and the code disagree, where rules fire on synthetic probe sentences, and what a native reviewer should decide.
- The probes are not evidence of a false-positive rate. Measuring that needs labelled human text (Issue #5 and the roadmap).

## Appendix A. Synthetic probe sentences

All sentences below were written by the assistant for this audit. **They are synthetic. They are not human-written text** and must not be used as human samples. "Spanish?" is the result of `is_spanish`. "Expected tags" are the tags `check()` returns, in order, with `(review)` where the checker marks a hit review-level. In ES-P10 and ES-P11 the characters `\n` stand for a line break.

| Probe | Finding | Spanish? | Expected tags | Sentence (synthetic) |
|---|---|---|---|---|
| ES-P01 | ES-T1 | True | es-chatbot | Espero que te sea útil el mapa que te dejé en el buzón de la casa de los abuelos para ti. |
| ES-P02 | ES-T1 | True | es-chatbot | Buena pregunta, no sé a qué hora abre la panadería los domingos, pero puedo preguntar. |
| ES-P03 | ES-T2 | True | es-filler | Sin lugar a dudas el mejor gol del partido fue el segundo, ¡qué manera de empezar la liga! |
| ES-P04 | ES-T2 | True | es-significance | La reforma marcó un antes y un después en mi casa: por fin tenemos calefacción. |
| ES-P05 | ES-T2 | True | es-promotional | Mi tío es un hombre vibrante, siempre cuenta chistes en las comidas de familia. |
| ES-P06 | ES-T2 | True | es-promotional | Pasé por el pueblo de mi abuela, enclavado en la sierra, y el aire olía a leña. |
| ES-P07 | ES-T2 | True | es-weasel | Según los expertos del taller, el motor necesita un cambio de aceite cada diez mil kilómetros. |
| ES-P08 | ES-T2 | True | es-promotional | El libro es una joya escondida que encontré en un mercadillo de Sevilla por dos euros. |
| ES-P09 | ES-T3 | True | ai-vocab: crucial (review); es-significance | Para mi madre, el huerto es un papel crucial que nadie más en la casa quiere hacer cada mañana. |
| ES-P10 | ES-T4 | True | title-case heading; title heading at top (review) | # Visita a Nueva York\n\nEl otro día en la casa de los abuelos hablamos de la ciudad y de sus calles, que son muy largas. |
| ES-P11 | ES-T4 | True | title heading at top (review) | # Guía de Buenos Aires\n\nEl otro día en la casa de los abuelos hablamos de la ciudad y de sus calles, que son muy largas. |
| ES-P12 | ES-T5 | True | es-hype (review) | El transformador del barrio se quemó anoche y estuvimos tres horas sin luz en casa de mis padres. |
| ES-P13 | ES-T5 | True | es-hype (review) | Hoy hemos visitado el panorama de la ciudad desde el mirador, y el ecosistema del humedal es precioso para los niños. |
| ES-P14 | ES-T6 | True | es-chatbot-soft (review) | Si tienes alguna pregunta sobre la casa o el contrato, no dudes en escribirme y te contesto en el día. |
| ES-P15 | ES-T6 | True | (none) | Si tenéis alguna pregunta sobre la casa o el contrato, no dudéis en escribirme y os contesto en el día. |
| ES-P16 | ES-T6 | True | (none) | Si tienen alguna pregunta sobre la casa o el contrato, no duden en escribirme y les contesto en el día. |
| ES-P17 | ES-T6 | True | (none) | Si tiene alguna pregunta sobre la casa o el contrato, no dude en escribirme y le contesto en el día. |
| ES-P18 | ES-T6 | True | es-chatbot-soft (review) | Aquí tienes el informe de ventas que me pediste para la reunión de la semana. |
| ES-P19 | ES-T6 | True | (none) | Aquí tiene el informe de ventas que me pidió para la reunión de la semana. |
| ES-P20 | ES-T6 | True | (none) | Aquí tienen el informe de ventas que me pidieron para la reunión de la semana. |
| ES-P21 | ES-T6 | True | (none) | Aquí tenéis el informe de ventas que me pedisteis para la reunión de la semana. |
| ES-P22 | ES-T6 | True | es-chatbot-soft (review) | ¿Quieres que te llame cuando llegue a la estación de autobuses de la ciudad? |
| ES-P23 | ES-T6 | True | (none) | ¿Querés que te llame cuando llegue a la estación de colectivos de la ciudad? |
| ES-P24 | ES-T6 | True | (none) | ¿Queréis que os llame cuando llegue a la estación de autobuses de la ciudad? |
| ES-P25 | ES-T6 | True | (none) | ¿Quieren que les llame cuando llegue a la estación de autobuses de la ciudad? |
| ES-P26 | ES-T6 | True | es-chatbot | Espero que te sea útil la receta que te escribí para la cena de la familia. |
| ES-P27 | ES-T6 | True | (none) | Espero que les sea útil la receta que les escribí para la cena de la familia. |
| ES-P28 | ES-T6 | True | (none) | Espero que os sea útil la receta que os escribí para la cena de la familia. |
| ES-P29 | ES-T8 | True | es-significance; es-hype (review) | En el panorama actual de la ciudad, los vecinos de la calle hablan de la obra con los demás. |
| ES-P30 | ES-T9 | True | (none) | Si tenés alguna pregunta sobre la casa o el contrato, escribime y te contesto en el día. |
| ES-P31 | ES-T9 | True | es-chatbot-soft (review) | Si tienes alguna pregunta sobre la casa o el contrato, escríbeme y te contesto en el día. |
| ES-P32 | ES-T9 | True | es-chatbot-soft (review) | No dudés en escribirme sobre la casa o el contrato, que te contesto en el día. |
| ES-P33 | ES-T10 | True | (none) | Aquest cap de setmana hem anat a la platja amb la família i el temps era molt bo per a tothom. |
| ES-P34 | ES-T10 | False | (none) | O luns saímos da casa cedo para ir á praia coa familia e o tempo era moi bo para todos. |
| ES-P35 | ES-T10 | True | (none) | No fim de semana fomos à praia com a família e o tempo estava muito bom para todos nós. |
| ES-P36 | ES-T10 | True | es-hype (review) | El panorama de la ciutat és molt bo per a la família i el ecosistema del riu és de tothom. |
| ES-P37 | Section C | True | (none) | Mañana platicamos con calma en la casa de los abuelos, ahorita no puedo, vale, porque tengo que salir. |
| ES-P38 | ES-T11 | True | es-connector (review) | Además de la casa, cabe añadir que el barrio de los abuelos es muy tranquilo para todos los niños. |

## Appendix B. Commands

Run all commands from the repository root. They read only repository files and change nothing. They were run on commit `60ca4b3`'s versions of the checker and the list (the branch does not change them).

**B1. Re-run every probe and compare with the table above.** Expected output ends with `38 probes, 0 mismatches`.

```
python3 - <<'PY'
import re, sys
sys.path.insert(0, 'skills/humanize/scripts')
import check_patterns as cp
rows, bad = 0, 0
for line in open('docs/reviews/issue-3-spanish-pattern-audit.md', encoding='utf-8'):
    m = re.match(r'\| (ES-P\d+) \| [^|]+ \| (True|False) \| ([^|]+) \| (.+) \|$', line.rstrip('\n'))
    if not m:
        continue
    pid, spanish, expected, text = m.groups()
    text = text.replace('\\n', '\n')
    got = [tag for _, tag, _ in cp.check(text)]
    want = [] if expected.strip() == '(none)' else [e.strip() for e in expected.split(';')]
    rows += 1
    if str(cp.is_spanish(text)) != spanish or got != want:
        bad += 1
        print('MISMATCH', pid, cp.is_spanish(text), got)
print(rows, 'probes,', bad, 'mismatches')
PY
```

**B2. Counts, list-versus-table comparison, redundant entries and review tags.** Expected output: `115 phrases; 22 not verbatim in patterns-es.md`, then six `redundant:` lines (the four `papel` pairs, `marca un antes y un despues`, `claro, aqui tienes`), then `review tags: 6 fix tags: 5`. Phrases print in their accent-free form.

```
python3 - <<'PY'
import sys
sys.path.insert(0, 'skills/humanize/scripts')
import check_patterns as cp
doc = cp.es_norm(open('skills/humanize/references/patterns-es.md', encoding='utf-8').read())
es = [(t, p) for t, b in cp.ES_PHRASES.items() for p in cp.split(b)]
print(len(es), 'phrases;', sum(p not in doc for _, p in es), 'not verbatim in patterns-es.md')
for ta, a in es:
    for tb, b in es:
        if ta == tb and a != b and cp.has(a, b):
            print('redundant:', a, '<-', b)
print('review tags:', len(cp.ES_REVIEW), 'fix tags:', len(set(cp.ES_PHRASES) - cp.ES_REVIEW))
PY
```

**B3. Run one sentence through the command-line checker** (the same entry point a contributor uses; the sentence is read from standard input). Exit status is 1 when a hit is reported and 0 when there is none. For ES-P01 the output is the line `L1    [es-chatbot] Espero que te sea útil ...` and `1 hit: 1 to fix, 0 to judge in context.`

```
echo "Espero que te sea útil el mapa que te dejé en el buzón de la casa de los abuelos para ti." | python3 skills/humanize/scripts/check_patterns.py
echo "exit status: $?"
```
