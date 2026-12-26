# Shared code for the Humanize functional test kit. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Used by run_tests.py (on the test machine) and grade.py (afterwards). Settings live in kit.json.
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / 'kit.json').read_text(encoding='utf-8'))
AGENTS = CONFIG['agents']
MODES = ('auto', 'named')  # every agent
SINGLE_AGENT_MODES = ('skill-tool',)  # only agents with a kit.json skill_tool entry (Claude Code)
ALL_MODES = MODES + SINGLE_AGENT_MODES

LIMIT = re.compile(CONFIG['limit_pattern'], re.I)
AUTH = re.compile(CONFIG['auth_pattern'], re.I)
BLOCKED = re.compile(CONFIG['limit_pattern'] + '|' + CONFIG['auth_pattern'], re.I)
PERMISSION = re.compile(CONFIG['permission_pattern'], re.I)
SECRETS = [re.compile(p) for p in CONFIG['secret_patterns']]

LOADED, NOT_LOADED, UNKNOWN = 'loaded', 'not loaded', 'unknown'

# Columns of review-sheet.csv, filled in by hand after each run.
SHEET_FIELDS = ['agent', 'mode', 'case', 'kind', 'load_status', 'auto_result', 'facts_kept (y/n)',
                'meaning_changed (y/n)', 'naturalness (1-5)', 'false_alarms (review-human: phrases wrongly flagged)',
                'missed_signs (review-ai: expected phrases not flagged)', 'format_follows_skill (y/n)', 'notes']


# ---------- prompts and commands ----------

def supports(agent, mode):
    """skill-tool mode needs a skill_tool entry in kit.json (only Claude Code has a Skill tool to call)."""
    return mode != 'skill-tool' or 'skill_tool' in AGENTS[agent]


def build_prompt(agent, mode, prompt):
    """The exact text sent to the agent. auto: the case prompt unchanged. named: the agent's
    documented way of calling the skill (for Gemini CLI a plain request, labelled as such).
    skill-tool: kit.json's instruction to call the Skill tool for the exact skill, then the case prompt."""
    if mode not in ALL_MODES:
        raise ValueError(f'unknown mode {mode!r}')
    prompt = prompt.strip()
    if mode == 'auto':
        return prompt
    if mode == 'skill-tool':
        if not supports(agent, mode):
            raise ValueError(f'{agent} has no skill_tool entry in kit.json')
        st = AGENTS[agent]['skill_tool']
        return st['instruction'].replace('{skill}', st['skill']) + prompt
    return AGENTS[agent]['named']['prefix'] + prompt


def invocation(agent, mode):
    """How the skill was asked for, in words, for the results."""
    if mode == 'auto':
        return 'none (the agent decides)'
    if mode == 'skill-tool':
        return AGENTS[agent]['skill_tool']['method']
    return AGENTS[agent]['named']['method']


def plugin_dir(run_dir):
    """A plugin folder inside the run: .claude-plugin/plugin.json plus skills/humanize/. Claude Code loads it
    with --plugin-dir for that session only, as the plugin "humanize", so the skill is /humanize:humanize."""
    return Path(run_dir) / 'plugin'


def _fill(text, wd, home, kit, run_dir):
    return (text.replace('{plugin_dir}', str(plugin_dir(run_dir))).replace('{wd}', str(wd))
            .replace('{kit}', str(kit)))


def skill_dir(agent, home, run_dir):
    """The copy of Humanize this agent uses: kit.json skill_dir, under the run folder ({plugin_dir}) or the home folder."""
    rel = AGENTS[agent]['skill_dir']
    if rel.startswith('{plugin_dir}'):
        return Path(os.path.normpath(_fill(rel, '', home, '', run_dir)))
    return Path(home) / rel


def build_args(agent, prompt, wd, home, kit, run_dir):
    """Arguments after the agent's executable. Placeholders are replaced per argument, so the
    prompt is always one argument and never parsed by a shell. A whole-path argument is normalised
    to the platform's separators."""
    sdir = str(skill_dir(agent, home, run_dir))
    out = []
    for a in AGENTS[agent]['args']:
        if a == '{prompt}':
            out.append(prompt)
            continue
        filled = _fill(a, wd, home, kit, run_dir).replace('{skill_dir}', sdir)
        whole_path = a.startswith(('{wd}', '{kit}', '{plugin_dir}', '{skill_dir}'))
        out.append(os.path.normpath(filled) if whole_path else filled)
    return out


def build_env(agent, base_env):
    env = dict(base_env)
    env.update(AGENTS[agent].get('env', {}))
    return env


# ---------- run folders ----------

def new_run_dir(runs, stamp, mode):
    """runs/<stamp>-<mode>, or with -2, -3 ... if that already exists. Never reuses a folder."""
    runs = Path(runs)
    runs.mkdir(parents=True, exist_ok=True)
    name = f'{stamp}-{mode}'
    d, n = runs / name, 2
    while d.exists() or (runs / (d.name + '.zip')).exists():
        d, n = runs / f'{name}-{n}', n + 1
    d.mkdir()
    return d


# ---------- logs ----------

def scrub(text):
    """Replace anything that looks like a key, token, password or e-mail address. Returns (text, count)."""
    total = 0
    for rx in SECRETS:
        if rx.groups >= 2:
            text, n = rx.subn(lambda m: m.group(1) + '[REDACTED]' + m.group(2), text)
        else:
            text, n = rx.subn('[REDACTED]', text)
        total += n
    return text, total


def blocked_reason(text):
    m = LIMIT.search(text)
    if m:
        return 'usage limit', m.group(0)
    m = AUTH.search(text)
    if m:
        return 'sign-in', m.group(0)
    return None, None


def permission_denials(text):
    return sorted({m.group(0).lower() for m in PERMISSION.finditer(text)})


def json_events(text):
    events = []
    for line in text.splitlines():
        line = line.strip().lstrip('﻿')
        if line.startswith('{'):
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
    return events


def _walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def skill_marker(skill_md_text):
    """The first sentence of the skill's instructions (after the frontmatter). It is not part of the
    description that agents list, so it only appears in a log once the skill's text has been loaded."""
    body = skill_md_text.split('---', 2)[2] if skill_md_text.startswith('---') else skill_md_text
    first = next(l.strip() for l in body.splitlines() if l.strip() and not l.startswith('#'))
    return first.split('. ')[0].rstrip('.')


def extract_model(text, extra=()):
    keys = ('model', 'modelID', 'modelId', 'model_id')
    for src in (text, *extra):
        for e in json_events(src) if isinstance(src, str) else [src]:
            for o in _walk(e):
                for k in keys:
                    v = o.get(k)
                    if isinstance(v, str) and v.strip():
                        return v.strip()
                for k in ('models', 'modelUsage', 'model_usage'):
                    v = o.get(k)
                    if isinstance(v, dict) and v:
                        return ', '.join(sorted(v))
    return ''


def init_event(log):
    for e in json_events(log):
        if e.get('type') == 'system' and e.get('subtype') == 'init':
            return e
    return None


def discovered(agent, log):
    """Whether the agent listed Humanize before doing anything: True, False, or None when the agent's log can't
    say (no required_skill in kit.json, or no init event). Only Claude Code's stream-json init event lists skills."""
    need = AGENTS.get(agent, {}).get('required_skill')
    init = init_event(log) if need else None
    if not need or init is None or ('skills' not in init and 'slash_commands' not in init):
        return None
    return need in (init.get('skills') or []) or need in (init.get('slash_commands') or [])


def _claude_skill_call(events):
    for e in events:
        for o in _walk(e):
            if o.get('type') == 'tool_use' and o.get('name') == 'Skill':
                inp = o.get('input') or {}
                if str(inp.get('skill', '')).split(':')[-1] == 'humanize':
                    return True
    return False


def _norm(path):
    return re.sub(r'[\\/]+', '/', str(path)).rstrip('/').lower()


def skill_tool_evidence(log, skill, marker, expected_base=None):
    """What a Claude Code stream-json log shows about a Skill tool call for `skill` (for example humanize:humanize).
    A real call leaves, in order: an assistant tool_use named Skill with input {"skill": ...}; a user tool_result
    for that tool_use id ("Launching skill: ..."); then a user text message with "Base directory for this skill: ..."
    and the skill's own instructions (marker). Fields:
      skills_called      every skill name passed to the Skill tool, in order
      exact_call         the Skill tool was called with exactly `skill`
      call_succeeded     its tool_result is not an error (tool_use_result.success when present)
      instructions       the skill's text (marker) arrived in a user message after that result
      base_dir           the "Base directory for this skill" line; base_dir_ok: it is expected_base (when given)
      read_before_call   input.txt was read before the call; writes_after: output.md written only after the text
    direct is True only when exact_call, call_succeeded, instructions, base_dir_ok and writes_after all hold."""
    ev = dict(skills_called=[], exact_call=False, call_succeeded=False, instructions=False, base_dir='',
              base_dir_ok=None, read_before_call=False, writes_after=False, output_writes=0, direct=False)
    events = json_events(log)
    call_id, call_at, text_at, result_at = None, None, None, None
    reads, writes = [], []
    for i, e in enumerate(events):
        msg = e.get('message')
        msg = msg if isinstance(msg, dict) else {}  # system events carry plain text here
        content = msg.get('content') if isinstance(msg.get('content'), list) else []
        for o in content:
            if not isinstance(o, dict):
                continue
            if e.get('type') == 'assistant' and o.get('type') == 'tool_use':
                inp = o.get('input') or {}
                if o.get('name') == 'Skill':
                    name = str(inp.get('skill', ''))
                    ev['skills_called'].append(name)
                    if name == skill and call_id is None:
                        call_id, call_at = o.get('id'), i
                path = str(inp.get('file_path', ''))
                if o.get('name') == 'Read' and _norm(path).endswith('/input.txt'):
                    reads.append(i)
                if o.get('name') in ('Write', 'Edit') and _norm(path).endswith('/output.md'):
                    writes.append(i)
            if e.get('type') == 'user' and o.get('type') == 'tool_result' and call_id and o.get('tool_use_id') == call_id:
                tur = e.get('tool_use_result')
                ok = not o.get('is_error') and (not isinstance(tur, dict) or tur.get('success', True) is not False)
                ev['call_succeeded'] = bool(ok)
                result_at = i
            if (e.get('type') == 'user' and o.get('type') == 'text' and result_at is not None and text_at is None
                    and marker and marker in str(o.get('text', ''))):
                text_at = i
                m = re.search(r'Base directory for this skill:\s*(.+)', str(o.get('text', '')))
                ev['base_dir'] = m.group(1).strip() if m else ''
    ev['exact_call'] = call_id is not None
    ev['instructions'] = text_at is not None
    if expected_base is not None:
        ev['base_dir_ok'] = bool(ev['base_dir']) and _norm(ev['base_dir']) == _norm(expected_base)
    ev['read_before_call'] = bool(reads) and call_at is not None and min(reads) < call_at
    ev['output_writes'] = len(writes)
    ev['writes_after'] = bool(writes) and text_at is not None and min(writes) > text_at
    ev['direct'] = bool(ev['exact_call'] and ev['call_succeeded'] and ev['instructions']
                        and ev['base_dir_ok'] is not False and ev['writes_after'])
    return ev


def indirect_signs(log):
    """Hints that the skill's instructions were in context, without its text in the log: a tool call into the
    skill's own folder, or the answer mentioning its pattern checker. Never enough on its own to call it loaded."""
    signs = []
    for e in json_events(log):
        for o in _walk(e):
            if o.get('type') == 'tool_use' and re.search(r'skills[\\/]+humanize', json.dumps(o.get('input', {}))):
                signs.append(f"{o.get('name')} call into skills/humanize")
            if o.get('type') == 'text' and re.search(r'check_patterns|pattern checker', str(o.get('text', '')), re.I):
                signs.append('answer mentions the pattern checker')
    return sorted(set(signs))


def detect_load(agent, log, extra_logs='', marker=None, slash_invoked=False, skill_tool=None):
    """Returns (status, evidence). status is 'loaded', 'not loaded' or 'unknown'.
    Only positive evidence counts as loaded; a good answer is never taken as evidence. 'not loaded'
    is given only for agents whose logs have been checked (calibrated) and only for a finished log.
    skill_tool: the evidence dict from skill_tool_evidence (skill-tool mode). Then only a successful Skill call
    for the exact skill whose result brought the skill's instructions into the log counts as loaded."""
    text = log + '\n' + extra_logs
    cfg = AGENTS.get(agent, {})
    kind, what = blocked_reason(text)
    if not log.strip():
        return UNKNOWN, 'empty log'
    if skill_tool is not None:
        ev = skill_tool
        if ev['exact_call'] and ev['call_succeeded'] and ev['instructions']:
            where = f" from {ev['base_dir']}" if ev['base_dir'] else ''
            return LOADED, f"Skill tool call for {cfg.get('skill_tool', {}).get('skill', 'the skill')} returned its instructions{where}"
        if kind:
            return UNKNOWN, f'run blocked ({kind}: {what})'
        types = {(e.get('type'), e.get('subtype')) for e in json_events(log)}
        if not (('system', 'init') in types and any(t == 'result' for t, _ in types)):
            return UNKNOWN, 'log incomplete (no init or result event)'
        if not ev['skills_called']:
            why = 'no Skill tool call'
        elif not ev['exact_call']:
            why = f"Skill tool called with {', '.join(ev['skills_called'])}, not the required skill"
        elif not ev['call_succeeded']:
            why = 'the Skill tool call failed'
        else:
            why = "the Skill tool call returned no skill instructions"
        return NOT_LOADED, why
    if marker and marker in text:
        return LOADED, "the skill's instructions appear in the log"
    events = json_events(log)
    if agent == 'claude' and _claude_skill_call(events):
        return LOADED, 'Skill tool call for humanize'
    if kind:
        return UNKNOWN, f'run blocked ({kind}: {what})'
    req = cfg.get('request_pattern')
    if req and re.search(req, text):
        return UNKNOWN, 'the agent asked for the skill, but the log does not show it loaded'
    if slash_invoked and discovered(agent, log):
        # Claude Code does not echo a /plugin:skill prompt's expansion in stream-json, so a finished log without the
        # skill's text can't show it was not loaded. Report what there is, but never call it loaded.
        signs = indirect_signs(log)
        return UNKNOWN, ('the prompt called the listed skill by name, but the log does not show its instructions'
                         + (f'; indirect signs: {", ".join(signs)}' if signs else '; no indirect signs'))
    if cfg.get('load_detection', {}).get('calibrated'):
        types = {(e.get('type'), e.get('subtype')) for e in events}
        if ('system', 'init') in types and any(t == 'result' for t, _ in types):
            return NOT_LOADED, 'finished log with no Skill call and no skill text'
        return UNKNOWN, 'log incomplete (no init or result event)'
    return UNKNOWN, 'no load evidence, and detection for this agent is not calibrated yet'


# ---------- output format (observed, not graded) ----------

def format_notes(out):
    lines = out.splitlines()
    notes = {
        'headings': sum(1 for l in lines if re.match(r'\s{0,3}#{1,6}\s', l)),
        'bold': len(re.findall(r'\*\*[^*\n]+\*\*', out)),
        'table_rows': sum(1 for l in lines if re.match(r'\s*\|.*\|\s*$', l)),
        'bullets': sum(1 for l in lines if re.match(r'\s*([-*+]|\d+[.)])\s', l)),
    }
    return notes
