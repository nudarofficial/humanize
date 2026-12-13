# Humanize functional tests: runner. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Installs the skill, gives each installed agent CLI the 10 real text tasks in cases/, and saves every
# prompt, answer, log and status under runs/<date-time>-<mode>/. Earlier runs are never changed.
#
#   py run_tests.py --mode auto            the agent decides whether to load Humanize
#   py run_tests.py --mode named           Humanize is asked for by name (see kit.json for each agent)
#   py run_tests.py --mode skill-tool      Claude Code only: the prompt asks for an explicit Skill tool call
#   options: --agents claude,codex  --cases en-review-ai,zh-review-ai  --skip-install  --timeout 420
#            --dry-run   print what would run, write nothing, start no agent
#
# Outside this folder it only touches the skill folders in kit.json, never ~/.claude (older Humanize copies are
# moved into backup/<run>/, then the skill is copied to ~/.agents/skills/humanize; Claude Code gets a copy inside
# the run folder, runs/<run>/plugin, loaded as a plugin). It reads no credentials; each agent uses its own sign-in, and each run
# counts against that account's usage. Logs are scrubbed of anything that looks like a key or token.
import argparse
import csv
import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402

SUMMARY_FIELDS = ['agent', 'agent_version', 'model', 'mode', 'invocation', 'case', 'status', 'blocked',
                  'exit_code', 'seconds', 'output', 'discovered', 'load_status', 'load_evidence', 'skill_tool_direct',
                  'skill_tool_calls', 'permission_denials',
                  'skill_folder_changed', 'redactions']


# ---------- launching ----------

def parse_cmd_shim(text, folder):
    """npm installs agents on Windows as .cmd launchers. Rather than running them through cmd.exe (which
    would re-parse the prompt), read the target from the launcher and run it directly."""
    m = re.search(r'"%_prog%"\s+"%dp0%\\([^"]+)"', text)
    if m:
        node = Path(folder) / 'node.exe'
        node = str(node) if node.exists() else shutil.which('node')
        if not node:
            return None, 'launch error: node not found'
        return [node, str(Path(folder) / m.group(1))], None
    m = re.search(r'"%dp0%\\([^"]+\.exe)"', text, re.I)
    if m:
        return [str(Path(folder) / m.group(1))], None
    return None, 'launch error: could not read the npm launcher'


def resolve(name):
    p = shutil.which(name)
    if not p:
        return None, 'not installed'
    if os.name == 'nt' and p.lower().endswith(('.cmd', '.bat')):
        return parse_cmd_shim(Path(p).read_text(encoding='utf-8', errors='replace'), Path(p).parent)
    return [p], None


def _kill(p):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
    else:
        import signal
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            p.kill()


def run_proc(cmd, cwd, env, timeout, required_skill=None):
    """Run one case. Returns (output, exit code, timed out, stopped reason). With required_skill (Claude Code), the
    output is read as it arrives and the run is stopped at the init event if that skill is not listed, so a case
    can't go on without Humanize."""
    kw = dict(cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if os.name == 'nt':
        kw['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw['start_new_session'] = True
    try:
        p = subprocess.Popen(cmd, **kw)
    except OSError as e:
        return f'launch error: {e}', None, False, None
    chunks, stop = [], []

    def reader():
        for raw in iter(p.stdout.readline, b''):
            chunks.append(raw)
            if required_skill and not stop:
                line = raw.decode('utf-8', 'replace').strip()
                if line.startswith('{') and '"subtype":"init"' in line.replace(' ', ''):
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    if e.get('type') == 'system' and e.get('subtype') == 'init':
                        listed = (e.get('skills') or []) + (e.get('slash_commands') or [])
                        if required_skill not in listed:
                            stop.append(f'{required_skill} not listed by the agent')
                            _kill(p)
        p.stdout.close()

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    t0, timed_out = time.time(), False
    while p.poll() is None:
        if time.time() - t0 > timeout:
            timed_out = True
            _kill(p)
            break
        time.sleep(0.2)
    p.wait()
    t.join(10)
    out = b''.join(chunks).decode('utf-8', 'replace')
    return out, (None if timed_out or stop else p.returncode), timed_out, (stop[0] if stop else None)


def first_line(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)
        text = (r.stdout or r.stderr).decode('utf-8', 'replace').strip()
        return kit.scrub(text.splitlines()[0] if text else '')[0]
    except (OSError, subprocess.SubprocessError) as e:
        return f'error: {e}'


def tool_versions():
    v = {'os': platform.platform(), 'python': platform.python_version()}
    node = shutil.which('node')
    v['node'] = first_line([node, '--version']) if node else 'not found'
    npm = shutil.which('npm')
    v['npm'] = (first_line(['cmd', '/c', 'npm', '--version'] if os.name == 'nt' else [npm, '--version'])
                if npm else 'not found')
    return v


# ---------- skill install ----------

def tree_hash(folder):
    h = hashlib.sha256()
    folder = Path(folder)
    if not folder.exists():
        return ''
    for p in sorted(folder.rglob('*')):
        if p.is_file():
            h.update(p.relative_to(folder).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def install(pkg, home, backup, note):
    """Install into ~/.agents/skills/humanize (Codex, Copilot CLI, Gemini CLI, OpenCode). Older Humanize copies in
    the other agents' skill folders are moved into backup/<run>/ first. ~/.claude/skills is never touched:
    Claude Code uses the run's own plugin folder (see plugin_dir in kit.py)."""
    for rel in kit.CONFIG['skill_dirs']:
        if rel == '.claude/skills':
            continue
        p = Path(home) / rel / 'humanize'
        if p.exists():
            backup.mkdir(parents=True, exist_ok=True)
            dest = backup / (rel.replace('/', '_') + '_humanize')
            shutil.move(str(p), str(dest))
            note.append(f'moved older copy: {p} -> {dest}')
    d = Path(home) / '.agents/skills'
    d.mkdir(parents=True, exist_ok=True)
    shutil.copytree(pkg / 'skill', d / 'humanize')
    note.append(f'installed: {d / "humanize"}')


def make_plugin_dir(pkg, dest):
    """Humanize as a Claude Code plugin: .claude-plugin/ (plugin.json, icon) and skills/humanize/, nothing else."""
    shutil.copytree(pkg / 'plugin' / '.claude-plugin', Path(dest) / '.claude-plugin')
    shutil.copytree(pkg / 'skill', Path(dest) / 'skills' / 'humanize')
    return Path(dest)


def installed_skills(home):
    found = {}
    for rel in kit.CONFIG['skill_dirs']:
        d = Path(home) / rel
        if d.is_dir():
            found[rel] = sorted(p.name for p in d.iterdir() if (p / 'SKILL.md').exists())
    return found


# ---------- main ----------

def main(argv=None, base=None, home=None, now=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description='Humanize functional tests')
    ap.add_argument('--mode', choices=kit.ALL_MODES, default='auto')
    ap.add_argument('--agents', default=','.join(kit.AGENTS))
    ap.add_argument('--cases', default='')
    ap.add_argument('--skip-install', action='store_true')
    ap.add_argument('--timeout', type=int, default=420)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)
    base = Path(base or Path(__file__).resolve().parent)
    home = Path(home or Path.home())
    agents = [x.strip() for x in a.agents.split(',') if x.strip()]
    unknown = [x for x in agents if x not in kit.AGENTS]
    if unknown:
        ap.error(f'unknown agent(s): {", ".join(unknown)}')
    unsupported = [x for x in agents if not kit.supports(x, a.mode)]
    if unsupported:
        ap.error(f'mode {a.mode} is only for agents with a Skill tool (kit.json skill_tool); not: {", ".join(unsupported)}')

    zpath = base / 'humanize-tests.zip'
    with zipfile.ZipFile(zpath) as z:
        cases = json.loads(z.read('cases/cases.json').decode('utf-8'))
        skill_md = z.read('skill/SKILL.md').decode('utf-8')
    if a.cases:
        want = [x.strip() for x in a.cases.split(',') if x.strip()]
        missing = sorted(set(want) - {c['id'] for c in cases})
        if missing:
            ap.error(f'unknown case(s): {", ".join(missing)}')
        cases = [c for c in cases if c['id'] in want]
    marker = kit.skill_marker(skill_md)
    version = (re.search(r'version:\s*"?([\w.]+)', skill_md) or [None, '?'])[1]
    stamp = (now or datetime.datetime.now()).strftime('%Y%m%d-%H%M%S')
    launchers = {ag: resolve(ag) for ag in agents}

    if a.dry_run:
        print(f'Dry run: mode {a.mode}, skill {version}, {len(cases)} case(s). Nothing is written and no agent is started.')
        print('Tools: ' + ', '.join(f'{k} {v}' for k, v in tool_versions().items()))
        with zipfile.ZipFile(zpath) as z:
            for ag in agents:
                cmd, err = launchers[ag]
                print(f'\n[{ag}] {kit.AGENTS[ag]["label"]}: ' + (err or ' '.join(cmd)))
                print(f'  invocation: {kit.invocation(ag, a.mode)}')
                print(f'  permissions: {kit.AGENTS[ag]["permissions"]}')
                run_dir = base / 'runs' / f'{stamp}-{a.mode}'
                for c in cases:
                    wd = run_dir / ag / c['id']
                    prompt = kit.build_prompt(ag, a.mode, z.read(f'cases/{c["id"]}/prompt.txt').decode('utf-8'))
                    print(f'  {c["id"]}: ' + json.dumps(kit.build_args(ag, prompt, wd, home, base, run_dir), ensure_ascii=False))
        return 0

    run_dir = kit.new_run_dir(base / 'runs', stamp, a.mode)
    pkg = run_dir / 'pkg'
    with zipfile.ZipFile(zpath) as z:
        z.extractall(pkg)
    note = [f'Run {run_dir.name} started {datetime.datetime.now().isoformat(timespec="seconds")}', f'mode: {a.mode}']
    if not a.skip_install:
        install(pkg, home, base / 'backup' / run_dir.name, note)
    if 'claude' in agents and launchers['claude'][0] is not None:
        make_plugin_dir(pkg, kit.plugin_dir(run_dir))
        note.append(f'plugin folder for Claude Code: {kit.plugin_dir(run_dir)}')
    note.append(f'skill version: {version}')
    info = {'run': run_dir.name, 'mode': a.mode, 'skill_version': version, 'skill_marker': marker,
            'timeout_seconds': a.timeout, 'tools': tool_versions(), 'installed_skills': installed_skills(home),
            'agents': {}}
    for ag in agents:
        cmd, err = launchers[ag]
        cfg = kit.AGENTS[ag]
        info['agents'][ag] = {
            'label': cfg['label'], 'installed': cmd is not None, 'launch': err or ' '.join(cmd),
            'version': first_line(cmd + ['--version']) if cmd else '',
            'invocation': kit.invocation(ag, a.mode), 'named_syntax_documented': cfg['named']['documented'],
            'permissions': cfg['permissions'], 'load_detection': cfg['load_detection']}
    (run_dir / 'run.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')

    rows = []
    for ag in agents:
        cmd, err = launchers[ag]
        meta = info['agents'][ag]
        base_row = {'agent': ag, 'agent_version': meta['version'], 'mode': a.mode, 'invocation': meta['invocation']}
        if cmd is None:
            for c in cases:
                rows.append({**base_row, 'case': c['id'], 'status': err, 'load_status': kit.UNKNOWN,
                             'load_evidence': 'agent not run', 'output': False})
            continue
        stop_reason = None
        for c in cases:
            wd = run_dir / ag / c['id']
            wd.mkdir(parents=True)
            row = {**base_row, 'case': c['id']}
            if stop_reason:
                row.update(status=f'not run ({stop_reason} earlier in this run)', load_status=kit.UNKNOWN,
                           load_evidence='agent not run', output=False)
                (wd / 'status.txt').write_text(row['status'] + '\n', encoding='utf-8')
                rows.append(row)
                continue
            shutil.copyfile(pkg / 'cases' / c['id'] / 'input.txt', wd / 'input.txt')
            prompt = kit.build_prompt(ag, a.mode, (pkg / 'cases' / c['id'] / 'prompt.txt').read_text(encoding='utf-8'))
            args = kit.build_args(ag, prompt, wd, home, base, run_dir)
            sdir = kit.skill_dir(ag, home, run_dir)
            (wd / 'prompt-sent.txt').write_text(prompt + '\n', encoding='utf-8')
            before = tree_hash(sdir)
            print(f'[{ag} {a.mode}] {c["id"]} ...', flush=True)
            t0 = time.time()
            log, code, timed_out, stopped = run_proc(cmd + args, wd, kit.build_env(ag, os.environ), a.timeout,
                                                     kit.AGENTS[ag].get('required_skill'))
            secs = int(time.time() - t0)
            log, red = kit.scrub(log)
            (wd / 'log.txt').write_text(log, encoding='utf-8')
            extra = ''
            for name in kit.AGENTS[ag].get('extra_logs', []):
                p = wd / name
                if p.exists():
                    t, n = kit.scrub(p.read_text(encoding='utf-8', errors='replace'))
                    p.write_text(t, encoding='utf-8')
                    extra += '\n' + t
                    red += n
            out = wd / 'output.md'
            has_out = out.exists() and out.stat().st_size > 0
            if log.startswith('launch error:'):
                status = log.strip()
            elif stopped:
                status = f'stopped: {stopped}'
            elif timed_out:
                status = 'timeout'
            else:
                status = 'finished' if has_out else 'no output'
            kind, what = kit.blocked_reason(log + extra)
            slash = a.mode == 'named' and kit.AGENTS[ag]['named']['prefix'].startswith('/')
            st = None
            if a.mode == 'skill-tool':
                st = kit.skill_tool_evidence(log, kit.AGENTS[ag]['skill_tool']['skill'], marker, sdir)
            load, evidence = kit.detect_load(ag, log, extra, marker, slash_invoked=slash, skill_tool=st)
            usage = []
            if (wd / 'usage.json').exists():
                try:
                    usage = [json.loads((wd / 'usage.json').read_text(encoding='utf-8'))]
                except ValueError:
                    pass
            row.update(status=status, blocked=f'{kind}: {what}' if kind else '', exit_code='' if code is None else code,
                       seconds=secs, output=has_out, load_status=load, load_evidence=evidence,
                       permission_denials='; '.join(kit.permission_denials(log + extra)),
                       skill_folder_changed=tree_hash(sdir) != before, redactions=red,
                       model=kit.extract_model(log, usage), discovered=kit.discovered(ag, log))
            if st is not None:
                row.update(skill_tool_direct=st['direct'], skill_tool_calls=' '.join(st['skills_called']))
            (wd / 'status.txt').write_text(f'{status}; exit {row["exit_code"]}; {secs} s; load {load}'
                                           + (f'; BLOCKED {row["blocked"]}' if kind else '') + '\n', encoding='utf-8')
            (wd / 'case.json').write_text(json.dumps({**row, 'prompt_sent': prompt, 'args': args,
                                                      **({'skill_tool_evidence': st} if st is not None else {})},
                                                     ensure_ascii=False, indent=2), encoding='utf-8')
            rows.append(row)
            if kind:
                stop_reason = kind
    with open(run_dir / 'summary.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, SUMMARY_FIELDS, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    write_sheet(run_dir / 'review-sheet.csv', rows, {c['id']: c['kind'] for c in cases})
    info['finished'] = datetime.datetime.now().isoformat(timespec='seconds')
    (run_dir / 'run.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    (run_dir / 'run.txt').write_text('\n'.join(note) + '\n', encoding='utf-8')
    shutil.rmtree(pkg)
    zip_path = shutil.make_archive(str(run_dir), 'zip', root_dir=run_dir)
    print()
    for r in rows:
        print(f"{r['agent']:9} {r['case']:20} {r['status']:12} load={r['load_status']:10} {r.get('blocked', '')}")
    print(f'\nRun folder: {run_dir}\nResults zip: {zip_path}')
    problems = [r for r in rows if r['status'] != 'finished' or r.get('blocked')]
    if problems:
        print(f'WARNING: {len(problems)} case(s) did not finish cleanly. See status.txt and log.txt in each case folder.')
    return 0


def write_sheet(path, rows, kinds):
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, kit.SHEET_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({'agent': r['agent'], 'mode': r['mode'], 'case': r['case'], 'kind': kinds.get(r['case'], ''),
                        'load_status': r['load_status']})


if __name__ == '__main__':
    sys.exit(main())
