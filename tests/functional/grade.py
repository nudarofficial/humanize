# Grades one run folder written by run_tests.py (or an older run). Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Usage: python3 tests/functional/grade.py path/to/runs/<run> [--sheet]   (--sheet writes review-sheet.csv if it is missing)
# Prints one JSON line per agent and case, then a table. Each case gets one result:
#   blocked (usage limit) / blocked (sign-in)   the log shows a limit or sign-in error and Humanize did not load
#   not loaded                                   the agent answered (or was stopped) without Humanize: no Skill call,
#                                                no skill text, or (Claude Code) humanize:humanize missing from its init list
#   execution failed                             Humanize loaded but the case did not finish with an answer in output.md
#   quality failed                               Humanize loaded and answered, but an automatic quality check failed
#   needs human review                           Humanize loaded and answered and no check failed, but a claim of the author's could not be
#                                                verified by script (see claims.py): never counted as a pass
#   pass                                         Humanize loaded, the case finished and every automatic check passed
#                                                (skill-tool mode: a successful Skill call for humanize:humanize whose
#                                                result brought the instructions from the run's own plugin copy, and
#                                                output.md written only after that)
#   load unknown / no answer                     the log can't show whether Humanize loaded (agents not yet calibrated)
# A good answer without Humanize is never a pass.
# Quality checks are computed whatever the load status, so a not-loaded answer can still be compared.
#   rewrite      facts kept (see fact_kept), no new numbers, no new names (English), no hard checker hits left,
#                code block unchanged (edge case). A case with claims in cases/claims.json also checks that each claim of the
#                author's is kept at full strength, and lets a kept claim excuse only its own checker hit (see claims.py)
#   review-ai    at least 3 expected AI phrases quoted (fewer = missed signs), strength words present
#   review-human at most 1 line rating a phrase strong (more = false alarms)
# Output format (headings, bold, tables, bullets) is recorded under "format" and never graded.
# A human must still read every answer (review-sheet.csv): the script can't judge meaning, tone or fluency.
import csv
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claims as claimlib  # noqa: E402
import kit  # noqa: E402

ROOT = HERE.parents[1]
CASES_DIR = HERE / 'cases'
# Which rewrite cases are graded with claims (cases/claims.json). Declared here, apart from claims.json, and checked against it and against
# cases.json when this module loads: a missing claims.json, a missing or extra entry, a rewrite case in neither list or a malformed definition
# raises instead of quietly grading the case with the old rule. NO_CLAIM_CASES are rewrite cases intentionally left to the old rule.
CLAIM_CASES = ('edge-en-email-code', 'en-rewrite-formal', 'es-rewrite-social', 'zh-rewrite-social')
NO_CLAIM_CASES = ()
spec = importlib.util.spec_from_file_location('cp', ROOT / 'skills' / 'humanize' / 'scripts' / 'check_patterns.py')
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)
CLAIMS = claimlib.load_declared(CASES_DIR, CLAIM_CASES, NO_CLAIM_CASES, cp)
DIG = re.compile(r'\d+(?:[.,]\d+)?')
BLOCKED = kit.BLOCKED  # the same pattern the runner uses (from kit.json)
STRENGTH = re.compile(r'\b(strong|medium|weak|fuerte|media|débil|debil)\b|强|中等|弱', re.I)
STRONG_LINE = re.compile(r'\b(strong|fuerte)\b|信号强|强信号|：强|: 强|（强）|\(强\)', re.I)
NEGATED = re.compile(r'\b(no|not|none|sin|ningún|ninguna|nada)\b[^.\n]{0,30}\b(strong|fuerte)|没有[^。\n]{0,10}强|无[^。\n]{0,6}强', re.I)


# Fact checking (fact_kept). A fact is kept when the output says the same thing, not only when it repeats the words:
#   - exact: the fact appears as written (case ignored). Always enough.
#   - reworded: allowed only for an English fact of two or more words with at least one ordinary word. Then one output
#     sentence must contain every word that carries the fact: numbers and capitalised names exactly as written, other
#     words in the same or another form of the same word (visitors / visiting, millions / million). Small linking words
#     (of, the, a, in, ...) may change. Qualifiers (about, up to, at least, over, only, annually, ...) are never treated
#     as linking words, so dropping one loses the fact. The sentence also must not add a negation (not, never, no,
#     without, ...) that the source sentence did not have.
#   - Everything else must be exact: single words, names, and protected strings (anything with characters other than
#     letters, digits, spaces and apostrophes, such as commands, paths and identifiers).
# Changed quantities and dates fail twice over: the number is missing from the fact and shows up as a new number.
# Invented claims are caught only when they bring a new number or (English) a new capitalised name; a script cannot
# judge every invented claim, which is one reason a person still reads each answer.
LINKING = {'a', 'an', 'the', 'of', 'and', 'in', 'on', 'at', 'for', 'with', 'by', 'as', 'its', 'their', 'is', 'are',
           'was', 'were', 'be', 'been', 'it', 'this', 'that', 'to'}
NEGATION = re.compile(r"\b(not|no|never|none|nobody|nothing|neither|nor|without|hardly|barely|cannot)\b|n't\b", re.I)
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’]*")
SUFFIXES = ('ations', 'ation', 'ings', 'ing', 'ors', 'ers', 'ies', 'ied', 'ed', 'es', 'or', 'er', 's', 'ly')


def stem(w):
    """A light English stem: visitors/visiting/visit -> visit, millions -> million. Never below 3 letters."""
    w = w.lower().replace('’', "'").removesuffix("'s").strip("'")
    for suf in SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)] + ('y' if suf in ('ies', 'ied') else '')
    return w


def sentences(text):
    return [x for x in re.split(r'(?<=[.!?])\s+|\n+', text) if x.strip()]


def protected(fact):
    return re.search(r"[^\w\s'’]", fact) is not None


CJK = re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')


def contains(fact, out):
    """True when fact appears in out as a whole word or number ("search" is not in "research", "Dana" is not in "Danaher", "828" is not in
    "1828"). A fact with Chinese characters is matched as a substring, since Chinese has no spaces between words; a side of the fact that is
    not a letter or digit (an emoji, a symbol) needs no boundary."""
    f, o = fact.lower(), out.lower()
    if CJK.search(f):
        return f in o
    word = r'[^\W\u3400-\u9fff\uf900-\ufaff]'  # a letter or digit that is not Chinese: "1896" is a whole number inside "成立于1896年"
    left = '(?<!' + word + ')' if re.match(r'\w', f[:1]) else ''
    right = '(?!' + word + ')' if re.match(r'\w', f[-1:]) else ''
    return re.search(left + re.escape(f) + right, o) is not None


def fact_kept(fact, inp, out, lang):
    """Returns (kept, how). how is 'exact', 'reworded: ...' or why it is missing."""
    if contains(fact, out):
        return True, 'exact'
    words = WORD.findall(fact)
    plain = [w for w in words if w.lower() not in LINKING and not w[0].isdigit() and not w[0].isupper()]
    if lang != 'en' or protected(fact) or len(words) < 2 or not plain:
        return False, 'missing (must appear as written)'
    need_exact = [w for w in words if w[0].isdigit() or w[0].isupper()]
    need_stem = [stem(w) for w in plain]
    src = next((x for x in sentences(inp) if all(stem(w) in {stem(v) for v in WORD.findall(x)} for w in plain)), inp)
    for sent in sentences(out):
        toks = WORD.findall(sent)
        bare = set(toks) | {re.sub(r"['’]s$", '', t) for t in toks}
        if all(w in bare for w in need_exact) and set(need_stem) <= {stem(t) for t in toks}:
            if NEGATION.search(sent) and not NEGATION.search(src):
                return False, f'missing (reworded sentence adds a negation: "{sent.strip()}")'
            return True, f'reworded: "{sent.strip()}" keeps ' + ', '.join(need_exact + need_stem)
    return False, 'missing (no output sentence keeps all of: ' + ', '.join(need_exact + need_stem) + ')'


def new_names(inp, out):
    """English: capitalised words inside a sentence (not its first word) that the input never uses."""
    bare = lambda w: re.sub(r"['’]s$", '', w)
    known = {bare(w).lower() for w in WORD.findall(inp)}
    found = set()
    for sent in sentences(re.sub(r'```.*?```', ' ', out, flags=re.S)):
        for w in map(bare, WORD.findall(sent)[1:]):
            if re.fullmatch(r'[A-Z][A-Za-z]+', w) and w.lower() not in known:
                found.add(w)
    return sorted(found)


def read(p):
    return p.read_text(encoding='utf-8-sig', errors='replace') if p.exists() else ''


def quality(c, inp, out, claims=None):
    """Returns (checks dict, passed or None when there is no answer). claims: the case's claim definitions (claims.py), if any.
    A claim that cannot be verified makes passed False and sets checks['needs_review'] when nothing else failed."""
    if not out.strip():
        return {}, None
    r, ok, review = {}, [], False
    if c['kind'].startswith('rewrite'):
        lang = c.get('lang', 'en')
        r['fact_checks'] = {f: fact_kept(f, inp, out, lang)[1] for f in c['facts']}
        r['facts_missing'] = [f for f in c['facts'] if not fact_kept(f, inp, out, lang)[0]]
        r['new_numbers'] = sorted(set(DIG.findall(out)) - set(DIG.findall(inp)))
        r['claims_checked'] = len(claims or [])  # 0 means this case was graded without claim definitions
        if lang == 'en':
            r['new_names'] = new_names(inp, out)
            ok.append(not r['new_names'])
        # The skill keeps the author's own emoji, so an emoji only counts if the input had none.
        had_emoji = any(t == 'emoji' for _, t, _ in cp.check(inp))
        if claims:
            cl = claimlib.grade_claims(cp, inp, out, claims, lang, had_emoji)
            r['claims'], r['claims_exempt'] = cl['claims'], cl['exempt']
            r['claims_failed'], r['claims_review'] = cl['fail'], cl['review']
            r['hard_hits_left'], r['hits_pending_review'] = cl['hits_left'], cl['hits_pending']
            ok.append(not cl['fail'])
            review = bool(cl['review'] or cl['hits_pending'])
        else:
            r['hard_hits_left'] = sorted({t for _, t, _ in cp.check(out) if '(review' not in t and not (t == 'emoji' and had_emoji)})
        ok += [not r['facts_missing'], not r['new_numbers'], not r['hard_hits_left']]
        if c['kind'] == 'rewrite-code':
            code = re.search(r'```bash\n(.*?)```', inp, re.S).group(1)
            r['code_unchanged'] = code in out.replace('\r\n', '\n')
            ok.append(r['code_unchanged'])
    elif c['kind'] == 'review-ai':
        r['quoted'] = [q for q in c['must_quote'] if contains(q, out)]
        r['missed'] = [q for q in c['must_quote'] if q not in r['quoted']]
        r['strength_words'] = bool(STRENGTH.search(out))
        ok += [len(r['quoted']) >= 3, r['strength_words']]
    elif c['kind'] == 'review-human':
        lines = [l for l in out.splitlines() if STRONG_LINE.search(l) and not NEGATED.search(l)]
        r['strong_lines'] = len(lines)
        ok.append(len(lines) <= 1)
    if review and all(ok):
        r['needs_review'] = True
    return r, all(ok) and not review


def grade(run):
    run = Path(run)
    cases = json.loads((CASES_DIR / 'cases.json').read_text(encoding='utf-8'))
    info = json.loads(read(run / 'run.json') or '{}')
    mode = info.get('mode', 'auto')  # runs before run.json existed were all automatic
    marker = info.get('skill_marker') or kit.skill_marker(read(ROOT / 'skills' / 'humanize' / 'SKILL.md'))
    rows = []
    for agent_dir in sorted(p for p in run.iterdir() if p.is_dir() and p.name not in ('pkg', 'backup')):
        agent = agent_dir.name
        for c in cases:
            d = agent_dir / c['id']
            if not d.exists():
                continue
            inp = read(CASES_DIR / c['id'] / 'input.txt')
            out = read(d / 'output.md')
            log = read(d / 'log.txt')
            extra = ''.join('\n' + read(d / n) for n in kit.AGENTS.get(agent, {}).get('extra_logs', []))
            sent = read(d / 'prompt-sent.txt').strip()
            prefix = kit.AGENTS.get(agent, {}).get('named', {}).get('prefix', '').strip()
            slash = mode == 'named' and bool(prefix) and prefix.startswith('/') and sent.startswith(prefix)
            st = None
            if mode == 'skill-tool' and 'skill_tool' in kit.AGENTS.get(agent, {}):
                case_json = json.loads(read(d / 'case.json') or '{}')
                args = case_json.get('args') or []
                base = None
                if '--plugin-dir' in args:
                    base = str(Path(args[args.index('--plugin-dir') + 1])) + '/skills/humanize'
                st = kit.skill_tool_evidence(log, kit.AGENTS[agent]['skill_tool']['skill'], marker, base)
            load, evidence = kit.detect_load(agent, log, extra, marker, slash_invoked=slash, skill_tool=st)
            kind, what = kit.blocked_reason(log + extra)
            r = dict(agent=agent, mode=mode, case=c['id'], status=read(d / 'status.txt').strip(),
                     load_status=load, load_evidence=evidence, answer=bool(out.strip()))
            if st is not None:
                r['skill_tool'] = st
            if kind:
                r['blocked'] = f'{kind}: {what}'
            checks, passed = quality(c, inp, out, CLAIMS[c['id']]['claims'] if c['id'] in CLAIM_CASES else None)
            r.update(checks)
            r['quality_pass'] = passed
            if out.strip():
                r['format'] = kit.format_notes(out)
            disc = kit.discovered(agent, log)
            if disc is not None:
                r['discovered'] = disc
            if kind and load != kit.LOADED:
                r['result'] = f'blocked ({kind})'
            elif load == kit.NOT_LOADED or (disc is False and load != kit.LOADED):
                r['result'] = 'not loaded'
            elif st is not None and load == kit.LOADED and st['base_dir_ok'] is False:
                r['result'] = 'not loaded'  # a skill loaded, but not the run's own copy of Humanize
            elif load == kit.LOADED:
                finished = r['status'].startswith('finished') or (not r['status'] and out.strip())
                if not out.strip() or not finished or (st is not None and not st['writes_after']):
                    r['result'] = 'execution failed'  # in skill-tool mode also: output.md written before the skill text
                else:
                    r['result'] = 'pass' if passed else ('needs human review' if r.get('needs_review') else 'quality failed')
            else:
                r['result'] = 'load unknown' if out.strip() else 'no answer'
            r['auto_pass'] = r['result'] == 'pass'
            rows.append(r)
    return rows


def write_sheet(run, rows):
    """review-sheet.csv for reading by hand (only with --sheet); never overwrites one that exists."""
    p = Path(run) / 'review-sheet.csv'
    if p.exists():
        return None
    kinds = {c['id']: c['kind'] for c in json.loads((CASES_DIR / 'cases.json').read_text(encoding='utf-8'))}
    with open(p, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, kit.SHEET_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({'agent': r['agent'], 'mode': r['mode'], 'case': r['case'], 'kind': kinds[r['case']],
                        'load_status': r['load_status'], 'auto_result': r['result']})
    return p


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--sheet']
    rows = grade(Path(args[0]))
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    print()
    for r in rows:
        print(f"{r['agent']:9} {r['mode']:10} {r['case']:20} {r['result']:18} load={r['load_status']}")
    sheet = write_sheet(Path(args[0]), rows) if '--sheet' in sys.argv else None
    if sheet:
        print(f'\nHand-review sheet: {sheet}')
    sys.exit(0 if rows and all(r['auto_pass'] for r in rows) else 1)
