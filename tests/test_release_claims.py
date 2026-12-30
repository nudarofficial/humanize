# Release-accuracy tests (1.7.0 remediation of the EGM findings). Copyright (c) 2026 nudarofficial. MIT License.
# They read text only. They keep the public pages, READMEs, changelog and SKILL.md from claiming more than the evidence shows
# (only Claude Code was ever run with a live model; the test suite checks facts and numbers on every rewrite example, claims where listed),
# and guard the SKILL.md rules added for the remaining EGM findings. They cannot show that an agent follows the rules.
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills' / 'humanize'


def read(p):
    return (ROOT / p).read_text(encoding='utf-8').replace('\r\n', '\n')


PUBLIC = ['README.md', 'README.es.md', 'README.zh-CN.md', 'skills/humanize/README.md', 'docs/index.html', 'docs/es/index.html',
          'docs/zh/index.html', 'docs/llms.txt',
          'docs/add-humanizer-skill-to-claude/index.html', 'docs/signs-of-ai-writing/index.html']


def section(text, start, stop):
    # The lines from the one starting with `start` up to the one starting with `stop`, joined into one string.
    lines = text.split('\n')
    i = next(n for n, l in enumerate(lines) if l.startswith(start))
    j = next((n for n in range(i + 1, len(lines)) if lines[n].startswith(stop)), len(lines))
    return ' '.join(l.strip() for l in lines[i:j])


class PublicClaimsMatchEvidence(unittest.TestCase):
    BANNED = [  # phrases that said the skill works in agents that were never run, or that the tests check more than they do
        'It works in Claude Code', 'Works in Claude Code', 'for Claude, Codex, GitHub Copilot and Gemini CLI',
        'para Claude, Codex, Copilot y Gemini', 'para Claude, Codex, GitHub Copilot y Gemini CLI', '可用于 Claude、Codex',
        'The test suite checks this on every example', 'Not signs at all', 'No son señales:', '根本不算信号',
    ]

    def test_no_banned_overclaim_survives_anywhere_public(self):
        for p in PUBLIC:
            t = read(p)
            for b in self.BANNED:
                self.assertNotIn(b, t, f'{p}: {b!r}')

    def test_every_page_that_lists_agents_says_only_claude_code_was_run(self):
        need = {'docs/index.html': 'Only Claude Code has been run with a live model', 'docs/llms.txt': 'Only Claude Code has been run with a live model',
                'docs/es/index.html': 'Solo Claude Code se ha probado con un modelo real', 'docs/zh/index.html': '只有 Claude Code 用真实模型运行过'}
        for p, s in need.items():
            self.assertIn(s, read(p), p)

    def test_english_faq_names_what_the_tests_check(self):
        t = read('docs/index.html')
        self.assertIn('The test suite checks that every fact and number survives each example rewrite, that no number is invented, and that the claims listed for each example are still there', t)

    def test_structured_data_and_meta_descriptions_do_not_say_it_runs_in_untested_agents(self):
        for p in ('docs/index.html', 'docs/es/index.html', 'docs/zh/index.html'):
            t = read(p)
            for m in re.findall(r'(?:"description": "|name="description" content=")([^"]*)"', t) + re.findall(r'og:description" content="([^"]*)"', t):
                self.assertNotRegex(m, r'(?i)(para|for|可用于)\s+Claude,? (Codex|、Codex)', f'{p}: {m}')

    def test_weak_signs_wording_matches_skill_md(self):
        for p, s in (('README.md', 'Unreliable signs, not reported'), ('README.es.md', 'Señales poco fiables, que no se reportan'), ('README.zh-CN.md', '不可靠、不会报告的信号')):
            self.assertIn(s, read(p), p)


class ChangelogMatchesEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t = read('CHANGELOG.md')
        cls.entry = t.split('## 1.7.0')[1].split('\n## ')[0]

    def test_notes_no_longer_make_the_four_audited_overclaims(self):
        for s in ('New examples cover the informal registers', 'Write mode invents nothing', 'sends some correct rewrites to human review',
                  'with the skill loaded in every run'):
            self.assertNotIn(s, self.entry)

    def test_notes_state_how_the_skill_was_loaded_and_what_was_rerun(self):
        for s in ('explicit Skill tool call', 'docs/validation-1.7.0.md', 'only the Chinese formal case', 'Codex, Copilot CLI, Gemini CLI and OpenCode were not run'):
            self.assertIn(s, self.entry)

    def test_validation_record_has_the_graders_own_counts(self):
        v = read('docs/validation-1.7.0.md')
        for s in ('14 FAIL', '30 PASS', 'grader', 'manual', 'explicit', 'Automated tests', 'not run on Linux'):
            self.assertIn(s, v)


class RemainingFindingsRules(unittest.TestCase):
    def test_mixed_request_order_is_stated(self):
        self.assertIn('a review and a rewrite gets the review first, then the rewrite', read('skills/humanize/SKILL.md'))

    @classmethod
    def setUpClass(cls):
        cls.skill = read('skills/humanize/SKILL.md')
        lines = cls.skill.split('\n')
        cls.write = section(cls.skill, '### Write', '### ')
        cls.files = next(l for l in lines if l.startswith('- `references/patterns.md` is the full pattern catalog'))
        cls.guard = '\n'.join(l for l in lines if l.startswith('- ') and 'Wikipedia' in l)

    def test_wikipedia_disclosure_says_what_to_do(self):
        self.assertIn("don't draft the article prose", self.guard)
        self.assertIn('finding sources', self.guard)
        pm = read('skills/humanize/references/patterns.md')
        self.assertIn("SKILL.md's Guardrails say what to do about article text", pm)

    def test_write_mode_checker_has_the_same_condition_as_rewrite(self):
        self.assertIn('Run the checker on the draft (Running the checker)', self.write)
        running = section(self.skill, '## Running the checker', '## ')
        self.assertIn('If you can run code and `scripts/check_patterns.py` is present', running)
        self.assertIn('or `--brief "<brief>"` for new text', running)

    def test_catalog_and_checker_have_no_length_threshold(self):
        self.assertIn('Read it for every rewrite, review and new text', self.files)
        self.assertNotIn('150 words', self.skill)
        self.assertNotIn('longer than a short paragraph', self.skill)

    def test_odd_inputs_are_handled(self):
        for s in ('no text to work on', 'ask for the text in one line and write nothing', 'very long', "don't summarize", 'file path',
                  'Save the result only if asked'):
            self.assertIn(s, self.skill)

    def test_traditional_chinese_limit_is_stated_and_matches_the_readme(self):
        self.assertIn('Traditional Chinese', self.skill)
        self.assertIn('for Simplified Chinese', self.skill)
        self.assertIn('繁体中文只适用通用规则', read('README.zh-CN.md'))

    def test_compatibility_page_records_the_format_deviation_in_the_claude_code_row(self):
        c = read('docs/COMPATIBILITY.md')
        row = next(l for l in c.split('\n') if l.startswith('| Claude Code |') and 'Run 2' in l)
        self.assertIn('review format', row)
        self.assertIn('1.7.0', c)


if __name__ == '__main__':
    unittest.main()
