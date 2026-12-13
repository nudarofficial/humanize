# Tests for the functional test kit: runner, grader and shared settings. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Agents are replaced by small local fake CLIs; nothing here starts a real agent or uses a network.
import datetime
import hashlib
import importlib.util
import json
import os
import re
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

    def _run(self, files, run_json=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for rel, text in files.items():
            p = Path(tmp.name) / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')
        if run_json:
            (Path(tmp.name) / 'run.json').write_text(json.dumps(run_json), encoding='utf-8')
        return {(r['agent'], r['case']): r for r in grade.grade(Path(tmp.name))}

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
        })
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
        }, run_json={'mode': 'named', 'skill_marker': MARKER})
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
        }, run_json={'mode': 'named', 'skill_marker': MARKER})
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
        rows = self._run(files, run_json={'mode': 'skill-tool', 'skill_marker': MARKER})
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
Path('output.md').write_text('The Burj Khalifa in Dubai is 828 metres tall, opened in 2010, and gets millions of visitors.', encoding='utf-8')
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
        self.assertEqual(rows['claude', 'en-rewrite-formal']['result'], 'pass')
        self.assertEqual(rows['claude', 'en-rewrite-formal']['mode'], 'skill-tool')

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
        clean = clean.replace('I hope this helps! ', '')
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


if __name__ == '__main__':
    unittest.main()
