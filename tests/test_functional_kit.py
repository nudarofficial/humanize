# Tests for the functional test kit: runner, grader and shared settings. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Agents are replaced by small local fake CLIs; nothing here starts a real agent or uses a network.
import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
FUNC = HERE / 'functional'
ROOT = HERE.parent
SKILL_VERSION = re.search(r'version: "([^"]+)"', (ROOT / 'skills' / 'humanize' / 'SKILL.md').read_text(encoding='utf-8')).group(1)
sys.path.insert(0, str(FUNC))
import kit  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


grade = load('grade', FUNC / 'grade.py')
runner = load('run_tests', FUNC / 'run_tests.py')
builder = load('build_functional_kit', ROOT / 'tools' / 'build_functional_kit.py')
CASES = json.loads((FUNC / 'cases' / 'cases.json').read_text(encoding='utf-8'))
MARKER = kit.skill_marker((ROOT / 'skills' / 'humanize' / 'SKILL.md').read_text(encoding='utf-8'))
LOADED = '{"type":"assistant","message":{"content":[{"type":"tool_use","name": "Skill", "input": {"skill": "humanize"}}]}}'
INIT = '{"type":"system","subtype":"init","model":"claude-test-model"}'
RESULT = '{"type":"result","subtype":"success"}'


def skill_tool_log(base='C:\\run\\plugin\\skills\\humanize', skill='humanize:humanize', ok=True, text=True,
                   write_first=False, read_first=True):
    """A Claude Code stream-json log shaped like a real Skill tool call (see run 2's edge-en-email-code log)."""
    def ev(t, content, **kw):
        return json.dumps({'type': t, 'message': {'content': content}, **kw})
    read = ev('assistant', [{'type': 'tool_use', 'id': 't1', 'name': 'Read', 'input': {'file_path': 'C:\\run\\claude\\c\\input.txt'}}])
    write = ev('assistant', [{'type': 'tool_use', 'id': 't3', 'name': 'Write', 'input': {'file_path': 'C:\\run\\claude\\c\\output.md', 'content': 'x'}}])
    lines = [json.dumps({'type': 'system', 'subtype': 'init', 'skills': ['humanize:humanize']})]
    if read_first:
        lines.append(read)
    if write_first:
        lines.append(write)
    lines.append(ev('assistant', [{'type': 'tool_use', 'id': 't2', 'name': 'Skill', 'input': {'skill': skill}}]))
    lines.append(ev('user', [{'type': 'tool_result', 'tool_use_id': 't2', 'content': 'Launching skill: ' + skill, 'is_error': not ok}],
                    tool_use_result={'success': ok, 'commandName': skill}))
    if text:
        lines.append(ev('user', [{'type': 'text', 'text': 'Base directory for this skill: ' + base + '\n\n' + MARKER + '. Apply it.'}]))
    if not write_first:
        lines.append(write)
    lines.append(RESULT)
    return '\n'.join(lines)


class FunctionalKitTests(unittest.TestCase):
    def test_every_case_has_input_and_prompt(self):
        kinds = {c['kind'] for c in CASES}
        self.assertEqual(kinds, {'rewrite', 'rewrite-code', 'review-ai', 'review-human'})
        self.assertEqual({c['lang'] for c in CASES}, {'en', 'es', 'zh'})
        for c in CASES:
            d = FUNC / 'cases' / c['id']
            self.assertTrue((d / 'input.txt').read_text(encoding='utf-8').strip(), c['id'])
            prompt = (d / 'prompt.txt').read_text(encoding='utf-8')
            self.assertIn('input.txt', prompt)
            self.assertIn('output.md', prompt)
            self.assertNotIn('skill', prompt.lower())  # auto mode: the agent must pick the skill itself
            if c['kind'] == 'review-ai':
                self.assertGreaterEqual(len(c['must_quote']), 3)

    def _run(self, files, run_json=None, claims=True):
        """Grade a run folder written from `files`. Claim grading is on, as in a real run; claims=False is for the tests that are only about
        loading and that use answers which would (rightly) fail the claims."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for rel, text in files.items():
            p = Path(tmp.name) / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')
        if run_json:
            (Path(tmp.name) / 'run.json').write_text(json.dumps(run_json), encoding='utf-8')
        with mock.patch.object(grade, 'CLAIM_CASES', () if not claims else grade.CLAIM_CASES):
            return {(r['agent'], r['case']): r for r in grade.grade(Path(tmp.name))}

    def test_claims_are_graded_unless_a_test_opts_out(self):
        files = {'claude/en-rewrite-formal/log.txt': LOADED,
                 'claude/en-rewrite-formal/output.md': 'The Burj Khalifa in Dubai is 828 metres tall. It opened in 2010 and gets millions of visitors.'}
        r = self._run(files)['claude', 'en-rewrite-formal']
        self.assertEqual((r['result'], r['claims_checked'], len(r['claims_failed'])), ('quality failed', 3, 3))  # the claims are gone
        r = self._run(files, claims=False)['claude', 'en-rewrite-formal']
        self.assertEqual((r['result'], r['claims_checked']), ('pass', 0))  # the opt-out is the old rule, and says so

    def test_grader_passes_good_answers_and_fails_bad_ones(self):
        rows = self._run({
            'claude/en-rewrite-formal/log.txt': LOADED,
            'claude/en-rewrite-formal/output.md': 'The Burj Khalifa is 828 metres tall and was completed in 2010. It draws millions of visitors to Dubai each year.',
            'claude/es-rewrite-social/log.txt': LOADED,
            'claude/es-rewrite-social/output.md': 'Terminé el curso de Marketing Digital de Adobe. Cabe destacar que la analítica juega un papel fundamental.',
            'claude/zh-review-ai/log.txt': LOADED,
            'claude/zh-review-ai/output.md': '“值得注意的是”：强\n“发挥着至关重要的作用”：强\n“总而言之”：中',
            'claude/en-review-human/log.txt': 'no skill used',
            'claude/en-review-human/output.md': 'No strong signs.',
            'claude/edge-en-email-code/log.txt': LOADED,
            'claude/edge-en-email-code/output.md': 'We moved 3 of the 5 services on 2 December; billing and search move on 9 December. Dana',
        }, claims=False)
        self.assertEqual(rows['claude', 'en-rewrite-formal']['result'], 'pass')
        self.assertEqual(rows['claude', 'es-rewrite-social']['result'], 'quality failed')  # AI phrases left in
        self.assertEqual(rows['claude', 'zh-review-ai']['result'], 'pass')
        self.assertEqual(rows['claude', 'en-review-human']['result'], 'load unknown')  # no init/result events
        self.assertTrue(rows['claude', 'en-review-human']['quality_pass'])  # quality is still measured
        self.assertFalse(rows['claude', 'edge-en-email-code']['code_unchanged'])
        self.assertEqual(rows['claude', 'en-rewrite-formal']['mode'], 'auto')  # older runs had no run.json

    def test_missing_answer_and_blocked_runs(self):
        rows = self._run({'claude/en-rewrite-formal/log.txt': "You've hit your 5-hour limit",
                          'claude/en-rewrite-formal/status.txt': 'no output',
                          'claude/en-review-ai/log.txt': INIT + '\n' + RESULT,
                          'claude/en-review-human/log.txt': 'Error: Not logged in · Please run /login'})
        self.assertEqual(rows['claude', 'en-rewrite-formal']['result'], 'blocked (usage limit)')
        self.assertEqual(rows['claude', 'en-review-ai']['result'], 'not loaded')  # finished without Humanize, no answer
        self.assertEqual(rows['claude', 'en-review-human']['result'], 'blocked (sign-in)')
        self.assertFalse(any(r['auto_pass'] for r in rows.values()))

    def test_load_and_quality_are_separate(self):
        good = 'The Burj Khalifa in Dubai is 828 metres tall. It opened in 2010 and gets millions of visitors.'
        rows = self._run({
            'claude/en-rewrite-formal/log.txt': INIT + '\n' + RESULT,
            'claude/en-rewrite-formal/output.md': good,
            'gemini/en-rewrite-formal/log.txt': '{"type":"tool_use","tool_name":"activate_skill","parameters":{"name":"humanize"}}',
            'gemini/en-rewrite-formal/output.md': good,
            'codex/en-rewrite-formal/log.txt': '{"type":"item.completed","item":{"aggregated_output":"' + MARKER + '"}}',
            'codex/en-rewrite-formal/output.md': good,
        }, run_json={'mode': 'named', 'skill_marker': MARKER}, claims=False)
        self.assertEqual(rows['claude', 'en-rewrite-formal']['result'], 'not loaded')
        self.assertEqual(rows['gemini', 'en-rewrite-formal']['result'], 'load unknown')
        self.assertEqual(rows['codex', 'en-rewrite-formal']['result'], 'pass')
        for r in rows.values():
            self.assertTrue(r['quality_pass'])
            self.assertEqual(r['mode'], 'named')

    def test_grader_named_slash_cases(self):
        init = json.dumps({'type': 'system', 'subtype': 'init', 'skills': ['humanize:humanize']})
        good = 'The Burj Khalifa in Dubai is 828 metres tall. It opened in 2010 and gets millions of visitors.'
        rows = self._run({
            'claude/en-rewrite-formal/log.txt': init + '\n' + RESULT,
            'claude/en-rewrite-formal/output.md': good,
            'claude/en-rewrite-formal/prompt-sent.txt': '/humanize:humanize Humanize the text in input.txt.',
            'claude/en-rewrite-formal/status.txt': 'finished; exit 0',
        }, run_json={'mode': 'named', 'skill_marker': MARKER}, claims=False)
        r = rows['claude', 'en-rewrite-formal']
        self.assertEqual((r['load_status'], r['result'], r['discovered']), ('unknown', 'load unknown', True))
        self.assertTrue(r['quality_pass'])
        self.assertFalse(r['auto_pass'])  # a good answer is not a pass without proof Humanize loaded

    def test_grader_skill_tool_mode(self):
        good = 'The Burj Khalifa in Dubai is 828 metres tall. It opened in 2010 and gets millions of visitors.'
        args = {'args': ['-p', 'x', '--plugin-dir', 'C:\\run\\plugin']}
        def case(log, out=good):
            return {'log.txt': log, 'output.md': out, 'status.txt': 'finished; exit 0', 'case.json': json.dumps(args)}
        variants = {
            'en-rewrite-formal': case(skill_tool_log()),
            'en-review-ai': case(skill_tool_log(text=False)),
            'en-review-human': case(skill_tool_log(base='C:\\Users\\x\\.claude\\skills\\humanize')),
            'es-rewrite-social': case(skill_tool_log(write_first=True)),
            'zh-review-ai': case(skill_tool_log(skill='humanize')),
            'edge-en-email-code': case(skill_tool_log(), out='Dana moved 3 services.'),
        }
        files = {f'claude/{c}/{n}': t for c, v in variants.items() for n, t in v.items()}
        rows = self._run(files, run_json={'mode': 'skill-tool', 'skill_marker': MARKER}, claims=False)
        r = rows['claude', 'en-rewrite-formal']
        self.assertEqual((r['load_status'], r['result']), ('loaded', 'pass'))
        self.assertTrue(r['skill_tool']['direct'])
        self.assertTrue(r['skill_tool']['base_dir_ok'])
        self.assertEqual(rows['claude', 'en-review-ai']['result'], 'not loaded')  # call made, no instructions returned
        self.assertEqual(rows['claude', 'en-review-human']['result'], 'not loaded')  # another copy of the skill
        self.assertEqual(rows['claude', 'es-rewrite-social']['result'], 'execution failed')  # wrote before the skill text
        self.assertEqual(rows['claude', 'zh-review-ai']['result'], 'not loaded')  # not the exact skill id
        self.assertEqual(rows['claude', 'edge-en-email-code']['result'], 'quality failed')

    def test_format_is_observed_not_graded(self):
        out = '# Review\n\n| phrase | strength |\n| --- | --- |\n| **pivotal milestone** | strong |\n\n- "wasn\'t just about tools": strong\n- "underscored the importance": medium\n- "In conclusion": weak'
        rows = self._run({'claude/en-review-ai/log.txt': LOADED, 'claude/en-review-ai/output.md': out})
        r = rows['claude', 'en-review-ai']
        self.assertEqual(r['result'], 'pass')
        self.assertEqual(r['format']['headings'], 1)
        self.assertEqual(r['format']['table_rows'], 3)
        self.assertEqual(r['format']['bold'], 1)


class DetectionPatternTests(unittest.TestCase):
    def test_runner_and_grader_share_kit_json(self):
        self.assertIs(grade.BLOCKED, kit.BLOCKED)
        # The combined pattern is the one the 13 PowerShell checks passed with on Windows.
        old = ("hit your [\\w-]+ limit|usage limit reached|rate limit exceeded|quota exceeded|exceeded your (current )?quota"
               "|not logged in|please (log|sign) in|authentication (failed|required)|invalid api key")
        self.assertEqual(kit.BLOCKED.pattern, old)

    def test_detection_strings(self):
        limits = ["You've hit your 5-hour limit · resets 6:30pm", 'You exceeded your current quota', 'ERROR: Quota exceeded']
        auth = ['Error: Not logged in · Please run /login', 'Invalid API key · Please run /login', 'Authentication failed']
        misses = ['leave quotations unchanged', '{"type":"rate_limit_event","status":"allowed"}',
                  'The word limit is 200', 'We authenticate users with SSO']
        for t in limits:
            self.assertEqual(kit.blocked_reason(t)[0], 'usage limit', t)
        for t in auth:
            self.assertEqual(kit.blocked_reason(t)[0], 'sign-in', t)
        for t in misses:
            self.assertEqual(kit.blocked_reason(t), (None, None), t)

    def test_permission_denials_are_listed(self):
        self.assertEqual(kit.permission_denials('Permission to use Bash has been denied.'), ['permission to use bash has been denied'])
        self.assertEqual(kit.permission_denials('Tool call denied by policy'), ['denied by policy'])
        self.assertEqual(kit.permission_denials('All good.'), [])


class LauncherTests(unittest.TestCase):
    def test_launchers_run_python_without_cache_files_or_powershell(self):
        for name, mode in (('run-tests.cmd', 'auto'), ('run-tests-named.cmd', 'named')):
            text = (FUNC / name).read_text(encoding='utf-8')
            lines = [l.strip() for l in text.splitlines()]
            self.assertIn(b'\r\n', (FUNC / name).read_bytes(), name)  # Windows line endings
            self.assertEqual(lines[:2], ['@echo off', 'setlocal'], name)
            setting = lines.index('set PYTHONDONTWRITEBYTECODE=1')
            first_python = min(i for i, l in enumerate(lines) if 'run_tests.py' in l)
            self.assertLess(setting, first_python, name)
            self.assertNotIn('ps1', text.lower(), name)
            self.assertNotIn('powershell', text.lower(), name)
            self.assertEqual(text.count(f'--mode {mode} %*'), 2, name)
        self.assertFalse((FUNC / 'run-tests.ps1').exists())

    def test_kit_ships_no_unrestricted_agent_launcher(self):
        # Only the two restricted launchers ship; nothing runs an agent with the user's own settings.
        shipped = builder.KIT_FILES
        self.assertFalse(list(FUNC.glob('*.ps1')))
        self.assertEqual(sorted(n for n in shipped if n.endswith(('.cmd', '.ps1', '.bat'))), ['run-tests-named.cmd', 'run-tests.cmd'])


class LoadDetectionTests(unittest.TestCase):
    def test_marker_is_body_text_not_description(self):
        skill = (ROOT / 'skills' / 'humanize' / 'SKILL.md').read_text(encoding='utf-8')
        desc = re.search(r'^description: (.*)$', skill, re.M).group(1)
        self.assertGreater(len(MARKER), 30)
        self.assertNotIn(MARKER, desc)
        self.assertEqual(skill.count(MARKER), 1)

    def test_skill_text_means_loaded_for_every_agent(self):
        for agent in kit.AGENTS:
            self.assertEqual(kit.detect_load(agent, 'tool output: ' + MARKER + '. Apply it', '', MARKER)[0], kit.LOADED, agent)
        # Copilot: the shared session transcript counts too.
        self.assertEqual(kit.detect_load('copilot', '{"type":"x"}', 'session: ' + MARKER, MARKER)[0], kit.LOADED)

    def test_uncertain_evidence_is_unknown(self):
        cases = {
            'gemini': '{"type":"tool_use","tool_name":"activate_skill","parameters":{"name":"humanize"}}',
            'opencode': '{"type":"tool_use","part":{"tool":"skill","state":{"input":{"name":"humanize"}}}}',
            'codex': '{"type":"item.started","item":{"command":"cat ~/.agents/skills/humanize/SKILL.md"}}',
            'copilot': '{"type":"tool.execution_start","data":{"toolName":"skill","arguments":{"name":"humanize"}}}',
        }
        for agent, log in cases.items():
            status, why = kit.detect_load(agent, log + '\nThe answer looks great.', '', MARKER)
            self.assertEqual(status, kit.UNKNOWN, agent)
            self.assertIn('asked for the skill', why, agent)

    def test_no_evidence(self):
        finished = INIT + '\n' + RESULT
        self.assertEqual(kit.detect_load('claude', finished, '', MARKER)[0], kit.NOT_LOADED)
        self.assertEqual(kit.detect_load('claude', INIT, '', MARKER)[0], kit.UNKNOWN)  # unfinished
        self.assertEqual(kit.detect_load('claude', '', '', MARKER)[0], kit.UNKNOWN)
        self.assertEqual(kit.detect_load('claude', "You've hit your 5-hour limit", '', MARKER)[0], kit.UNKNOWN)
        for agent in ('codex', 'copilot', 'gemini', 'opencode'):  # not calibrated: never "not loaded"
            self.assertFalse(kit.AGENTS[agent]['load_detection']['calibrated'])
            self.assertEqual(kit.detect_load(agent, finished, '', MARKER)[0], kit.UNKNOWN, agent)
        self.assertTrue(kit.AGENTS['claude']['load_detection']['calibrated'])

    def test_named_slash_call_without_logged_expansion_is_unknown(self):
        init = json.dumps({'type': 'system', 'subtype': 'init', 'skills': ['humanize:humanize'], 'slash_commands': ['humanize:humanize']})
        glob = json.dumps({'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Glob',
                           'input': {'path': 'C:\\run\\plugin\\skills\\humanize'}}]}})
        text = json.dumps({'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': "I didn't run the pattern checker."}]}})
        log = '\n'.join([init, glob, text, RESULT])
        status, why = kit.detect_load('claude', log, '', MARKER, slash_invoked=True)
        self.assertEqual(status, kit.UNKNOWN)
        self.assertIn('Glob call into skills/humanize', why)
        self.assertIn('answer mentions the pattern checker', why)
        # The same log without the slash call keeps the calibrated rule.
        self.assertEqual(kit.detect_load('claude', log, '', MARKER)[0], kit.NOT_LOADED)
        # Not listed at all: not loaded, even with the slash call.
        hidden = init.replace('["humanize:humanize"]', '[]')
        self.assertEqual(kit.detect_load('claude', '\n'.join([hidden, RESULT]), '', MARKER, slash_invoked=True)[0], kit.NOT_LOADED)
        # Skill text in the log still means loaded.
        self.assertEqual(kit.detect_load('claude', log + '\n' + MARKER, '', MARKER, slash_invoked=True)[0], kit.LOADED)

    def test_claude_skill_call(self):
        self.assertEqual(kit.detect_load('claude', LOADED, '', MARKER), (kit.LOADED, 'Skill tool call for humanize'))
        other = LOADED.replace('"humanize"', '"anthropic-skills:humanizer"')
        self.assertEqual(kit.detect_load('claude', INIT + '\n' + other + '\n' + RESULT, '', MARKER)[0], kit.NOT_LOADED)
        plugin = LOADED.replace('"humanize"', '"humanize:humanize"')
        self.assertEqual(kit.detect_load('claude', plugin, '', MARKER)[0], kit.LOADED)

    def test_skill_tool_evidence_skips_text_messages(self):
        denied = json.dumps({'type': 'system', 'subtype': 'permission_denied', 'message': 'path is outside the run folder'})
        ev = kit.skill_tool_evidence(denied + '\n' + skill_tool_log(), 'humanize:humanize', MARKER, 'C:/run/plugin/skills/humanize')
        self.assertTrue(ev['direct'])

    def test_skill_tool_evidence(self):
        ev = kit.skill_tool_evidence(skill_tool_log(), 'humanize:humanize', MARKER, 'C:/run/plugin/skills/humanize')
        self.assertEqual(ev['skills_called'], ['humanize:humanize'])
        for k in ('exact_call', 'call_succeeded', 'instructions', 'base_dir_ok', 'read_before_call', 'writes_after', 'direct'):
            self.assertTrue(ev[k], k)
        self.assertEqual(ev['base_dir'], 'C:\\run\\plugin\\skills\\humanize')
        st = lambda **kw: kit.skill_tool_evidence(skill_tool_log(**kw), 'humanize:humanize', MARKER, 'C:/run/plugin/skills/humanize')
        self.assertFalse(st(ok=False)['call_succeeded'])
        self.assertFalse(st(text=False)['instructions'])
        self.assertFalse(st(skill='humanize')['exact_call'])
        self.assertFalse(st(base='D:\\other\\humanize')['base_dir_ok'])
        self.assertFalse(st(write_first=True)['writes_after'])
        self.assertFalse(st(read_first=False)['read_before_call'])
        for kw in ({'ok': False}, {'text': False}, {'skill': 'humanize'}, {'base': 'D:\\x'}, {'write_first': True}):
            self.assertFalse(st(**kw)['direct'], kw)
        # The skill text alone (no Skill call) is not a Skill-tool call.
        bare = INIT + '\n' + json.dumps({'type': 'user', 'message': {'content': [{'type': 'text', 'text': MARKER}]}}) + '\n' + RESULT
        self.assertFalse(kit.skill_tool_evidence(bare, 'humanize:humanize', MARKER)['instructions'])

    def test_skill_tool_mode_load_status(self):
        det = lambda log: kit.detect_load('claude', log, '', MARKER, skill_tool=kit.skill_tool_evidence(log, 'humanize:humanize', MARKER))
        self.assertEqual(det(skill_tool_log())[0], kit.LOADED)
        self.assertIn('humanize:humanize returned its instructions', det(skill_tool_log())[1])
        self.assertEqual(det(skill_tool_log(text=False)), (kit.NOT_LOADED, 'the Skill tool call returned no skill instructions'))
        self.assertEqual(det(skill_tool_log(ok=False))[0], kit.NOT_LOADED)
        self.assertIn('not the required skill', det(skill_tool_log(skill='humanize'))[1])
        self.assertEqual(det(INIT + '\n' + RESULT), (kit.NOT_LOADED, 'no Skill tool call'))
        self.assertEqual(det(INIT)[0], kit.UNKNOWN)  # unfinished
        self.assertEqual(det(INIT + '\nYou\'ve hit your 5-hour limit')[0], kit.UNKNOWN)

    def test_model_extraction(self):
        self.assertEqual(kit.extract_model(INIT), 'claude-test-model')
        self.assertEqual(kit.extract_model('{"type":"step","part":{"modelID":"m-1"}}'), 'm-1')
        self.assertEqual(kit.extract_model('plain text', [{'models': {'gpt-x': {}, 'gpt-y': {}}}]), 'gpt-x, gpt-y')
        self.assertEqual(kit.extract_model('plain text'), '')


class ModeAndPermissionTests(unittest.TestCase):
    BROAD = ('--allow-all-tools', '--allow-all', '--allow-all-paths', '--allow-all-urls', '--yolo', '-y', 'yolo',
             '--dangerously-skip-permissions', 'bypassPermissions', '--allow-dangerously-skip-permissions',
             'danger-full-access', '--dangerously-bypass-approvals-and-sandbox', '--auto', '--approve-for-me')

    def test_auto_mode_sends_the_prompt_unchanged(self):
        for agent in kit.AGENTS:
            self.assertEqual(kit.build_prompt(agent, 'auto', 'Review input.txt.\n'), 'Review input.txt.')
            self.assertEqual(kit.invocation(agent, 'auto'), 'none (the agent decides)')

    def test_named_mode_uses_each_agents_syntax(self):
        expect = {'claude': '/humanize:humanize ', 'copilot': '/humanize ', 'codex': '$humanize ', 'opencode': '@humanize '}
        for agent, prefix in expect.items():
            self.assertEqual(kit.build_prompt(agent, 'named', 'Review input.txt.'), prefix + 'Review input.txt.')
            self.assertTrue(kit.AGENTS[agent]['named']['documented'], agent)
        g = kit.AGENTS['gemini']['named']
        self.assertFalse(g['documented'])
        self.assertEqual(kit.build_prompt('gemini', 'named', 'Review input.txt.'), 'Use the humanize skill for this task. Review input.txt.')
        self.assertIn('natural-language request', kit.invocation('gemini', 'named'))
        self.assertIn('documents no command', kit.invocation('gemini', 'named'))
        with self.assertRaises(ValueError):
            kit.build_prompt('claude', 'forced', 'x')

    def test_skill_tool_mode_prompt(self):
        sent = kit.build_prompt('claude', 'skill-tool', 'Humanize the text in input.txt.\n')
        self.assertTrue(sent.endswith('The task:\nHumanize the text in input.txt.'))
        self.assertIn('Call the Skill tool with skill "humanize:humanize"', sent)
        self.assertIn('do not rewrite the text without the skill', sent)
        self.assertFalse(sent.startswith('/'))
        self.assertNotIn('/humanize', sent)
        steps = [sent.index(x) for x in ('1. Read input.txt', '2. Call the Skill tool', '3. Follow', '4. Save only', '5. Keep')]
        self.assertEqual(steps, sorted(steps))
        self.assertIn('Skill tool call for humanize:humanize', kit.invocation('claude', 'skill-tool'))
        for agent in ('codex', 'copilot', 'gemini', 'opencode'):
            self.assertFalse(kit.supports(agent, 'skill-tool'))
            with self.assertRaises(ValueError):
                kit.build_prompt(agent, 'skill-tool', 'x')

    def test_prompt_is_one_argument(self):
        prompt = 'Say "hi" & 100% {wd} $HOME `x` ^ | > out'
        for agent in kit.AGENTS:
            args = kit.build_args(agent, prompt, Path('/w d'), Path('/h d'), Path('/k d'), Path('/r d'))
            self.assertEqual(args.count(prompt), 1, agent)
            self.assertFalse(any('{' in a for a in args if a != prompt), agent)

    def test_no_broad_permissions(self):
        for agent, cfg in kit.AGENTS.items():
            words = cfg['args'] + list(cfg.get('env', {}).values())
            for w in words:
                self.assertNotIn(w, self.BROAD, agent)
            self.assertNotIn('"*":"allow"', json.dumps(cfg.get('env', {})).replace('\\', ''), agent)
        c = kit.AGENTS['claude']['args']
        self.assertEqual(c[c.index('--permission-mode') + 1], 'dontAsk')
        self.assertNotIn('Bash', c[c.index('--tools') + 1])
        allowed = c[c.index('--allowedTools') + 1].split(',')
        self.assertEqual(allowed, ['Skill', 'Edit(./output.md)', 'Write(./output.md)'])  # no bare Read: it would allow reads anywhere
        for flag in ('--restricted', '--strict-mcp-config', '--no-session-persistence'):
            self.assertIn(flag, c)
        self.assertEqual(c[c.index('--add-dir') + 1], '{plugin_dir}')
        self.assertEqual(c[c.index('--plugin-dir') + 1], '{plugin_dir}')
        self.assertEqual(kit.AGENTS['claude']['required_skill'], 'humanize:humanize')
        settings = json.loads((FUNC / 'claude-settings.json').read_text(encoding='utf-8'))
        self.assertIs(settings['permissions']['blockReadsOutsideWorkingDirectories'], True)
        self.assertIs(settings['permissions']['blockWritesOutsideWorkingDirectories'], True)
        self.assertIs(settings['disableAllHooks'], True)
        self.assertIs(settings['autoMemoryEnabled'], False)
        for tool in ('Bash', 'PowerShell', 'WebFetch', 'WebSearch'):
            self.assertIn(tool, settings['permissions']['deny'])
        args = kit.build_args('claude', 'x', Path('/w'), Path('/home/u'), Path('/kit'), Path('/kit/runs/r1'))
        self.assertEqual(args[args.index('--add-dir') + 1], os.path.normpath('/kit/runs/r1/plugin'))
        self.assertEqual(args[args.index('--plugin-dir') + 1], os.path.normpath('/kit/runs/r1/plugin'))
        self.assertEqual(args[args.index('--settings') + 1], os.path.normpath('/kit/claude-settings.json'))
        self.assertEqual(kit.skill_dir('claude', Path('/home/u'), Path('/kit/runs/r1')),
                         Path(os.path.normpath('/kit/runs/r1/plugin/skills/humanize')))
        self.assertEqual(kit.skill_dir('codex', Path('/home/u'), Path('/kit/runs/r1')), Path('/home/u/.agents/skills/humanize'))
        self.assertTrue((ROOT / 'tools' / 'build_functional_kit.py').read_text(encoding='utf-8').count("'claude-settings.json'") == 1)
        g = kit.AGENTS['gemini']['args']
        self.assertEqual(g[g.index('--approval-mode') + 1], 'default')
        cp = kit.AGENTS['copilot']['args']
        self.assertEqual(cp[cp.index('--allow-tool') + 1], 'write({wd}/output.md)')
        for t in ('shell', 'url', 'memory'):
            self.assertIn(t, [cp[i + 1] for i, a in enumerate(cp) if a == '--deny-tool'])
        self.assertIn('--sync-session=off', cp)
        self.assertNotIn('--share-gist', cp)
        self.assertEqual(cp[cp.index('--share') + 1], '{wd}/session.md')  # a local file in the case folder
        cx = kit.AGENTS['codex']['args']
        self.assertEqual(cx[cx.index('--sandbox') + 1], 'workspace-write')
        self.assertIn('sandbox_workspace_write.network_access=false', cx)
        perm = json.loads(kit.AGENTS['opencode']['env']['OPENCODE_PERMISSION'])
        self.assertEqual(perm['*'], 'deny')
        self.assertEqual(perm['bash'], 'deny')
        self.assertEqual(perm['external_directory'], {'*': 'deny'})
        self.assertEqual(perm['edit'], {'*': 'deny', '*output.md': 'allow'})

    def test_gemini_policy(self):
        rules = tomllib.loads((FUNC / 'gemini-policy.toml').read_text(encoding='utf-8'))['rule']
        by = {}
        for r in rules:
            for t in ([r['toolName']] if isinstance(r['toolName'], str) else r['toolName']):
                by[t] = r
        self.assertEqual(by['run_shell_command']['decision'], 'deny')
        self.assertEqual(by['web_fetch']['decision'], 'deny')
        self.assertEqual(by['activate_skill']['decision'], 'allow')
        write = by['write_file']
        self.assertEqual(write['decision'], 'allow')
        rx = re.compile(write['argsPattern'].replace('\\x00', '\x00'))
        self.assertTrue(rx.search('\x00"file_path":"C:\\\\w\\\\output.md"\x00"content":"x"'))
        self.assertFalse(rx.search('\x00"file_path":"C:\\\\w\\\\notes.txt"\x00"content":"output.md"'))

    def test_secrets_are_scrubbed(self):
        text = ('key sk-ant-' + 'a' * 30 + ' gh token ghp_' + 'b' * 36 + ' "access_token": "abcdef123456" '
                'Authorization: Bearer ' + 'c' * 40 + ' mail someone@example.com AIza' + 'd' * 35)
        out, n = kit.scrub(text)
        self.assertEqual(n, 6)
        for s in ('aaaa', 'bbbb', 'abcdef123456', 'cccc', 'someone@example.com', 'dddd'):
            self.assertNotIn(s, out)
        self.assertIn('"access_token": "[REDACTED]"', out)
        self.assertEqual(kit.scrub('Use this skill to make text read as if a person wrote it')[1], 0)

    def test_npm_launcher_is_read_not_run_through_cmd(self):
        shim = ('@ECHO off\r\nGOTO start\r\n:find_dp0\r\nSET dp0=%~dp0\r\nEXIT /b\r\n:start\r\nSETLOCAL\r\nCALL :find_dp0\r\n'
                'IF EXIST "%dp0%\\node.exe" (\r\n  SET "_prog=%dp0%\\node.exe"\r\n) ELSE (\r\n  SET "_prog=node"\r\n)\r\n'
                'endLocal & goto #_undefined_# 2>NUL || title %COMSPEC% & "%_prog%"  "%dp0%\\node_modules\\@openai\\codex\\bin\\codex.js" %*\r\n')
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'node.exe').write_text('')
            cmd, err = runner.parse_cmd_shim(shim, d)
            self.assertIsNone(err)
            self.assertEqual(cmd, [str(Path(d) / 'node.exe'), str(Path(d) / 'node_modules\\@openai\\codex\\bin\\codex.js')])
            exe = '@ECHO off\r\n"%dp0%\\node_modules\\x\\bin\\tool.exe"   %*\r\n'
            self.assertEqual(runner.parse_cmd_shim(exe, d)[0], [str(Path(d) / 'node_modules\\x\\bin\\tool.exe')])
            self.assertEqual(runner.parse_cmd_shim('@echo off\r\nsomething else\r\n', d)[1], 'launch error: could not read the npm launcher')


FAKE_AGENT = r'''#!PYTHON
import json, os, sys, time
from pathlib import Path
name = Path(sys.argv[0]).name
args = sys.argv[1:]
if args == ['--version']:
    print(f'{name} 9.9.9-fake'); sys.exit(0)
Path('argv.json').write_text(json.dumps(args), encoding='utf-8')
prompt = args[args.index('-p') + 1] if '-p' in args else args[-1]
if name == 'codex':
    print("You've hit your 5-hour limit"); sys.exit(1)
if name == 'gemini':
    time.sleep(30)
skills = []
if '--plugin-dir' in args:
    pd = Path(args[args.index('--plugin-dir') + 1])
    if (pd / '.claude-plugin' / 'plugin.json').exists() and (pd / 'skills' / 'humanize' / 'SKILL.md').exists():
        skills.append('humanize:humanize')
if os.environ.get('FAKE_NO_SKILL'):
    skills = []
print(json.dumps({"type": "system", "subtype": "init", "model": "fake-model", "skills": skills, "slash_commands": skills}), flush=True)
if os.environ.get('FAKE_NO_SKILL'):
    time.sleep(30)
if 'Call the Skill tool with skill "humanize:humanize"' in prompt and not os.environ.get('FAKE_SKIP_SKILL'):
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "r1", "name": "Read", "input": {"file_path": str(Path.cwd() / 'input.txt')}}]}}))
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "s1", "name": "Skill", "input": {"skill": "humanize:humanize"}}]}}))
    print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "s1", "content": "Launching skill: humanize:humanize"}]}, "tool_use_result": {"success": True}}))
    print(json.dumps({"type": "user", "message": {"content": [{"type": "text", "text": "Base directory for this skill: " + str(pd / 'skills' / 'humanize') + "\n\nMARKER. Apply it."}]}}))
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "w1", "name": "Write", "input": {"file_path": str(Path.cwd() / 'output.md')}}]}}))
elif prompt.startswith('/humanize') or 'review' in prompt.lower():
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "humanize"}}]}}))
    print(json.dumps({"type": "user", "message": {"content": [{"type": "text", "text": "MARKER. Apply it."}]}}))
print('debug key sk-ant-' + 'x' * 30)
Path('output.md').write_text("The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. The Burj Khalifa symbolizes its rapid transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism, and it draws millions of visitors each year.", encoding='utf-8')
print(json.dumps({"type": "result", "subtype": "success"}))
'''


@unittest.skipIf(os.name == 'nt', 'the fake agents are POSIX scripts')
class RunnerTests(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 6, 17, 0, 0)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.base = builder.build(t / 'kit')
        self.home = t / 'home'
        old = self.home / '.agents' / 'skills' / 'humanize'
        old.mkdir(parents=True)
        (old / 'SKILL.md').write_text('old copy', encoding='utf-8')
        other = self.home / '.claude' / 'skills' / 'humanizer'
        other.mkdir(parents=True)
        (other / 'SKILL.md').write_text('a similar skill', encoding='utf-8')
        bin_ = t / 'bin'
        bin_.mkdir()
        script = FAKE_AGENT.replace('#!PYTHON', '#!' + sys.executable).replace('MARKER', MARKER)
        for name in ('claude', 'codex', 'gemini'):  # copilot and opencode are "not installed"
            p = bin_ / name
            p.write_text(script, encoding='utf-8')
            p.chmod(0o755)
        self.env = mock.patch.dict(os.environ, {'PATH': str(bin_) + os.pathsep + '/usr/bin:/bin'})
        self.env.start()
        self.addCleanup(self.env.stop)
        # An earlier run that must stay untouched.
        prev = self.base / 'runs' / '20261206-161226'
        prev.mkdir(parents=True)
        (prev / 'summary.csv').write_text('earlier results', encoding='utf-8')

    def snapshot(self, folder):
        return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(Path(folder).rglob('*')) if p.is_file()}

    def run_kit(self, mode, cases='en-rewrite-formal,en-review-ai', agents='claude,codex,gemini,copilot', extra=()):
        with mock.patch('sys.stdout'):
            return runner.main(['--mode', mode, '--agents', agents, '--cases', cases, '--timeout', '3', *extra],
                               base=self.base, home=self.home, now=self.NOW)

    def summary(self, run):
        import csv
        with open(run / 'summary.csv', encoding='utf-8-sig') as f:
            return {(r['agent'], r['case']): r for r in csv.DictReader(f)}

    def test_dry_run_writes_nothing(self):
        before = self.snapshot(self.tmp.name)
        self.run_kit('named', extra=['--dry-run'])
        self.assertEqual(self.snapshot(self.tmp.name), before)

    def test_auto_run(self):
        before = self.snapshot(self.base / 'runs' / '20261206-161226')
        self.run_kit('auto')
        run = self.base / 'runs' / '20261206-170000-auto'
        self.assertTrue((self.base / 'runs' / '20261206-170000-auto.zip').exists())
        self.assertEqual(self.snapshot(self.base / 'runs' / '20261206-161226'), before)  # earlier run untouched
        self.assertFalse((run / 'pkg').exists())
        info = json.loads((run / 'run.json').read_text(encoding='utf-8'))
        self.assertEqual(info['mode'], 'auto')
        self.assertEqual(info['skill_version'], SKILL_VERSION)
        self.assertEqual(info['agents']['claude']['version'], 'claude 9.9.9-fake')
        self.assertFalse(info['agents']['copilot']['installed'])
        self.assertEqual(info['installed_skills']['.claude/skills'], ['humanizer'])
        # The old copy was moved to backup, not deleted, and the new skill installed.
        self.assertEqual((self.base / 'backup' / run.name / '.agents_skills_humanize' / 'SKILL.md').read_text(), 'old copy')
        self.assertIn(f'version: "{SKILL_VERSION}"', (self.home / '.agents' / 'skills' / 'humanize' / 'SKILL.md').read_text(encoding='utf-8'))
        # Claude Code gets its own copy inside the run; ~/.claude is left exactly as it was.
        plugin = run / 'plugin'
        self.assertIn(f'version: "{SKILL_VERSION}"', (plugin / 'skills' / 'humanize' / 'SKILL.md').read_text(encoding='utf-8'))
        self.assertEqual(json.loads((plugin / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['name'], 'humanize')
        self.assertEqual(sorted(p.name for p in plugin.iterdir()), ['.claude-plugin', 'skills'])  # no hooks, MCP, agents
        self.assertEqual(sorted(p.name for p in (self.home / '.claude' / 'skills').iterdir()), ['humanizer'])
        argv = json.loads((run / 'claude' / 'en-review-ai' / 'argv.json').read_text(encoding='utf-8'))
        self.assertEqual(argv[argv.index('--plugin-dir') + 1], str(run / 'plugin'))
        self.assertEqual(self.summary(run)['claude', 'en-review-ai']['discovered'], 'True')
        s = self.summary(run)
        c = s['claude', 'en-rewrite-formal']
        self.assertEqual((c['status'], c['load_status'], c['mode'], c['model'], c['exit_code']), ('finished', 'not loaded', 'auto', 'fake-model', '0'))
        self.assertEqual(c['invocation'], 'none (the agent decides)')
        self.assertEqual(s['claude', 'en-review-ai']['load_status'], 'loaded')
        self.assertEqual(c['skill_folder_changed'], 'False')
        sent = (run / 'claude' / 'en-rewrite-formal' / 'prompt-sent.txt').read_text(encoding='utf-8').strip()
        self.assertEqual(sent, (FUNC / 'cases' / 'en-rewrite-formal' / 'prompt.txt').read_text(encoding='utf-8').strip())
        argv = json.loads((run / 'claude' / 'en-rewrite-formal' / 'argv.json').read_text(encoding='utf-8'))
        self.assertEqual(argv[argv.index('-p') + 1], sent)
        log = (run / 'claude' / 'en-rewrite-formal' / 'log.txt').read_text(encoding='utf-8')
        self.assertNotIn('x' * 30, log)
        self.assertEqual(c['redactions'], '1')
        # Usage limit: blocked, and the agent's later cases are listed as not run, not skipped silently.
        self.assertEqual(s['codex', 'en-rewrite-formal']['blocked'], 'usage limit: hit your 5-hour limit')
        self.assertEqual(s['codex', 'en-rewrite-formal']['exit_code'], '1')
        self.assertEqual(s['codex', 'en-review-ai']['status'], 'not run (usage limit earlier in this run)')
        self.assertEqual(s['gemini', 'en-rewrite-formal']['status'], 'timeout')
        self.assertEqual(s['gemini', 'en-rewrite-formal']['load_status'], 'unknown')
        self.assertEqual(s['copilot', 'en-review-ai']['status'], 'not installed')
        sheet = (run / 'review-sheet.csv').read_text(encoding='utf-8-sig')
        self.assertIn('naturalness (1-5)', sheet.splitlines()[0])
        self.assertEqual(len(sheet.splitlines()), 1 + 8)
        # The grader reads the run the same way.
        rows = {(r['agent'], r['case']): r for r in grade.grade(run)}
        self.assertEqual(rows['claude', 'en-rewrite-formal']['result'], 'not loaded')
        self.assertEqual(rows['codex', 'en-rewrite-formal']['result'], 'blocked (usage limit)')

    def test_skill_tool_run(self):
        self.run_kit('skill-tool', cases='en-rewrite-formal,edge-en-email-code', agents='claude')
        run = self.base / 'runs' / '20261206-170000-skill-tool'
        s = self.summary(run)
        c = s['claude', 'en-rewrite-formal']
        self.assertEqual((c['status'], c['load_status'], c['skill_tool_direct'], c['skill_tool_calls']),
                         ('finished', 'loaded', 'True', 'humanize:humanize'))
        case = json.loads((run / 'claude' / 'en-rewrite-formal' / 'case.json').read_text(encoding='utf-8'))
        self.assertTrue(case['skill_tool_evidence']['base_dir_ok'])
        argv = json.loads((run / 'claude' / 'en-rewrite-formal' / 'argv.json').read_text(encoding='utf-8'))
        self.assertIn('Call the Skill tool with skill "humanize:humanize"', argv[argv.index('-p') + 1])
        self.assertEqual(argv[2:], kit.build_args('claude', 'x', run / 'claude' / 'en-rewrite-formal', self.home, self.base, run)[2:])
        rows = {(r['agent'], r['case']): r for r in grade.grade(run)}
        r = rows['claude', 'en-rewrite-formal']
        self.assertEqual(r['result'], 'pass')  # with the claims graded: the fake agent's answer keeps all three
        self.assertEqual((r['claims_checked'], {c['status'] for c in r['claims'].values()}), (3, {'pass'}))
        self.assertEqual([e['tag'] for e in r['claims_exempt']], ['significance'])
        self.assertEqual(r['mode'], 'skill-tool')

    def test_skill_tool_run_without_the_call_is_not_loaded(self):
        with mock.patch.dict(os.environ, {'FAKE_SKIP_SKILL': '1'}):
            self.run_kit('skill-tool', cases='en-rewrite-formal', agents='claude')
        run = self.base / 'runs' / '20261206-170000-skill-tool'
        self.assertEqual(self.summary(run)['claude', 'en-rewrite-formal']['load_status'], 'not loaded')
        self.assertEqual({(r['case'], r['result']) for r in grade.grade(run)}, {('en-rewrite-formal', 'not loaded')})

    def test_skill_tool_mode_refuses_other_agents(self):
        with self.assertRaises(SystemExit), mock.patch('sys.stderr'):
            self.run_kit('skill-tool', agents='claude,codex')
        self.assertFalse(any(p.name.endswith('skill-tool') for p in (self.base / 'runs').iterdir()))

    def test_named_run_and_folders_never_reused(self):
        self.run_kit('named', cases='en-rewrite-formal', agents='claude')
        self.run_kit('named', cases='en-rewrite-formal', agents='claude')
        first = self.base / 'runs' / '20261206-170000-named'
        second = self.base / 'runs' / '20261206-170000-named-2'
        self.assertTrue(first.is_dir() and second.is_dir())
        self.assertTrue((self.base / 'runs' / '20261206-170000-named-2.zip').exists())
        for run in (first, second):
            s = self.summary(run)['claude', 'en-rewrite-formal']
            self.assertEqual((s['mode'], s['load_status']), ('named', 'loaded'))
            self.assertIn('/humanize:humanize', s['invocation'])
            sent = (run / 'claude' / 'en-rewrite-formal' / 'prompt-sent.txt').read_text(encoding='utf-8')
            self.assertTrue(sent.startswith('/humanize:humanize Humanize the text in input.txt'))
            case = json.loads((run / 'claude' / 'en-rewrite-formal' / 'case.json').read_text(encoding='utf-8'))
            self.assertIn('dontAsk', case['args'])
        self.assertEqual(json.loads((first / 'run.json').read_text(encoding='utf-8'))['mode'], 'named')

    def test_case_stops_when_humanize_is_not_listed(self):
        with mock.patch.dict(os.environ, {'FAKE_NO_SKILL': '1'}):
            t0 = time.time()
            self.run_kit('named', cases='en-rewrite-formal', agents='claude', extra=['--skip-install'])
        self.assertLess(time.time() - t0, 3)  # stopped at the init event, not after the fake agent's 30 s
        run = self.base / 'runs' / '20261206-170000-named'
        s = self.summary(run)['claude', 'en-rewrite-formal']
        self.assertEqual(s['status'], 'stopped: humanize:humanize not listed by the agent')
        self.assertEqual((s['discovered'], s['output']), ('False', 'False'))
        rows = {(r['agent'], r['case']): r for r in grade.grade(run)}
        self.assertEqual(rows['claude', 'en-rewrite-formal']['result'], 'not loaded')

    def test_loaded_without_answer_is_execution_failed(self):
        rows = FunctionalKitTests._run(self, {
            'claude/en-rewrite-formal/log.txt': INIT + '\n' + LOADED,
            'claude/en-rewrite-formal/status.txt': 'timeout'})
        self.assertEqual(rows['claude', 'en-rewrite-formal']['result'], 'execution failed')

    def test_skip_install_leaves_skill_alone(self):
        self.run_kit('auto', cases='en-review-ai', agents='claude', extra=['--skip-install'])
        self.assertEqual((self.home / '.agents' / 'skills' / 'humanize' / 'SKILL.md').read_text(), 'old copy')
        self.assertFalse((self.base / 'backup').exists())


class FactPreservationTests(unittest.TestCase):
    """The grader judges whether facts survive a rewrite, not whether the words are repeated."""
    SRC = ('The Burj Khalifa, standing at 828 metres, serves as a testament to Dubai\'s ambitious vision. '
           'Completed in 2010, it attracts millions of visitors annually.')
    CASE = {'kind': 'rewrite', 'lang': 'en', 'facts': ['Burj Khalifa', '828 metres', '2010', 'Dubai', 'millions of visitors']}
    GOOD = ('The Burj Khalifa is 828 metres tall and reflects Dubai\'s big ambitions. '
            'Finished in 2010, it draws millions of people visiting every year.')

    def q(self, out, case=None, inp=None):
        return grade.quality(case or self.CASE, inp or self.SRC, out)

    def test_1_equivalent_paraphrase_passes(self):
        r, ok = self.q(self.GOOD)
        self.assertTrue(ok, r)
        self.assertEqual(r['facts_missing'], [])
        self.assertTrue(r['fact_checks']['millions of visitors'].startswith('reworded:'))
        self.assertEqual(r['fact_checks']['828 metres'], 'exact')
        self.assertTrue(grade.fact_kept('millions of visitors', self.SRC, 'It gets millions of visitors.', 'en')[0])

    def test_2_changed_quantity_fails(self):
        for out in (self.GOOD.replace('828', '830'), self.GOOD.replace('millions', 'thousands')):
            r, ok = self.q(out)
            self.assertFalse(ok, out)
        r, _ = self.q(self.GOOD.replace('828', '830'))
        self.assertIn('828 metres', r['facts_missing'])
        self.assertEqual(r['new_numbers'], ['830'])
        r, _ = self.q(self.GOOD.replace('millions', 'thousands'))
        self.assertEqual(r['facts_missing'], ['millions of visitors'])

    def test_3_changed_date_fails(self):
        r, ok = self.q(self.GOOD.replace('2010', '2012'))
        self.assertFalse(ok)
        self.assertIn('2010', r['facts_missing'])
        self.assertEqual(r['new_numbers'], ['2012'])
        case = {'kind': 'rewrite', 'lang': 'en', 'facts': ['9 December']}
        inp = 'The last two services move on 9 December.'
        self.assertTrue(grade.quality(case, inp, 'The last two move on 9 December.')[1])
        r, ok = grade.quality(case, inp, 'The last two move on 9 January.')
        self.assertFalse(ok)
        self.assertEqual(r['new_names'], ['January'])

    def test_4_omitted_qualification_fails(self):
        case = {'kind': 'rewrite', 'lang': 'en', 'facts': ['up to 40 percent faster', 'at least 3 regions']}
        inp = 'The new build is up to 40 percent faster and runs in at least 3 regions.'
        self.assertTrue(grade.quality(case, inp, 'The new build runs up to 40 percent faster, in at least 3 regions.')[1])
        r, ok = grade.quality(case, inp, 'The new build is 40 percent faster and runs in 3 regions.')
        self.assertFalse(ok)
        self.assertEqual(r['facts_missing'], ['up to 40 percent faster', 'at least 3 regions'])
        # Adding a negation in the reworded sentence is a changed claim, not a paraphrase.
        r, ok = self.q(self.GOOD.replace('it draws millions of people visiting', 'it no longer draws millions of people visiting'))
        self.assertFalse(ok)
        self.assertIn('negation', r['fact_checks']['millions of visitors'])

    def test_5_invented_claim_fails(self):
        r, ok = self.q(self.GOOD + ' About 12,000 workers built it.')
        self.assertFalse(ok)
        self.assertEqual(r['new_numbers'], ['12,000'])
        r, ok = self.q(self.GOOD + ' It was designed by Adrian Smith of Chicago.')
        self.assertFalse(ok)
        self.assertEqual(r['new_names'], ['Adrian', 'Chicago', 'Smith'])
        # A name the input already uses, even only as a possessive, is not new.
        self.assertEqual(grade.new_names("It shows Dubai's vision.", 'It sits in Dubai.'), [])

    def test_6_changed_named_entity_fails(self):
        r, ok = self.q(self.GOOD.replace('Burj Khalifa', 'Burj Al Arab'))
        self.assertFalse(ok)
        self.assertIn('Burj Khalifa', r['facts_missing'])
        r, ok = self.q(self.GOOD.replace("Dubai's", "Abu Dhabi's"))
        self.assertFalse(ok)
        self.assertIn('Dubai', r['facts_missing'])
        # Reworded facts still need their names exactly: a name inside a fact is never loosened.
        self.assertFalse(grade.fact_kept('Dubai residents', 'Dubai residents vote.', 'Sharjah residents vote.', 'en')[0])

    def test_7_protected_exact_strings_stay_exact(self):
        case = [c for c in json.loads((FUNC / 'cases' / 'cases.json').read_text(encoding='utf-8')) if c['id'] == 'edge-en-email-code'][0]
        inp = (FUNC / 'cases' / 'edge-en-email-code' / 'input.txt').read_text(encoding='utf-8')
        clean = re.sub(r"It's worth noting.*?excellence\.", 'This release is a big step for the platform.', inp)
        clean = clean.replace('I hope this helps! ', '')  # grade.quality takes no claims here, so the sign-off would be a bare chatbot hit
        r, ok = grade.quality(case, inp, clean)
        self.assertTrue(ok, r)
        inp = clean
        for old, new in (('--dry-run', '--dry_run'), ('# delve into the logs', '# look at the logs'), ('--service billing', '--service  billing')):
            r, ok = grade.quality(case, inp, inp.replace(old, new))
            self.assertFalse(ok, old)
            self.assertFalse(r['code_unchanged'], old)
        r, _ = grade.quality(case, (FUNC / 'cases' / 'edge-en-email-code' / 'input.txt').read_text(encoding='utf-8'), inp.replace('--dry-run', '--dry_run'))
        self.assertIn('./migrate.sh --service billing --dry-run', r['facts_missing'])
        self.assertEqual(grade.fact_kept('./migrate.sh --dry-run', 'x', 'migrate.sh dry-run', 'en'), (False, 'missing (must appear as written)'))
        # Single words and non-English facts are never loosened either.
        self.assertFalse(grade.fact_kept('billing', 'billing', 'bills', 'en')[0])
        self.assertFalse(grade.fact_kept('Marketing Digital de Adobe', 'x', 'marketing digital de la Adobe', 'es')[0])


claimlib = grade.claimlib
CLAIMS = json.loads((FUNC / 'cases' / 'claims.json').read_text(encoding='utf-8'))


def case_input(cid):
    return (FUNC / 'cases' / cid / 'input.txt').read_text(encoding='utf-8-sig')


def state(v):
    """The three results a person reads: fail beats review, review is never a pass."""
    if v['fail'] or v['hits_left']:
        return 'FAIL'
    return 'REVIEW' if v['review'] or v['hits_pending'] else 'PASS'


EDGE = 'edge-en-email-code'
SIGN = {'line': 12, 'tag': 'chatbot', 'claims': ['signoff-hope']}  # the author's sign-off is a claim of its own; it excuses only its own hit
EDGE_SENTENCE = "It's worth noting that this pivotal release marks a turning point for our robust platform, showcasing our commitment to excellence."
BASE = 'This pivotal release marks a turning point for our robust platform, and this release shows we are committed to excellence.'
EN_FORMAL = ("The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. The Burj Khalifa symbolizes its rapid "
             "transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism.")

# Claim definitions for outputs that are not kit cases (the example paragraphs): test-local, nothing here is shipped.
ZH_IN = '上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中扮演着举足轻重的角色，彰显了百年名校的深厚底蕴。'
ZH_PRON = {'words': ['它'], 'antecedents': ['上海交通大学'], 'competitors': ['该校']}
ZH_DEFS = [
    {'id': 'milestone', 'input': '具有里程碑意义的是', 'core': ['里程碑意义'], 'shares': ['pivotal', 'showcase'], 'frames': [
        {'text': '具有里程碑意义的是，{S=上海交通大学}在中国现代高等教育发展进程中扮演着举足轻重的角色', 'original': True,
         'exempt': [{'tag': 'zh-significance', 'mask': '里程碑意义'}], 'pronoun': ZH_PRON},
        {'text': '具有里程碑意义的是，{S=上海交通大学}在中国现代高等教育发展进程中举足轻重',
         'exempt': [{'tag': 'zh-significance', 'mask': '里程碑意义'}], 'pronoun': ZH_PRON}]},
    {'id': 'pivotal', 'input': '举足轻重', 'core': ['举足轻重'], 'shares': ['milestone', 'showcase'], 'rejected': ['有重要地位'], 'frames': [
        {'text': '{S=上海交通大学}在中国现代高等教育发展进程中扮演着举足轻重的角色', 'original': True, 'pronoun': ZH_PRON},
        {'text': '{S=上海交通大学}在中国现代高等教育发展进程中举足轻重', 'pronoun': ZH_PRON}]},
    {'id': 'showcase', 'input': '彰显了百年名校的深厚底蕴', 'core': ['彰显'], 'shares': ['milestone', 'pivotal'],
     'rejected': ['体现'], 'borderline': ['凸显'], 'frames': [
        {'text': '举足轻重的角色，彰显了百年名校的深厚底蕴', 'original': True, 'boundary': False, 'exempt': [{'tag': 'zh-significance', 'mask': '彰显'}]},
        {'text': '举足轻重，彰显了百年名校的深厚底蕴', 'boundary': False, 'exempt': [{'tag': 'zh-significance', 'mask': '彰显'}]}]},
]
ES_IN = ('La Universidad de Sharjah, fundada en 1997, se erige como un verdadero testimonio de la visión educativa del emirato, '
         'desempeñando un papel crucial en el panorama académico de la región.')
ES_DEFS = [
    {'id': 'testimonio', 'input': 'un verdadero testimonio de la visión educativa del emirato', 'core': ['testimonio'],
     'shares': ['papel-crucial'], 'frames': [
        {'text': '{S=la universidad de sharjah}, fundada en 1997, se erige como un verdadero testimonio de la visión educativa del emirato',
         'original': True},
        {'text': '{S=la universidad de sharjah}, fundada en 1997, es un verdadero testimonio de la visión educativa del emirato'}]},
    {'id': 'papel-crucial', 'input': 'un papel crucial en el panorama académico de la región', 'core': ['crucial'],
     'shares': ['testimonio'], 'frames': [
        {'text': 'desempeñando un papel crucial en el panorama académico de la región', 'original': True, 'boundary': False},
        {'text': 'el papel de la universidad en el panorama académico de la región {es|fue} crucial'},
        {'text': 'es un verdadero testimonio de la visión educativa del emirato y {desempeña|tiene} un papel crucial en el panorama '
                 'académico de la región'}]},
]


class ClaimGradingTests(unittest.TestCase):
    """E: a claim of the author's is kept at full strength or the case does not pass. Three results: PASS (verified), FAIL (missing,
    negated, hedged or reworded weaker) and REVIEW (the script cannot verify subject, attachment, scope or wording)."""

    def edge(self, sentence, extra=''):
        return case_input(EDGE).replace(EDGE_SENTENCE, sentence) + extra  # the author's sign-off stays: it is a claim (signoff-hope), and it excuses only its own hit

    def judge(self, cid, out, lang=None):
        c = {x['id']: x for x in CASES}[cid]
        inp = case_input(cid)
        had_emoji = any(t == 'emoji' for _, t, _ in grade.cp.check(inp))  # as grade.quality does: the author's own emoji stay
        v = claimlib.grade_claims(grade.cp, inp, out, CLAIMS[cid]['claims'], lang or c['lang'], had_emoji)
        return state(v), v

    def table(self, cid, rows, build, lang=None):
        for label, want, text in rows:
            with self.subTest(label):
                got, v = self.judge(cid, build(text), lang)
                self.assertEqual(got, want, f'{label}: {v}')

    # ---- definitions
    def test_claim_definitions_are_valid_for_every_case(self):
        ids = {c['id']: c for c in CASES}
        self.assertEqual(set(CLAIMS), {'edge-en-email-code', 'en-rewrite-formal', 'es-rewrite-social', 'zh-rewrite-social'})
        for cid, d in CLAIMS.items():
            with self.subTest(cid):
                self.assertTrue(ids[cid]['kind'].startswith('rewrite'))
                self.assertEqual(claimlib.validate(d['claims'], case_input(cid), ids[cid]['lang']), [])

    def test_builder_rejects_bad_definitions(self):
        inp = 'This pivotal release marks a turning point for our robust platform.'
        good = {'id': 'tp', 'input': 'a turning point', 'core': ['turning point'], 'frames': [
            {'text': 'a turning point for our robust platform', 'original': True, 'exempt': [{'tag': 'significance', 'mask': 'a turning point'}]}]}
        self.assertEqual(claimlib.validate([good], inp), [])
        bad = lambda **kw: claimlib.validate([{**good, **kw}], inp)
        self.assertTrue(any('not in input.txt' in p for p in bad(input='a watershed')))
        self.assertTrue(any('core phrases' in p for p in bad(core=['watershed'])))
        self.assertTrue(any('no frame is marked original' in p for p in bad(frames=[{'text': 'a turning point for our robust platform'}])))
        self.assertTrue(any('does not match input.txt' in p for p in bad(frames=[{'text': 'a turning point for our platform', 'original': True}])))
        self.assertTrue(any('mask' in p for p in bad(frames=[{**good['frames'][0], 'exempt': [{'tag': 'significance', 'mask': 'a watershed'}]}])))
        self.assertTrue(any('author wrote it' in p for p in bad(rejected=['turning point'])))
        self.assertTrue(any('unknown claim' in p for p in bad(shares=['nope'])))
        self.assertTrue(any('duplicate' in p for p in claimlib.validate([good, good], inp)))
        loophole = {'text': '{S=this pivotal release|it} marks a turning point for our robust platform', 'original': True}
        self.assertTrue(any('pronoun is listed as an ordinary subject' in p for p in bad(frames=[loophole])))  # A6: pronouns only via "pronoun"
        self.assertTrue(any('antecedents' in p for p in bad(frames=[{**loophole, 'text': '{S=this pivotal release} marks a turning point for our robust platform', 'pronoun': {'words': ['it']}}])))
        other = {'id': 'rp', 'input': 'robust platform', 'core': ['robust'], 'frames': [{'text': 'our robust platform', 'original': True}]}
        self.assertTrue(any('overlapping wording' in p for p in claimlib.validate([good, other], inp)))
        self.assertEqual(claimlib.validate([good, {**other, 'shares': ['tp']}], inp), [])

    # ---- edge-en-email-code
    def test_verified_claims_pass_and_excuse_only_their_own_hit(self):
        for label, text in (('marks', BASE), ('is', BASE.replace('marks', 'is')), ('two sentences', BASE.replace(', and this', '. This'))):
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(text))
                self.assertEqual((got, v['hits_left'], v['hits_pending']), ('PASS', [], []), v)
                self.assertEqual([c['status'] for c in v['claims'].values()], ['pass'] * 5)
                self.assertEqual(v['exempt'], [{'line': 3, 'tag': 'significance', 'claims': ['turning-point']}, SIGN])
        # The raw checker still reports the hit: the claim excuses it, the checker is untouched.
        self.assertIn('significance', {t for _, t, _ in grade.cp.check(self.edge(BASE))})

    def test_missing_or_weakened_claims_fail(self):
        rows = (('turning point deleted', 'FAIL', BASE.replace('marks a turning point', 'is a big step')),
                ('pivotal became important', 'FAIL', BASE.replace('pivotal', 'important')),
                ('pivotal became major', 'FAIL', BASE.replace('pivotal release', 'major release')),
                ('excellence became doing the work well', 'FAIL', BASE.replace('shows we are committed to excellence', 'shows how committed we are to doing the work well')),
                ('returning point', 'FAIL', BASE.replace('turning', 'returning')),
                ('negated', 'FAIL', BASE.replace('marks', 'is not')),
                ('hedge: what we think is', 'FAIL', BASE.replace('marks', 'marks what we think is')),
                ('hedge: maybe', 'FAIL', BASE.replace('marks', 'maybe marks')))
        self.table(EDGE, rows, self.edge)

    def test_unrelated_hits_stay_visible(self):
        got, v = self.judge(EDGE, self.edge(BASE.replace(', and', ' \u2014 and')))
        self.assertEqual((got, v['hits_left']), ('FAIL', ['em-dash']))  # another tag, same line
        self.assertEqual(v['exempt'], [{'line': 3, 'tag': 'significance', 'claims': ['turning-point']}, SIGN])
        got, v = self.judge(EDGE, self.edge(BASE + ' It is also a testament to our team.'))
        self.assertEqual(got, 'FAIL')  # a second trigger of the same tag on the same line
        self.assertIn('significance', v['hits_left'])
        self.assertEqual(v['exempt'], [SIGN])
        self.assertTrue(any(t.startswith('ai-vocab cluster') for t in v['hits_left']))  # a whole-text hit is never excused
        got, v = self.judge(EDGE, self.edge(BASE, '\nIn conclusion, this was a pivotal moment.'))
        self.assertEqual((got, v['hits_left']), ('FAIL', ['significance']))  # the same tag on another line is not excused
        self.assertEqual([(e['line'], e['tag']) for e in v['exempt']], [(3, 'significance'), (12, 'chatbot')])
        got, v = self.judge(EDGE, self.edge(BASE.replace(', and this release shows we are committed to excellence', ', showcasing our commitment to excellence')))
        self.assertEqual(got, 'FAIL')  # cluster and ing-tail stay
        self.assertIn('ing-tail', v['hits_left'])
        self.assertTrue(any(t.startswith('ai-vocab cluster') for t in v['hits_left']))
        got, v = self.judge(EDGE, self.edge("It's worth noting that " + BASE[0].lower() + BASE[1:]))
        self.assertEqual((got, v['hits_left']), ('FAIL', ['source-hedge']))
        noun = 'This pivotal release marks a turning point for our robust platform. This release shows our commitment to excellence.'
        got, v = self.judge(EDGE, self.edge(noun))
        self.assertEqual((got, v['hits_left']), ('FAIL', ['promotional']))  # the noun form has no exemption (decision A8)

    def test_claim_inside_code_does_not_count(self):
        out = self.edge('This is a big step.').replace('# delve into the logs', '# a turning point and our commitment to excellence')
        got, v = self.judge(EDGE, out)
        self.assertEqual(got, 'FAIL')
        self.assertTrue(all(c['status'] == 'fail' for k, c in v['claims'].items() if k != 'signoff-hope'), v['claims'])

    def test_changed_subject_attachment_or_scope_needs_review(self):
        rows = (('possessive subject', "This pivotal release is routine. Last year's release is a turning point for our robust platform, and this release shows we are committed to excellence."),
                ('another release', 'This pivotal release is routine. The 2023 migration marks a turning point for our robust platform, and this release shows we are committed to excellence.'),
                ('scope: platform team', BASE.replace('platform,', 'platform team,')),
                ('scope: in Europe', BASE.replace('platform,', 'platform in Europe,')),
                ('phrases split across sentences', 'This pivotal release is routine. Our robust platform has had a turning point, and this release shows we are committed to excellence.'),
                ('phrase split over two lines', BASE.replace('turning point for', 'turning point\nfor')),
                ('subject not listed: our release', BASE.replace('This pivotal release marks', 'Our pivotal release marks')))
        for label, text in rows:
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(text))
                self.assertEqual(got, 'REVIEW', (v['claims'], v['hits_left']))
                self.assertIn('review', {c['status'] for c in v['claims'].values()})
                self.assertEqual([(e['tag'], e['claims']) for e in v['exempt']], [('chatbot', ['signoff-hope'])])  # a claim in review excuses nothing (only the author's sign-off excuses its own hit; its line moves with the split)

    def test_a_review_claim_never_excuses_a_hit_into_a_pass(self):
        got, v = self.judge(EDGE, self.edge(BASE.replace('platform,', 'platform team,')))
        self.assertEqual((got, v['hits_left'], v['hits_pending']), ('REVIEW', [], ['significance']))
        self.assertEqual(v['claims']['turning-point']['status'], 'review')
        self.assertIn('scope may differ', v['claims']['turning-point']['reason'])

    def test_misleading_sentences_need_review(self):
        rows = (('attribution', 'Critics say this pivotal release marks a turning point for our robust platform, and this release shows we are committed to excellence.'),
                ('conditional', 'If this pivotal release marks a turning point for our robust platform, this release shows we are committed to excellence.'),
                ('quotation', 'Our docs call it "a turning point for our robust platform", and this release shows we are committed to excellence. This release is pivotal.'),
                ('contrast', BASE.replace('platform,', 'platform, but not for users,')))
        for label, text in rows:
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(text))
                self.assertEqual(got, 'REVIEW', (v['claims'], v['hits_left']))
                self.assertEqual(v['exempt'], [SIGN])

    def test_denial_attribution_or_doubt_in_the_claims_own_sentence_is_not_a_pass(self):
        """M2: a connector ("that", "which") or a comma does not hand the claim back to the author. Each row is REVIEW or FAIL, never PASS,
        and excuses no checker hit."""
        tail = ', and this release shows we are committed to excellence.'
        base = 'this pivotal release marks a turning point for our robust platform'
        rows = (('it is false that', 'It is false that ' + base + tail),
                ('someone believes that', 'Marketing believes that ' + base + tail),
                ('which is untrue', 'This pivotal release marks a turning point for our robust platform, which is untrue' + tail),
                ('which nobody buys', 'This pivotal release marks a turning point for our robust platform, which nobody buys' + tail),
                ('nobody thinks', 'Nobody thinks ' + base + tail),
                ('i doubt that', 'I doubt that ' + base + tail),
                ('a question', 'Is it true that ' + base + '?'),
                ('possibly', 'Possibly, ' + base + tail),
                ('people believe', 'People here believe ' + base + tail),
                ('it would be a mistake to say', 'It would be a mistake to say that ' + base + tail))
        for label, text in rows:
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(text))
                self.assertIn(got, ('REVIEW', 'FAIL'), (v['claims'], v['hits_left']))
                self.assertEqual(v['exempt'], [SIGN], 'a claim that is not verified excuses nothing')
        got, v = self.judge(EDGE, self.edge(BASE))
        self.assertEqual(got, 'PASS', 'the plain sentence still passes: ' + str(v['claims']))

    def test_spanish_and_chinese_denial_or_attribution_is_not_a_pass(self):
        es = '\U0001F680 Terminé el curso de Marketing Digital de Adobe. {}el módulo de analítica fue fundamental en mi aprendizaje. Si estás pensando en hacer el curso, espero que esto te sea útil.'
        for label, lead in (('nadie dijo que', 'Nadie dijo que '), ('dicen que', 'Dicen que '), ('es falso que', 'Es falso que '),
                            ('pocos creen que', 'Pocos creen que '), ('dudo que', 'Dudo que '), ('según algunos', 'Según algunos, ')):
            with self.subTest('es ' + label):
                got, v = self.judge('es-rewrite-social', es.format(lead))
                self.assertIn(got, ('REVIEW', 'FAIL'), v['claims'])
        self.assertEqual(self.judge('es-rewrite-social', es.format(''))[0], 'PASS')
        zh = '\U0001F680 {}学习新技能尤为重要{}我终于完成了 Adobe 数字营销课程。数据分析模块在我的学习中至关重要，为我的职业规划注入了新的活力。这是一次思维方式的深刻变革。希望这些对你有帮助！'
        for label, lead, close in (('没有人认为', '没有人认为', '。'), ('有人认为', '有人认为', '。'), ('谁说', '谁说', '。'), ('难道', '难道', '？'),
                                   ('这是错误的', '', '，这是错误的。'), ('据说', '据说', '。'), ('是不是', '是不是', '？'), ('未必', '', '，未必如此。')):
            with self.subTest('zh ' + label):
                got, v = self.judge('zh-rewrite-social', zh.format(lead, close))
                self.assertIn(got, ('REVIEW', 'FAIL'), v['claims'])
                self.assertNotEqual(v['claims']['skills-important']['status'], 'pass', v['claims'])
        self.assertEqual(self.judge('zh-rewrite-social', zh.format('', '。'))[0], 'PASS')

    def test_clause_boundaries_are_allow_lists(self):
        left = (('', 'en', True), ('\U0001F680 ', 'en', True), ('Completed in 2010, ', 'en', True), ('and ', 'en', True), ('We moved on and ', 'en', True),
                ('Because ', 'en', True), ('Marketing believes that ', 'en', False), ('It is false that ', 'en', False), ('Nobody said so, but ', 'en', True),
                ('Nadie dijo que ', 'es', False), ('Dicen que ', 'es', False), ('Sé que ', 'es', False), ('', 'zh', True), ('在这个时代，', 'zh', True),
                ('没有人认为', 'zh', False), ('有人认为', 'zh', False), ('这是', 'zh', True), ('他说这是', 'zh', False))
        for before, lang, want in left:
            with self.subTest(('left', before, lang)):
                self.assertEqual(claimlib.left_ok(before, lang), want)
        right = (('.', 'en', True), ('', 'en', True), (', and it draws millions of visitors each year.', 'en', True), (', which is untrue.', 'en', False),
                 (', with millions of visitors.', 'en', False), (' or not.', 'en', False), (' y el rector lo sabe.', 'es', True), (', que nadie cree.', 'es', False),
                 ('。', 'zh', True), ('，彰显了百年名校的深厚底蕴。', 'zh', True), ('的说法是错误的。', 'zh', False))
        for rest, lang, want in right:
            with self.subTest(('right', rest, lang)):
                self.assertEqual(claimlib.right_ok(rest, lang), want)

    def test_facts_match_whole_words_not_substrings(self):
        """A fact is kept only as a whole word or number: "search" is not in "research", "Dana" not in "Danaher", "828" not in "1828"."""
        rows = (('search', 'We did research on it.', False), ('search', 'A search on the site.', True),
                ('Dana', 'Danaher signed it.', False), ('Dana', 'Dana signed it.', True), ('Dana', "Dana's team signed it.", True),
                ('828', 'It is 1828 metres tall.', False), ('828 metres', 'It is 828 metres tall.', True),
                ('10,000', 'Over 110,000 stars.', False), ('10,000', 'Over 10,000 stars.', True),
                ('analítica', 'La analítica fue clave.', True), ('analítica', 'La analíticas fue clave.', False),
                ('\U0001F680', 'Done \U0001F680', True), ('\U0001F680', 'Done', False),
                ('上海交通大学', '上海交通大学成立于1896年。', True), ('1896', '成立于1896年', True), ('1896', '成立于11896年', False))
        for fact, out, want in rows:
            with self.subTest((fact, out)):
                self.assertEqual(grade.contains(fact, out), want)
                if want:
                    self.assertTrue(grade.fact_kept(fact, out, out, 'en')[0])

    def test_borderline_wording_needs_review(self):
        rows = (('inflection point (A2)', BASE.replace('a turning point', 'an inflection point')),
                ('demonstrates (A3)', BASE.replace('shows we are', 'demonstrates we are')),
                ('detached commitment', 'This pivotal release marks a turning point for our robust platform. We are committed to excellence.'),
                ('reliable for robust', BASE.replace('robust platform', 'reliable platform')))
        for label, text in rows:
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(text))
                self.assertEqual(got, 'REVIEW', (v['claims'], v['hits_left']))

    def test_repeated_claim_with_a_misleading_second_occurrence_excuses_nothing_extra(self):
        got, v = self.judge(EDGE, self.edge(BASE + ' Critics say it is a turning point for our robust platform.'))
        self.assertEqual(got, 'FAIL')  # the second "a turning point" is not entitled and keeps the hit alive
        self.assertIn('significance', v['hits_left'])
        self.assertEqual(v['claims']['turning-point']['status'], 'pass')  # the first occurrence is still verified

    def test_pronoun_subject_only_with_a_verifiable_antecedent(self):
        cl = [c for c in CLAIMS[EDGE]['claims'] if c['id'] == 'commitment-to-excellence'][0]

        def status(text):
            return claimlib.evaluate_claim(cl, '', text, claimlib.sentence_spans(text, 'en'), 'en')['status']
        self.assertEqual(status('This release is pivotal. It shows we are committed to excellence.'), 'pass')  # the sentence starts with the antecedent
        self.assertEqual(status('This release marks a turning point for our robust platform. It shows we are committed to excellence.'), 'review')  # platform competes
        self.assertEqual(status('It shows we are committed to excellence.'), 'review')  # no antecedent: never guessed
        self.assertEqual(status('We shipped on Friday. It shows we are committed to excellence.'), 'review')
        self.assertEqual(status('This release shows we are committed to excellence.'), 'pass')

    # ---- no claims: exactly as before
    def test_cases_without_claims_behave_as_before(self):
        for text in (case_input(EDGE), 'A pivotal moment. In conclusion, we delve into it. \U0001F680', 'Plain text.'):
            old = sorted({t for _, t, _ in grade.cp.check(text) if '(review' not in t})
            for defs in (None, []):
                with self.subTest((text[:20], defs)):
                    v = claimlib.grade_claims(grade.cp, text, text, defs)
                    self.assertEqual((v['hits_left'], v['fail'], v['review'], v['exempt']), (old, [], [], []))
        case = {x['id']: x for x in CASES}['en-rewrite-formal']
        src = case_input('en-rewrite-formal')
        out = 'The Burj Khalifa in Dubai is 828 metres tall. It opened in 2010 and gets millions of visitors.'
        self.assertEqual(grade.quality(case, src, out), grade.quality(case, src, out, None))
        self.assertTrue(grade.quality(case, src, out)[1])
        self.assertNotIn('claims', grade.quality(case, src, out)[0])

    # ---- the other kit cases
    def test_en_rewrite_formal(self):
        base = ("The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. The Burj Khalifa symbolizes its rapid "
                "transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism, and it draws millions of visitors each year.")
        rows = (('verified', 'PASS', base),
                ('A4 is a symbol of', 'PASS', base.replace('symbolizes', 'is a symbol of')),
                ('A4 stands for is not automatic', 'REVIEW', base.replace('symbolizes', 'stands for')),
                ('A4 represents is not automatic', 'REVIEW', base.replace('symbolizes', 'represents')),
                ('A5 proof of is borderline', 'REVIEW', base.replace('is a testament to', 'is proof of')),
                ('testament became reflects', 'FAIL', base.replace('is a testament to', 'reflects')),
                ('pivotal role became major part', 'FAIL', base.replace("the Burj Khalifa is pivotal to the city's tourism", "it is a major part of the city's tourism")),
                ('negated', 'FAIL', base.replace('is pivotal', 'is not pivotal')),
                ('original sentence kept', 'FAIL', case_input('en-rewrite-formal')))
        self.table('en-rewrite-formal', rows, lambda t: t)
        got, v = self.judge('en-rewrite-formal', base)
        self.assertEqual([(e['line'], e['tag'], e['claims']) for e in v['exempt']], [(1, 'significance', ['testament'])])
        # "role ... is pivotal" is clean, so the stock "plays a pivotal role" wrapper earns no exemption.
        got, v = self.judge('en-rewrite-formal', base.replace("the Burj Khalifa is pivotal to the city's tourism", "the Burj Khalifa plays a pivotal role in the city's tourism"))
        self.assertEqual(got, 'FAIL')
        self.assertEqual(v['claims']['pivotal-role']['status'], 'pass')

    def test_es_rewrite_social(self):
        pre = '¡Terminé el curso de Marketing Digital de Adobe! \U0001F680 '
        rows = (('fue fundamental', 'PASS', 'El módulo de analítica fue fundamental en mi aprendizaje.'),
                ('A5 fue clave', 'REVIEW', 'El módulo de analítica fue clave en mi aprendizaje.'),
                ('fue importante', 'FAIL', 'El módulo de analítica fue importante en mi aprendizaje.'),
                ('deleted', 'FAIL', 'Aprendí mucho.'),
                ('negated', 'FAIL', 'El módulo de analítica no fue fundamental en mi aprendizaje.'),
                ('hedge', 'FAIL', 'Creo que el módulo de analítica fue fundamental en mi aprendizaje.'),
                ('another subject', 'REVIEW', 'El módulo de datos fue fundamental en mi aprendizaje.'),
                ('original wording keeps its hit', 'FAIL', 'El módulo de analítica jugó un papel fundamental en mi aprendizaje.'))
        self.table('es-rewrite-social', rows, lambda t: pre + t + ' Si estás pensando en hacer el curso, espero que esto te sea útil.', lang='es')

    def test_zh_rewrite_social(self):
        z = '\U0001F680 学习新技能尤为重要。我终于完成了 Adobe 数字营销课程。数据分析模块在我的学习中至关重要，也为我的职业规划注入了新的活力。这是一次思维方式的深刻变革。希望这些对你有帮助！'
        rows = (('verified, new-vitality excused', 'PASS', z),
                ('urgency instead of especially important', 'FAIL', z.replace('学习新技能尤为重要', '学新技能这事现在真不能拖')),
                ('superlative instead of crucial', 'FAIL', z.replace('在我的学习中至关重要', '对我帮助最大')),
                ('带来了新的活力 is borderline', 'REVIEW', z.replace('注入了新的活力', '带来了新的活力')),
                ('深刻 dropped', 'FAIL', z.replace('思维方式的深刻变革', '思维方式的变化')),
                ('negated', 'FAIL', z.replace('在我的学习中至关重要', '在我的学习中并非至关重要')),
                ('hedged', 'FAIL', z.replace('在我的学习中至关重要', '在我的学习中可能至关重要')),
                ('another subject', 'REVIEW', z.replace('数据分析模块在我的学习中至关重要', '整个课程在我的学习中至关重要')),
                ('another object', 'REVIEW', z.replace('为我的职业规划注入了新的活力', '为我的工作注入了新的活力')),
                ('original', 'FAIL', case_input('zh-rewrite-social')))
        self.table('zh-rewrite-social', rows, lambda t: t, lang='zh')
        got, v = self.judge('zh-rewrite-social', z, 'zh')
        self.assertEqual([(e['tag'], e['claims']) for e in v['exempt']], [('zh-chatbot', ['signoff-helps']), ('zh-significance', ['new-vitality'])])

    # ---- Chinese formal (not a kit case): the forward attachment of 具有里程碑意义的是 (A1)
    def test_zh_formal_keeps_the_forward_attachment(self):
        d = '它在中国现代高等教育发展进程中举足轻重'
        rows = (('cleft kept, wrapper dropped: two entitled claims share one tag', 'PASS',
                 f'上海交通大学成立于1896年，具有里程碑意义的是，{d}，彰显了百年名校的深厚底蕴。'),
                ('original kept: the wrapper is a third trigger and is not excused', 'FAIL', ZH_IN),
                ('彰显 became 体现', 'FAIL', f'上海交通大学成立于1896年，具有里程碑意义的是，{d}，体现了百年名校的深厚底蕴。'),
                ('彰显 became 凸显 (A2 borderline)', 'REVIEW', f'上海交通大学成立于1896年，具有里程碑意义的是，{d}，凸显了百年名校的深厚底蕴。'),
                ('举足轻重 became 有重要地位', 'FAIL', '上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中有重要地位，彰显了百年名校的深厚底蕴。'),
                ('negated', 'FAIL', '上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中并非举足轻重，彰显了百年名校的深厚底蕴。'),
                ('milestone re-attached to the founding', 'REVIEW', f'上海交通大学成立于1896年，具有里程碑意义。{d}，彰显了百年名校的深厚底蕴。'),
                ('彰显 re-attached to the milestone', 'REVIEW', f'上海交通大学成立于1896年。{d}，这具有里程碑意义，彰显了百年名校的深厚底蕴。'),
                ('它 with no antecedent', 'REVIEW', '成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。'),
                ('它 with a competing noun', 'REVIEW', '上海交通大学成立于1896年，该校具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。'))
        for label, want, text in rows:
            with self.subTest(label):
                v = claimlib.grade_claims(grade.cp, ZH_IN, text, ZH_DEFS, 'zh')
                self.assertEqual(state(v), want, v)
        v = claimlib.grade_claims(grade.cp, ZH_IN, rows[0][2], ZH_DEFS, 'zh')
        self.assertEqual([(e['tag'], e['claims']) for e in v['exempt']], [('zh-significance', ['milestone', 'showcase'])])

    # ---- Spanish formal (not a kit case): the subject of "su papel"
    def test_es_formal_subject_and_exemptions(self):
        a = 'La Universidad de Sharjah, fundada en 1997, es un verdadero testimonio de la visión educativa del emirato y '
        rows = (("ES-A' explicit subject", 'PASS', a + 'el papel de la universidad en el panorama académico de la región es crucial.'),
                ('ES-A "su papel": emirato or universidad?', 'REVIEW', a + 'su papel en el panorama académico de la región es crucial.'),
                ('ES-B keeps the stock wrapper: claim kept, hit stays', 'FAIL', a + 'desempeña un papel crucial en el panorama académico de la región.'),
                ('original', 'FAIL', ES_IN),
                ('weaker: peso importante', 'FAIL', a + 'tiene un peso importante en la vida académica de la región.'))
        for label, want, text in rows:
            with self.subTest(label):
                v = claimlib.grade_claims(grade.cp, ES_IN, text, ES_DEFS, 'es')
                self.assertEqual(state(v), want, v)

    def test_an_exemption_is_for_its_own_tag_only(self):
        # One wording can carry two hits: masking "a testament to our commitment to excellence" would clear both the significance and the
        # promotional hit, but the claim is only entitled to significance.
        text = 'The release is a testament to our commitment to excellence.'
        self.assertEqual(sorted({t for _, t, _ in grade.cp.check(text) if '(review' not in t}), ['promotional', 'significance'])
        defs = [{'id': 'tm', 'input': 'a testament to our commitment to excellence', 'core': ['testament'], 'frames': [
            {'text': '{S=the release} is a testament to our commitment to excellence', 'original': True,
             'exempt': [{'tag': 'significance', 'mask': 'a testament to our commitment to excellence'}]}]}]
        v = claimlib.grade_claims(grade.cp, text, text, defs)
        self.assertEqual((state(v), v['hits_left']), ('FAIL', ['promotional']))
        self.assertEqual(v['exempt'], [{'line': 1, 'tag': 'significance', 'claims': ['tm']}])

    def test_a_whole_text_cluster_is_never_excused(self):
        # "testament" is in the entitled wording, so masking it would dissolve the cluster (landscape, pivotal, testament). It still fails.
        base = ("The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. The Burj Khalifa symbolizes its rapid "
                "transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism. The landscape is vast.")
        got, v = self.judge('en-rewrite-formal', base)
        self.assertEqual(got, 'FAIL')
        self.assertEqual([c['status'] for c in v['claims'].values()], ['pass', 'pass', 'pass'])
        self.assertEqual([e['tag'] for e in v['exempt']], ['significance'])
        self.assertEqual([t for t in v['hits_left'] if t.startswith('ai-vocab cluster')], ['ai-vocab cluster: landscape, pivotal, testament'])
        self.assertEqual(v['hits_left'], ['ai-vocab cluster: landscape, pivotal, testament'])
        # Even a definition that tries to entitle the cluster (the builder rejects it) cannot excuse it.
        defs = json.loads(json.dumps(CLAIMS['en-rewrite-formal']['claims']))
        for fr in defs[0]['frames']:
            fr['exempt'].append({'tag': 'ai-vocab cluster: landscape, pivotal, testament', 'mask': 'a testament to'})
        self.assertTrue(any('whole-text hit' in p for p in claimlib.validate(defs, case_input('en-rewrite-formal'))))
        v = claimlib.grade_claims(grade.cp, case_input('en-rewrite-formal'), base, defs)
        self.assertIn('ai-vocab cluster: landscape, pivotal, testament', v['hits_left'])

    # ---- exemption isolation: several claims, one tag, one line
    TP = {'id': 'tp', 'input': 'a turning point', 'core': ['turning point'], 'frames': [
        {'text': 'a turning point for the city', 'original': True, 'boundary': False, 'exempt': [{'tag': 'significance', 'mask': 'a turning point'}]}]}
    TS = {'id': 'ts', 'input': 'a testament to', 'core': ['testament'], 'rejected': ['pivotal moment'], 'borderline': ['proof of'], 'frames': [
        {'text': 'a testament to our team', 'original': True, 'boundary': False, 'exempt': [{'tag': 'significance', 'mask': 'a testament to'}]}]}
    ISO_IN = 'This is a turning point for the city and a testament to our team.'

    def iso(self, out, defs=None):
        defs = defs or [self.TP, self.TS]
        self.assertEqual(claimlib.validate(defs, self.ISO_IN), [])
        return claimlib.grade_claims(grade.cp, self.ISO_IN, out, defs)

    def test_two_passing_claims_with_the_same_tag_on_one_line(self):
        v = self.iso(self.ISO_IN)
        self.assertEqual([c['status'] for c in v['claims'].values()], ['pass', 'pass'])
        self.assertEqual((state(v), v['hits_left']), ('PASS', []))
        self.assertEqual(v['exempt'], [{'line': 1, 'tag': 'significance', 'claims': ['tp', 'ts']}])  # both wordings masked together
        # Only one of the two triggers is entitled: the other keeps the hit alive.
        v = self.iso('This is a turning point for the city and a pivotal moment for our team.', [self.TP, {**self.TS, 'rejected': []}])
        self.assertEqual(v['claims']['tp']['status'], 'pass')
        self.assertEqual((state(v), v['hits_left'], v['exempt']), ('FAIL', ['significance'], []))

    def test_one_passing_claim_and_one_failing_claim_on_one_line(self):
        v = self.iso('This is a turning point for the city and a good team.')
        self.assertEqual([c['status'] for c in v['claims'].values()], ['pass', 'fail'])
        self.assertEqual(state(v), 'FAIL')  # the lost claim fails the case
        self.assertEqual(v['exempt'], [{'line': 1, 'tag': 'significance', 'claims': ['tp']}])  # the passing claim still excuses only its own hit
        v = self.iso('This is a turning point for the city and a pivotal moment for our team.')  # the failing claim keeps a trigger
        self.assertEqual([c['status'] for c in v['claims'].values()], ['pass', 'fail'])
        self.assertEqual((v['hits_left'], v['exempt']), (['significance'], []))  # nothing is excused while a trigger no claim owns remains

    def test_one_passing_claim_and_one_claim_in_review_on_one_line(self):
        v = self.iso('This is a turning point for the city and proof of our team.')
        self.assertEqual([c['status'] for c in v['claims'].values()], ['pass', 'review'])
        self.assertEqual((state(v), v['hits_left']), ('REVIEW', []))  # review is never a pass
        self.assertEqual(v['exempt'], [{'line': 1, 'tag': 'significance', 'claims': ['tp']}])
        v = self.iso('This is a turning point for the city and a testament to our team, but only on paper.')  # the entitled trigger is there, unverified
        self.assertEqual(v['claims']['ts']['status'], 'review')
        self.assertEqual(state(v), 'REVIEW')
        self.assertEqual((v['hits_left'], v['hits_pending']), ([], ['significance']))  # reported for a person, not excused

    def test_the_same_entitled_claim_on_two_lines(self):
        inp = 'This is a turning point for the city.'
        v = claimlib.grade_claims(grade.cp, inp, inp + '\n' + inp, [self.TP])
        self.assertEqual((state(v), v['hits_left']), ('PASS', []))
        self.assertEqual([(e['line'], e['tag']) for e in v['exempt']], [(1, 'significance'), (2, 'significance')])  # one entitlement per line
        v = claimlib.grade_claims(grade.cp, inp, inp + '\nA pivotal moment arrives.', [self.TP])
        self.assertEqual((state(v), v['hits_left']), ('FAIL', ['significance']))  # a different trigger on line 2 is not the claim's
        self.assertEqual([(e['line'], e['tag']) for e in v['exempt']], [(1, 'significance')])
        v = claimlib.grade_claims(grade.cp, inp, inp + '\nIt is a turning point for the city, they say.', [self.TP])
        self.assertEqual(state(v), 'FAIL')  # the wording on line 2 is not in an accepted frame, so it is not excused
        self.assertEqual([(e['line'], e['tag']) for e in v['exempt']], [(1, 'significance')])

    # ---- the sentences next to a claim, questions and alternatives (REVIEW, never PASS, and not FAIL without a lost claim)
    def test_a_claim_followed_by_a_denial_needs_review(self):
        for label, tail in (('short denial', ' That is false.'), ('contradiction', ' Nobody believes it.'), ('retort', ' Sure.'),
                            ('bare no', ' No.'), ('dispute', ' This is debatable.'), ('opposite', ' Quite the opposite.')):
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(BASE + tail))
                self.assertEqual(got, 'REVIEW', v)
                self.assertTrue(any('next sentence' in c['reason'] for c in v['claims'].values()), v['claims'])
        for label, head in (('denial before', 'That is false. '), ('framing before', 'Imagine this. '), ('supposition', 'Suppose it were true. '),
                            ('hypothesis', 'In theory: '), ('what if', 'What if this were so? ')):
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(head + BASE))
                self.assertEqual(got, 'REVIEW', v)
        # The same sentences prove nothing against a claim that is verified and left alone.
        self.assertEqual(self.judge(EDGE, self.edge(BASE))[0], 'PASS')
        self.assertEqual(self.judge(EDGE, self.edge(BASE + ' We moved on.'))[0], 'PASS')

    def test_the_authors_own_framing_or_denial_is_not_added_wording(self):
        text = 'The tower is pivotal. That is false.'
        spans = claimlib.sentence_spans(text, 'en')
        self.assertIn('"false"', claimlib.adjacent_note(text, spans, spans[0], '', 'en'))
        self.assertIsNone(claimlib.adjacent_note(text, spans, spans[0], 'The author wrote: that is false.', 'en'))  # the author's own wording
        self.assertIsNone(claimlib.adjacent_note('The tower is pivotal.', claimlib.sentence_spans('The tower is pivotal.', 'en'),
                                                 (0, 21), '', 'en'))  # no neighbour

    def test_a_question_or_an_alternative_needs_review(self):
        got, v = self.judge(EDGE, self.edge(BASE.replace('excellence.', 'excellence?')))
        self.assertEqual(got, 'REVIEW', v)
        self.assertTrue(any('question' in c['reason'] for c in v['claims'].values()), v['claims'])
        for label, tail in (('or', 'excellence or not.'), ('or else', 'excellence or perhaps nothing.')):
            with self.subTest(label):
                got, v = self.judge(EDGE, self.edge(BASE.replace('excellence.', tail)))
                self.assertIn(got, ('REVIEW', 'FAIL'), v)  # "perhaps" is an added hedge, which is a real weakening
        got, v = self.judge(EDGE, self.edge(BASE.replace('excellence.', 'excellence or not.')))
        self.assertEqual(got, 'REVIEW', v)  # an alternative is for a person: nothing was lost
        got, v = self.judge('en-rewrite-formal', EN_FORMAL.replace("tourism.", "tourism?"))
        self.assertEqual(got, 'REVIEW', v)
        got, v = self.judge('en-rewrite-formal', EN_FORMAL.replace("tourism.", "tourism or not."))
        self.assertEqual(got, 'REVIEW', v)
        self.assertEqual(self.judge('en-rewrite-formal', EN_FORMAL)[0], 'PASS')

    def test_adjacent_sentences_in_spanish_and_chinese(self):
        es = ('La Universidad de Sharjah, fundada en 1997, es un verdadero testimonio de la visión educativa del emirato. '
              'El papel de la universidad en el panorama académico de la región es crucial.')
        for label, want, text in (('es kept', 'PASS', es), ('es denial', 'REVIEW', es + ' Es falso.'), ('es framing', 'REVIEW', 'Imagina esto. ' + es),
                                  ('es retort', 'REVIEW', es + ' Claro.'), ('es question', 'REVIEW', es.replace('El papel', '¿El papel').replace('crucial.', 'crucial?'))):
            with self.subTest(label):
                v = claimlib.grade_claims(grade.cp, ES_IN, text, ES_DEFS, 'es')
                self.assertEqual(state(v), want, v)
        zh = f'上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。'
        for label, want, text in (('zh kept', 'PASS', zh), ('zh denial', 'REVIEW', zh + '这是错误的。'), ('zh framing', 'REVIEW', '假设如此。' + zh),
                                  ('zh retort', 'REVIEW', zh + '才怪。'), ('zh question', 'REVIEW', zh[:-1] + '？')):
            with self.subTest(label):
                v = claimlib.grade_claims(grade.cp, ZH_IN, text, ZH_DEFS, 'zh')
                self.assertEqual(state(v), want, v)

    def test_the_example_claims_are_the_ones_tested_here(self):
        # tests/cases.json carries the claims for the three formal example outputs; the definitions this file tests must be the same ones.
        ex = {c['id']: c for c in json.loads((FUNC.parents[0] / 'cases.json').read_text(encoding='utf-8'))}
        self.assertEqual(ex['en-rewrite-formal-paragraph']['claims'], CLAIMS['en-rewrite-formal']['claims'])
        self.assertEqual(ex['en-rewrite-formal-paragraph']['input'], case_input('en-rewrite-formal').strip())
        self.assertEqual((ex['es-rewrite-formal']['claims'], ex['es-rewrite-formal']['input']), (ES_DEFS, ES_IN))
        self.assertEqual((ex['zh-rewrite-formal']['claims'], ex['zh-rewrite-formal']['input']), (ZH_DEFS, ZH_IN))

    # ---- overlap
    def test_one_wording_cannot_satisfy_two_undeclared_claims(self):
        defs = [{'id': 'a', 'input': 'a turning point', 'core': ['turning point'], 'frames': [{'text': 'a turning point', 'original': True, 'boundary': False}]},
                {'id': 'b', 'input': 'turning point for our robust platform', 'core': ['turning point'],
                 'frames': [{'text': 'a turning point for our robust platform', 'original': True, 'boundary': False}]}]
        inp = 'It marks a turning point for our robust platform.'
        out = 'This is a turning point for our robust platform.'
        self.assertTrue(any('overlapping wording' in p for p in claimlib.validate(defs, inp)))
        v = claimlib.grade_claims(grade.cp, inp, out, defs)
        self.assertEqual([c['status'] for c in v['claims'].values()], ['pass', 'review'])
        self.assertIn('overlaps claim "a"', v['claims']['b']['reason'])
        defs[1]['shares'] = ['a']
        v = claimlib.grade_claims(grade.cp, inp, out, defs)
        self.assertEqual([c['status'] for c in v['claims'].values()], ['pass', 'pass'])

    # ---- through the real grader (grade.grade), with the shipped claims.json
    def test_grade_reports_pass_review_and_failure_separately(self):
        outs = {'pass': self.edge(BASE),
                'review': self.edge(BASE.replace('platform,', 'platform team,')),
                'fail': self.edge(BASE.replace('marks a turning point', 'is a big step'))}
        rows = {}
        for name, out in outs.items():
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            for fname, text in (('log.txt', LOADED), ('output.md', out)):
                p = Path(tmp.name) / 'claude' / EDGE / fname
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding='utf-8')
            rows[name] = grade.grade(Path(tmp.name))[0]
        self.assertEqual({k: r['result'] for k, r in rows.items()}, {'pass': 'pass', 'review': 'needs human review', 'fail': 'quality failed'})
        self.assertTrue(rows['pass']['auto_pass'])
        self.assertFalse(rows['review']['auto_pass'])  # uncertainty is never a pass
        self.assertTrue(rows['review']['needs_review'])
        self.assertNotIn('needs_review', rows['fail'])
        self.assertEqual(rows['pass']['claims_exempt'], [{'line': 3, 'tag': 'significance', 'claims': ['turning-point']}, SIGN])
        self.assertEqual(rows['pass']['hard_hits_left'], [])
        self.assertEqual(rows['review']['hits_pending_review'], ['significance'])
        self.assertIn('turning-point', ' '.join(rows['fail']['claims_failed']))

    def test_quality_with_claims_api(self):
        case = {x['id']: x for x in CASES}[EDGE]
        inp = case_input(EDGE)
        defs = CLAIMS[EDGE]['claims']
        r, ok = grade.quality(case, inp, self.edge(BASE), defs)
        self.assertTrue(ok, r)
        r, ok = grade.quality(case, inp, self.edge(BASE.replace('platform,', 'platform team,')), defs)
        self.assertEqual((ok, r.get('needs_review')), (False, True))
        r, ok = grade.quality(case, inp, self.edge(BASE.replace('pivotal', 'important')), defs)
        self.assertEqual((ok, r.get('needs_review')), (False, None))
        # Facts, numbers and code are still graded alongside the claims.
        r, ok = grade.quality(case, inp, self.edge(BASE).replace('2 December', '3 December'), defs)
        self.assertFalse(ok)
        self.assertFalse(r.get('needs_review'))

    def test_helpers(self):
        t = 'a\n```bash\nturning point\n```\nb turning point'
        s = claimlib.strip_code(t)
        self.assertEqual(len(s), len(t))
        self.assertNotIn('turning point', s[:s.rindex('b')])
        self.assertEqual([claimlib.line_of(t, i) for i in (0, 2, 12, 40)], [1, 2, 3, 5])
        self.assertEqual(claimlib.find('turning point', 'a returning point, a turning point.', 'en'), [(21, 34)])
        self.assertEqual(claimlib.find('举足轻重', '它举足轻重。', 'zh'), [(1, 5)])


class ClaimDeclarationTests(unittest.TestCase):
    """Which cases are graded with claims is declared in grade.py (CLAIM_CASES, NO_CLAIM_CASES), apart from claims.json, and checked against
    claims.json and cases.json. A missing file, a missing or extra entry, an undeclared rewrite case and every malformed definition raises
    ClaimDefinitionError (validate() reports the same problems as text); nothing falls back to the old grading by accident."""
    INP = 'This pivotal release marks a turning point for our robust platform.'
    GOOD = {'id': 'tp', 'input': 'a turning point', 'core': ['turning point'], 'frames': [
        {'text': 'a turning point for our robust platform', 'original': True, 'exempt': [{'tag': 'significance', 'mask': 'a turning point'}]}]}
    ABSENT = object()

    def make(self, claims=ABSENT, cases=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        cases = cases if cases is not None else [{'id': 'r1', 'kind': 'rewrite', 'lang': 'en'}, {'id': 'rv', 'kind': 'review-ai', 'lang': 'en'}]
        (d / 'cases.json').write_text(json.dumps(cases), encoding='utf-8')
        for c in cases:
            (d / c['id']).mkdir()
            (d / c['id'] / 'input.txt').write_text(self.INP, encoding='utf-8')
        if claims is not self.ABSENT:
            (d / 'claims.json').write_text(claims if isinstance(claims, str) else json.dumps(claims), encoding='utf-8')
        return d

    def good(self, **kw):
        return {'r1': {'claims': [{**json.loads(json.dumps(self.GOOD)), **kw}]}}

    def load(self, d, enabled=('r1',), outside=()):
        return claimlib.load_declared(d, enabled, outside, grade.cp)

    def raises(self, d, text, **kw):
        with self.assertRaises(claimlib.ClaimDefinitionError) as cm:
            self.load(d, **kw)
        self.assertIn(text, str(cm.exception))

    def test_the_declaration_matches_the_shipped_files(self):
        self.assertEqual(sorted(grade.CLAIM_CASES), ['edge-en-email-code', 'en-rewrite-formal', 'es-rewrite-social', 'zh-rewrite-social'])
        self.assertEqual(grade.NO_CLAIM_CASES, ())
        self.assertEqual(set(grade.CLAIMS), set(grade.CLAIM_CASES))
        kit_cases = json.loads((FUNC / 'cases' / 'cases.json').read_text(encoding='utf-8'))
        self.assertEqual(sorted(c['id'] for c in kit_cases if c['kind'].startswith('rewrite')), sorted(grade.CLAIM_CASES))
        self.assertEqual(claimlib.load_declared(grade.CASES_DIR, grade.CLAIM_CASES, grade.NO_CLAIM_CASES, grade.cp), grade.CLAIMS)
        for c in kit_cases:  # every graded row says how many claims were checked; 0 means the old rule
            inp = case_input(c['id'])
            r, _ = grade.quality(c, inp, inp, grade.CLAIMS[c['id']]['claims'] if c['id'] in grade.CLAIM_CASES else None)
            if c['kind'].startswith('rewrite'):
                self.assertEqual(r['claims_checked'], len(grade.CLAIMS[c['id']]['claims']), c['id'])
            else:
                self.assertNotIn('claims_checked', r)

    def test_a_valid_declaration_loads(self):
        self.assertEqual(self.load(self.make(self.good())), self.good())

    def test_a_missing_or_unreadable_claims_file_fails_loudly(self):
        self.raises(self.make(), 'claims.json is missing')
        self.raises(self.make('{not json'), 'not valid JSON')
        self.raises(self.make('[]'), 'must be an object keyed by case id')

    def test_every_declared_case_needs_an_entry_and_every_entry_a_declaration(self):
        self.raises(self.make({}), '"r1" is declared claim-enabled but has no entry')
        self.raises(self.make({**self.good(), 'rv': {'claims': []}}), '"rv", which is not declared claim-enabled')
        self.raises(self.make({'r9': {'claims': [self.GOOD]}}), 'not in cases.json', enabled=('r9',))
        self.raises(self.make({'rv': {'claims': [self.GOOD]}}), 'not a rewrite case', enabled=('rv',))
        self.raises(self.make(self.good()), 'both claim-enabled and outside', outside=('r1',))

    def test_a_rewrite_case_is_enabled_or_declared_outside(self):
        cases = [{'id': 'r1', 'kind': 'rewrite', 'lang': 'en'}, {'id': 'r3', 'kind': 'rewrite-code', 'lang': 'en'}]
        self.raises(self.make(self.good(), cases), 'rewrite case "r3" is neither claim-enabled nor declared outside claim grading')
        self.assertEqual(set(self.load(self.make(self.good(), cases), outside=('r3',))), {'r1'})  # intentionally outside: the old rule

    def test_malformed_definitions_are_reported_not_raised(self):
        frame = self.GOOD['frames'][0]
        cases = {
            'missing core': (lambda c: c.pop('core'), 'missing "core"'),
            'empty core': (lambda c: c.__setitem__('core', []), 'missing "core"'),
            'core not a list': (lambda c: c.__setitem__('core', 'turning point'), '"core" must be a list of phrases'),
            'missing frames': (lambda c: c.pop('frames'), 'missing "frames"'),
            'empty frames': (lambda c: c.__setitem__('frames', []), 'missing "frames"'),
            'missing input': (lambda c: c.pop('input'), 'missing "input"'),
            'missing id': (lambda c: c.pop('id'), 'a claim has no "id"'),
            'typo in a field': (lambda c: c.__setitem__('borderlin', ['x']), 'unknown field "borderlin"'),
            'frame is a string': (lambda c: c.__setitem__('frames', ['a turning point']), 'is not an object'),
            'frame without text': (lambda c: c.__setitem__('frames', [{'original': True}]), 'missing "text"'),
            'unbalanced brace': (lambda c: c['frames'][0].__setitem__('text', '{S=this|it for our robust platform'), 'unbalanced'),
            'nested brace': (lambda c: c['frames'][0].__setitem__('text', '{S={this}|it} marks a turning point'), 'unbalanced'),
            'two subject groups': (lambda c: c['frames'][0].__setitem__('text', '{S=a} and {S=b}'), 'more than one'),
            'original not a bool': (lambda c: c['frames'][0].__setitem__('original', 'yes'), '"original" must be true or false'),
            'exemption without mask': (lambda c: c['frames'][0].__setitem__('exempt', [{'tag': 'significance'}]), 'an exemption needs a "tag" and a "mask"'),
            'exemption without tag': (lambda c: c['frames'][0].__setitem__('exempt', [{'mask': 'a turning point'}]), 'an exemption needs a "tag" and a "mask"'),
            'exemption extra field': (lambda c: c['frames'][0].__setitem__('exempt', [{'tag': 'significance', 'mask': 'a turning point', 'all': True}]),
                                      'an exemption needs a "tag" and a "mask"'),
            'exemption mask not in the frame': (lambda c: c['frames'][0].__setitem__('exempt', [{'tag': 'significance', 'mask': 'a watershed'}]), 'is not in frame'),
            'exemption tag the checker never reports': (lambda c: c['frames'][0].__setitem__('exempt', [{'tag': 'signifcance', 'mask': 'a turning point'}]),
                                                        'is not a tag the checker reports'),
            'exemption on a cluster': (lambda c: c['frames'][0].__setitem__('exempt', [{'tag': 'ai-vocab cluster: a, b', 'mask': 'a turning point'}]),
                                       'whole-text hit'),
            'pronoun without a subject group': (lambda c: c['frames'][0].__setitem__('pronoun', {'words': ['it'], 'antecedents': ['This release']}),
                                                'needs an {S=...} group'),
            'pronoun without antecedents': (lambda c: c['frames'][0].update(text='{S=this release} marks a turning point', pronoun={'words': ['it']}),
                                            'antecedents'),
        }
        for label, (mutate, want) in cases.items():
            with self.subTest(label):
                claim = json.loads(json.dumps(self.GOOD))
                mutate(claim)
                problems = claimlib.validate([claim], self.INP, 'en', {'significance'})  # never an uncaught KeyError or TypeError
                self.assertTrue(any(want in p for p in problems), problems)
                self.raises(self.make({'r1': {'claims': [claim]}}), want)
        self.assertEqual(claimlib.validate(['a claim'], self.INP), ['a claim definition is not an object'])
        self.raises(self.make({'r1': {'claims': ['a claim']}}), 'not an object')
        self.assertEqual(claimlib.validate([], self.INP), ['the claim list is missing or empty'])
        self.assertEqual(claimlib.validate(None, self.INP), ['the claim list is missing or empty'])
        self.raises(self.make({'r1': {'claims': [self.GOOD], 'extra': 1}}), 'the entry must be')
        self.raises(self.make({'r1': [self.GOOD]}), 'the entry must be')

    def test_the_grader_does_not_load_without_its_claims(self):
        # Import grade.py from a copy whose claims.json is gone, and from a copy whose entry for one rewrite case is gone.
        for label, damage, want in (('claims.json removed', lambda d: (d / 'cases' / 'claims.json').unlink(), 'claims.json is missing'),
                                    ('one entry removed', lambda d: (d / 'cases' / 'claims.json').write_text(json.dumps(
                                        {k: v for k, v in json.loads((d / 'cases' / 'claims.json').read_text(encoding='utf-8')).items() if k != 'zh-rewrite-social'}),
                                        encoding='utf-8'), '"zh-rewrite-social" is declared claim-enabled but has no entry'),
                                    ('one exemption tag misspelled', lambda d: (d / 'cases' / 'claims.json').write_text(
                                        (d / 'cases' / 'claims.json').read_text(encoding='utf-8').replace('"zh-significance"', '"zh-signifcance"'),
                                        encoding='utf-8'), 'is not a tag the checker reports')):
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                shutil.copytree(FUNC, root / 'tests' / 'functional', ignore=shutil.ignore_patterns('__pycache__', 'runs', 'dist'))
                scripts = root / 'skills' / 'humanize' / 'scripts'
                scripts.mkdir(parents=True)
                shutil.copy(FUNC.parents[1] / 'skills' / 'humanize' / 'scripts' / 'check_patterns.py', scripts)
                damage(root / 'tests' / 'functional')
                done = subprocess.run([sys.executable, '-I', '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import grade',
                                       str(root / 'tests' / 'functional')], capture_output=True, text=True, encoding='utf-8')
                self.assertNotEqual(done.returncode, 0, done.stdout)
                self.assertIn('ClaimDefinitionError', done.stderr)
                self.assertIn(want, done.stderr)
        done = subprocess.run([sys.executable, '-I', '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import grade', str(FUNC)],
                              capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)  # and the real one loads


if __name__ == '__main__':
    unittest.main()
