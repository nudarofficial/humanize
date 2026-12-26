#!/usr/bin/env python3
# check_patterns.py: flags AI-writing tells listed on Wikipedia's Signs of AI writing page (read 6 December 2026).
# Part of the humanize skill. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Usage: python3 check_patterns.py [--fix-only] [--neutral] [--original before.txt | --brief brief.txt] draft.txt   (or pipe text in).
# --neutral: for languages without their own list; only chatbot markup, placeholder, bold-label bullet, number and
# link hits are reported.
# --original: formatting, claim wording and reader sign-offs the author already had are review-level, and links, numbers or strength
# words the draft lost, numbers or links it added, and added speaker words, intensifiers, "!" or "?" are listed.
# --brief: for new text; numbers and links the brief does not have are listed.
# Exit codes: 0 no hits, 1 hits found, 2 the check did not run (unreadable or non-UTF-8 input, or an internal error).
# Hits marked (review) are often fine in context: judge them instead of deleting on sight.
# English lists follow Wikipedia, plus some words that are not in its word lists (checked against the page
# on 19 December 2026; a few appear there only inside example sentences or prose): seamless, transformative,
# game-changer, synergy, unlock, elevate, realm, myriad, plethora, ever-evolving and embark (with their
# inflected forms) in WORDS, and notably, moreover and furthermore in SOFT. The Spanish (ES_PHRASES) and Chinese
# (ZH_PHRASES) lists are nudarofficial's editorial lists of stock phrases common in chatbot output
# in those languages, built from the research in docs/RESEARCH_AND_ROADMAP.md (in the repository, not in the skill folder); Wikipedia's page
# covers English only. For other languages, use --neutral.
# Context first: one listed word or phrase is weak evidence, because people write all of them.
# Single AI-vocabulary words are review-level; three or more different ones in a text are a hit. Forms of one
# word (delve, delves) count once.
import re
from collections import Counter
import sys
import unicodedata

APOS = chr(39)
EM, BULLET, ARROW = chr(0x2014), chr(0x2022), chr(0x21A9)
CURLY = chr(0x2018) + chr(0x2019) + chr(0x201C) + chr(0x201D)

WORDS = '''additionally|align with|aligns with|boasts|bolstered|crucial|deep dive|delve|delves|delving|
emphasizing|enduring|enhance|enhances|enhanced|enhancing|foster|fosters|fostering|garner|garnered|
highlight|highlights|highlighted|highlighting|interplay|intricate|intricacies|landscape|meticulous|
meticulously|pivotal|robust|showcase|showcases|showcased|showcasing|tapestry|testament|underscore|
underscores|underscored|underscoring|valuable|vibrant|leverage|leveraging|multifaceted|quietly|
universally|echoed|dependable|seamless|seamlessly|transformative|game-changer|game-changing|synergy|
unlock|unlocks|unlocking|elevate|elevates|elevating|realm|myriad|plethora|ever-evolving|embark|
nestled|groundbreaking|renowned|profound|exemplifies|resonate with|resonates with'''
SOFT = '''challenge|challenges|clearer|matters|practical|prioritize|prioritise|steady|key|causal|
empirical|correlate|notably|moreover|furthermore'''

# Forms that count as one word in the cluster rule.
FORMS = {form: group.split('|')[0] for group in (
    'delve|delves|delving', 'enhance|enhances|enhanced|enhancing', 'foster|fosters|fostering', 'garner|garnered',
    'highlight|highlights|highlighted|highlighting', 'intricate|intricacies', 'meticulous|meticulously',
    'showcase|showcases|showcased|showcasing', 'underscore|underscores|underscored|underscoring',
    'leverage|leveraging', 'seamless|seamlessly', 'game-changer|game-changing', 'unlock|unlocks|unlocking',
    'elevate|elevates|elevating', 'align with|aligns with', 'resonate with|resonates with',
    'challenge|challenges', 'prioritize|prioritise') for form in group.split('|')}

PHRASES = {
 'significance': '''stands as|serves as|served as|a testament to|is a reminder|crucial role|
pivotal role|vital role|significant role|key role|pivotal moment|crucial moment|key moment|
underscores its importance|highlights its importance|underscores the importance|highlights the importance|
underscored the importance|highlighted the importance|underscoring the importance|highlighting the importance|
reflects broader|reflects the broader|symbolizing|setting the stage|marks a shift|marking a shift|
represents a shift|turning point|evolving landscape|focal point|indelible mark|deeply rooted|
forms part of the wider|distinction matters because|shaped conversations|shaped discussions|
shaped the debate|generated debate|sparked debate|prompted broader reflection|wider discussions about''',
 'promotional': '''in the heart of|natural beauty|diverse array|commitment to|rich cultural heritage''',
 'notability': '''independent coverage|media outlets|trade publications|tech outlets|business outlets|
music outlets|featured in|profiled in|cited in|extensively documented''',
 'identifies-as': '''identifies him as|identifies her as|identifies them as|identified him as|
identified her as|lists him as|lists her as|describes him as|describes her as|was identified by|
is listed in|profile lists''',
 'online-presence': '''social media presence|digital presence|online presence''',
 'ing-tail': ''', highlighting|, underscoring|, emphasizing|, ensuring|, reflecting|, symbolizing|
, contributing to|, cultivating|, fostering|, encompassing|, enhancing|, showcasing|, demonstrating|
, cementing|, solidifying|, reinforcing|valuable insight''',
 'vague-link': '''associated with|connected with|connected to|in connection with|in association with|
ventured into''',
 'weasel': '''industry reports|observers have cited|observers have noted|experts argue|experts say|
experts agree|experts suggest|some critics|some experts|some observers|some analysts|several sources|
several publications|numerous sources|various sources|described in scholarship|many believe''',
 'challenges-formula': '''faces several challenges|faces challenges|despite these challenges|
despite its challenges|future outlook|future prospects|challenges and legacy|awards and recognition''',
 'is-has-dodge': '''functions as|operates as|represents a|represents an|boasts a|boasts an|features a|
features an|refers to|holds the distinction''',
 'parallelism': '''not only|not just|'t just|not merely|'t merely|not simply''',
 'contrast': '''rather than|no longer''',
 'source-hedge': '''details are limited|details are scarce|details remain limited|not widely available|
not widely documented|not widely disclosed|not widely known|in the provided sources|
in the available sources|in the search results|based on available information|
based on the available information|should be treated as|should be presented as|
should be understood as|should be viewed as|should be read as|does not by itself|
should not be confused with|low profile|personal life private|personal details private|
important to note|worth noting|worth mentioning|it should be noted''',
 'chatbot': '''i hope this helps|of course!|certainly!|absolutely!|you're absolutely right|
is there anything else|detailed breakdown|great question|as an ai|language model|my last knowledge update|
my last training update|i'm sorry, but|wikipedia-style|before publishing|before submitting''',
 'chatbot-soft': '''would you like|let me know|here is a |here's a |here is an |here's an |feel free to|
happy to help''',
 'placeholder': '''xx-xx|example.com|insert_|add your|insert your|(if available)|lorem ipsum''',
 'chatbot-markup': '''oaicite|contentreference|oai_citation|turn0search|attributableindex|[cite:|
start_span|end_span|<mark>|grok_card|grok-card|grok_render|[attached_file:|[web:|ppl-ai-file-upload|
:::writing|utm_source=chatgpt|utm_source=openai|utm_source=copilot|referrer=grok|```wikitext''',
 'summary-ending': '''in summary|in conclusion|to sum up|to summarize|all in all|in essence''',
 'change-note': '''improved clarity|improved the clarity|improved flow|improved the flow|
improved readability|refined the tone|refined tone|refined the language|streamlined|while preserving|
while retaining|ensured that|ensured neutrality|for clarity|for better clarity|for better flow|
in compliance with|sourced content|verified content|sourced information|reviewer feedback|
preserved the original|preserved existing|retained the original|improved sourcing|improved neutrality|
neutral tone|encyclopedic tone|independent sources|with independent|added coverage''',
 'service-voice': '''carefully reviewed|apologize for any inconvenience|apologise for any inconvenience|
if there are specific issues|if there are any specific issues|unsubstantiated speculation''',
 'stiff-word': '''authored|relocated|utilize|utilizes|utilized|utilizing|utilization|utilise|utilised|
attempted|passed away''',
 'social-hook (talk page)': '''here's the thing|the truth is|here's the best part|here's the crazy part|
part nobody tells you|part no one tells you|no one talks about|nobody talks about''',
}
# Spanish: matched on lowercased text with accents removed, so "cabe señalar" and "cabe senalar"
# match the same entry. Spanish rules run on paragraphs that look Spanish (see spanish_lines).
ES_PHRASES = {
 'es-significance': '''juega un papel crucial|juega un papel fundamental|juega un papel clave|juega un papel vital|
desempena un papel crucial|desempena un papel fundamental|un papel crucial|un papel fundamental|piedra angular|
marca un antes y un despues|un antes y un despues|un testimonio de|es testimonio de|se erige como|
en el mundo actual|en el panorama actual|en un mundo cada vez mas|en la era digital|en el vertiginoso mundo|
lo que subraya|lo que pone de manifiesto|subrayando su|dejando una huella|
huella imborrable|nuevos horizontes|redefinir la forma''',
 'es-promotional': '''en el corazon de|enclavado en|enclavada en|una joya|joya escondida|una experiencia unica|
sin igual|rico patrimonio|rica herencia|fascinante mundo|mundo fascinante|vibrante''',
 'es-weasel': '''los expertos senalan|los expertos coinciden|los expertos afirman|segun los expertos|muchos expertos|
algunos expertos|diversos estudios|numerosos estudios|segun algunas fuentes|muchos consideran|algunos criticos|
se considera ampliamente''',
 'es-filler': '''cabe destacar|cabe senalar|cabe mencionar|cabe resaltar|es importante destacar|es importante senalar|
es importante mencionar|vale la pena mencionar|vale la pena destacar|sin lugar a dudas|
no cabe duda de que|sin duda alguna''',
 'es-summary-ending': '''en conclusion|en resumen|en definitiva|en sintesis|para concluir|en ultima instancia|
a fin de cuentas''',
 'es-chatbot': '''espero que esto te sea util|espero que te sea util|espero que esto ayude|espero haberte ayudado|
excelente pregunta|buena pregunta|como modelo de lenguaje|como inteligencia artificial,''',
 'es-parallelism': '''no solo|no se trata solo de|no es solo|sino tambien|no se trata de''',
 'es-hype': '''sumergirse en|sumergete en|adentrarse en|adentremonos|profundizar en|potenciar|revolucionar|
revolucionario|revolucionaria|transformador|transformadora|desbloquear|llevar al siguiente nivel|sinergia|
panorama|ecosistema''',
 'es-chatbot-soft': '''no dudes en|si tienes alguna pregunta|si necesitas mas|claro, aqui tienes|aqui tienes|quieres que''',
 'es-common': '''es importante tener en cuenta|un hito|lo que refleja|lo que evidencia''',
 'es-connector': '''ademas,|asimismo,|por otro lado,|por ultimo,|en este sentido,|de igual manera,|cabe anadir''',
}
# Review-level: common in ordinary Spanish (emails, support replies, news), a sign only in bulk.
ES_REVIEW = {'es-summary-ending', 'es-connector', 'es-hype', 'es-parallelism', 'es-chatbot-soft', 'es-common'}
ES_WORDS = {'de', 'la', 'que', 'el', 'en', 'y', 'los', 'del', 'las', 'por', 'un', 'una', 'para', 'con', 'es',
            'se', 'su', 'al', 'lo', 'como', 'mas', 'pero', 'sus', 'este', 'esta', 'entre', 'cuando', 'muy',
            'sin', 'sobre', 'tambien', 'nos', 'tiene', 'son', 'fue', 'han', 'hay', 'donde', 'porque'}
EN_WORDS = {'the', 'and', 'of', 'to', 'is', 'in', 'that', 'it', 'for', 'was', 'with', 'as', 'on', 'are',
            'this', 'be', 'by', 'have', 'from', 'at', 'not', 'but', 'they', 'you', 'we', 'his', 'her'}


def es_norm(text):
    out = []
    for c in unicodedata.normalize('NFD', text.lower().replace(chr(0x2019), APOS)):
        if unicodedata.category(c) != 'Mn':
            out.append(c)
    return unicodedata.normalize('NFC', ''.join(out))


def is_spanish(text):
    words = [w.strip('.,;:!?()[]{}"' + APOS + chr(0xBF) + chr(0xA1) + chr(0xAB) + chr(0xBB)) for w in es_norm(text).split()]
    words = [w for w in words if w]
    if len(words) < 5:
        return False
    es_n = sum(w in ES_WORDS for w in words)
    en_n = sum(w in EN_WORDS for w in words)
    marks = sum(text.count(c) for c in (chr(0xBF), chr(0xA1), chr(0xF1)))
    return es_n + 2 * marks >= 3 and es_n + 2 * marks > 1.5 * en_n



# Chinese (Simplified): matched after NFKC normalization (full-width ASCII becomes half-width) with
# whitespace removed. Chinese rules run on lines that are mostly Han characters with no Japanese kana.
# Sources: HC3 (Guo et al. 2023), Jian Shengyu in Chinese Social Sciences Today (3 July 2026),
# RUC Xinwenfang's analysis of AI essays (Huxiu, 24 September 2025), TMTPost on DeepSeek style
# (30 June 2025). See references/patterns-zh.md.
ZH_PHRASES = {
 'zh-significance': """起着至关重要的作用|发挥着至关重要的作用|起着举足轻重的作用|发挥着举足轻重的作用|扮演着重要的角色|
扮演着至关重要的角色|扮演着关键角色|具有里程碑意义|里程碑式的|有力的见证|有力见证|不可磨灭的印记|不可磨灭的贡献|
浓墨重彩的一笔|彰显了|彰显出|深刻诠释了|生动诠释了|书写了传奇""",
 'zh-weasel': """有专家指出|有专家表示|有关专家指出|业内人士指出|业内人士认为|有研究表明|有研究显示|
据业内人士|不少专家认为|许多专家认为|多位专家表示""",
 'zh-filler': """值得注意的是|需要指出的是|需要注意的是|值得一提的是|毋庸置疑|不可否认的是|不言而喻""",
 'zh-chatbot': """如果你还有其他问题|如果您还有其他问题|如有其他问题|欢迎随时提问|作为一个人工智能|
作为人工智能语言模型|作为AI语言模型|作为一个AI|作为一个语言模型|这是一个很好的问题|好问题!|当然可以!|
截至我的知识更新|截至我最后一次更新""",
 'zh-source-hedge': """公开资料有限|公开信息有限|目前公开资料较少|根据现有资料|根据可获得的信息|根据目前可获得|
相关信息并未公开|未被广泛报道|不应被视为|不应被理解为|并不足以证明""",
 'zh-summary-ending': """总而言之|综上所述|总的来说|由此可见|不难看出|简而言之|归根结底""",
 'zh-template-opener': """在信息爆炸的时代|在数字化时代""",
 'zh-hype': """赋能|助力|抓手|闭环|底层逻辑|颗粒度|深度融合|全方位|多维度|深度剖析|深入探讨|一场革命|
重塑|颠覆|解锁|新范式|无缝""",
 'zh-sci-metaphor': """量子纠缠|熵增|拓扑|克莱因瓶|赛博|时间的褶皱|时间褶皱|坍缩""",
 'zh-chatbot-soft': """以下是|让我们一起|一起来看看|你的观察很敏锐|我能理解你的感受|我来为你""",
 'zh-common': """发挥着重要作用|发挥重要作用|具有重要意义|重要意义|不可或缺|举足轻重""",
}
ZH_REVIEW = {'zh-summary-ending', 'zh-template-opener', 'zh-hype', 'zh-sci-metaphor', 'zh-chatbot-soft', 'zh-common'}
ZH_PATTERNS = [
 (re.compile('扮演(?:着|了)[^,。!?;]{0,6}(?:重要|关键|核心|举足轻重|至关重要|不可或缺)的?角色'), 'zh-significance'),
 (re.compile('希望(?:以上|这些|本文|这篇|这个)?(?:内容|回答|信息|建议|解答)?(?:能|可以)?对(?:你|您)有(?:所)?帮助'), 'zh-chatbot'),
 (re.compile('(?:开启|谱写|书写|翻开)了?[^,。!?;]{0,10}(?:新篇章|新的篇章)'), 'zh-significance'),
 (re.compile('注入了?[^,。!?;]{0,8}(?:活力|动能|动力)'), 'zh-significance'),
 (re.compile('在(?:当今|这个)[^,。!?;]{0,12}(?:时代|社会|世界)'), 'zh-template-opener (review)'),
 (re.compile('随着[^,。!?;]{1,16}的(?:不断|快速|飞速|迅猛|日益)?(?:发展|进步|普及)'), 'zh-template-opener (review)'),
 (re.compile('不是[^,。!?;]{1,18}[,]?而是'), 'zh-contrast: 不是…而是 (review)'),
 (re.compile('不仅仅是[^。!?;]{1,24}更是|不仅[^。!?;]{1,24}更是'), 'zh-parallelism: 不仅…更是'),
 (re.compile('与其说[^。!?;]{1,24}不如说'), 'zh-parallelism: 与其说…不如说'),
 (re.compile('这不是[^。!?;]{1,18}[,。]这是'), 'zh-parallelism: 这不是…这是'),
]
KANA = re.compile('[぀-ヿ]')


def han_count(text):
    return sum(1 for c in text if '一' <= c <= '鿿' or '㐀' <= c <= '䶿')


def is_chinese_line(line):
    letters = sum(1 for c in line if c.isalpha())
    han = han_count(line)
    return han >= 4 and not KANA.search(line) and han >= 0.5 * max(letters, 1)


def zh_norm(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text))


def zh_sentences(text):
    return [x for x in re.split('[。!?;\n]+', zh_norm(text)) if x]

REVIEW = {'vague-link', 'notability', 'identifies-as', 'is-has-dodge', 'summary-ending', 'change-note', 'stiff-word',
          'contrast', 'chatbot-soft'}
SMALL = {'a', 'an', 'the', 'and', 'or', 'of', 'in', 'on', 'to', 'for', 'with', 'at', 'by', 'vs', 'from'}
SUBJECTS = {'i', 'we', 'you', 'they', 'he', 'she', 'it', 'then'}


# Leaked search markers such as turn0search0: digits follow the word, so whole-word matching misses them.
TURN_CODE = re.compile(r'turn\d+(?:search|view|news|image|fetch|forecast|finance|sports)\d+')


def split(block):
    return [p for p in block.replace(chr(10), '').split('|') if p]


def has(low, phrase):
    i = low.find(phrase)
    while i != -1:
        j = i + len(phrase)
        left = i == 0 or not phrase[0].isalnum() or not low[i - 1].isalnum()
        right = j == len(low) or not phrase[-1].isalnum() or not low[j].isalnum()
        if left and right:
            return True
        i = low.find(phrase, i + 1)
    return False


def sentences(text):
    out, cur = [], ''
    for ch in text:
        cur += ch
        if ch in '.!?':
            out.append(cur.strip())
            cur = ''
    if cur.strip():
        out.append(cur.strip())
    return [s for s in out if s]


def triple(sent):
    t = sent.replace(',', ' , ').split()
    for i, w in enumerate(t):
        if w.lower() not in ('and', 'or') or i + 1 >= len(t):
            continue
        nxt = t[i + 1].lower()
        if nxt in SUBJECTS or nxt.startswith('i' + APOS):
            continue
        j = i - 1
        if j >= 0 and t[j] == ',':
            j -= 1
        k = j
        while k >= 0 and t[k] != ',' and j - k < 2:
            k -= 1
        if k < 1 or t[k] != ',' or k == j:
            continue
        if t[k - 1] != ',':
            return True
    return False


def bullet_rest(s):
    if s[:2] in ('- ', '* ') or s[:1] == BULLET:
        return s[1:].strip()
    tok = s.split(' ', 1)
    if len(tok) == 2 and tok[0][:-1].isdigit() and tok[0][-1:] in '.)':
        return tok[1].strip()
    return None


def spanish_lines(lines, whole):
    """Line number (from 1) -> whether the Spanish rules apply, decided for each paragraph."""
    out, para = {}, []
    for n, line in enumerate(lines + [''], 1):
        if line.strip():
            para.append((n, line))
            continue
        block = ' '.join(l for _, l in para)
        words = [w.strip('.,;:!?()') for w in es_norm(block).split()]
        if is_spanish(block):
            es = True
        elif sum(w in EN_WORDS for w in words) >= 3 and sum(w in EN_WORDS for w in words) > sum(w in ES_WORDS for w in words):
            es = False
        else:
            es = whole
        out.update((i, es) for i, _ in para)
        para = []
    return out


def check(text):
    hits, lines = [], text.splitlines()
    vocab, soft = split(WORDS), split(SOFT)
    phrases = {tag: split(block) for tag, block in PHRASES.items()}
    es_at = spanish_lines(lines, is_spanish(text))
    es_phrases = {tag: split(block) for tag, block in ES_PHRASES.items()}
    zh_phrases = {tag: [zh_norm(p) for p in split(block)] for tag, block in ZH_PHRASES.items()}
    zh_lines = [l for l in lines if is_chinese_line(l)]
    chinese = len(''.join(zh_lines)) >= 0.5 * len(''.join(lines)) if zh_lines else False
    soft_seen, vocab_seen, heads, table, prose = set(), set(), [], [], []
    fence = False
    for n, line in enumerate(lines, 1):
        s = line.strip()
        # Code blocks are left as written, so skip them. The opening fence line
        # is still checked, which catches leaked markup such as ```wikitext.
        if s.startswith(('```', '~~~')):
            fence = not fence
            if not fence:
                continue
        elif fence:
            continue
        low = line.lower().replace(chr(0x2019), APOS)
        spanish = es_at.get(n, False)
        add = lambda tag: None if (n, tag, s) in hits else hits.append((n, tag, s))
        zh_line = is_chinese_line(line)
        if EM in line:
            if zh_line:
                if line.replace(EM * 2, '').count(EM): add('single dash (review: Chinese uses —— as the dash)')
            else:
                add('em-dash (review: the raya is normal in Spanish dialogue and asides)' if spanish else 'em-dash')
        if ' -- ' in line: add('double-hyphen dash')
        if any(c in line for c in CURLY) and not zh_line:
            add('curly quotes (review: fine as second-level quotes in Spanish)' if spanish else 'curly quotes')
        if any(0x1F300 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF or ord(c) in (0x2B50, 0x2705, 0x274C) for c in line):
            add('emoji')
        if line.count('**') >= 2 or line.count('__') >= 2: add('bold')
        if ARROW in line or (chr(0x3010) in line and chr(0x2020) in line) or TURN_CODE.search(low): add('chatbot-markup')
        if s[:1] == BULLET: add('bullet character')
        if len(s) >= 3 and set(s) <= set('-*_'): add('horizontal rule')
        rest = bullet_rest(s)
        if rest is not None:
            head = rest.split(':', 1)[0]
            if rest.startswith('**') and ':' in rest[:60]: add('bold-label bullet')
            elif ':' in rest[:42] and rest[:1].isupper() and len(head.split()) <= 5 and '.' not in head:
                add('label-colon bullet (review)')
        in_table = s.startswith('|')
        if in_table:
            table.append(n)
        elif table:
            if len(table) <= 4: hits.append((table[0], 'small table (review: would prose do?)', ''))
            table = []
        if s.startswith('#'):
            level = len(s) - len(s.lstrip('#'))
            title = s.lstrip('#').strip()
            heads.append((n, level))
            words = [w for w in title.split() if w[:1].isalpha()]
            body = [w for w in words[1:] if w.lower() not in SMALL]
            if len(body) >= 2 and all(w[0].isupper() for w in body): add('title-case heading')
            if ' and ' in title.lower(): add('X-and-Y heading (review)')
        elif s and rest is None and not in_table:
            prose.append(s)
        for w in vocab:
            if has(low, w):
                add('ai-vocab: ' + w + ' (review)')
                vocab_seen.add(w)
        soft_seen.update(w for w in soft if has(low, w))
        for tag, plist in phrases.items():
            if any(has(low, p) for p in plist):
                add(tag + (' (review)' if tag in REVIEW else ''))
        if '<!--' in line: add('hidden note in the text (review: notes left for the user?)')
        if spanish:
            esl = es_norm(line)
            for tag, plist in es_phrases.items():
                if any(has(esl, p) for p in plist):
                    add(tag + (' (review)' if tag in ES_REVIEW else ''))
        if zh_line:
            zl = zh_norm(line)
            for tag, plist in zh_phrases.items():
                if any(p in zl for p in plist):
                    add(tag + (' (review)' if tag in ZH_REVIEW else ''))
            for rx, tag in ZH_PATTERNS:
                if rx.search(zl): add(tag)
            if re.search('[\u4e00-\u9fff][,.?!:;](?![0-9a-zA-Z])', line):
                add('half-width punctuation in Chinese (review: use ，。？！)')
            if '"' in line: add('straight quotes in Chinese (review: use “” or 「」)')
            if re.search('[^、,，。]{1,8}、[^、,，。]{1,8}(?:、|和|与|及)[^、,，。]{1,8}[,，。]', line) and line.count('、') <= 2:
                add('three-item list (review)')
        for i in range(len(line)):
            if line[i] == '[':
                j = line.find(']', i)
                inner = line[i + 1:j] if j != -1 else ''
                if 2 <= len(inner) <= 40 and (inner[0].isupper() or not inner[0].isascii()) and all(c.isalpha() or c in ' ' + APOS for c in inner) and line[j + 1:j + 2] != '(':
                    add('placeholder')
                    break
        if any(triple(x) for x in sentences(s)): add('three-item list (review)')
    if table and len(table) <= 4: hits.append((table[0], 'small table (review: would prose do?)', ''))
    first = next((l.strip() for l in lines if l.strip()), '')
    if first.startswith('# '): hits.append((1, 'title heading at top (review)', first))
    for (n1, l1), (n2, l2) in zip(heads, heads[1:]):
        if l2 > l1 + 1: hits.append((n2, 'skipped heading level', lines[n2 - 1].strip()))
        if l2 > l1 and not any(x.strip() for x in lines[n1:n2 - 1]):
            hits.append((n1, 'heading with only subheadings', lines[n1 - 1].strip()))
    if len({FORMS.get(w, w) for w in soft_seen}) >= 3: hits.append((0, '2026 vocab cluster: ' + ', '.join(sorted(soft_seen)), ''))
    if len({FORMS.get(w, w) for w in vocab_seen}) >= 3: hits.append((0, 'ai-vocab cluster: ' + ', '.join(sorted(vocab_seen)), ''))
    if chinese:
        zall = zh_norm(text)
        if all(w in zall for w in ('首先', '其次')) and any(w in zall for w in ('最后', '再次', '此外')):
            hits.append((0, 'zh-enumeration: 首先…其次…最后 (review)', ''))
        zl = [len(x) for x in zh_sentences(text)]
        if len(zl) >= 8 and sum(12 <= k <= 40 for k in zl) / len(zl) >= 0.9 and max(zl) <= 50:
            hits.append((0, 'zh sentence lengths all similar (review: vary rhythm)', ''))
    sents = sentences(' '.join(prose))
    lows = [x.lower().replace(chr(0x2019), APOS) for x in sents]
    for a, x in enumerate(lows):
        if x.startswith(('overall,', 'ultimately,')): hits.append((0, 'summary-ending (review)', sents[a]))
        if (x.startswith(('it' + APOS + 's not ', 'it is not ', 'this is not ', 'that' + APOS + 's not ', 'it isn' + APOS + 't '))
                and any(m in x for m in (', it' + APOS + 's ', '; it' + APOS + 's ', ', but '))):
            hits.append((0, 'parallelism', sents[a]))
        cut = x.rfind(', not ')
        if cut != -1 and len(x[cut + 6:].split()) <= 4: hits.append((0, 'parallelism (X, not Y) (review: fine as a plain correction)', sents[a]))
        if x.startswith('here' + APOS + 's the') and ':' in x: hits.append((0, 'social-hook (colon reveal)', sents[a]))
        if a >= 2 and lows[a - 2].startswith('no ') and lows[a - 1].startswith('no ') and x.startswith(('just ', 'only ')):
            hits.append((0, 'parallelism (No X. No Y. Just Z.)', sents[a]))
    lens = [len(x.split()) for x in sents]
    if len(lens) >= 8 and max(lens) <= 25 and sum(8 <= k <= 20 for k in lens) / len(lens) >= 0.9:
        hits.append((0, 'sentences all sit in the 8-20 word band (review: vary length)', ''))
    joined = ' '.join(prose)
    if len(text.split()) >= 150 and not any(c in joined for c in ':;()?'):
        hits.append((0, 'flat punctuation, only commas and periods (review)', ''))
    return hits


# Formatting an author may have written. With --original these are review-level when the draft has no more
# of them than the original, so a hit the agent added still fails.
AUTHOR_TAGS = ('emoji', 'bold', 'title-case heading', 'horizontal rule', 'bullet character', 'skipped heading level',
               'heading with only subheadings')
# Claim wording. A hit is review-level when the original already had each matching phrase at least as often.
CLAIM_TAGS = ('significance', 'promotional', 'ing-tail', 'parallelism', 'weasel', 'online-presence', 'challenges-formula',
              'source-hedge', 'es-significance', 'es-promotional', 'es-weasel', 'zh-significance', 'zh-weasel', 'zh-parallelism')
# Asides about the text itself. They are cut even when the author wrote them, so --original does not downgrade them.
META_ASIDES = ('important to note', 'worth noting', 'worth mentioning', 'it should be noted')
STRENGTH = ('especially', 'particularly', 'seamlessly', 'pivotal', 'crucial', 'vital', 'essential', 'truly', 'deeply',
            'significantly', 'remarkably', 'testament', 'cornerstone', 'game-changer', 'game-changing', 'especialmente', 'fundamental',
            'clave', 'piedra angular', 'transformation', 'reminder', 'symbol', 'enduring', 'testimonio', '彰显', '里程碑', '变革', '尤为', '尤其', '至关重要', '举足轻重')
# Words that change who is speaking or add emphasis or praise. A tone request must not bring them in.
ADDED = ('we', 'our', 'us', 'you', 'your', 'here', 'very', 'really', 'truly', 'incredibly', 'wonderful', 'amazing', 'fantastic', 'real', 'proud',
         'thrilled', 'excited', 'all', 'what a', 'such a', 'nuestro', 'nuestra', 'nuestros', 'nuestras', '我们', '您', 'a whole', '!', '！', '?', '？')
# Sign-offs an author may write to their own readers. With --original, a kept one is review-level; wording that
# only an assistant writes ("Certainly!", "as an AI") stays a hit to fix.
CHATBOT_TAGS = ('chatbot', 'es-chatbot', 'zh-chatbot')
SIGNOFFS = ('i hope this helps', 'espero que esto te sea util', 'espero que te sea util', 'espero que esto ayude',
            'espero haberte ayudado', '如果你还有其他问题', '如果您还有其他问题', '如有其他问题', '欢迎随时提问')


def claim_phrases(tag):
    if tag.startswith('es-'):
        return split(ES_PHRASES.get(tag, '')), es_norm
    if tag.startswith('zh-'):
        return [zh_norm(p) for p in split(ZH_PHRASES.get(tag.split(':')[0], ''))], zh_norm
    return split(PHRASES.get(tag, '')), lambda text: text.lower().replace(chr(0x2019), APOS)


def signoffs_in(tag, text):
    """Reader sign-offs of one language in a text, however each is worded."""
    plist, norm = claim_phrases(tag)
    signoffs = {norm(p) for p in SIGNOFFS}
    found = [p for p in plist if p in signoffs for _ in range(norm(text).count(p))]
    if tag == 'zh-chatbot':
        for rx, t in ZH_PATTERNS:
            if t == tag:
                found += rx.findall(zh_norm(text))
    return found


def authors_signoff(tag, line, draft, original):
    plist, norm = claim_phrases(tag)
    signoffs = {norm(p) for p in SIGNOFFS}
    if any(p not in signoffs for p in plist if p in norm(line)):
        return False
    return bool(signoffs_in(tag, line)) and len(signoffs_in(tag, draft)) <= len(signoffs_in(tag, original))


def authors_wording(tag, line, draft, original):
    if tag.startswith(('ai-vocab cluster: ', '2026 vocab cluster: ')):
        return all(original.lower().count(w) >= draft.lower().count(w) for w in tag.split(': ', 1)[1].split(', '))
    base = tag.split(' (')[0]
    if base in CHATBOT_TAGS:
        return authors_signoff(base, line, draft, original)
    if base.split(':')[0] not in CLAIM_TAGS:
        return False
    plist, norm = claim_phrases(base)
    found = [p for p in plist if p in norm(line)]
    if base == 'source-hedge' and any(p in META_ASIDES for p in found):
        return False
    if base.startswith('zh-'):
        found += [m for rx, t in ZH_PATTERNS if t == base for m in rx.findall(zh_norm(line))]
    if not found:   # a sentence shape such as "X, not Y": the author's only if the sentence is
        return ' '.join(line.split()) in ' '.join(original.split())
    return all(norm(original).count(p) >= norm(draft).count(p) for p in found)
EMOJI = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2705\u274C]')
URL = re.compile(r'https?://[^\s<>()\[\]"\']+')
NUMBER = re.compile(r'\d+(?:[.,]\d+)*')
THOUSANDS = re.compile(r',(?=\d{3}(?!\d))')
AI_TRACKING = re.compile(r'(?:utm_source=(?:chatgpt\.com|openai|copilot\.com)|referrer=grok\.com)')
# Citation code the skill strips; its digits are not the author's numbers.
CITATION_CODE = re.compile(r':?contentReference\[oaicite:\d+\](?:\{index=\d+\})?|:?oai_?citation:\d+(?:\u2021[^\s\]\)]*)?'
                           r'|\[(?:cite|web|attached_file|span_\d+)(?:_start)?(?::[^\]]*)?\](?:\((?:start|end)_span\))?'
                           r'|\u3010[^\u3011]*\u2020[^\u3011]*\u3011|:::writing(?:\{[^}]*\})?|<grok[^>]*>'
                           r'|turn\d+(?:search|view|news|image|fetch|forecast|finance|sports)\d+')


def clean_link(url):
    """The link without AI-tool tracking tags, which the skill strips; the author's own parameters stay."""
    base, mark, fragment = url.rstrip('.,;:!?').partition('#')
    path, question, query = base.partition('?')
    if question:
        query = '&'.join(p for p in query.split('&') if not AI_TRACKING.fullmatch(p))
        base = path + ('?' + query if query else '')
    return base + mark + fragment


def links(text):
    return {clean_link(u) for u in URL.findall(text) if 'ppl-ai-file-upload' not in u}


def numbers(text):
    # Only thousands separators are dropped, so "1,5" and "15" stay different; repeats are counted.
    return Counter(THOUSANDS.sub('', m) for m in NUMBER.findall(URL.sub(' ', CITATION_CODE.sub(' ', text))))


def additions(draft, brief):
    """Numbers and links in new text that its brief does not have. A number used more often than in the brief is fine."""
    new = sorted(links(draft) - links(brief)) + sorted(set(numbers(draft)) - set(numbers(brief)))
    return [(0, 'in the draft, not in the brief (review: was it invented?)', x) for x in new]


def compare(found, draft, original):
    before = [t for _, t, _ in check(original)]
    now = [t for _, t, _ in found]
    keep = {t for t in AUTHOR_TAGS if t in before and now.count(t) <= before.count(t)}
    if 'emoji' in keep and Counter(EMOJI.findall(draft)) - Counter(EMOJI.findall(original)):
        keep.discard('emoji')
    lines = draft.splitlines()
    out = []
    for n, t, s in found:
        line = lines[n - 1] if n else s
        if t in keep or ('(review' not in t and authors_wording(t, line, draft, original)):
            t += ' (review: the original has it)'
        out.append((n, t, s))

    for gone in sorted(links(original) - links(draft)) + sorted((numbers(original) - numbers(draft)).elements()):
        out.append((0, 'in the original, not in the draft (review: was it lost?)', gone))
    for new in sorted(links(draft) - links(original)) + sorted((numbers(draft) - numbers(original)).elements()):
        out.append((0, 'in the draft, not in the original (review: was it added?)', new))
    for word in STRENGTH:
        # Han text has no spaces, so Chinese words are matched as substrings.
        match = has if word.isascii() or word[0].isalpha() and ord(word[0]) < 0x3000 else str.__contains__
        if match(original.lower(), word) and uses(draft, word) < uses(original, word):
            out.append((0, 'strength word used less than in the original (review: was a claim weakened? put it back unless the user asked for the change)', word))
    before, after = original.lower(), draft.lower()
    if 'thank' in before:
        # "Thank you" is the formal wording of "thanks", not new direct address.
        after = after.replace('thank you', 'thanks')
    for word in ADDED:
        count = str.count if word in ('!', '！', '?', '？', '您', '我们') else uses
        had = count(before, word)
        # A "we" or "us" the text already had may be repeated when a sentence is recast.
        if count(after, word) > had and not (had and word in ('we', 'us', '我们')):
            out.append((0, 'added wording (review: delete it unless the user asked for it)', word))
    return out


def uses(text, word):
    """Whole-word count for spaced languages; substring count for Chinese."""
    low = text.lower()
    if ord(word[0]) >= 0x3000:
        return low.count(word)
    return len(re.findall(r'(?<!\w)' + re.escape(word) + r'(?!\w)', low))


def unchecked(text):
    """Code blocks are skipped, so say when that leaves text unread: a fence never closed, or the whole text inside one."""
    marks = [n for n, line in enumerate(text.splitlines(), 1) if line.strip().startswith(('```', '~~~'))]
    filled = [n for n, line in enumerate(text.splitlines(), 1) if line.strip()]
    if len(marks) % 2:
        return [(marks[-1], 'not checked (review: the code block opened here is never closed)', '')]
    if len(marks) == 2 and marks == [filled[0], filled[-1]]:
        return [(marks[0], 'not checked (review: the whole text is inside a code block)', '')]
    return []


def neutral(found):
    """Hits that do not depend on the language: chatbot markup, placeholders, bold-label bullets, numbers and links."""
    return [h for h in found if h[1].startswith(('chatbot-markup', 'placeholder', 'bold-label bullet', 'in the original,', 'in the draft,', 'not checked'))]


def _read(path):
    try:
        with open(path, 'rb') as fh:
            return fh.read()
    except OSError as err:
        print('Cannot read ' + path + ': ' + (err.strerror or str(err)), file=sys.stderr)
        sys.exit(2)


def _decode(raw):
    # Read input as UTF-8 whatever the console's code page is, so Spanish and
    # Chinese text works on Windows and in agents that pipe the output.
    # Windows PowerShell 5.1 redirection writes UTF-16 with a byte-order mark.
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return raw.decode('utf-16', errors='replace')
    src = raw.decode('utf-8', errors='replace')
    if src.startswith(chr(0xFEFF)):
        src = src[1:]
    if chr(0xFFFD) in src and chr(0xFFFD).encode('utf-8') not in raw:
        print('Error: the input is not valid UTF-8. Save it as UTF-8 and run the check again.', file=sys.stderr)
        sys.exit(2)
    return src


def main(args):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except (AttributeError, ValueError):
            pass
    # --fix-only: exit 1 only for hits to fix, so review-only hits don't fail a script or CI job.
    fix_only = '--fix-only' in args
    only_neutral = '--neutral' in args
    paths = [a for a in args if a not in ('--fix-only', '--neutral')]
    original = None
    if '--original' in paths:
        i = paths.index('--original')
        if i + 1 >= len(paths):
            print('--original needs a file', file=sys.stderr)
            sys.exit(2)
        original = _decode(_read(paths[i + 1]))
        del paths[i:i + 2]
    brief = None
    if '--brief' in paths:
        i = paths.index('--brief')
        if i + 1 >= len(paths):
            print('--brief needs a file', file=sys.stderr)
            sys.exit(2)
        brief = _decode(_read(paths[i + 1]))
        del paths[i:i + 2]
    if paths:
        raw = _read(paths[0])
    else:
        raw = sys.stdin.buffer.read() if hasattr(sys.stdin, 'buffer') else sys.stdin.read().encode('utf-8', errors='replace')
    src = _decode(raw)
    found = check(src)
    if original is not None:
        found = compare(found, src, original)
    if brief is not None:
        found += additions(src, brief)
    found += unchecked(src)
    if only_neutral:
        found = neutral(found)
    for n, tag, s in found:
        print('L' + str(n).ljust(4), '[' + tag + ']', s[:100])
    print()
    judge = sum('(review' in t for _, t, _ in found)
    if found:
        print(str(len(found)) + (' hit' if len(found) == 1 else ' hits') + ': ' + str(len(found) - judge)
              + ' to fix, ' + str(judge) + ' to judge in context.')
    else:
        print('No hits. Reread for inflated significance, vague claims and synonym cycling.')
    if fix_only:
        sys.exit(1 if len(found) > judge else 0)
    sys.exit(1 if found else 0)


def run(args):
    """Exit 1 means hits, so a crash must not end with Python's default status 1."""
    try:
        main(args)
    except Exception as err:
        print('The check did not run: ' + type(err).__name__ + ': ' + str(err), file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    run(sys.argv[1:])
