# Claim-aware checks for rewrite cases. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# The checker flags stock phrasing ("a turning point", "a testament to"), but some of those phrases ARE the author's claim, and the skill
# must keep a claim at full strength. A rewrite that keeps such a claim should not fail only because the checker still flags the wording
# that carries it; a rewrite that deletes, weakens or re-attaches the claim must fail. This module judges that, per claim, in three states:
#   pass    the claim is verified: an accepted frame (subject, relation, claim, scope) matched and no guard objected
#   fail    the claim is missing, negated, hedged, or reworded to a listed weaker wording
#   review  the claim may be there but the script cannot verify it (frame not matched, wording borderline, attachment, subject or
#           scope unclear, a pronoun whose antecedent cannot be established). Never counted as a pass.
# Only a claim that PASSES can excuse a checker hit, and only the hit its accepted wording is entitled to:
#   - the entitlement is a tag plus the exact wording ("mask") inside one accepted frame, never a whole claim or a whole line
#   - the hit (line, tag) is excused only if it disappears when ALL entitled wordings for that tag on that line are masked together
#   - a hit that stays after masking has another trigger and is unrelated; whole-text hits (line 0, clusters) are never excused
#   - a hit no passing claim is entitled to is unrelated
# The checker is never changed. Claim definitions live in cases/claims.json (see the README of the case for the fields).
import json
import pathlib
import re

NEUTRAL = {'en': 'thing', 'es': 'cosa', 'zh': '事'}
TOK = r"[\w'’-]+"
GROUP = re.compile(r'\{(?:(S)=)?([^{}]*)\}')

NEG = {
    'en': {'not', 'no', 'never', 'hardly', 'barely', 'without', 'neither', 'nor', 'none', 'nothing', 'cannot', 'nobody', 'nowhere', 'rarely',
           'seldom', 'few', 'deny', 'denies', 'denied', 'doubt', 'doubts', 'doubted', 'disagree', 'disagrees', 'disputes', 'refuse', 'refuses'},
    'es': {'no', 'nunca', 'jamás', 'jamas', 'ni', 'sin', 'tampoco', 'nada', 'ningún', 'ningun', 'ninguna', 'nadie', 'pocos', 'pocas', 'raramente',
           'niego', 'niega', 'niegan', 'dudo', 'duda', 'dudan'},
}
PRONOUNS = {'it', 'its', 'they', 'their', 'them', 'he', 'she', 'his', 'her', 'this', 'that', 'these', 'those', 'él', 'ella', 'ello', 'ellos', 'esto',
            'eso', 'su', 'sus', '它', '他', '她', '它们', '其', '该', '此', '这', '那'}
NEG_ZH = ('难以', '没有', '并非', '毫无', '不', '没', '非', '无', '未', '别', '勿')
NOT_A_NEGATION_ZH = ('不仅', '不只', '不但', '无论', '不管', '不断', '不同', '不少', '不错', '不得不')
HEDGES = {
    'en': ['we think', 'i think', 'we believe', 'i believe', 'perhaps', 'maybe', 'might', 'could', 'arguably', 'probably', 'seems',
           'seem to', 'appears to', 'kind of', 'sort of', 'somewhat', 'partly', 'partially', 'almost', 'nearly',
           'to some extent', 'in some ways', 'in a way', 'possibly', 'presumably', 'apparently', 'seemingly', 'potentially', 'fairly',
           'relatively', 'i guess', 'i suppose', 'in my view', 'in my opinion', 'to me'],
    'es': ['creo que', 'pienso que', 'quizás', 'quizá', 'tal vez', 'posiblemente', 'probablemente', 'parece', 'casi', 'algo así',
           'en cierto modo', 'de alguna manera', 'podría', 'pudiera', 'aparentemente', 'presuntamente', 'supongo', 'en mi opinión',
           'a mi parecer', 'creemos que', 'pensamos que'],
    'zh': ['我觉得', '我认为', '可能', '也许', '或许', '似乎', '大概', '差不多', '某种程度上', '在某种意义上', '算是', '有点', '在我看来', '我猜',
           '据我看', '相对', '不一定'],
}
MARKERS = {  # contrast, condition, concession, attribution and quotation: the phrase may be there in a misleading sentence
    'en': ['but', 'however', 'although', 'though', 'whereas', 'while', 'yet', 'despite', 'unless', 'if', 'except', 'critics',
           'people say', 'some say', 'they say', 'it is said', 'reportedly', 'rumoured', 'rumored', 'claimed', 'claims', 'claim', 'so-called', 'allegedly', 'supposedly', 'according to',
           'believes', 'believe', 'believed', 'thinks', 'think', 'thought', 'says', 'say', 'said', 'argues', 'argue', 'argued', 'insists',
           'suggests', 'suggested', 'reckons', 'assumes', 'assume', 'feels', 'feel', 'felt', 'may', 'likely', 'whether', 'allege', 'alleged',
           'denies', 'deny', 'doubts', 'doubt', 'maintains', 'contends', 'pretends', 'would', 'which is'],
    'es': ['pero', 'aunque', 'sin embargo', 'mientras', 'si', 'salvo', 'excepto', 'según', 'dicen', 'supuestamente', 'cree que', 'creen que',
           'piensa que', 'piensan que', 'dice que', 'afirma', 'sostiene', 'opina', 'alega', 'niega', 'duda', 'dudo', 'quizás', 'si es que', 'cuál'],
    'zh': ['但是', '但', '然而', '不过', '虽然', '尽管', '如果', '假如', '除非', '只是', '据说', '声称', '所谓', '有人说', '据称', '有人认为', '有人觉得',
           '有些人认为', '听说', '传闻', '据报道', '传说', '认为', '觉得', '是否', '能否', '会不会', '该不会'],
}
QUOTES = '"“”«»「」'
# Boundaries are allow-lists. A frame starts a clause when what comes before it in its sentence is nothing, or ends in clause punctuation, or ends in
# a connector that itself follows nothing or clause punctuation ("..., and this release ..."). "It is false that" / "Marketing believes that" /
# "Nadie dijo que" are not on the list: a subordinating word after an unlisted clause hands the claim to someone else. After the frame only
# nothing, or a coordinated continuation (", and ..."), is accepted; ", which ...", ", with ...", "?" and "or" are for a person.
CLAUSE_END = r'[,;:(\u2014\u2013-]'
COORD = re.compile(r'(?:^|\s)(?:and|y|e)\s*$', re.I)  # joins two clauses of the author's; it hands the claim to nobody
SUBORD = re.compile(r'(?:^|\s)(?:that|so|because|as|but|which|que|porque|pero|como)\s*$', re.I)  # "X believes that ...": only after nothing or a comma
RIGHT_CONT = re.compile(r'^\s*(?:[,;:\u2014\u2013-]\s*)?(?:and|y|e|also|además)\b', re.I)
ZH_CLAUSE_END = '，、；：,;:—'
ZH_LEFT_CONNECT = ('因为', '由于', '所以', '因此', '而且', '并且', '同时', '此外', '另外', '而是', '更是', '也是', '就是', '而', '并', '且', '也', '还', '又',
                   '更', '就', '才', '正是', '是', '这是', '这也是', '这就是', '这更是', '那是', '它是')


def left_ok(before, lang):
    """True when the text before a frame (from the start of its sentence) lets the frame start a clause of its own."""
    b = before.rstrip()
    if not re.search(r'\w', b):
        return True  # an emoji, a bullet or a quotation mark before the frame
    if lang == 'zh':
        if b[-1] in ZH_CLAUSE_END:
            return True
        for c in sorted(ZH_LEFT_CONNECT, key=len, reverse=True):  # the longest connector first: "这也是" before "也是"
            if b.endswith(c):
                pre = b[:-len(c)].rstrip()
                return not re.search(r'\w', pre) or pre[-1] in ZH_CLAUSE_END
        return False
    if re.search(CLAUSE_END + r'$', b):
        return True
    if COORD.search(b):
        return True
    m = SUBORD.search(b)
    if m:
        pre = b[:m.start()].rstrip()
        return not re.search(r'\w', pre) or bool(re.search(CLAUSE_END + r'$', pre))
    return False


def right_ok(rest, lang):
    """True when what follows a frame in its sentence is nothing, or (en, es) a coordinated continuation, or (zh) punctuation and more."""
    if not re.search(r'\w', rest):
        return True
    if lang == 'zh':
        return rest.lstrip()[:1] in ZH_CLAUSE_END
    return bool(RIGHT_CONT.match(rest))
FRAMING = {  # the sentence before or after the claim changes how the claim is to be read (supposition, hypothesis)
    'en': ['imagine', 'suppose', 'pretend', 'hypothetically', 'what if', 'picture this', 'in theory', 'for the sake of argument'],
    'es': ['imagina', 'imaginemos', 'imagine', 'supón', 'supongamos', 'suponga', 'hipotéticamente', 'en teoría', 'pongamos que'],
    'zh': ['想象', '设想', '假设', '理论上'],
}
ZH_QUESTION = ('吗', '难道', '何尝', '怎么可能', '岂', '是不是', '有没有', '会不会')
DENIAL = {  # the sentence before or after the claim denies, disputes or contradicts it
    'en': ['false', 'untrue', 'not true', "isn't true", 'isn’t true', 'wrong', 'nobody believes', 'no one believes', 'nobody buys', 'not really', 'i doubt',
           'doubtful', 'debatable', 'disputed', 'myth', 'overstated', 'exaggerated', 'a lie', 'nonsense', 'not the case', 'far from it',
           'quite the opposite', 'on the contrary', 'incorrect', 'inaccurate', 'unfounded', 'baseless', 'bogus', 'fake', 'hoax', 'lie', 'lies',
           'ridiculous', 'absurd', 'laughable', 'dubious', 'questionable', 'unproven', 'no evidence', 'not so', 'fiction', 'overblown', 'hype'],
    'es': ['falso', 'falsa', 'mentira', 'no es cierto', 'no es verdad', 'nadie cree', 'nadie lo cree', 'dudoso', 'discutible', 'exagerado',
           'al contrario', 'todo lo contrario', 'tonterías', 'incorrecto', 'infundado', 'sin fundamento', 'absurdo', 'ridículo', 'engaño', 'dudosa'],
    'zh': ['不对', '错误', '不是真的', '不属实', '没人相信', '无人相信', '并非如此', '并不是这样', '夸大', '言过其实', '未必', '有待商榷', '恰恰相反', '胡说',
           '谁说', '才怪', '没人', '没有人', '无人', '不可能', '难道', '怎么可能', '根本不', '子虚乌有', '虚假', '不实', '荒谬', '可疑'],
}
SHORT_DENIAL = {  # a whole sentence that is only this
    'en': {'no', 'not', 'nope', 'not really', 'sure', 'right', 'yeah right', 'as if', 'hardly', 'whatever', 'ha'},
    'es': {'no', 'nada de eso', 'claro', 'sí claro', 'ya', 'ja'},
    'zh': {'不', '才怪', '呵呵', '没有', '并没有'},
}


def strip_code(text):
    """Blank out fenced code blocks (same fence rule as the checker), keeping every offset and line break."""
    out, fenced = [], False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith(('```', '~~~')):
            fenced = not fenced
            out.append(re.sub(r'[^\r\n]', ' ', line))
        elif fenced:
            out.append(re.sub(r'[^\r\n]', ' ', line))
        else:
            out.append(line)
    return ''.join(out)


def line_of(text, pos):
    """The 1-based line number the checker would give the character at pos (it uses str.splitlines)."""
    n, end = 0, 0
    for n, line in enumerate(text.splitlines(keepends=True), 1):
        end += len(line)
        if pos < end:
            return n
    return n


def line_bounds(text, n):
    start = 0
    for i, line in enumerate(text.splitlines(keepends=True), 1):
        if i == n:
            return start, start + len(line)
        start += len(line)
    return len(text), len(text)


def norm(s):
    return re.sub(r'\s+', ' ', s.replace('’', "'")).strip()


def _lit(a, lang):
    e = re.escape(a)
    return e if lang == 'zh' else e.replace(r'\ ', r'\s+')


def find(phrase, text, lang):
    """All (start, end) of a phrase: whole words for Latin text, plain substring for Chinese (no word boundaries)."""
    if lang == 'zh':
        return [m.span() for m in re.finditer(re.escape(phrase), text)]
    pat = r"(?<![\w'’-])" + _lit(phrase, lang) + r"(?![\w'’-])"
    return [m.span() for m in re.finditer(pat, text, re.I)]


def sentence_spans(text, lang):
    spans, start = [], 0
    for m in re.finditer(r'(?<=[.!?])\s+|\n+|(?<=[。！？])', text):
        if m.start() > start or m.end() > m.start():
            spans.append((start, m.start()))
            start = m.end()
    spans.append((start, len(text)))
    return [(s, e) for s, e in spans if text[s:e].strip()]


def sentence_at(spans, pos):
    for s, e in spans:
        if s <= pos < e:  # sentences of Chinese text abut, so the end belongs to the next sentence
            return s, e
    return spans[-1] if spans and pos == spans[-1][1] else None


def compile_frame(frame, lang):
    """A frame is text with {a|b|c} groups of accepted alternatives (one may be empty) and one optional named subject group {S=a|b}.
    Returns [(regex, is_pronoun)]: the frame as written, and the same frame with each listed pronoun in place of the subject group."""
    parts = GROUP.split(frame['text'])  # literal, 'S' or None, alternatives, literal, ...

    def build(subject_alts):
        rx = ''
        for i in range(0, len(parts) - 1, 3):
            rx += _lit(parts[i], lang)
            named, alts = parts[i + 1], parts[i + 2].split('|')
            if named and subject_alts is not None:
                alts = subject_alts
            rx += '(?P<S>' if named else '(?:'
            rx += '|'.join(_lit(a, lang) for a in sorted(alts, key=len, reverse=True)) + ')'
        rx += _lit(parts[-1], lang)
        if lang != 'zh':
            rx = r"(?<![\w'’-])" + rx + r"(?![\w'’-])"
        return re.compile(rx, re.I)
    out = [(build(None), False)]
    pron = frame.get('pronoun')
    if pron and 'S' in {p for p in parts[1::3]}:
        out.append((build(pron['words']), True))
    return out


def negated(text, start, sent_start, lang):
    before = re.split(r'[,;:()\u2014\u2013，；：（）、]', text[sent_start:start])[-1]  # only the clause the phrase is in
    if lang == 'zh':
        window = before[-3:]
        return any(n in window and not any(x in before[-4:] for x in NOT_A_NEGATION_ZH) for n in NEG_ZH)
    toks = re.findall(TOK, before.lower())[-4:]
    rest = re.findall(TOK, text[start:start + 30].lower())[:1]
    neg = NEG.get(lang, NEG['en'])
    for i, t in enumerate(toks):
        nxt = (toks[i + 1:] + rest)[:1]
        if (t in neg or t.endswith(("n't", 'n’t'))) and not (t in ('not', 'no') and nxt and nxt[0] in ('only', 'solo', 'sólo')):
            return True
    return False


def wide_negation(text, start, sent_start, lang):
    """A negation or doubt word ANYWHERE earlier in the clause the frame is in ("Nobody here thinks that ...", "没有人认为...").
    negated() only looks at the last few words and fails the claim; this wider look can only send it to a person."""
    before = re.split(r'[,;:()\u2014\u2013，；：（）、]', text[sent_start:start])[-1]
    if lang == 'zh':
        scrub = before
        for x in NOT_A_NEGATION_ZH:
            scrub = scrub.replace(x, '')
        return any(n in scrub for n in NEG_ZH)
    neg = NEG.get(lang, NEG['en'])
    return any(t in neg or t.endswith(("n't", 'n’t')) for t in re.findall(TOK, before.lower()))


def denial_in(sentence, ctx_in, lang):
    """A denial, doubt or contradiction word in the claim's OWN sentence ("It is false that ...", "..., which is untrue"), unless the author wrote it."""
    for d in DENIAL.get(lang, []):
        if find(d, sentence, lang) and not find(d, ctx_in, lang):
            return d
    return None


def hedge_in(sentence, ctx_in, lang):
    for h in HEDGES.get(lang, []):
        if find(h, sentence, lang) and not find(h, ctx_in, lang):
            return h
    return None


def marker_in(sentence, ctx_in, lang):
    for k in MARKERS.get(lang, []) + FRAMING.get(lang, []):  # framing in the claim's own sentence reads like a condition
        if find(k, sentence, lang) and not find(k, ctx_in, lang):
            return k
    for q in QUOTES:
        if q in sentence and q not in ctx_in:
            return q
    return None


def question_in(sentence, lang='en'):
    return any(q in sentence for q in '?？¿') or (lang == 'zh' and any(q in sentence for q in ZH_QUESTION))


def adjacent_note(text, spans, sent, inp, lang):
    """A note when the sentence before or after the claim's sentence frames, denies or contradicts it (unless the author's own text has that
    wording). Never decides the claim is lost: the caller reports it for a person."""
    i = spans.index(sent)
    for j in (i - 1, i + 1):
        if not 0 <= j < len(spans):
            continue
        near = text[spans[j][0]:spans[j][1]]
        side = 'previous' if j < i else 'next'
        for ph in FRAMING.get(lang, []) + DENIAL.get(lang, []):
            if find(ph, near, lang) and not find(ph, inp, lang):
                return f'the {side} sentence has "{ph}" (framing, denial or contradiction)'
        bare = re.sub(r'[\s.!?…"“”。！？]+', ' ', near).strip().lower()
        if bare in SHORT_DENIAL.get(lang, ()):
            return f'the {side} sentence is only "{bare}" (a denial or a retort)'
    return None


def antecedent_verified(text, spans, m, pron, lang):
    """A pronoun subject counts only if its sentence (or the one right before it) STARTS with a listed antecedent and none of the listed
    competing nouns comes between that antecedent and the pronoun. Anything else is not guessed: the caller reports review."""
    s_pos = m.start('S')
    cur = sentence_at(spans, s_pos)
    if not cur:
        return False
    ants, comps = pron.get('antecedents', []), pron.get('competitors', [])
    cand = [(cur, text[cur[0]:s_pos])]
    prev = [sp for sp in spans if sp[1] <= cur[0]]
    if prev:
        p = prev[-1]
        cand.append((p, text[p[0]:p[1]] + ' ' + text[cur[0]:s_pos]))
    for sp, upto in cand:
        lead = upto.lstrip(' "“\'«(')
        for a in ants:
            if lead.lower().startswith(a.lower()):
                tail = lead[len(a):]
                if not any(find(c, tail, lang) for c in comps):
                    return True
    return False


def evaluate_claim(cl, ctx_in, text, spans, lang, inp=''):
    """Returns dict(status, reason, verified=[candidates], flagged=[candidates]); a candidate is dict(span, frame, notes)."""
    cores = [sp for ph in cl['core'] for sp in find(ph, text, lang)]
    for s, e in cores:
        sent = sentence_at(spans, s)
        if sent and negated(text, s, sent[0], lang):
            return dict(status='fail', reason=f'negated: "{text[s:e]}"', verified=[], flagged=[])
        if sent and (h := hedge_in(text[sent[0]:sent[1]], ctx_in, lang)):
            return dict(status='fail', reason=f'hedge added: "{h}"', verified=[], flagged=[])
    verified, flagged = [], []
    for fi, fr in enumerate(cl['frames']):
        for rx, is_pron in compile_frame(fr, lang):
            for m in rx.finditer(text):
                sent = sentence_at(spans, m.start())
                if not sent or m.end() > sent[1]:
                    continue  # a frame never spans two sentences
                notes = []
                if negated(text, m.start(), sent[0], lang):
                    return dict(status='fail', reason=f'negated: "{m.group(0)}"', verified=[], flagged=[])
                h = hedge_in(text[sent[0]:sent[1]], ctx_in, lang)
                if h:
                    return dict(status='fail', reason=f'hedge added: "{h}"', verified=[], flagged=[])
                k = marker_in(text[sent[0]:sent[1]], ctx_in, lang)
                if k:
                    notes.append(f'sentence has "{k}" (contrast, condition, attribution or quotation)')
                d = denial_in(text[sent[0]:sent[1]], ctx_in, lang)
                if d:
                    notes.append(f'sentence has "{d}" (denial, doubt or contradiction)')
                if wide_negation(text, m.start(), sent[0], lang):
                    notes.append('a negation or doubt word comes earlier in the clause')
                if question_in(text[sent[0]:sent[1]], lang):
                    notes.append('the sentence is a question')
                adj = adjacent_note(text, spans, sent, inp, lang)
                if adj:
                    notes.append(adj)
                if fr.get('boundary', True):  # soft: unusual grammar is reported for a person, never failed
                    if not left_ok(text[sent[0]:m.start()], lang):
                        notes.append('the frame does not start a clause of its own (left boundary)')
                    if not right_ok(text[m.end():sent[1]], lang):
                        notes.append('the clause continues after the frame (scope may differ)')
                if is_pron and not antecedent_verified(text, spans, m, fr['pronoun'], lang):
                    notes.append(f'pronoun "{m.group("S")}" has no verifiable antecedent')
                cand = dict(span=m.span(), frame=fr, notes=notes, text=m.group(0))
                (flagged if notes else verified).append(cand)
    if verified:
        return dict(status='pass', reason='verified: "' + verified[0]['text'] + '"', verified=verified, flagged=flagged)
    if flagged:
        return dict(status='review', reason='matched but unverified: ' + '; '.join(flagged[0]['notes']), verified=[], flagged=flagged)
    if cores:
        return dict(status='review', reason='claim wording is present but no accepted frame matched (subject, relation or scope unverified)',
                    verified=[], flagged=[])
    for b in cl.get('borderline', []):
        if find(b, text, lang):
            return dict(status='review', reason=f'borderline wording "{b}" (not accepted automatically)', verified=[], flagged=[])
    for w in cl.get('rejected', []):
        if find(w, text, lang):
            return dict(status='fail', reason=f'weakened or changed: "{w}"', verified=[], flagged=[])
    return dict(status='fail', reason='missing: the claim is not in the output', verified=[], flagged=[])


def entitlements(cand, text):
    """(tag, claim span of the exact wording) for one matched frame."""
    out = []
    s0, e0 = cand['span']
    for ex in cand['frame'].get('exempt', []):
        i = text[s0:e0].lower().find(ex['mask'].lower())
        if i >= 0:
            out.append((ex['tag'], (s0 + i, s0 + i + len(ex['mask']))))
    return out


def masked(text, spans, token):
    for s, e in sorted(set(spans), reverse=True):
        text = text[:s] + token + text[e:]
    return text


def fix_hits(cp, text, had_emoji=False, ignore_tags=()):
    return {(n, t) for n, t, _ in cp.check(text)
            if '(review' not in t and not (t == 'emoji' and had_emoji) and t not in ignore_tags}


def grade_claims(cp, inp, out, defs, lang='en', had_emoji=False, ignore_tags=()):
    """The claim-aware replacement for 'every fix-level hit fails'. With no claim definitions it is exactly that rule.
    Returns dict(claims, exempt, hits_left, hits_pending, fail, review). hits_left are tags that fail; hits_pending are tags that
    would be excused if the claims in review were approved by a person."""
    hits = fix_hits(cp, out, had_emoji, ignore_tags)
    res = dict(claims={}, exempt=[], hits_left=sorted({t for _, t in hits}), hits_pending=[], fail=[], review=[])
    if not defs:
        return res
    text = strip_code(out)
    spans = sentence_spans(text, lang)
    inp_spans = sentence_spans(inp, lang)
    ev = {}
    for cl in defs:
        ctx = ' '.join(inp[s:e] for s, e in inp_spans if norm(cl['input']).lower() in norm(inp[s:e]).lower())
        ev[cl['id']] = evaluate_claim(cl, ctx, text, spans, lang, inp)
    shares = {c['id']: set(c.get('shares', [])) for c in defs}
    ids = [c['id'] for c in defs]
    for i, a in enumerate(ids):  # one wording must not satisfy two claims unless the case declares them to share it
        for b in ids[:i]:
            if ev[a]['status'] == 'pass' and ev[b]['status'] == 'pass' and b not in shares[a] and a not in shares[b]:
                if any(x['span'][0] < y['span'][1] and y['span'][0] < x['span'][1] for x in ev[a]['verified'] for y in ev[b]['verified']):
                    ev[a].update(status='review', reason=f'its wording overlaps claim "{b}" (not declared as shared)', verified=[])
    for cl in defs:
        e = ev[cl['id']]
        res['claims'][cl['id']] = dict(status=e['status'], reason=e['reason'])
        (res['fail'] if e['status'] == 'fail' else res['review'] if e['status'] == 'review' else []).append(f'{cl["id"]}: {e["reason"]}')
    ok_ent, pend_ent = [], []  # (tag, span, claim id)
    for cl in defs:
        e = ev[cl['id']]
        if e['status'] == 'pass':
            ok_ent += [(t, sp, cl['id']) for c in e['verified'] for t, sp in entitlements(c, text)]
        elif e['status'] == 'review':
            pend_ent += [(t, sp, cl['id']) for c in e['flagged'] for t, sp in entitlements(c, text)]
            for fr in cl['frames']:  # review claim, wording unmatched: its exempt wordings, wherever they stand
                for ex in fr.get('exempt', []):
                    pend_ent += [(ex['tag'], sp, cl['id']) for sp in find(ex['mask'], text, lang)]
    left, pending = set(), set()
    for n, t in sorted(hits):
        if n == 0 or 'cluster' in t:
            left.add(t)
            continue
        lo, hi = line_bounds(out, n)
        pick = lambda ents: [(sp, cid) for tg, sp, cid in ents if tg == t and lo <= sp[0] and sp[1] <= hi]
        tok = NEUTRAL.get(lang, 'thing')
        for ents, bucket in ((ok_ent, 'exempt'), (ok_ent + pend_ent, 'pending')):
            got = pick(ents)
            if got and (n, t) not in fix_hits(cp, masked(out, [sp for sp, _ in got], tok), had_emoji, ignore_tags):
                if bucket == 'exempt':
                    res['exempt'].append(dict(line=n, tag=t, claims=sorted({c for _, c in got})))
                else:
                    pending.add(t)
                break
        else:
            # The checker's own --original rule: a reader sign-off the author wrote stays theirs when reworded.
            # A person still reads it, so it is pending and not a pass.
            line = out.splitlines()[n - 1]
            (pending if t in cp.CHATBOT_TAGS and cp.authors_signoff(t, line, out, inp) else left).add(t)
    res['hits_left'] = sorted(left)
    res['hits_pending'] = sorted(pending - left)
    return res


CLAIM_KEYS = {'id', 'input', 'core', 'frames', 'rejected', 'borderline', 'shares'}
FRAME_KEYS = {'text', 'original', 'exempt', 'pronoun', 'boundary'}
PRONOUN_KEYS = {'words', 'antecedents', 'competitors'}


class ClaimDefinitionError(ValueError):
    """The claim definitions are missing, malformed or do not match the declaration. Raised, never papered over."""


def _phrases(v, allow_empty=False):
    return isinstance(v, list) and (allow_empty or bool(v)) and all(isinstance(x, str) and x.strip() for x in v)


def _frame_problems(cid, i, fr):
    where = f'{cid} frame {i + 1}'
    if not isinstance(fr, dict):
        return [f'{where}: is not an object']
    p = [f'{where}: unknown field "{k}"' for k in fr if k not in FRAME_KEYS]
    text = fr.get('text')
    if not (isinstance(text, str) and text.strip()):
        return p + [f'{where}: missing "text"']
    if '{' in GROUP.sub('', text) or '}' in GROUP.sub('', text):
        p.append(f'{where}: unbalanced or nested braces in "{text}"')
    groups = list(GROUP.finditer(text))
    named = [g for g in groups if g.group(1)]
    if len(named) > 1:
        p.append(f'{where}: more than one {{S=...}} group in "{text}"')
    if any(not a.strip() for g in named for a in g.group(2).split('|')):
        p.append(f'{where}: the {{S=...}} group has an empty alternative')
    for k in ('original', 'boundary'):
        if k in fr and not isinstance(fr[k], bool):
            p.append(f'{where}: "{k}" must be true or false')
    ex = fr.get('exempt', [])
    if not isinstance(ex, list):
        p.append(f'{where}: "exempt" must be a list')
    else:
        for e in ex:
            if not (isinstance(e, dict) and set(e) == {'tag', 'mask'} and all(isinstance(e[k], str) and e[k].strip() for k in e)):
                p.append(f'{where}: an exemption needs a "tag" and a "mask" (and nothing else): {e!r}')
    pr = fr.get('pronoun')
    if pr is not None:
        if not isinstance(pr, dict):
            p.append(f'{where}: "pronoun" must be an object')
        else:
            p += [f'{where}: unknown pronoun field "{k}"' for k in pr if k not in PRONOUN_KEYS]
            if not _phrases(pr.get('words')):
                p.append(f'{where}: "pronoun" needs a list of "words"')
            if not _phrases(pr.get('antecedents')):
                p.append(f'{where}: "pronoun" needs a list of "antecedents"')
            if 'competitors' in pr and not _phrases(pr['competitors'], True):
                p.append(f'{where}: "competitors" must be a list of phrases')
            if not named:
                p.append(f'{where}: "pronoun" needs an {{S=...}} group in the frame text')
    if not p:
        try:
            compile_frame(fr, 'en')
        except re.error as e:
            p.append(f'{where}: the frame text does not compile ({e})')
    return p


def shape_problems(cl):
    """Structural problems of one claim definition (types, required fields, unknown fields, frame text, exemptions, pronoun)."""
    if not isinstance(cl, dict):
        return ['a claim definition is not an object']
    cid = cl['id'] if isinstance(cl.get('id'), str) and cl['id'].strip() else '?'
    p = [f'{cid}: unknown field "{k}"' for k in cl if k not in CLAIM_KEYS]
    if cid == '?':
        p.append('a claim has no "id"')
    if not (isinstance(cl.get('input'), str) and cl['input'].strip()):
        p.append(f'{cid}: missing "input"')
    if 'core' not in cl or cl['core'] in (None, [], ''):
        p.append(f'{cid}: missing "core"')
    elif not _phrases(cl['core']):
        p.append(f'{cid}: "core" must be a list of phrases')
    for k in ('rejected', 'borderline', 'shares'):
        if k in cl and not _phrases(cl[k], True):
            p.append(f'{cid}: "{k}" must be a list of phrases')
    if not (isinstance(cl.get('frames'), list) and cl['frames']):
        p.append(f'{cid}: missing "frames"')
    else:
        for i, fr in enumerate(cl['frames']):
            p += _frame_problems(cid, i, fr)
    return p


def validate(defs, inp, lang='en', tags=None):
    """Problems in a case's claim definitions, as a list of strings (empty = fine). Run against the case's input.txt.
    Malformed metadata is reported, never raised. tags: when given, the checker tags an exemption may name (those the checker reports for input.txt)."""
    if not isinstance(defs, list) or not defs:
        return ['the claim list is missing or empty']
    probs = []
    for cl in defs:
        probs += shape_problems(cl)
    if probs:
        return probs  # the rest needs well-formed definitions
    ids = [c['id'] for c in defs]
    if len(set(ids)) != len(ids):
        probs.append('duplicate claim ids')
    text = strip_code(inp)
    inp_spans = []
    for cl in defs:
        cid = cl['id']
        if norm(cl['input']).lower() not in norm(inp).lower():
            probs.append(f'{cid}: input phrase "{cl["input"]}" is not in input.txt')
        if not any(find(c, text, lang) for c in cl['core']):
            probs.append(f'{cid}: none of its core phrases is in input.txt')
        for k in ('rejected', 'borderline'):
            for w in cl.get(k, []):
                if find(w, text, lang):
                    probs.append(f'{cid}: "{w}" is listed as {k} but the author wrote it')
        if not any(fr.get('original') for fr in cl['frames']):
            probs.append(f'{cid}: no frame is marked original')
        mine = []
        for fr in cl['frames']:
            plain = GROUP.sub(lambda m: m.group(2), fr['text']).lower()
            for g in GROUP.finditer(fr['text']):
                alts = {a.strip().lower() for a in g.group(2).split('|')}
                if g.group(1) and alts & (PRONOUNS | {w.lower() for w in fr.get('pronoun', {}).get('words', [])}):
                    probs.append(f'{cid}: a pronoun is listed as an ordinary subject in "{fr["text"]}" (use the "pronoun" field, which checks the antecedent)')
            for ex in fr.get('exempt', []):
                if 'cluster' in ex['tag']:
                    probs.append(f'{cid}: "{ex["tag"]}" is a whole-text hit; those are never excused')
                if tags is not None and ex['tag'] not in tags:
                    probs.append(f'{cid}: exemption tag "{ex["tag"]}" is not a tag the checker reports for input.txt')
                if ex['mask'].lower() not in plain:
                    probs.append(f'{cid}: mask "{ex["mask"]}" is not in frame "{fr["text"]}"')
            hit = [m.span() for rx, p in compile_frame(fr, lang) for m in rx.finditer(text)]
            if fr.get('original') and not hit:
                probs.append(f'{cid}: original frame "{fr["text"]}" does not match input.txt')
            mine += hit
        inp_spans.append((cid, set(cl.get('shares', [])), mine))
        for s in cl.get('shares', []):
            if s not in ids:
                probs.append(f'{cid}: shares unknown claim "{s}"')
    for i, (a, sa, xa) in enumerate(inp_spans):
        for b, sb, xb in inp_spans[:i]:
            if b not in sa and a not in sb and any(x[0] < y[1] and y[0] < x[1] for x in xa for y in xb):
                probs.append(f'{a} and {b} match overlapping wording in input.txt without declaring "shares"')
    return probs


def load_declared(cases_dir, enabled, outside=(), cp=None):
    """Load cases/claims.json and check it against the declaration. Raises ClaimDefinitionError (never falls back to the old grading) when:
    claims.json is missing or not JSON, its case ids differ from `enabled`, a declared case is unknown or not a rewrite case, a rewrite case is
    neither enabled nor listed in `outside` (cases intentionally left to the old rule), or any definition fails validate()."""
    cases_dir = pathlib.Path(cases_dir)
    f = cases_dir / 'claims.json'
    if not f.exists():
        raise ClaimDefinitionError(f'{f} is missing, but claim grading is declared for: {", ".join(enabled)}')
    try:
        data = json.loads(f.read_text(encoding='utf-8'))
        cases = json.loads((cases_dir / 'cases.json').read_text(encoding='utf-8'))
    except ValueError as e:
        raise ClaimDefinitionError(f'claims.json or cases.json is not valid JSON: {e}') from e
    byid = {c['id']: c for c in cases}
    probs = []
    if not isinstance(data, dict):
        raise ClaimDefinitionError('claims.json must be an object keyed by case id')
    for cid in sorted(set(data) - set(enabled)):
        probs.append(f'claims.json has "{cid}", which is not declared claim-enabled')
    for cid in sorted(set(enabled) - set(data)):
        probs.append(f'"{cid}" is declared claim-enabled but has no entry in claims.json')
    for cid in sorted(set(enabled) & set(outside)):
        probs.append(f'"{cid}" is declared both claim-enabled and outside claim grading')
    for cid in list(enabled) + list(outside):
        if cid not in byid:
            probs.append(f'declared case "{cid}" is not in cases.json')
        elif not byid[cid]['kind'].startswith('rewrite'):
            probs.append(f'declared case "{cid}" is not a rewrite case')
    for c in cases:
        if c['kind'].startswith('rewrite') and c['id'] not in enabled and c['id'] not in outside:
            probs.append(f'rewrite case "{c["id"]}" is neither claim-enabled nor declared outside claim grading')
    for cid in enabled:
        entry = data.get(cid)
        if entry is None or cid not in byid:
            continue
        if not isinstance(entry, dict) or set(entry) != {'claims'}:
            probs.append(f'{cid}: the entry must be {{"claims": [...]}}')
            continue
        src = cases_dir / cid / 'input.txt'
        if not src.exists():
            probs.append(f'{cid}: input.txt is missing')
            continue
        inp = src.read_text(encoding='utf-8')
        tags = {t for _, t, _ in cp.check(inp) if '(review' not in t} if cp else None
        probs += [f'{cid}: {p}' if not p.startswith(cid) else p for p in validate(entry['claims'], inp, byid[cid].get('lang', 'en'), tags)]
    if probs:
        raise ClaimDefinitionError('claim definitions are invalid:\n  ' + '\n  '.join(probs))
    return data
