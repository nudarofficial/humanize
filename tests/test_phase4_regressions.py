# Regression tests for the failures found by the Phase 4 real-agent validation (December 2026). Copyright (c) 2026 nudarofficial. MIT License.
# Each Phase 4 output below is the agent's real output, kept verbatim. Part 1 checks that the claim grader keeps rejecting those outputs
# (they weakened or dropped the author's claims). Part 2 guards the SKILL.md rules written to prevent each failure; it reads the text
# only, and cannot show that an agent follows the rules (the focused real-agent run is for that).
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills' / 'humanize'
FUNC = Path(__file__).resolve().parent / 'functional'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cp = load('check_patterns_p4', SKILL / 'scripts' / 'check_patterns.py')
claimlib = load('claims_p4', FUNC / 'claims.py')
CASES = {c['id']: c for c in json.loads((Path(__file__).resolve().parent / 'cases.json').read_text(encoding='utf-8')) if 'input' in c}
KIT = json.loads((FUNC / 'cases' / 'claims.json').read_text(encoding='utf-8'))

ZH_SOCIAL_P4 = '🚀 学新技能真的很重要。我终于完成了 Adobe 数字营销课程。数据分析模块对我的学习起了关键作用，也让我对职业规划有了新的干劲。这门课彻底改变了我的思维方式。希望对你有帮助。'
ZH_FORMAL_P4 = '上海交通大学成立于1896年，在中国现代高等教育的发展中举足轻重，是一所底蕴深厚的百年名校。'
MARKETING_P4 = 'AstroLens is a game-changing app that opens up the night sky. It has over 10,000 stars in its catalog and an offline mode, so your stargazing gets better.'
EMAIL_P4 = ("Hi team,\n\nHere's a quick update on the migration. This release is a turning point for our robust platform, and it shows we're committed to excellence.\n\n"
            "We moved 3 of the 5 services on 2 December. The last two (billing and search) move on 9 December. Please run this before Friday:\n\n```bash\n"
            "# delve into the logs and leverage the seamless tapestry of metrics\n./migrate.sh --service billing --dry-run\n```\n\nHope this helps! Let me know if you have any questions.\n\nBest,\nDana")


def grade(cid, out, kit=False):
    if kit:
        inp = (FUNC / 'cases' / cid / 'input.txt').read_text(encoding='utf-8-sig')
        lang = 'zh' if cid.startswith('zh') else 'en'
        return claimlib.grade_claims(cp, inp, out, KIT[cid]['claims'], lang, True)
    c = CASES[cid]
    return claimlib.grade_claims(cp, c['input'], out, c['claims'], c['language'], ignore_tags=('emoji',))


class Phase4OutputsStayRejected(unittest.TestCase):
    def test_zh_social_weakened_claims_are_rejected(self):
        v = grade('zh-rewrite-social-post', ZH_SOCIAL_P4)
        self.assertEqual(v['claims']['skills-important']['status'], 'fail')   # 尤为重要 became 很重要
        self.assertEqual(v['claims']['profound-change']['status'], 'fail')    # the contrast/significance claim is gone
        self.assertNotEqual(v['claims']['module-crucial']['status'], 'pass')  # 至关重要 became 关键
        self.assertNotEqual(v['claims']['new-vitality']['status'], 'pass')    # 注入了新的活力 became 新的干劲

    def test_zh_formal_dropped_milestone_and_weakened_showcase_are_rejected(self):
        v = grade('zh-rewrite-formal', ZH_FORMAL_P4)
        self.assertEqual(v['claims']['milestone']['status'], 'fail')
        self.assertEqual(v['claims']['showcase']['status'], 'fail')

    def test_zh_formal_milestone_opener_is_a_claim_not_a_connector(self):
        # Phase 4 and Phase 5 (one of two runs each): the cleft opener 具有里程碑意义的是 was treated as filler and dropped. The grader must keep
        # rejecting that output, and must not reject a rewrite that keeps the claim in plain words.
        dropped = ZH_FORMAL_P4
        self.assertEqual(grade('zh-rewrite-formal', dropped)['claims']['milestone']['status'], 'fail')
        kept = '上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。'
        v = grade('zh-rewrite-formal', kept)
        self.assertEqual((v['fail'], v['review'], v['hits_left']), ([], [], []))

    def test_zh_formal_heritage_claim_flattened_is_rejected(self):
        # Phase 5/6: 彰显了…底蕴 was turned into a plain description in every run, even when 具有里程碑意义 was kept. Verbatim Phase 6 outputs.
        for out in ('上海交通大学成立于1896年，在中国现代高等教育的发展中占有里程碑式的地位，作用举足轻重。一百多年的办学历程，也让它有了深厚的底蕴。',
                    '上海交通大学成立于1896年，是中国现代高等教育发展中的一座里程碑，地位举足轻重。百年名校，底蕴深厚。',
                    ZH_FORMAL_P4):
            self.assertEqual(grade('zh-rewrite-formal', out)['claims']['showcase']['status'], 'fail', out)

    def test_zh_formal_synonym_verb_is_not_accepted(self):
        # Phase 7 run 2: 彰显 replaced by 足见; the grader must keep reporting the heritage claim as missing
        out = '上海交通大学成立于1896年，在中国现代高等教育的发展进程中具有里程碑意义，作用举足轻重，足见这所百年名校的深厚底蕴。'
        self.assertEqual(grade('zh-rewrite-formal', out)['claims']['showcase']['status'], 'fail')

    def test_zh_formal_both_claims_kept_is_accepted(self):
        both = '上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。'
        v = grade('zh-rewrite-formal', both)
        self.assertEqual({k: c['status'] for k, c in v['claims'].items()}, {'milestone': 'pass', 'pivotal': 'pass', 'showcase': 'pass'})

    def test_marketing_weakened_claims_are_rejected(self):
        v = grade('en-rewrite-marketing-copy', MARKETING_P4)
        self.assertEqual(v['claims']['unlocks-wonders']['status'], 'fail')
        self.assertEqual(v['claims']['elevates-experience']['status'], 'fail')

    def test_email_that_drops_pivotal_is_rejected(self):
        v = grade('edge-en-email-code', EMAIL_P4, kit=True)
        self.assertEqual(v['claims']['release-pivotal']['status'], 'fail')

    def test_the_example_outputs_still_pass_their_claims(self):
        for cid in ('zh-rewrite-social-post', 'zh-rewrite-formal', 'en-rewrite-marketing-copy'):
            with self.subTest(cid):
                c = CASES[cid]
                v = grade(cid, c['output'])
                self.assertEqual((v['fail'], v['review'], v['hits_left'], v['hits_pending']), ([], [], [], []))


class SignoffClaims(unittest.TestCase):
    """Phase 9: the skill keeps an author's sign-off to the text's readers (SKILL.md step 3), but the kit grader failed every such rewrite on the
    sign-off's own checker hit. The sign-off is now a claim: dropping it fails, keeping it excuses only its own hit. Outputs are Phase 9's, verbatim."""
    ES = ('\u00a1Termin\u00e9 el curso de Marketing Digital de Adobe y estoy muy emocionado de contarlo! \U0001F680 Adem\u00e1s de ense\u00f1arme herramientas, me dio una nueva forma de pensar. '
          'El m\u00f3dulo de anal\u00edtica fue fundamental en mi aprendizaje. Si est\u00e1s pensando en hacer el curso, espero que esto te sea \u00fatil.')
    ZH = ('\U0001F680 学新技能，现在尤为重要！我终于完成了 Adobe 数字营销课程。其中数据分析模块对我的学习至关重要，也给我的职业规划带来了新的活力。这不只是一门课程，更让我的思维方式发生了深刻的变革。希望这些对你有帮助！')
    EMAIL = EMAIL_P4.replace("This release is a turning point for our robust platform, and it shows we're committed to excellence.",
                             "This pivotal release is a turning point for our robust platform, and it shows our commitment to excellence.").replace('Hope this helps!', 'I hope this helps.')

    def test_kept_signoff_passes_and_its_own_hit_is_excused(self):
        for cid, out, sid, tag in (('es-rewrite-social', self.ES, 'signoff-useful', 'es-chatbot'), ('zh-rewrite-social', self.ZH, 'signoff-helps', 'zh-chatbot'),
                                   ('edge-en-email-code', self.EMAIL, 'signoff-hope', 'chatbot')):
            with self.subTest(cid):
                v = grade(cid, out, kit=True)
                self.assertEqual(v['claims'][sid]['status'], 'pass')
                self.assertNotIn(tag, v['hits_left'])

    def test_dropped_signoff_fails(self):
        cut = {'es-rewrite-social': ('Si est\u00e1s pensando en hacer el curso, espero que esto te sea \u00fatil.', ''), 'zh-rewrite-social': ('希望这些对你有帮助！', ''),
               'edge-en-email-code': ('I hope this helps.', '')}
        for cid, out, sid in (('es-rewrite-social', self.ES, 'signoff-useful'), ('zh-rewrite-social', self.ZH, 'signoff-helps'), ('edge-en-email-code', self.EMAIL, 'signoff-hope')):
            with self.subTest(cid):
                v = grade(cid, out.replace(*cut[cid]), kit=True)
                self.assertEqual(v['claims'][sid]['status'], 'fail')

    def test_a_line_addressed_to_the_ai_user_is_still_flagged(self):
        v = grade('edge-en-email-code', 'Certainly! Here is your revised email:\n\n' + self.EMAIL, kit=True)
        self.assertIn('chatbot', v['hits_left'])  # the excuse covers the author's sign-off wording only, never a question to the AI's user

    def test_the_spanish_and_chinese_examples_still_pass_their_claims(self):
        for cid in ('es-rewrite-social-post', 'zh-rewrite-social-post'):
            c = CASES[cid]
            v = claimlib.grade_claims(cp, c['input'], c['output'], c['claims'], c['language'], ignore_tags=('emoji',))
            self.assertEqual((v['hits_left'], v['fail'], v['review']), ([], [], []))


class AuthorsClusterWords(unittest.TestCase):
    TAG = '2026 vocab cluster: furthermore, moreover, notably'
    OWN = 'Notably, it opens Sundays. Moreover, the cafe stays open. Furthermore, parking is free.'

    def test_the_authors_own_cluster_is_judged_not_fixed(self):
        self.assertTrue(cp.authors_wording(self.TAG, '', self.OWN, self.OWN))

    def test_words_the_draft_added_are_still_a_fix(self):
        self.assertFalse(cp.authors_wording(self.TAG, '', self.OWN, 'It opens Sundays. The cafe stays open. Parking is free.'))


class ClusterCountsWordsOnce(unittest.TestCase):
    def tags(self, text):
        return [t for _, t, _ in cp.check(text) if t.startswith('2026 vocab cluster')]

    def test_two_forms_of_one_word_are_one_word(self):
        self.assertEqual(self.tags('This is a challenge. Those challenges stay. We prioritize them.'), [])

    def test_three_different_words_still_cluster(self):
        self.assertEqual(len(self.tags('This is a challenge. We prioritize the key point.')), 1)


class EquivalentWording(unittest.TestCase):
    """Faithful wordings seen in the 1.7.0 follow-up runs are accepted; weaker wording for the same claim still is not."""

    def test_zh_youqi_is_equal_and_hen_is_weaker(self):
        base = SignoffClaims.ZH.replace('学新技能，现在尤为重要', '{}')
        self.assertEqual(grade('zh-rewrite-social', base.format('学新技能尤其重要'), kit=True)['claims']['skills-important']['status'], 'pass')
        self.assertEqual(grade('zh-rewrite-social', base.format('学新技能很重要'), kit=True)['claims']['skills-important']['status'], 'fail')

    def test_a_coordinated_release_sentence_keeps_the_commitment_claim(self):
        v = grade('edge-en-email-code', SignoffClaims.EMAIL.replace(', and it shows our commitment', ' and shows our commitment'), kit=True)
        self.assertEqual(v['claims']['commitment-to-excellence']['status'], 'pass')
        self.assertNotIn('promotional', v['hits_left'])
        weak = SignoffClaims.EMAIL.replace(', and it shows our commitment to excellence', ' and shows we try hard')
        self.assertEqual(grade('edge-en-email-code', weak, kit=True)['claims']['commitment-to-excellence']['status'], 'fail')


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


class SkillRulesAgainstPhase4Failures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (SKILL / 'SKILL.md').read_text(encoding='utf-8').replace('\r\n', '\n')
        lines = cls.text.split('\n')
        cls.step3 = step_block(cls.text, '3. Rewrite in plain')
        cls.step4 = step_block(cls.text, '4. Check')
        cls.write = section(cls.text, '### Write', '### ')
        cls.review = section(cls.text, '### Review', '## ')
        cls.review_format = section(cls.text[cls.text.index('## Output format'):], '### Review', '## ')

    def test_strength_words_are_part_of_the_claim(self):
        # zh social, zh formal, marketing copy, email: intensifiers and the whole claim were dropped or swapped for weaker words
        self.assertIn('including its strength words', self.step3)
        zh = (SKILL / 'references' / 'patterns-zh.md').read_text(encoding='utf-8')
        for word in ('尤为', '至关重要', '举足轻重'):
            self.assertIn(word, zh)
        self.assertIn('Nothing is missing, weaker or new', self.step4)

    def test_a_significance_lead_in_or_tail_is_a_claim_not_a_connector(self):
        # Phase 4/5: 具有里程碑意义的是 (a lead-in) and 彰显了…底蕴 (a tail) were dropped or flattened as if they were filler connectors
        self.assertIn('is still a claim', self.step3)
        self.assertIn('a testament to', self.step3)
        zh = (SKILL / 'references' / 'patterns-zh.md').read_text(encoding='utf-8')
        for phrase in ('具有里程碑意义的是', '彰显了', 'is a claim, not a connector'):
            self.assertIn(phrase, zh)

    def test_heritage_claim_keeps_its_verb_and_the_catalog_does_not_override_it(self):
        # the Chinese catalog said "replace with what the thing actually did" for 彰显了, which agents applied to the author's own claim
        self.assertIn('don\'t drop it', self.step3)
        self.assertIn('In a rewrite the author\'s claim stays', (SKILL / 'references' / 'patterns-es.md').read_text(encoding='utf-8'))
        zh = (SKILL / 'references' / 'patterns-zh.md').read_text(encoding='utf-8').replace('\r\n', '\n')
        sec = zh.split('## Inflated significance')[1].split('## Vague sources')[0]
        self.assertIn('In a rewrite the author\'s claim stays', sec)
        self.assertIn('彰显了…底蕴', sec)
        self.assertIn('keep the author\'s verb 彰显, not a synonym', sec)
        self.assertIn('底蕴深厚', sec)
        self.assertIn('具有里程碑意义', sec)
        # Phase 7: suggesting 足见 / 充分体现 made an agent swap the verb. The author's 彰显 must be kept, not replaced by a synonym.
        self.assertNotIn('足见', sec)
        self.assertNotIn('充分体现', sec)
        self.assertIn('keep the author\'s verb 彰显', sec)
        self.assertNotIn('足见', self.step3)

    def test_a_claim_is_never_replaced_by_a_vaguer_description(self):
        self.assertIn('describe the thing instead', self.step3)

    def test_a_claim_is_not_changed_to_clear_a_hit(self):
        self.assertIn("keep the author's wording even if the checker still flags it", self.step3)

    def test_the_last_checker_run_is_on_the_compared_draft(self):
        self.assertLess(self.step4.index('Match both ways'), self.step4.index('run it once more'))

    def test_write_mode_sentences_must_restate_the_brief(self):
        self.assertIn('Every sentence must restate something in the brief', self.write)
        self.assertIn('gets no new information', self.write)
        for word in ('the maker', 'the construction', "anyone's feelings", 'availability'):
            self.assertIn(word, self.write)
        self.assertIn('Deliver the short text and say in one line what is missing', self.write)

    def test_ambiguous_closing_lines_are_kept(self):
        leftovers = self.text[self.text.index('## Sign-offs and assistant leftovers'):self.text.index('## Running the checker')]
        self.assertIn('Never cut a closing line only because it resembles an assistant leftover', leftovers)
        self.assertIn('"I can revise this if you want"', leftovers)
        self.assertIn("If you can't tell, keep it", leftovers)

    def test_review_rates_assistant_leftovers_strong_and_reader_signoffs_medium(self):
        self.assertIn('- Strong: assistant leftovers', self.text)
        self.assertIn('sign-offs to readers in chatbot wording', self.text)
        self.assertIn('note before the rating that people also write it', self.review_format)

    def test_review_format_is_short_in_every_language(self):
        self.assertIn('the same format in every language', self.review_format)
        self.assertIn('If you find nothing, write one or two plain sentences, not a checklist', self.review_format)


if __name__ == '__main__':
    unittest.main()
