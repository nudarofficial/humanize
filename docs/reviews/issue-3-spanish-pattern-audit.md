# Issue #3: Spanish pattern list, preliminary technical audit

Status: **not a native-speaker review.** This is a technical and consistency audit prepared by an AI assistant (Claude) on 20 December 2026, against commit `60ca4b3`. Nothing here confirms that any phrase is, or is not, a real sign of AI-written Spanish, in Spain or in Latin America. Issue #3 stays open until a native speaker has done the review described in the issue.

Files audited: `skills/humanize/references/patterns-es.md` (the list) and `skills/humanize/scripts/check_patterns.py`, `ES_PHRASES` (lines 98-125), `ES_REVIEW`, `is_spanish`, `es_norm`.

## How the findings were produced

- Read the whole list and the checker tables, then compared them entry by entry.
- Counted entries: 115 phrases in 11 tags; 6 tags are review-level, 5 are fix-level.
- Ran the checker on about 45 short Spanish sentences written by the assistant. They are **synthetic probes**: ordinary-sounding sentences made up to test a rule. They are not human-written samples and say nothing about real-world false-positive rates. Each probe sentence is quoted below only to show which rule fires.
- Ran the existing suite before and after (242 tests before; 252 after adding `tests/test_pattern_tables.py`; all pass).

Finding types: **[T]** confirmed technical fact, reproducible from the code. **[L]** linguistic question that only a native speaker can answer. Severity: High = a fix-level rule fires on ordinary text, or the docs and code contradict each other; Medium = likely noise or a coverage gap; Low = cosmetic or review-level only.

## A. Confirmed technical findings

| ID | Sev | Location | Finding | Evidence (synthetic probe) | Recommended action |
|---|---|---|---|---|---|
| ES-T1 | High | `es-chatbot` (check_patterns.py:115); patterns-es.md "Chatbot leftovers" | `espero que te sea útil`, `buena pregunta`, `excelente pregunta` are fix-level. The list itself says `aquí tienes`, `no dudes en`, `¿quieres que...?` are review-level "because people write them in normal emails and support replies". The same reasoning applies to these three. | "Espero que te sea útil el mapa que te dejé en el buzón" and "Buena pregunta, no sé a qué hora abre la panadería" both flagged `es-chatbot`. | Native reviewer to decide whether they move to review-level. A change needs checker edits, so it is outside Issue #3's text-only scope. |
| ES-T2 | High | `es-weasel`, `es-filler`, `es-significance`, `es-promotional` (lines 99-112) | Fix-level rules include everyday phrases: `según los expertos`, `sin lugar a dudas`, `sin duda alguna`, `un antes y un después`, `vibrante`, `una joya`, `enclavado en`, `huella imborrable`. | "Sin lugar a dudas el mejor gol del partido fue el segundo", "La reforma marcó un antes y un después en mi casa", "Mi tío es un hombre vibrante", "enclavado en la sierra" all flagged at fix level. | Native reviewer to rate each entry (see section B). Candidates for review-level are listed there. |
| ES-T3 | High | `es-significance` (line 99) vs patterns-es.md lines 9-10 | The code also matches the bare phrases `un papel crucial` and `un papel fundamental`; the list documents only `juega/desempeña un papel ...`. The code is broader than the documentation. | "Para mi madre, el huerto es un papel crucial que nadie más en la casa quiere hacer" (awkward on purpose, to isolate the bare phrase) gives `es-significance`, though no documented form is present. | Either document the bare forms or narrow the code. Maintainer decision. |
| ES-T4 | High | `title-case heading` rule (check_patterns.py, heading branch), applies to Spanish text | A correct Spanish sentence-case heading with a proper noun is flagged as Title Case: `# Visita a Nueva York` gives `title-case heading`. `# Guía de Buenos Aires` does not. The rule skips English small words only, so `a` is skipped but the two capitalized proper nouns trigger it. patterns-es.md says a Title Case heading is a stronger sign in Spanish, so a false hit here is costly. | Run: `# Visita a Nueva York` plus one Spanish paragraph. | Out of scope for Issue #3 (heading rule is shared across languages). Report as a separate false-positive issue. |
| ES-T5 | Medium | `es-hype` (line 118) vs patterns-es.md lines 57-63 | The list says `panorama` and `ecosistema` count "when they mean situation or group of things". The code cannot tell and flags every use. `transformador` also fires on the electrical device. Review-level, so the harm is limited. | "El transformador del barrio se quemó anoche", "el panorama de la ciudad desde el mirador", "el ecosistema del humedal" all flagged `es-hype (review)`. | Keep review-level. Add a note to the list that the checker cannot apply the condition. |
| ES-T6 | Medium | `es-chatbot-soft`, `es-chatbot`, `es-connector`, `es-hype` | Phrases are written for the tú form only. Spain's vosotros forms and Latin America's ustedes, usted and voseo forms are not matched. The list claims to cover both Spain and Latin America. | Not flagged: "si tenéis alguna pregunta, no dudéis en", "si tienen alguna pregunta, no duden en", "si tiene alguna pregunta, no dude en", "Aquí tiene el informe", "Aquí tenéis el informe", "¿Queréis que os llame?", "¿Quieren que les llame?", "¿Querés que te llame?", "Espero que les sea útil", "Espero que os sea útil". Flagged: the tú forms of each. | Native reviewer to say which of these forms chatbots actually produce in each region, then decide whether to add them. This changes detection, so it needs a separate approved change. |
| ES-T7 | Low | `ES_PHRASES` | Six entries are redundant, because a shorter entry in the same tag always matches first: `juega un papel crucial`, `juega un papel fundamental`, `desempeña un papel crucial`, `desempeña un papel fundamental` (all contain `un papel crucial/fundamental`), `marca un antes y un después` (contains `un antes y un después`), `claro, aquí tienes` (contains `aquí tienes`). Matching is word-bounded, so `revolucionario` and `transformadora` are **not** redundant with `revolucionar` and `transformador`. | Reproducible: run the snippet under "Reproducing the counts" at the end of this file; it lists these six pairs. | Optional cleanup. The long forms may be worth keeping as documentation of intent. No behavior changes if removed. |
| ES-T8 | Low | `es-significance` plus `es-hype` | One phrase can produce two hits. `en el panorama actual` matches `es-significance` and, through `panorama`, `es-hype (review)`. | "En el panorama actual de la ciudad..." gives both tags. | Optional. Note in the list that double hits are expected. |
| ES-T9 | Low | `es_norm` | Accent folding makes distinct forms equal. The voseo imperative `dudés` folds to the tú form `dudes`, so `no dudés en` matches by accident while `si tenés` does not. Folding is also what lets `cabe señalar` and `cabe senalar` both match, which is intended. | "Si tenés alguna pregunta ... no dudés en escribirme" flagged only through `no dudes en`. | Informational. Keep. |
| ES-T10 | Low | `is_spanish` | Catalan and Portuguese sentences are classified as Spanish, so Spanish rules run on them. Galician was not. This matters only for words spelled alike, such as `panorama` and `ecosistema`. | A Catalan sentence containing `panorama` and `ecosistema` flagged `es-hype (review)`. | Informational. Language detection for other Iberian languages is out of scope. |
| ES-T11 | Low | patterns-es.md vs `ES_PHRASES` | 22 table phrases do not appear verbatim in the list. Most are variants of a listed phrase (`juega un papel clave`, `los expertos afirman`, `enclavada en`, `cabe añadir`). `es testimonio de`, `se considera ampliamente` and `si necesitas más` have no listed counterpart. | Reproducible: the snippet under "Reproducing the counts" prints 22 for the comparison against patterns-es.md after accent folding. | Add the variants to the list so the documentation matches the code. Text-only. |
| ES-T12 | Medium | tests | Spanish has no human-written false-positive test (Issue #5). The three Spanish cases in `tests/cases.json` are two rewrites and one AI-style review. | See `docs/reviews/issue-5-spanish-human-paragraph.md`. | Needs a human-written paragraph. |

What checked out: no phrase appears twice, every phrase is in the normal form the matcher uses (lowercase, no accents), every review tag exists, and every entry is reachable through `check()`. These four properties are now pinned by `tests/test_pattern_tables.py`.

## B. Linguistic questions for a native speaker [L]

Everything in this section is an open question. The "technical note" column says only what the code does. It does not say whether the phrase is an AI sign.

Please state which variety of Spanish you speak natively and, where you can, a second variety you know well.

| Section of patterns-es.md | Entries to rate | Technical note | Questions |
|---|---|---|---|
| Inflated importance | `piedra angular`, `un testimonio de`, `se erige como`, `marca un antes y un después`, `en el mundo actual`, `en la era digital`, `en el vertiginoso mundo de`, `lo que subraya`, `lo que pone de manifiesto`, `dejando una huella`, `huella imborrable`, `nuevos horizontes`, `redefinir la forma de` | All fix-level. `lo que refleja`, `lo que evidencia` and `un hito` are review-level. | Which of these are normal in news, reports or school essays in your variety? Which should move to review? Is `se erige como` or `en el vertiginoso mundo de` characteristic of machine text? |
| Promotional tone | `en el corazón de`, `enclavado en`, `una joya (escondida)`, `una experiencia única`, `sin igual`, `rico patrimonio`, `rica herencia`, `fascinante mundo`, `vibrante` | All fix-level. | Are these normal in tourism writing and travel blogs? Is `vibrante` ordinary for a person or a place? |
| Vague sources | `los expertos señalan/coinciden/afirman`, `según los expertos`, `muchos expertos`, `algunos expertos`, `diversos estudios`, `numerosos estudios`, `según algunas fuentes`, `muchos consideran`, `algunos críticos`, `se considera ampliamente` | All fix-level. | Do journalists in your variety use these as neutral attributions? Should any be review-only? |
| Filler and certainty markers | `cabe destacar/señalar/mencionar/resaltar`, `es importante destacar/señalar/mencionar`, `vale la pena mencionar/destacar`, `sin lugar a dudas`, `no cabe duda de que`, `sin duda alguna` | Fix-level, except `es importante tener en cuenta` (review). | `cabe` + verb is formal. Is it also common in speech in some regions? Are the three "sin duda" forms ordinary in sport and opinion writing? |
| Wrap-up endings | `en conclusión`, `en resumen`, `en definitiva`, `en síntesis`, `para concluir`, `en última instancia`, `a fin de cuentas` | Review-level. | Is `a fin de cuentas` or `en definitiva` more at home in one region? |
| Chatbot leftovers | `espero que esto te sea útil`, `espero haberte ayudado`, `excelente pregunta`, `buena pregunta`, `como modelo de lenguaje`, `como inteligencia artificial,` and the review-level `aquí tienes`, `no dudes en`, `si tienes alguna pregunta`, `¿quieres que...?` | The strong ones are fix-level. Only tú forms are matched (finding ES-T6). | Which forms do chatbots produce for your variety (usted, ustedes, vosotros, voseo)? Is `buena pregunta` ordinary in conversation? |
| Contrast framing | `no solo... sino también`, `no se trata solo de`, `no es solo`, `no se trata de... sino de...` | Review-level. The code flags any `no solo`, `sino también` or `no se trata de` on its own. | Is `no se trata de` common in everyday advice? Does the rule need the second half to mean anything? |
| Hype words | `sumergirse en`, `adentrarse en`, `adentrémonos`, `profundizar en`, `potenciar`, `revolucionar`, `transformador`, `desbloquear`, `llevar al siguiente nivel`, `sinergia`, `panorama`, `ecosistema` | Review-level. | Which are normal in business or journalism in Spain and which in Latin America? Is `potenciar` regional? Is `desbloquear` natural only for phones and doors, as the list says? |
| Connector stacking | `Además,`, `Asimismo,`, `Por otro lado,`, `Por último,`, `En este sentido,`, `De igual manera,` | Review-level, matched only with the comma. | Is `Asimismo,` or `En este sentido,` marked as formal or regional? |
| Punctuation and typography | raya, `¿ ¡`, `« »` versus `“ ”`, sentence-case headings, keeping `ustedes` and `vosotros` as written | The code marks a raya and curly quotes as review in Spanish text. | Are the quote and raya notes right for your variety? Is a Title Case heading really a stronger sign in Spanish? |
| Rewriting Spanish | verb over noun (`decidimos` for `tomamos la decisión de`), drop `el mismo` as a pronoun, cut stacked gerunds, keep `usted` or `tú` | Advice only, no code. | Are the examples natural? Is the `el mismo` note true for your variety? |

## C. Regional questions the list does not answer

These are questions, not claims. The list says it covers Spain and Latin America, yet it records no region for any entry.

1. Which entries are typical of Spain, of Mexico, of the River Plate, of the Andean countries, or of the Caribbean?
2. Does a chatbot's Spanish differ by region of the prompt, or is it largely neutral? A reviewer who has seen both would know.
3. Vocabulary such as `platicar`, `ahorita`, `vale`, `chamba` and `coger` is not in the list. Do any need a "do not flag" note? (A probe sentence containing `platicamos`, `ahorita` and `vale` produced no hits, so those words trigger nothing today; the hits seen in other probes with `vale` or `platicar` came from other words in the sentence.)
4. Does the list need a field for region, or is a note per entry enough?

## D. Recommended actions, in order

1. **Native review** (needs a person). Use the worksheet below.
2. **Text-only fixes, safe to prepare now** (no checker change): add the missing variants to patterns-es.md (ES-T11); note that `panorama` and `ecosistema` conditions cannot be applied by the checker (ES-T5); note that the code also matches the bare `un papel crucial/fundamental` forms (ES-T3).
3. **After the native review, a separate approved change** to move rules between fix-level and review-level, add vosotros, ustedes, usted and voseo forms, and remove redundant entries (ES-T1, T2, T6, T7). These edit `check_patterns.py`, so each needs its own test and a decision about the release.
4. **Open two false-positive issues** using the repository's template: the Spanish sentence-case heading (ES-T4), and, once Issue #5 has a human paragraph, anything it reveals.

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
- It does not say the list is wrong. It says where the list and the code disagree, where rules fire on invented ordinary sentences, and what a native reviewer should decide.
- The probe sentences are not evidence of a false-positive rate. Measuring that needs labelled human text (Issue #5 and the roadmap).

## Reproducing the counts

Run from the repository root. It reads only repository files. The sentence probes quoted in section A are not scripted; you can reproduce each by passing the quoted sentence to `skills/humanize/scripts/check_patterns.py`.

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
PY
```

Expected output: `115 phrases; 22 not verbatim in patterns-es.md`, then six `redundant:` lines (the four `papel` pairs, `marca un antes y un despues`, `claro, aqui tienes`). The phrases are printed in their accent-free form.
