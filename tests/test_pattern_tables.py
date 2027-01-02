"""Consistency checks for the Spanish and Chinese phrase tables in check_patterns.py.

These tests look at the tables themselves (duplicates, normal form, review tags, reachability).
They do not judge whether a phrase is a real sign of AI writing; that needs a native speaker
(see docs/reviews/). They also do not change what the checker detects.
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('check_patterns', ROOT / 'skills' / 'humanize' / 'scripts' / 'check_patterns.py')
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)

# Carrier sentences that carry no pattern of their own, so a phrase can be tested in a plain context.
ES_FRAME = 'El otro dia en la casa de los abuelos, {} para los que tienen que venir con nosotros a la mesa.'
ZH_FRAME = '昨天我们一起在公园里散步，{}，然后一起回家吃了晚饭。'


def entries(table, norm=lambda x: x):
    return [(tag, norm(p)) for tag, block in table.items() for p in cp.split(block)]


def tags_of(text):
    return [t.replace(' (review)', '') for _, t, _ in cp.check(text)]


class SpanishTable(unittest.TestCase):
    def test_no_phrase_is_listed_twice(self):
        seen = {}
        for tag, p in entries(cp.ES_PHRASES):
            self.assertNotIn(p, seen, f'{p!r} is in {tag} and {seen.get(p)}')
            seen[p] = tag

    def test_phrases_are_in_the_normal_form_the_matcher_uses(self):
        # The checker normalizes the text (lowercase, accents removed) but not the phrases,
        # so a phrase written with an accent or a capital letter could never match.
        for tag, p in entries(cp.ES_PHRASES):
            self.assertEqual(cp.es_norm(p), p, f'{tag}: {p!r} is not in normal form and would never match')
            self.assertEqual(p, p.strip(), f'{tag}: {p!r} has leading or trailing space')

    def test_review_tags_exist(self):
        # A misspelled tag in ES_REVIEW would silently turn a review-only rule into a fix-level one.
        self.assertLessEqual(cp.ES_REVIEW, set(cp.ES_PHRASES))

    def test_every_phrase_is_reachable(self):
        for tag, p in entries(cp.ES_PHRASES):
            with self.subTest(phrase=p):
                text = ES_FRAME.format(p)
                self.assertTrue(cp.is_spanish(text), 'frame is not detected as Spanish')
                self.assertIn(tag, tags_of(text))

    def test_accented_and_unaccented_forms_match_alike(self):
        self.assertEqual(tags_of('Cabe señalar que el barrio de mis abuelos cambió mucho, y la casa es más pequeña.'),
                         tags_of('Cabe senalar que el barrio de mis abuelos cambio mucho, y la casa es mas pequena.'))


class ChineseTable(unittest.TestCase):
    def test_no_phrase_is_listed_twice(self):
        seen = {}
        for tag, p in entries(cp.ZH_PHRASES, cp.zh_norm):
            self.assertNotIn(p, seen, f'{p!r} is in {tag} and {seen.get(p)}')
            seen[p] = tag

    def test_phrases_survive_normalization(self):
        for tag, p in entries(cp.ZH_PHRASES, cp.zh_norm):
            self.assertTrue(p, f'{tag}: empty phrase')
            self.assertNotIn(' ', p, f'{tag}: {p!r} contains a space that normalization removes from the text')

    def test_review_tags_exist(self):
        self.assertLessEqual(cp.ZH_REVIEW, set(cp.ZH_PHRASES))

    def test_every_phrase_is_reachable(self):
        for tag, p in entries(cp.ZH_PHRASES):
            with self.subTest(phrase=p):
                self.assertIn(tag, tags_of(ZH_FRAME.format(p)))

    def test_regex_rules_use_known_tag_names(self):
        known = set(cp.ZH_PHRASES) | {'zh-contrast', 'zh-parallelism'}
        for _, tag in cp.ZH_PATTERNS:
            self.assertTrue(any(tag.startswith(k) for k in known), tag)


if __name__ == '__main__':
    unittest.main()
