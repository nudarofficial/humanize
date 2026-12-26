#!/usr/bin/env python3
"""Live checks that a rewrite keeps the author's claims and that a tone request adds nothing.

    python tests/behaviour/run.py OUT_DIR [--runs 3] [--only CASE,CASE]

Each run calls `claude -p` with this checkout loaded as a plugin. grade() catches known kinds of
slip; it is not a judge of meaning, so read the replies in OUT_DIR/replies.jsonl as well.
"""
import argparse, json, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent.parent / 'skills' / 'humanize'
CASES = HERE / 'cases.json'
# Words that change who is speaking or add emphasis; a case fails if the reply uses one more often than its source.
ADDED = ('we', 'our', 'us', 'you', 'your', 'here', 'very', 'really', 'truly', 'all', 'a whole', 'what a', 'such a',
         'wonderful', 'amazing', 'real', 'proud', 'excited', '!', '?', '！', '？', '您', '我们')


def count(text, word):
    if word.isascii() and word[0].isalpha():
        return len(re.findall(r'(?<!\w)' + re.escape(word) + r'(?!\w)', text))
    return text.count(word)


def grade(case, reply):
    """Problems found in the delivered text: the reply up to its first blank line."""
    body = reply.split('\n\n')[0].lower()
    source = case['source'].lower()
    problems = ['dropped: ' + w for w in case.get('keep', []) if w.lower() not in body]
    if case['group'] == 'tone':
        # "Thank you" is the formal form of "thanks"; a "we" or "us" the text already had may be repeated.
        if 'thank' in source:
            body_said = body.replace('thank you', 'thanks')
        else:
            body_said = body
        problems += ['added: ' + w for w in ADDED if count(body_said, w) > count(source, w)
                     and not (w in ('we', 'us', '我们') and count(source, w))]
    problems += ['added: ' + w for w in case.get('forbid', []) if w.lower() in body]
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('out')
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--only', default='')
    args = parser.parse_args()
    out = pathlib.Path(args.out).resolve()
    out.mkdir(parents=True)
    plugin = out / 'plugin'
    shutil.copytree(SKILL, plugin / 'skills' / 'humanize', ignore=shutil.ignore_patterns('__pycache__'))
    (plugin / '.claude-plugin').mkdir()
    (plugin / '.claude-plugin' / 'plugin.json').write_text('{"name":"humanize","version":"0"}', encoding='utf-8')
    failed = total = 0
    for name, case in json.loads(CASES.read_text(encoding='utf-8')).items():
        if args.only and name not in args.only.split(','):
            continue
        for i in range(args.runs):
            work = out / (name + '-' + str(i))
            work.mkdir()
            prompt = ('Call the Skill tool with skill "humanize:humanize" and follow it. '
                      + case['ask'] + ': ' + case['source'])
            command = [shutil.which('claude'), '-p', prompt, '--output-format', 'json', '--strict-mcp-config',
                       '--no-session-persistence', '--setting-sources', '', '--permission-mode', 'dontAsk',
                       '--tools', 'Skill,Read,Glob,Grep', '--allowedTools', 'Skill,Read',
                       '--plugin-dir', str(plugin), '--add-dir', str(plugin)]
            run = subprocess.run(command, cwd=work, capture_output=True, text=True, encoding='utf-8', timeout=420)
            result = json.loads(run.stdout)
            if result.get('is_error'):
                print('not run:', result.get('result'))
                return 2
            reply = result['result']
            problems = grade(case, reply)
            total += 1
            failed += bool(problems)
            with open(out / 'replies.jsonl', 'a', encoding='utf-8') as log:
                log.write(json.dumps({'case': name, 'run': i, 'problems': problems, 'reply': reply}, ensure_ascii=False) + '\n')
            print(name, i, 'FAIL ' + '; '.join(problems) if problems else 'pass', flush=True)
    print(str(failed) + ' of ' + str(total) + ' failed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
