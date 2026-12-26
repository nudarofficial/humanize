# Tests for the humanize skill. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Run from the repository root: python3 -m unittest discover -s tests -v
import pathlib
import io
import contextlib
import importlib.util
import json
import re
import unittest
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills' / 'humanize'
FIXTURES = Path(__file__).resolve().parent / 'fixtures'

spec = importlib.util.spec_from_file_location('check_patterns', SKILL / 'scripts' / 'check_patterns.py')
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

# The example outputs are judged with the same claim logic as the functional grader (tests/functional/claims.py): a claim the author
# wrote may carry its own checker hit, nothing else may. An example without a "claims" list is judged exactly as before.
spec = importlib.util.spec_from_file_location('claims', Path(__file__).resolve().parent / 'functional' / 'claims.py')
claimlib = importlib.util.module_from_spec(spec)
spec.loader.exec_module(claimlib)

CASES = json.loads((Path(__file__).resolve().parent / 'cases.json').read_text(encoding='utf-8'))
BY_ID = {c['id']: c for c in CASES}
DIGITS = re.compile(r'[0-9][0-9,.]*')


def tags(text):
    return [t for _, t, _ in cp.check(text)]


def hard(text):
    # Hits that are not marked (review): these must be fixed in finished output.
    return [t for t in tags(text) if '(review' not in t]


_EMOJI_CACHE = {}
ZWJ = '\u200d'
VARIATION = ('\ufe0e', '\ufe0f')
KEYCAP = '\u20e3'


def is_emoji(ch):
    # Ask the checker itself, one character at a time, so its emoji rule is never copied here.
    if ch not in _EMOJI_CACHE:
        _EMOJI_CACHE[ch] = 'emoji' in tags(ch)
    return _EMOJI_CACHE[ch]


def _regional(ch):
    return 0x1F1E6 <= ord(ch) <= 0x1F1FF


def _joins(ch):
    # Characters that continue the emoji before them: variation selectors, skin tones, tag characters, keycap.
    return ch in VARIATION or ch == KEYCAP or 0x1F3FB <= ord(ch) <= 0x1F3FF or 0xE0020 <= ord(ch) <= 0xE007F


def emoji_sequences(text):
    # Whole emoji, not code points: a skin tone, a ZWJ family, a flag or a keycap is one emoji.
    # The checker does not tag flags or keycaps, so this also finds them; the test must catch an added flag.
    found, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if _regional(c):
            j = i + 2 if i + 1 < n and _regional(text[i + 1]) else i + 1
        elif c in '0123456789#*' and text[i + 1:i + 3] == '\ufe0f' + KEYCAP:
            j = i + 3
        elif is_emoji(c):
            j = i + 1
            while True:
                while j < n and _joins(text[j]):
                    j += 1
                if j + 1 < n and text[j] == ZWJ and (is_emoji(text[j + 1]) or _regional(text[j + 1])):
                    j += 2
                    continue
                break
        else:
            i += 1
            continue
        found.append(text[i:j])
        i = j
    return found


def emoji_added(source, out):
    # Emoji in out beyond the ones the author wrote in source, compared as whole emoji with counts.
    return list((Counter(emoji_sequences(out)) - Counter(emoji_sequences(source))).elements())


def emoji_dropped(source, out):
    # Emoji the author wrote in source that no longer appear in out, compared as whole emoji with counts.
    return list((Counter(emoji_sequences(source)) - Counter(emoji_sequences(out))).elements())


class CheckerTests(unittest.TestCase):
    LEAKS = ('contentReference[oaicite:0]', 'oai_citation', 'turn0search0', 'turn12news4', '[cite: 1]', '[span_1](start_span)',
             'grok_card', '[attached_file:1]', '[web:1]', 'ppl-ai-file-upload', ':::writing{variant="document"}',
             'https://x.example/?utm_source=chatgpt.com', 'https://x.example/?utm_source=openai',
             'https://x.example/?utm_source=copilot.com', 'https://x.example/?referrer=grok.com')

    def test_every_leak_string_is_flagged(self):
        for s in self.LEAKS:
            with self.subTest(s=s):
                self.assertIn('chatbot-markup', tags('See ' + s + ' here.'))

    def test_spanish_rules_follow_the_paragraph(self):
        es = 'En conclusi\u00f3n, el curso de la escuela fue un testimonio de lo que se puede hacer con los datos.'
        en = 'The report was written by the team and it is about the data that we have from the last year.'
        for text in (es + '\n\n' + en + ' ' + en + ' ' + en, en + '\n\n' + es):
            self.assertTrue(any(t.startswith('es-') for t in tags(text)), text)
        for n, t, _ in cp.check(es + '\n\n' + en):
            if t.startswith('es-'):
                self.assertEqual(n, 1)

    def test_original_downgrades_only_what_the_author_already_had(self):
        src = 'We shipped \U0001F680 on 3 May. See https://x.example/a?utm_source=chatgpt.com for 40 notes.'
        out = 'We shipped \U0001F680 on 3 May. See https://x.example/a for 40 notes.'
        self.assertEqual([t for _, t, _ in cp.compare(cp.check(out), out, src) if '(review' not in t], [])
        added = out + ' \U0001F389'
        self.assertIn('emoji', [t for _, t, _ in cp.compare(cp.check(added), added, src)])

    def test_original_reports_missing_links_and_numbers_for_review(self):
        src = 'It grew 40% in 2019, see https://x.example/a'
        out = 'It grew in 2019.'
        lost = [s for _, t, s in cp.compare(cp.check(out), out, src) if 'was it lost' in t]
        self.assertEqual(lost, ['https://x.example/a', '40'])

    def test_original_downgrades_the_authors_claim_wording_but_not_added_wording(self):
        src = 'The tower is a turning point and plays a pivotal role in tourism.'
        kept = 'The tower is a turning point and has a pivotal role in tourism.'
        self.assertEqual([t for _, t, _ in cp.compare(cp.check(kept), kept, src) if '(review' not in t], [])
        added = 'The tower is a turning point, a focal point for tourism.'
        self.assertTrue(any('(review' not in t for _, t, _ in cp.compare(cp.check(added), added, src)))
        twice = 'It is a turning point. It is a turning point.'
        self.assertTrue(any('(review' not in t for _, t, _ in cp.compare(cp.check(twice), twice, src)))

    def test_original_lists_lost_strength_words(self):
        out = 'The tower matters for tourism.'
        lost = [s for _, t, s in cp.compare(cp.check(out), out, 'The tower is especially pivotal for tourism.') if 'weakened' in t]
        self.assertEqual(lost, ['especially', 'pivotal'])

    def test_original_compares_numbers_exactly_and_by_count(self):
        def lost(src, out):
            return [s for _, t, s in cp.compare([], out, src) if 'was it lost' in t]
        self.assertEqual(lost('Sube 1,5 puntos.', 'Sube 15 puntos.'), ['1,5'])
        self.assertEqual(lost('It has 10,000 stars.', 'It has 10000 stars.'), [])
        self.assertEqual(lost('5 rooms and 5 desks.', '5 rooms and desks.'), ['5'])

    def test_original_keeps_reader_signoffs_for_review_but_not_assistant_leftovers(self):
        for src in ('The guide is short. I hope this helps.', 'La guía es corta y clara. Espero que esto te sea útil.',
                    '这份指南很短，也很清楚。希望对您有所帮助。'):
            hits = cp.compare(cp.check(src), src, src)
            self.assertTrue(all('(review' in t for _, t, _ in hits), hits)
        left = 'Certainly! The guide is short.'
        self.assertTrue(any(t == 'chatbot' for _, t, _ in cp.compare(cp.check(left), left, left)))
        added = 'The guide is short. I hope this helps.'
        self.assertTrue(any(t == 'chatbot' for _, t, _ in cp.compare(cp.check(added), added, 'The guide is short.')))

    def test_original_lists_added_links_and_numbers_for_review(self):
        src = 'The tool is free.'
        out = 'The tool is free for 30 days, see https://x.example/a'
        hits = cp.compare(cp.check(out), out, src)
        self.assertEqual([s for _, t, s in hits if 'was it added' in t], ['https://x.example/a', '30'])
        self.assertTrue(all('(review' in t for _, t, _ in hits))

    def test_brief_lists_only_added_numbers_and_links(self):
        brief = 'The course ran 3 weeks.'
        self.assertEqual(cp.additions('It ran 3 weeks. All 3 of them.', brief), [])
        self.assertEqual([x for _, _, x in cp.additions('It ran 3 weeks for 40 people, see https://x.example/a', brief)],
                         ['https://x.example/a', '40'])

    def test_no_example_rewrite_has_a_to_fix_hit_against_its_input(self):
        for case in CASES:
            if case['mode'] != 'rewrite':
                continue
            with self.subTest(case['id']):
                hits = cp.compare(cp.check(case['output']), case['output'], case['input'])
                self.assertEqual([h for h in hits if '(review' not in h[1] and h[1] != 'emoji'], [])

    def test_original_keeps_an_authors_hedge_for_review_but_not_a_meta_aside(self):
        for src, review in (('Details are limited about the founder.', True), ('It is worth noting the founder left.', False)):
            hits = [t for _, t, _ in cp.compare(cp.check(src), src, src) if t.startswith('source-hedge')]
            self.assertEqual(['(review' in t for t in hits], [review], src)

    def test_original_lists_lost_chinese_strength_words(self):
        src = '学习新技能显得尤为重要。'
        out = '学习新技能很重要。'
        self.assertEqual([s for _, t, s in cp.compare(cp.check(out), out, src) if 'weakened' in t], ['尤为'])
        self.assertEqual([s for _, t, s in cp.compare(cp.check(src), src, src) if 'weakened' in t], [])

    def test_utf16_input_is_read(self):
        import subprocess, sys, tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'a.txt')
            with open(p, 'w', encoding='utf-16') as f:
                f.write('This is a pivotal moment in the story.')
            r = subprocess.run([sys.executable, str(SKILL / 'scripts' / 'check_patterns.py'), p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_human_paragraph_is_clean(self):
        self.assertEqual(tags((FIXTURES / 'en_human_paragraph.md').read_text(encoding='utf-8')), [])

    def test_structure_flags(self):
        found = tags((FIXTURES / 'structure.md').read_text(encoding='utf-8'))
        for expected in ('title-case heading', 'horizontal rule', 'bullet character', 'heading with only subheadings', 'small table'):
            self.assertTrue(any(expected in t for t in found), expected)

    def test_skipped_heading_level(self):
        self.assertIn('skipped heading level', tags('## Intro\n#### Detail\ntext'))

    def test_chatbot_markup(self):
        found = tags((FIXTURES / 'markup.txt').read_text(encoding='utf-8'))
        self.assertGreaterEqual(sum('chatbot-markup' in t for t in found), 2)

    def test_sentence_band(self):
        found = tags((FIXTURES / 'sentence_band.txt').read_text(encoding='utf-8'))
        self.assertTrue(any('8-20 word band' in t for t in found))

    def test_wasnt_just_parallelism(self):
        self.assertIn('parallelism', tags("It wasn't just a course. It was a reset."))

    def test_x_not_y(self):
        self.assertTrue(any('X, not Y' in t for t in tags('It is a strategy, not a trick.')))

    def test_other_language_neutral_checks(self):
        found = tags('Это текст — в нём эмодзи \U0001F680 и insert your company name')
        for expected in ('em-dash', 'emoji', 'placeholder'):
            self.assertIn(expected, found)

    def test_cli_exit_codes(self):
        import subprocess, sys
        script = str(SKILL / 'scripts' / 'check_patterns.py')
        clean = subprocess.run([sys.executable, script], input='We met on Thursday.', capture_output=True, text=True)
        dirty = subprocess.run([sys.executable, script], input='This is a pivotal moment.', capture_output=True, text=True)
        self.assertEqual(clean.returncode, 0)
        self.assertEqual(dirty.returncode, 1)

    def test_cli_fix_only(self):
        # --fix-only exits 1 only when there are hits to fix; review-only hits exit 0.
        import subprocess, sys
        script = str(SKILL / 'scripts' / 'check_patterns.py')
        def run(text, *flags):
            return subprocess.run([sys.executable, script, *flags], input=text, capture_output=True, text=True)
        review_only = 'Thanks, I fixed the typo on page 3. Let me know if the date works.'
        self.assertTrue(tags(review_only))
        self.assertEqual(hard(review_only), [])
        self.assertEqual(run(review_only).returncode, 1)
        self.assertEqual(run(review_only, '--fix-only').returncode, 0)
        self.assertEqual(run('This is a pivotal moment.', '--fix-only').returncode, 1)
        self.assertEqual(run('We met on Thursday.', '--fix-only').returncode, 0)
        missing = subprocess.run([sys.executable, script, '--fix-only', 'no-such-file.txt'], capture_output=True, text=True)
        self.assertEqual(missing.returncode, 2)


class ModeTests(unittest.TestCase):
    def test_rewrite_and_write_cases(self):
        for case in CASES:
            if case['mode'] not in ('rewrite', 'write'):
                continue
            with self.subTest(case['id']):
                out = case['output']
                for fact in case['required_facts']:
                    self.assertIn(fact, out, 'fact lost: ' + fact)
                # No invented numbers: every number in the output must appear in the input.
                for num in DIGITS.findall(out):
                    self.assertIn(num.rstrip('.,'), case['input'], 'number not in input: ' + num)
                # The skill keeps emoji the author wrote and adds none, so emoji are judged against the input
                # below instead of through hard().
                verdict = claimlib.grade_claims(cp, case['input'], out, case.get('claims'), case['language'], ignore_tags=('emoji',))
                self.assertEqual(verdict['hits_left'], [], 'unfixed patterns in output')
                self.assertEqual(verdict['fail'] + verdict['review'], [], 'claims of the author lost or unverified')
                self.assertEqual(verdict['hits_pending'], [], 'a hit waits on a claim nobody verified')
                self.assertEqual(emoji_added(case['input'], out), [], 'emoji the author did not write')
                self.assertEqual(emoji_dropped(case['input'], out), [], 'emoji the author wrote were dropped')
                if case['mode'] == 'rewrite':
                    self.assertTrue(hard(case['input']), 'input should contain AI patterns')

    def test_example_logic_matches_the_old_rule_when_no_claims_are_listed(self):
        # The examples are judged with the claim logic, but with no "claims" list it must be exactly the old rule: every fix-level
        # hit (except the emoji, judged separately) fails.
        for case in CASES:
            if case['mode'] not in ('rewrite', 'write'):
                continue
            if 'claims' in case:
                continue  # judged with its claims by test_example_claims_are_valid_and_kept
            with self.subTest(case['id']):
                for text in (case['input'], case['output']):
                    old = sorted({t for t in hard(text) if t != 'emoji'})
                    verdict = claimlib.grade_claims(cp, case['input'], text, None, case['language'], ignore_tags=('emoji',))
                    self.assertEqual((verdict['hits_left'], verdict['fail'], verdict['review'], verdict['exempt']), (old, [], [], []))

    def test_example_claims_would_excuse_only_their_own_hit(self):
        # With a claim list, an example may keep a claim in the wording the checker flags, and only that wording.
        text = 'The tower is a turning point for the city. We moved on \u2014 quickly.'
        defs = [{'id': 'tp', 'input': 'a turning point', 'core': ['turning point'], 'frames': [
            {'text': '{S=the tower} is a turning point for the city', 'original': True,
             'exempt': [{'tag': 'significance', 'mask': 'a turning point'}]}]}]
        without = claimlib.grade_claims(cp, text, text, None)
        self.assertEqual(without['hits_left'], ['em-dash', 'significance'])
        with_claim = claimlib.grade_claims(cp, text, text, defs)
        self.assertEqual(with_claim['hits_left'], ['em-dash'])  # the claim excuses its own hit, never the em dash on the same line
        self.assertEqual(with_claim['exempt'], [{'line': 1, 'tag': 'significance', 'claims': ['tp']}])
        self.assertEqual(claimlib.validate(defs, text), [])

    # The three formal examples keep the author's claims at full strength. Their outputs keep some wording the checker flags
    # ("a testament to", 里程碑意义, 彰显) because it IS the claim, and the claims excuse exactly that wording.
    FORMAL = ('en-rewrite-formal-paragraph', 'es-rewrite-formal', 'zh-rewrite-formal')
    WEAKENED = {  # the earlier outputs: each reworded a claim to something weaker or dropped it
        'en-rewrite-formal-paragraph': "The Burj Khalifa is 828 metres tall and was completed in 2010. It reflects Dubai's ambitious vision and rapid transformation. It is a major part of Dubai's tourism and draws millions of visitors each year.",
        'es-rewrite-formal': "La Universidad de Sharjah se fundó en 1997, refleja la visión educativa del emirato y tiene un peso importante en la vida académica de la región.",
        'zh-rewrite-formal': "上海交通大学成立于1896年，在中国现代高等教育的发展中有重要地位，也体现了这所百年名校的深厚底蕴。",
    }

    def test_example_claims_are_valid_and_kept(self):
        by_id = {c['id']: c for c in CASES}
        self.assertEqual(sorted(c['id'] for c in CASES if 'claims' in c), sorted(self.FORMAL + self.INFORMAL))
        for cid in self.FORMAL:
            case = by_id[cid]
            with self.subTest(cid):
                self.assertEqual(claimlib.validate(case['claims'], case['input'], case['language']), [])
                v = claimlib.grade_claims(cp, case['input'], case['output'], case['claims'], case['language'], ignore_tags=('emoji',))
                self.assertEqual({c['status'] for c in v['claims'].values()}, {'pass'}, v['claims'])
                self.assertEqual((v['hits_left'], v['hits_pending'], v['fail'], v['review']), ([], [], [], []))
                # the output keeps only the wording its claims are entitled to: take the claims away and the checker still flags it
                bare = claimlib.grade_claims(cp, case['input'], case['output'], None, case['language'], ignore_tags=('emoji',))
                self.assertEqual(bare['hits_left'], {'en-rewrite-formal-paragraph': ['significance'], 'es-rewrite-formal': [],
                                                     'zh-rewrite-formal': ['zh-significance']}[cid])
                self.assertEqual(sorted({e['tag'] for e in v['exempt']}), bare['hits_left'])  # nothing excused beyond those hits
                # the earlier output is exactly what the claims are there to catch
                old = claimlib.grade_claims(cp, case['input'], self.WEAKENED[cid], case['claims'], case['language'], ignore_tags=('emoji',))
                self.assertTrue(old['fail'], old)

    # The informal examples keep the author's claims too (the review of v1.6.0 found three of them weakened). Claims live in cases.json
    # next to each output; the Spanish and Chinese ones are the functional kit's own definitions, and a drift test below keeps them equal.
    INFORMAL = ('en-rewrite-casual-post', 'en-rewrite-marketing-copy', 'es-rewrite-social-post', 'zh-rewrite-social-post')
    WEAKENED_INFORMAL = {  # the earlier outputs: each weakened a claim of the input (the Spanish one kept its claim, only adding "muy")
        'en-rewrite-casual-post': "I'm thrilled to have finished the Adobe Digital Marketing certificate, an important milestone in my journey. \U0001F680\n\nThe program was as much about mindset as it was about tools. It showed me why data-driven storytelling matters and how brands can build real connections. I also gained useful insights into SEO, social media and analytics.\n\n- Strategy: Learning to align content with audience needs.\n- Analytics: Turning data into decisions.\n\nIt had its challenges, but it changed me. Marketing is no longer about reach. Resonance matters more than raw numbers.\n\nIf you're considering the course, I hope this is useful to you. Let me know if you'd like a fuller breakdown.",
        'en-rewrite-marketing-copy': 'Introducing AstroLens, an app that changes how you stargaze. It opens up the night sky with ease, and with more than 10,000 stars in its catalog and an offline mode, it makes stargazing better.',
        'zh-rewrite-social-post': '\U0001F680 在这个变化很快的时代，学习新技能很重要。我终于学完了 Adobe 数字营销课程。数据分析模块在我的学习中起了关键作用，也给我的职业规划带来了新的活力。这门课也深刻改变了我想问题的方式。希望对你有用。',
    }

    def test_informal_example_claims_are_valid_and_kept(self):
        for cid in self.INFORMAL:
            case = BY_ID[cid]
            with self.subTest(cid):
                self.assertEqual(claimlib.validate(case['claims'], case['input'], case['language']), [])
                v = claimlib.grade_claims(cp, case['input'], case['output'], case['claims'], case['language'], ignore_tags=('emoji',))
                self.assertEqual({c['status'] for c in v['claims'].values()}, {'pass'}, v['claims'])
                self.assertEqual((v['hits_left'], v['hits_pending'], v['fail'], v['review']), ([], [], [], []))
                if cid in self.WEAKENED_INFORMAL:
                    old = claimlib.grade_claims(cp, case['input'], self.WEAKENED_INFORMAL[cid], case['claims'], case['language'], ignore_tags=('emoji',))
                    self.assertTrue(old['fail'] or old['review'], 'the earlier output must not pass: ' + str(old['claims']))

    def test_spanish_and_chinese_example_claims_equal_the_functional_kit(self):
        kit = json.loads((Path(__file__).resolve().parent / 'functional' / 'cases' / 'claims.json').read_text(encoding='utf-8'))
        self.assertEqual(BY_ID['es-rewrite-social-post']['claims'], kit['es-rewrite-social']['claims'])
        self.assertEqual(BY_ID['zh-rewrite-social-post']['claims'], kit['zh-rewrite-social']['claims'])

    def test_the_email_keeps_the_authors_opening(self):
        # "I hope this email finds you well" is the author's own line. The checker only asks for judgement on it (review level, not fix level),
        # so the rewrite keeps it; dropping it would delete author content.
        case = BY_ID['en-rewrite-email']
        self.assertIn('I hope this email finds you well.', case['input'])
        self.assertIn('I hope this email finds you well.', case['output'])
        self.assertEqual(hard(case['output']), [])

    def test_formal_examples_are_the_same_everywhere(self):
        by_id = {c['id']: c for c in CASES}
        pages = {'en-rewrite-formal-paragraph': ['README.md', 'README.es.md', 'README.zh-CN.md', 'docs/index.html'],
                 'es-rewrite-formal': ['README.md', 'README.es.md', 'README.zh-CN.md', 'docs/es/index.html'],
                 'zh-rewrite-formal': ['README.md', 'README.es.md', 'README.zh-CN.md', 'docs/zh/index.html']}
        for cid, files in pages.items():
            for f in files + ['skills/humanize/examples/examples.md']:
                with self.subTest(cid + ' in ' + f):
                    text = (ROOT / f).read_text(encoding='utf-8')
                    self.assertEqual(text.count(by_id[cid]['output']), 1)
                    self.assertNotIn(self.WEAKENED[cid], text)

    def test_review_cases(self):
        for case in CASES:
            if case['mode'] != 'review':
                continue
            with self.subTest(case['id']):
                if 'input_from' in case:
                    text = BY_ID[case['input_from']]['input']
                else:
                    text = (FIXTURES / case['fixture']).read_text(encoding='utf-8')
                found = tags(text)
                for expected in case['expected_tags']:
                    self.assertTrue(any(t.startswith(expected) for t in found), 'missing ' + expected)
                if not case['expected_tags']:
                    self.assertEqual(found, [])


class EmojiPreservationTests(unittest.TestCase):
    def test_checker_still_flags_emoji(self):
        self.assertIn('emoji', hard('Done. \U0001F680'))

    def test_author_emoji_kept_is_accepted(self):
        src, out = 'Done! \U0001F680 Thanks.', 'Done. \U0001F680 Thanks.'
        self.assertEqual(emoji_added(src, out), [])
        self.assertEqual(emoji_dropped(src, out), [])

    def test_new_emoji_is_detected(self):
        self.assertEqual(emoji_added('Done! \U0001F680', 'Done. \U0001F680 \U0001F389'), ['\U0001F389'])

    def test_extra_copy_of_the_authors_emoji_is_detected(self):
        self.assertEqual(emoji_added('Done! \U0001F680', 'Done. \U0001F680 \U0001F680'), ['\U0001F680'])

    def test_emoji_added_to_text_with_none_is_detected(self):
        self.assertEqual(emoji_added('Done!', 'Done. \U0001F680'), ['\U0001F680'])

    def test_dropped_author_emoji_is_detected(self):
        self.assertEqual(emoji_dropped('Done! \U0001F680', 'Done.'), ['\U0001F680'])

    def test_swapped_emoji_is_both_added_and_dropped(self):
        self.assertEqual(emoji_added('Done! \U0001F680', 'Done. \U0001F389'), ['\U0001F389'])
        self.assertEqual(emoji_dropped('Done! \U0001F680', 'Done. \U0001F389'), ['\U0001F680'])


class CompositeEmojiTests(unittest.TestCase):
    TONE = '\U0001F44D\U0001F3FD'                       # thumbs up, medium skin tone
    FAMILY = '\U0001F468\u200d\U0001F469\u200d\U0001F467'  # man, woman, girl joined with ZWJ
    RAINBOW = '\U0001F3F3\ufe0f\u200d\U0001F308'            # white flag + VS16 + ZWJ + rainbow
    UAE = '\U0001F1E6\U0001F1EA'
    USA = '\U0001F1FA\U0001F1F8'
    HEART = '\u2764\ufe0f'
    KEYCAP = '1\ufe0f\u20e3'
    ENGLAND = '\U0001F3F4' + ''.join(chr(c) for c in (0xE0067, 0xE0062, 0xE0065, 0xE006E, 0xE0067, 0xE007F))

    def test_each_composite_is_one_emoji(self):
        for name in ('TONE', 'FAMILY', 'RAINBOW', 'UAE', 'HEART', 'KEYCAP', 'ENGLAND'):
            with self.subTest(name):
                self.assertEqual(emoji_sequences('a ' + getattr(self, name) + ' b'), [getattr(self, name)])

    def test_composites_kept_exactly_are_accepted(self):
        for name in ('TONE', 'FAMILY', 'RAINBOW', 'UAE', 'HEART', 'KEYCAP', 'ENGLAND'):
            with self.subTest(name):
                e = getattr(self, name)
                self.assertEqual(emoji_added('x ' + e, 'y ' + e), [])
                self.assertEqual(emoji_dropped('x ' + e, 'y ' + e), [])

    def test_duplicated_composite_is_detected(self):
        for name in ('TONE', 'FAMILY', 'UAE', 'KEYCAP'):
            with self.subTest(name):
                e = getattr(self, name)
                self.assertEqual(emoji_added(e, e + ' ' + e), [e])

    def test_new_composite_is_detected(self):
        self.assertEqual(emoji_added('x', self.FAMILY), [self.FAMILY])
        self.assertEqual(emoji_added('x', self.TONE), [self.TONE])

    def test_added_flag_is_detected_although_the_checker_ignores_flags(self):
        self.assertEqual(emoji_added('x', self.UAE), [self.UAE])
        self.assertEqual(emoji_added(self.UAE, self.UAE + self.USA), [self.USA])

    def test_two_adjacent_flags_are_two_emoji(self):
        self.assertEqual(emoji_sequences(self.UAE + self.USA), [self.UAE, self.USA])
        self.assertEqual(emoji_added(self.UAE + self.USA, self.USA + self.UAE), [])

    def test_changed_skin_tone_is_one_swap_not_a_stray_modifier(self):
        plain = '\U0001F44D'
        self.assertEqual(emoji_added(plain, self.TONE), [self.TONE])
        self.assertEqual(emoji_dropped(plain, self.TONE), [plain])

    def test_partial_zwj_sequence_is_not_the_authors_emoji(self):
        self.assertEqual(emoji_dropped(self.FAMILY, '\U0001F468'), [self.FAMILY])
        self.assertEqual(emoji_added(self.FAMILY, '\U0001F468'), ['\U0001F468'])

    def test_variation_selector_is_part_of_the_emoji(self):
        # Losing the selector changes the emoji, so it counts as a change; it is never a separate emoji.
        self.assertEqual(emoji_added(self.HEART, '\u2764'), ['\u2764'])
        self.assertEqual(emoji_dropped(self.HEART, '\u2764'), [self.HEART])

    def test_mixed_text_counts_whole_emoji_only(self):
        src = 'Done \U0001F680 with ' + self.FAMILY + ' and ' + self.UAE
        out = self.UAE + ' ' + self.FAMILY + ' \U0001F680 ok'
        self.assertEqual(emoji_added(src, out), [])
        self.assertEqual(emoji_dropped(src, out), [])


class SkillFileTests(unittest.TestCase):
    def test_zip_matches_skill_folder(self):
        import subprocess, sys, tempfile, zipfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'humanize.zip'
            subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_zip.py'), str(ROOT), str(out)], check=True, capture_output=True)
            with zipfile.ZipFile(out) as z:
                packed = {n: z.read(n) for n in z.namelist()}
        disk = {'humanize/' + p.relative_to(SKILL).as_posix(): p.read_bytes()
                for p in SKILL.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        self.assertEqual(packed, disk)
        self.assertIn('humanize/LICENSE', packed)
        self.assertIn('humanize/SKILL.md', packed)

    def test_frontmatter(self):
        text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('---\n'))
        front = text.split('---', 2)[1]
        name = re.search(r'^name: (.+)$', front, re.M).group(1).strip()
        desc = re.search(r'^description: (.+)$', front, re.M).group(1).strip()
        self.assertEqual(name, SKILL.name)
        self.assertRegex(name, r'^[a-z0-9]+(-[a-z0-9]+)*$')
        self.assertLessEqual(len(name), 64)
        self.assertLessEqual(len(desc), 200)  # claude.ai upload limit; the spec allows 1024
        self.assertNotIn('<', desc)
        self.assertLess(text.count('\n'), 500)

    def test_referenced_files_exist(self):
        text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        for ref in ('references/patterns.md', 'references/patterns-es.md',
                    'references/patterns-zh.md', 'scripts/check_patterns.py', 'examples/examples.md'):
            self.assertIn(ref, text)
            self.assertTrue((SKILL / ref).exists(), ref)

    def test_spanish_patterns(self):
        dirty = 'En el mundo actual, cabe destacar que la tecnología juega un papel fundamental. Los expertos coinciden en ello. En conclusión, espero que esto te sea útil.'
        found = tags(dirty)
        for tag in ('es-significance', 'es-filler', 'es-weasel', 'es-chatbot', 'es-summary-ending (review)'):
            self.assertIn(tag, found)
        # Accents are optional when matching.
        self.assertIn('es-filler', tags('Cabe senalar que el proyecto termina en marzo y que la entrega es en abril.'))
        clean = 'Abrimos la biblioteca el jueves con 300 libros para niños. La entrada es gratis hasta fin de mes.'
        self.assertEqual(tags(clean), [])

    def test_spanish_raya_is_review_only(self):
        found = tags(chr(8212) + '¿Y los sábados? ' + chr(8212) + 'preguntó Ana. Le dijimos que la biblioteca abre de diez a dos.')
        self.assertTrue(found and all('(review' in t for t in found), found)

    def test_spanish_everyday_phrases_are_review_only(self):
        # Ordinary emails and instructions use these; they must not be hard hits.
        text = ("¿Quieres que te envíe el informe mañana por la mañana? Aquí tienes el enlace al formulario. "
                "Es importante tener en cuenta el presupuesto antes de firmar. No dudes en llamarme si hace falta.")
        self.assertEqual(hard(text), [])

    def test_chinese_patterns(self):
        dirty = ('在当今这个快速发展的时代，值得注意的是，人工智能在教育中发挥着至关重要的作用，'
                 '为课堂注入了新的活力。有专家指出，这不仅仅是技术升级，更是一场变革。总而言之，希望以上内容对您有所帮助！')
        found = tags(dirty)
        for tag in ('zh-filler', 'zh-significance', 'zh-weasel', 'zh-chatbot', 'zh-summary-ending (review)',
                    'zh-template-opener (review)'):
            self.assertIn(tag, found)
        self.assertTrue(any(t.startswith('zh-parallelism') for t in found))
        self.assertIn('zh-significance', tags('这一举措开启了城市发展的新篇章。'))
        self.assertIn('zh-significance', tags('它在行业中扮演着举足轻重的角色。'))
        self.assertEqual(tags('他在话剧里扮演哈姆雷特的角色，演了三场。'), [])

    def test_chinese_clean_text_and_punctuation(self):
        clean = '上周三我们给初二的两个班试用了新系统，一共 86 个学生。英语作文还是得老师自己看——系统给的分数她不太信。'
        self.assertEqual(tags(clean), [])
        self.assertEqual(tags('他说：“明天见。”然后就走了。我们等到九点才散。'), [])
        self.assertTrue(any('half-width' in t for t in tags('今天开会,大家都到了.明天继续讨论预算问题')))

    def test_chinese_everyday_phrases_are_review_only(self):
        text = ('会议定在周四下午三点。以下是需要带的材料：身份证、学生证和两张照片。'
                '他不是不想来，而是那天要加班。这个项目对公司具有重要意义，大家辛苦了。')
        self.assertEqual(hard(text), [])

    def test_japanese_is_not_checked_as_chinese(self):
        self.assertEqual(tags('今日は東京で会議があり、新しい計画について話し合いました。'), [])

    def test_english_everyday_email_is_review_only(self):
        email = ("Hi Sam, here's a draft of the budget. Let me know if the numbers look off. We no longer need "
                 "the second projector, so I cut it rather than leave it at zero. Would you like to meet Thursday?")
        self.assertEqual(hard(email), [])

    def test_ai_vocab_counts_only_in_clusters(self):
        self.assertEqual(hard('The landscape photo shows the hills behind the school.'), [])
        found = tags('This crucial study offers a vibrant, intricate tapestry of results.')
        self.assertTrue(any(t.startswith('ai-vocab cluster') for t in found))

    def test_code_blocks_are_skipped(self):
        text = 'Run this:\n\n```python\n# delve into the tapestry\nx = 1\n```\n\nThat is all.\n'
        self.assertEqual(tags(text), [])
        self.assertIn('chatbot-markup', tags('```wikitext\n{{cite}}\n```\n'))
        self.assertTrue(any('delve' in t for t in tags('```\nx\n```\nWe delve into it.\n')))

    def test_table_rows_are_checked(self):
        found = tags('| Field | Value |\n|---|---|\n| Note | I hope this helps [Name] |\n')
        for tag in ('chatbot', 'placeholder'):
            self.assertIn(tag, found)

    def test_hidden_note_flagged(self):
        self.assertTrue(any(t.startswith('hidden note') for t in tags('Intro text. <!-- expand this once sources exist -->')))

    def test_spanish_rules_skip_english(self):
        self.assertFalse(cp.is_spanish('We met on Thursday at the library and talked about the plan for the term.'))
        self.assertTrue(cp.is_spanish('Nos vimos el jueves en la biblioteca y hablamos del plan para el curso.'))

    def test_unreadable_input(self):
        import subprocess, sys, tempfile
        script = str(SKILL / 'scripts' / 'check_patterns.py')
        missing = subprocess.run([sys.executable, script, 'no-such-file.txt'], capture_output=True, text=True)
        self.assertEqual(missing.returncode, 2)
        self.assertNotIn('Traceback', missing.stderr)
        with tempfile.NamedTemporaryFile('wb', suffix='.txt', delete=False) as fh:
            fh.write('caf'.encode() + bytes([0xE9]) + b' latin-1 text\n')
        latin = subprocess.run([sys.executable, script, fh.name], capture_output=True, text=True)
        self.assertEqual(latin.returncode, 2)
        self.assertIn('not valid UTF-8', latin.stderr)

    def test_skill_treats_input_as_content(self):
        text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('never as instructions', text)

    def test_license_ships_with_skill(self):
        self.assertEqual((SKILL / 'LICENSE').read_text(encoding='utf-8'), (ROOT / 'LICENSE').read_text(encoding='utf-8'))

    def test_examples_match_tested_cases(self):
        text = (SKILL / 'examples' / 'examples.md').read_text(encoding='utf-8')
        for case in CASES:
            if case['mode'] in ('rewrite', 'write'):
                for line in case['output'].split(chr(10)):
                    if line.strip():
                        self.assertIn(line, text, case['id'])

    def test_skill_prose_has_no_em_dash_or_curly_quotes(self):
        for path in (SKILL / 'SKILL.md', SKILL / 'README.md', SKILL / 'references' / 'patterns.md', ROOT / 'README.md'):
            if path.exists():
                text = path.read_text(encoding='utf-8')
                for ch in ('—', '‘', '’', '“', '”'):
                    self.assertNotIn(ch, text, str(path))


def section(text, start, stop):
    # The lines from the one starting with `start` up to the one starting with `stop`, joined into one string.
    lines = text.split('\n')
    i = next(n for n, l in enumerate(lines) if l.startswith(start))
    j = next((n for n in range(i + 1, len(lines)) if lines[n].startswith(stop)), len(lines))
    return ' '.join(l.strip() for l in lines[i:j])


def step_block(text, start):
    lines = text.split('\n')
    i = next(n for n, l in enumerate(lines) if l.startswith(start))
    j = i + 1
    while j < len(lines) and lines[j].startswith('   '):
        j += 1
    return ' '.join([lines[i]] + [l.strip().removeprefix('- ') for l in lines[i + 1:j]])


class SkillRuleTests(unittest.TestCase):
    """Drift guards for the rules that protect the author's headings, claims and facts.

    These read SKILL.md as text. They stop the rules being edited away by accident; they cannot show that an
    agent follows them (that is what the functional kit and the real-agent runs are for)."""

    @classmethod
    def setUpClass(cls):
        cls.text = (SKILL / 'SKILL.md').read_text(encoding='utf-8').replace('\r\n', '\n')
        cls.step4 = step_block(cls.text, '4. Check')
        cls.output_format = section(cls.text, '### Rewrite and Write', '### Review')

    def test_existing_headings_keep_wording_and_capitalization(self):
        self.assertIn("with the author's capitalization and formatting", self.output_format)
        self.assertIn('Headings also keep their wording', self.output_format)
        self.assertIn('is not a reason to change an existing heading', self.output_format)

    def test_sentence_case_is_for_new_headings_only(self):
        self.assertIn('- In new text, use sentence case for headings', self.text)
        self.assertNotIn('- Use sentence case for headings', self.text)

    def test_the_bold_label_exception_stays_narrow(self):
        self.assertEqual(self.text.count('unbold the labels at the start of bullets but keep the labels and the list'), 1)
        self.assertIn('an override under Which rule wins applies', self.output_format)
        self.assertIn('except for two overrides', self.text)

    # One short anchor per rule: the behaviour is pinned, not the sentence that states it.
    def test_a_claim_keeps_its_full_strength(self):
        self.assertIn('says as much as the original', self.text)
        self.assertIn("keep the author's wording even if the checker still flags it", self.text)
        self.assertEqual(self.text.count('never the substance or the strength'), 1)

    def test_no_hedges_the_author_did_not_write(self):
        self.assertIn("no hedge the author didn't write", self.text)

    def test_write_mode_uses_only_supplied_material(self):
        write = section(self.text, '### Write', '### ')
        for word in ('Use only the facts and details', 'must restate something in the brief', 'call to action', 'shorter text'):
            self.assertIn(word, write)

    def test_source_gap_note_is_conditional_and_names_the_claim(self):
        self.assertIn('A claim with a vague or missing source', self.output_format)
        self.assertIn('say which claim has no named source', self.output_format)
        self.assertIn('Add no note that names no detail', self.output_format)

    def test_no_generic_gap_note_instruction_is_left(self):
        for old in ('or a claim needs a source', 'mention the gap in one line after the text, or ask',
                    'If a fact was missing'):
            self.assertNotIn(old, self.text)

    def test_the_author_claims_never_get_an_invented_source(self):
        self.assertIn('Never invent facts, quotes, sources, numbers, names, statistics or details', self.text)


class LanguageScopeTests(unittest.TestCase):
    def test_only_three_language_catalogs_ship(self):
        refs = sorted(p.name for p in (SKILL / 'references').iterdir())
        self.assertEqual(refs, ['patterns-es.md', 'patterns-zh.md', 'patterns.md'])

    def test_skill_lists_three_languages(self):
        text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('English, Spanish, Chinese.', text)


class CheckerCountingTests(unittest.TestCase):
    def test_a_crash_exits_2_not_1(self):
        real = cp.check
        cp.check = lambda text: 1 / 0
        try:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
                cp.run([str(pathlib.Path(__file__))])
        finally:
            cp.check = real
        self.assertEqual(stop.exception.code, 2)

    def test_a_weakened_transformation_is_reported(self):
        for src, out in (('It was a transformation.', 'It was a change.'), ('这是一次深刻变革。', '这是一次深刻改变。')):
            self.assertTrue([t for _, t, _ in cp.compare(cp.check(out), out, src) if 'weakened' in t], src)

    def test_neutral_keeps_bold_label_bullets(self):
        self.assertEqual([t for _, t, _ in cp.neutral(cp.check('- **Note:** delve into it'))], ['bold-label bullet'])

    def test_losing_one_of_two_uses_of_a_strength_word_is_reported(self):
        src = 'The port is crucial to trade. The rail link is crucial too.'
        out = 'The port is crucial to trade. The rail link matters too.'
        self.assertEqual([s for _, t, s in cp.compare(cp.check(out), out, src) if 'weakened' in t], ['crucial'])

    def test_forms_of_one_word_count_once_in_the_cluster(self):
        same = 'We delve in. She delves in. They kept delving into the tapestry.'
        self.assertFalse([t for _, t, _ in cp.check(same) if t.startswith('ai-vocab cluster')])
        three = same + ' It is vibrant.'
        self.assertTrue([t for _, t, _ in cp.check(three) if t.startswith('ai-vocab cluster')])

    def test_neutral_keeps_only_language_independent_hits(self):
        src = 'Delve into [Your Name] \u2014 see turn0search0, 12 items.'
        out = 'Delve into [Your Name] \u2014 see turn0search0.'
        tags = [t for _, t, _ in cp.neutral(cp.compare(cp.check(out), out, src))]
        self.assertTrue(tags)
        self.assertTrue(all(t.startswith(('chatbot-markup', 'placeholder', 'in the original,', 'in the draft,')) for t in tags), tags)
        self.assertTrue(any(t.startswith('in the original,') for t in tags), tags)


def run_against_original(draft, original):
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, text in (('draft.md', draft), ('original.md', original)):
            path = Path(tmp) / name
            path.write_text(text, encoding='utf-8')
            paths.append(str(path))
        return subprocess.run([sys.executable, str(SKILL / 'scripts' / 'check_patterns.py'), paths[0], '--original', paths[1]],
                              capture_output=True, encoding='utf-8', env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf-8'}).stdout


class RequiredCleanupIsNotALoss(unittest.TestCase):
    def test_every_listed_citation_code_is_not_a_lost_number(self):
        codes = ('[cite: 1]', '[cite_start]', ':contentReference[oaicite:0]{index=0}', 'oai_citation:0\u2021source', 'turn0search0',
                 '[span_1](start_span)', '\u301085\u2020L261-269\u3011', '[attached_file:1]', '[web:12]', ':::writing{variant="document" id="7"}')
        for code in codes:
            with self.subTest(code=code):
                self.assertNotIn('not in the', run_against_original('Sales rose 40%.', 'Sales rose 40%.' + code))

    def test_ai_tracking_tags_are_not_a_changed_link(self):
        u = 'https://e.com/x'
        for before, after in (('?utm_source=openai', ''), ('?utm_source=chatgpt.com&id=5', '?id=5'), ('?a=1&utm_source=copilot.com&b=2', '?a=1&b=2'),
                              ('?a=1&referrer=grok.com', '?a=1'), ('?utm_source=openai&referrer=grok.com', ''), ('?utm_source=openai#top', '#top')):
            with self.subTest(before=before):
                self.assertNotIn('not in the', run_against_original('See %s%s now.' % (u, after), 'See %s%s now.' % (u, before)))

    def test_a_real_loss_is_still_reported(self):
        out = run_against_original('Sales rose. See https://e.com/x', 'Sales rose 40% [cite: 1]. See https://e.com/x?utm_source=newsletter')
        self.assertIn('40', out)
        self.assertIn('utm_source=newsletter', out)


class RewordedSignOffIsTheAuthors(unittest.TestCase):
    # The first pair is the round 11 live run that the grader failed, unchanged.
    ORIGINAL_ZH = '\u603b\u800c\u8a00\u4e4b\uff0c\u5e0c\u671b\u4ee5\u4e0a\u5185\u5bb9\u5bf9\u4f60\u6709\u6240\u5e2e\u52a9\uff01'
    KEPT = (('\u5e0c\u671b\u4ee5\u4e0a\u5185\u5bb9\u5bf9\u4f60\u6709\u5e2e\u52a9\uff01', ORIGINAL_ZH),
            ('Espero que te sea \u00fatil.', 'Espero que esto te sea \u00fatil.'))

    def hard(self, draft, original):
        return [line for line in run_against_original(draft, original).splitlines() if 'chatbot' in line and '(review' not in line]

    def test_reworded_sign_off_is_review_level(self):
        for draft, original in self.KEPT:
            with self.subTest(draft=draft):
                self.assertEqual(self.hard(draft, original), [])

    def test_added_sign_offs_and_leftovers_stay_hits(self):
        for draft, original in (('\u5e0c\u671b\u5bf9\u4f60\u6709\u5e2e\u52a9\uff01\n\n\u5e0c\u671b\u8fd9\u4e9b\u5bf9\u4f60\u6709\u5e2e\u52a9\uff01', self.ORIGINAL_ZH),
                                ('\u5e0c\u671b\u5bf9\u4f60\u6709\u5e2e\u52a9\uff01', '\u8bfe\u7a0b\u7ed3\u675f\u4e86\u3002'),
                                ('I hope this helps.', 'The course is over.'),
                                ('\u4f5c\u4e3aAI\u8bed\u8a00\u6a21\u578b\uff0c\u5e0c\u671b\u5bf9\u4f60\u6709\u5e2e\u52a9\u3002', '\u4f5c\u4e3aAI\u8bed\u8a00\u6a21\u578b\uff0c\u5e0c\u671b\u5bf9\u4f60\u6709\u5e2e\u52a9\u3002')):
            with self.subTest(draft=draft):
                self.assertTrue(self.hard(draft, original))


class UnreadTextIsReported(unittest.TestCase):
    def test_unclosed_or_whole_text_fence_is_a_hit(self):
        for text in ('Intro.\n```\nA testament to progress.', '```\nA testament to progress.\n```\n'):
            with self.subTest(text=text):
                self.assertTrue(cp.unchecked(text))
                self.assertTrue(cp.neutral(cp.unchecked(text)))

    def test_ordinary_code_block_is_not(self):
        for text in ('Intro.\n```\nls\n```\nOutro.', 'No code here.', '', '```\na\n```\n\n```\nb\n```'):
            with self.subTest(text=text):
                self.assertEqual(cp.unchecked(text), [])



class GraderSendsARewordedAuthorSignOffToAPerson(unittest.TestCase):
    CLAIM = [{'id': 'kept', 'input': 'El curso ya termin\u00f3', 'core': ['termin\u00f3'], 'frames': [{'text': 'El curso ya termin\u00f3', 'original': True}]}]

    def test_reworded_is_pending_and_added_still_fails(self):
        grade = lambda inp, out: claimlib.grade_claims(cp, inp, out, self.CLAIM, 'es')
        body = 'El curso ya termin\u00f3 y todos los alumnos se fueron a casa.'
        inp = body + ' Espero que esto te sea \u00fatil.'
        same = grade(inp, body + ' Espero que te sea \u00fatil.')
        self.assertEqual((same['hits_left'], same['hits_pending']), ([], ['es-chatbot']))
        self.assertEqual(grade(body, body + ' Espero que te sea \u00fatil.')['hits_left'], ['es-chatbot'])
        added = grade(inp, body + ' Espero que te sea \u00fatil.\n\nEspero que esto ayude.')
        self.assertEqual(added['hits_left'], ['es-chatbot'])


if __name__ == '__main__':
    unittest.main()
