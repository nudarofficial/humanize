# Builds the animated README banners in assets/ (hero-<lang>-<theme>.svg).
# Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Usage, from the repository root: python3 tools/make_hero.py
#
# The before/after sentences come from the tested examples (tests/cases.json).
# Each sentence gets a fixed textLength so the strike and underline line up in
# any font; WIDTHS holds the natural widths measured in Chrome with an
# Arial-metric font at 32px, and the font size is the largest that fits.
# Re-measure if you change a sentence.
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1000, 460
MAXW = 860  # widest a sentence may be
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
FONTS = {
    'en': SANS, 'es': SANS,
    'zh': "'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC', sans-serif",
}
TEXT = {
    'en': dict(rtl=False, tag='Agent Skill', tagline='Rewrites AI-generated text so it reads like a person wrote it. Every fact stays.',
               labels=('Before', 'After'),
               before=('It plays ', 'a pivotal role in Dubai’s tourism landscape', '.'),
               after=('It is ', 'pivotal to Dubai’s tourism', '.')),
    'es': dict(rtl=False, tag='Agent Skill', tagline='Reescribe textos de IA para que suenen escritos por una persona. Conserva cada dato.',
               labels=('Antes', 'Después'),
               before=('', 'Desempeña un papel crucial en el panorama académico', '.'),
               after=('Es ', 'crucial en el panorama académico', '.')),
    'zh': dict(rtl=False, tag='Agent Skill', tagline='把AI生成的文字改写得像人写的一样，保留每一个事实。',
               labels=('改写前', '改写后'),
               before=('它在高等教育发展进程中', '扮演着举足轻重的角色', '。'),
               after=('它在高等教育的发展中', '举足轻重', '。')),
}
WIDTHS = {  # natural width at 32px, measured in Chrome
    'en': (762, 464), 'es': (857, 582), 'zh': (704, 480),
}
THEMES = {
    'light': dict(bg='#f6f6f2', card='#ffffff', line='#e2e2da', ink='#1d1f24', mute='#5b6070', bad='#c2410c',
                  badbg='#fde7dc', good='#15803d', bar='#3fae6b', mark='#1d1f24', markink='#f3f4ef'),
    'dark': dict(bg='#111318', card='#1d1f24', line='#2c3038', ink='#f3f4ef', mute='#a3a8b4', bad='#fb923c',
                 badbg='#3a2418', good='#86efac', bar='#7ccf9a', mark='#f3f4ef', markink='#1d1f24'),
}
LANG_ROW = 'English · Español · 中文'


def svg(lang, theme):
    t, c, font = TEXT[lang], THEMES[theme], FONTS[lang]
    rtl = t['rtl']
    nb, na = WIDTHS[lang]
    size = min(36, round(32 * MAXW / max(nb, na), 1))  # largest size that fits
    wb, wa = round(nb * size / 32), round(na * size / 32)

    def X(x):  # mirror horizontal positions for right-to-left layouts
        return W - x if rtl else x

    anchor = 'start'  # with direction="rtl", start is the right edge
    direction = ' direction="rtl"' if rtl else ''
    tx = 70
    b0, b1, b2 = (escape(s) for s in t['before'])
    a0, a1, a2 = (escape(s) for s in t['after'])
    sx, ex_b, ex_a = X(tx), X(tx + wb), X(tx + wa)
    caret = ex_a + (-10 if rtl else 8)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d" lang="{'zh-CN' if lang == 'zh' else lang}">
<title id="t">Humanize</title>
<desc id="d">{escape(t['tagline'])} {escape(t['labels'][0])}: {b0}{b1}{b2} {escape(t['labels'][1])}: {a0}{a1}{a2}</desc>
<style>
text{{font-family:{font}}}
.st{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 9s ease-in-out infinite}}
.ul{{stroke-dasharray:1;stroke-dashoffset:1;animation:under 9s ease-in-out infinite}}
.bad{{animation:flag 9s ease-in-out infinite}}
.bf{{animation:dim 9s ease-in-out infinite}}
.af{{opacity:0;animation:show 9s ease-in-out infinite}}
.cr{{opacity:0;animation:blink 9s steps(1) infinite}}
@keyframes flag{{0%,8%{{fill:{c['ink']}}}16%,100%{{fill:{c['bad']}}}}}
@keyframes draw{{0%,20%{{stroke-dashoffset:1}}32%,90%{{stroke-dashoffset:0}}97%,100%{{stroke-dashoffset:1}}}}
@keyframes dim{{0%,32%{{opacity:1}}40%,90%{{opacity:.5}}97%,100%{{opacity:1}}}}
@keyframes show{{0%,38%{{opacity:0;transform:translateY(10px)}}48%,90%{{opacity:1;transform:translateY(0)}}96%,100%{{opacity:0;transform:translateY(0)}}}}
@keyframes under{{0%,50%{{stroke-dashoffset:1}}62%,90%{{stroke-dashoffset:0}}96%,100%{{stroke-dashoffset:1}}}}
@keyframes blink{{0%,62%{{opacity:0}}63%{{opacity:1}}70%{{opacity:0}}77%{{opacity:1}}84%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.st,.ul{{animation:none;stroke-dashoffset:0}}.bad{{animation:none;fill:{c['bad']}}}.bf{{animation:none;opacity:.5}}.af{{animation:none;opacity:1}}.cr{{animation:none;opacity:0}}}}
</style>
<rect width="{W}" height="{H}" rx="24" fill="{c['bg']}"/>
<g transform="translate({X(40) - (54 if rtl else 0)} 30)">
<rect width="54" height="54" rx="14" fill="{c['mark']}"/>
<text x="27" y="38" text-anchor="middle" font-size="34" font-weight="700" fill="{c['markink']}" style="font-family:{SANS}">h</text>
<rect x="15" y="44" width="24" height="3" rx="1.5" fill="{c['bar']}"/>
</g>
<text x="{X(108)}" y="69" text-anchor="{'end' if rtl else 'start'}" font-size="38" font-weight="700" fill="{c['ink']}" style="font-family:{SANS}">humanize</text>
<text x="{X(W - 40)}" y="66" text-anchor="{'start' if rtl else 'end'}" font-size="15" font-weight="600" letter-spacing="2" fill="{c['mute']}" style="font-family:{SANS}">{escape(t['tag'].upper())}</text>
<text x="{X(42)}" y="128" text-anchor="{anchor}" font-size="20" fill="{c['mute']}"{direction}>{escape(t['tagline'])}</text>
<rect x="30" y="156" width="{W - 60}" height="236" rx="16" fill="{c['card']}" stroke="{c['line']}"/>
<text x="{sx}" y="194" text-anchor="{anchor}" font-size="15" font-weight="600" letter-spacing="1" fill="{c['mute']}"{direction}>{escape(t['labels'][0].upper())}</text>
<g class="bf"><text x="{sx}" y="244" text-anchor="{anchor}" font-size="{size}" fill="{c['ink']}" textLength="{wb}" lengthAdjust="spacingAndGlyphs"{direction}>{b0}<tspan class="bad">{b1}</tspan>{b2}</text>
<path class="st" pathLength="1" d="M{sx} {244 - round(size * .32)} H{ex_b}" stroke="{c['bad']}" stroke-width="3" stroke-linecap="round"/></g>
<text x="{sx}" y="296" text-anchor="{anchor}" font-size="15" font-weight="600" letter-spacing="1" fill="{c['mute']}"{direction}>{escape(t['labels'][1].upper())}</text>
<g class="af"><text x="{sx}" y="346" text-anchor="{anchor}" font-size="{size}" fill="{c['ink']}" textLength="{wa}" lengthAdjust="spacingAndGlyphs"{direction}>{a0}<tspan fill="{c['good']}" font-weight="600">{a1}</tspan>{a2}</text>
<path class="ul" pathLength="1" d="M{sx} 362 H{ex_a}" stroke="{c['bar']}" stroke-width="4" stroke-linecap="round"/>
<rect class="cr" x="{caret - (3 if rtl else 0)}" y="{346 - size}" width="3" height="{size + 6}" fill="{c['ink']}"/></g>
<text x="{W // 2}" y="432" text-anchor="middle" font-size="17" fill="{c['mute']}" style="font-family:{SANS}">{escape(LANG_ROW)}</text>
</svg>
'''


if __name__ == '__main__':
    out = Path(__file__).resolve().parent.parent / 'assets'
    for lang in TEXT:
        for theme in THEMES:
            p = out / f'hero-{lang}-{theme}.svg'
            p.write_text(svg(lang, theme), encoding='utf-8')
            print(p.name, p.stat().st_size)
