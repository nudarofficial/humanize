"""Offline checks for the claim and tone regressions: the grader and the checker on replies the model really gave."""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests' / 'behaviour'))
sys.path.insert(0, str(ROOT / 'skills' / 'humanize' / 'scripts'))
import check_patterns as cp
import run

CASES = json.loads((ROOT / 'tests' / 'behaviour' / 'cases.json').read_text(encoding='utf-8'))
RECORDED = json.loads((ROOT / 'tests' / 'behaviour' / 'recorded.json').read_text(encoding='utf-8'))


class Grader(unittest.TestCase):
    def test_recorded_failures_still_fail(self):
        for item in RECORDED['bad']:
            with self.subTest(item['case']):
                self.assertTrue(run.grade(CASES[item['case']], item['reply']), item['reply'])

    def test_recorded_good_replies_pass(self):
        for item in RECORDED['good']:
            with self.subTest(item['case']):
                self.assertEqual(run.grade(CASES[item['case']], item['reply']), [], item['reply'])

    def test_note_after_the_text_is_not_graded(self):
        reply = 'Our new library is a testament to the town.\n\n"Says a lot about" is weaker.'
        self.assertEqual(run.grade(CASES['c_lib'], reply), [])


class CheckerComparison(unittest.TestCase):
    def found(self, original, draft):
        return {(tag.split(' (')[0], word) for _, tag, word in cp.compare([], draft, original)}

    def test_dropped_claim_words(self):
        for original, draft, word in (
                ('It stands as a testament to the town.', 'It shows the town.', 'testament'),
                ('It is a reminder of the past.', 'It recalls the past.', 'reminder'),
                ('It is an enduring symbol.', 'It is a sign.', 'symbol'),
                ('Es un testimonio del compromiso.', 'Demuestra el compromiso.', 'testimonio'),
                ('这充分彰显了承诺。', '这看得出承诺。', '彰显')):
            with self.subTest(word):
                self.assertIn(('strength word used less than in the original', word), self.found(original, draft))

    def test_added_words(self):
        for original, draft, word in (
                ('The office is closed.', 'Our office is closed.', 'our'),
                ('Requests will be answered.', "We'll answer requests.", 'we'),
                ('Parking is free.', "Parking won't cost you a thing.", 'you'),
                ('The garden grew 200 kilos.', 'The garden grew a whole 200 kilos.', 'a whole'),
                ('The market opens at 8.', 'The market opens at 8!', '!'),
                ('Parking is free.', 'And parking? It is free.', '?'),
                ('请勿停放。', '请您不要停放。', '您')):
            with self.subTest(word):
                self.assertIn(('added wording', word), self.found(original, draft))

    def test_recorded_good_replies_get_no_added_wording_hit(self):
        for item in RECORDED['good']:
            with self.subTest(item['case']):
                found = self.found(CASES[item['case']]['source'], item['reply'])
                self.assertEqual([word for tag, word in found if tag == 'added wording'], [], item['reply'])

    def test_thank_you_and_a_repeated_we_are_not_additions(self):
        for original, draft in (('Thanks for coming.', 'Thank you for coming.'),
                                ("We can't refund it, but we can swap it.", 'We regret that we cannot refund it; however, we can swap it.')):
            with self.subTest(draft):
                self.assertEqual(self.found(original, draft), set())

    def test_added_wording_is_not_a_language_neutral_hit(self):
        hits = cp.compare([], 'Our office is closed.', 'The office is closed.')
        self.assertEqual(cp.neutral(hits), [])

    def test_same_words_are_not_reported(self):
        for text in ('Our team is truly pivotal!', 'It is a testament to the town. Can you help?', '这充分彰显了我们的承诺。'):
            with self.subTest(text):
                self.assertEqual(self.found(text, text), set())


if __name__ == '__main__':
    unittest.main()
