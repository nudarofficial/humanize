# Checks the project website's GoatCounter setup and that the skill itself stays free of tracking.
# Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
import ast, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = {'en': ROOT / 'docs' / 'index.html', 'es': ROOT / 'docs' / 'es' / 'index.html',
         'zh': ROOT / 'docs' / 'zh' / 'index.html'}
GUIDES = [ROOT / 'docs' / n / 'index.html' for n in ('add-humanizer-skill-to-claude', 'signs-of-ai-writing')]
SRI = 'sha384-atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ'  # count.v5.js
EVENTS = {'click-github-repo', 'click-release', 'click-zip-download', 'click-agensi', 'doc-compatibility',
          'doc-readme-zh', 'doc-research', 'doc-privacy', 'ext-wikipedia', 'ext-agentskills-spec',
          'lang-en', 'lang-es', 'lang-zh',
          'guide-install', 'guide-signs', 'ext-ccbysa', 'ext-claude-help', 'doc-patterns',
          'click-install', 'copy-marketplace-add', 'copy-plugin-install', 'copy-skills-cli', 'copy-gemini'}
TRACKERS = ['goatcounter', 'zgo.at', 'google-analytics', 'googletagmanager', 'gtag(', 'plausible.io',
            'umami', 'posthog', 'mixpanel', 'segment.io', 'clarity.ms', 'hotjar', 'telemetry']
NETWORK_MODULES = {'urllib', 'http', 'socket', 'ssl', 'requests', 'httpx', 'aiohttp', 'ftplib', 'smtplib',
                   'webbrowser', 'subprocess'}
# The only places analytics may be mentioned or loaded.
ALLOWED = {'docs/index.html', 'docs/es/index.html', 'docs/zh/index.html', 'PRIVACY.md',
           'docs/add-humanizer-skill-to-claude/index.html', 'docs/signs-of-ai-writing/index.html', 'CHANGELOG.md',
           'tests/test_site.py', 'tests/test_readme_links.py'}


def loader(text):
    m = re.search(r'<script>\n// Cookie-free page and click counts.*?</script>', text, re.S)
    return m.group(0) if m else ''


class SiteAnalyticsTests(unittest.TestCase):
    def test_one_pinned_loader_per_page(self):
        codes = set()
        for lang, path in PAGES.items():
            text = path.read_text(encoding='utf-8')
            js = loader(text)
            self.assertTrue(js, path)
            self.assertEqual(text.count('gc.zgo.at'), 1, path)
            self.assertIn("s.src = 'https://gc.zgo.at/count.v5.js';", js)
            self.assertIn(f"s.integrity = '{SRI}';", js)
            self.assertIn("s.crossOrigin = 'anonymous';", js)
            self.assertLess(text.index('<script>\n// Cookie-free'), text.index('</head>'), path)
            codes |= set(re.findall(r"'https://([^.']+)\.goatcounter\.com/count'", js))
        self.assertEqual(len(codes), 1, f'one site code on all pages: {codes}')
        code = codes.pop()
        self.assertNotEqual(code, 'SITECODE', 'set the real GoatCounter site code')
        self.assertRegex(code, r'^[a-z0-9-]+$')

    def test_privacy_signals_and_host_checked_before_loading(self):
        for path in PAGES.values():
            js = loader(path.read_text(encoding='utf-8'))
            first_load = js.index('document.createElement')
            for check in ('n.globalPrivacyControl === true', "n.doNotTrack === '1'", "window.doNotTrack === '1'",
                          "n.msDoNotTrack === '1'", "location.hostname !== 'nudarofficial.github.io'"):
                self.assertLess(js.index(check), first_load, f'{path}: {check}')

    def test_every_link_has_a_known_event_and_language(self):
        for lang, path in PAGES.items():
            for tag in re.findall(r'<a [^>]*>', path.read_text(encoding='utf-8')):
                if 'href="#' in tag and 'href="#install"' not in tag:
                    continue  # other in-page jumps are not counted; both Install links are
                event = re.search(r'data-goatcounter-click="([^"]+)"', tag)
                self.assertTrue(event, f'{path}: {tag}')
                self.assertIn(event.group(1), EVENTS, tag)
                self.assertIn(f'data-goatcounter-title="{lang}"', tag)

    def test_every_copy_button_has_its_own_event(self):
        for lang, path in PAGES.items():
            tags = re.findall(r'<button [^>]*>', path.read_text(encoding='utf-8'))
            events = [re.search(r'data-goatcounter-click="([^"]+)"', tag).group(1) for tag in tags]
            self.assertEqual(sorted(events), sorted(e for e in EVENTS if e.startswith('copy-')), path)
            for tag in tags:
                self.assertIn(f'data-goatcounter-title="{lang}"', tag)

    def test_pages_share_one_stylesheet(self):
        # The styles are inline so the first paint needs one request; keep the three copies identical.
        sheets = {re.search(r'<style>.*?</style>', p.read_text(encoding='utf-8'), re.S).group(0) for p in PAGES.values()}
        self.assertEqual(len(sheets), 1)

    def test_guide_pages_follow_the_same_rules(self):
        home = PAGES['en'].read_text(encoding='utf-8')
        sheet = re.search(r'<style>.*?</style>', home, re.S).group(0)
        for path in GUIDES:
            text = path.read_text(encoding='utf-8')
            self.assertEqual(loader(text), loader(home), path)
            self.assertIn(sheet, text, path)
            self.assertIn('href="https://github.com/nudarofficial/humanize/blob/main/PRIVACY.md"', text)
            for tag in re.findall(r'<(?:a|button) [^>]*>', text):
                if 'class="skip"' in tag or 'class="brand"' in tag:
                    continue
                event = re.search(r'data-goatcounter-click="([^"]+)"', tag)
                self.assertTrue(event, f'{path}: {tag}')
                self.assertIn(event.group(1), EVENTS, tag)

    def test_every_page_links_the_privacy_notice(self):
        for path in PAGES.values():
            self.assertIn('href="https://github.com/nudarofficial/humanize/blob/main/PRIVACY.md"',
                          path.read_text(encoding='utf-8'))

    def test_privacy_notice_keeps_the_skill_promise(self):
        text = (ROOT / 'PRIVACY.md').read_text(encoding='utf-8')
        self.assertIn('It has no server, no account, no analytics and no network calls', text)
        self.assertIn('never to the skill', text)


class NoTrackingOutsideTheSiteTests(unittest.TestCase):
    def test_skill_has_no_tracking_and_no_network_code(self):
        skill = ROOT / 'skills' / 'humanize'
        for path in skill.rglob('*'):
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
            for word in TRACKERS:
                self.assertNotIn(word, text.lower(), f'{path}: {word}')
            self.assertNotIn('<script', text.lower(), path)
            if path.suffix == '.py':
                for node in ast.walk(ast.parse(text)):
                    names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                            [node.module or ''] if isinstance(node, ast.ImportFrom) else []
                    for name in names:
                        self.assertNotIn(name.split('.')[0], NETWORK_MODULES, f'{path}: imports {name}')

    def test_analytics_only_where_expected(self):
        skip = {'.git', '__pycache__', 'node_modules'}
        for path in ROOT.rglob('*'):
            if not path.is_file() or skip & set(path.parts) or path.suffix in {'.png', '.zip', '.pyc'}:
                continue
            rel = path.relative_to(ROOT).as_posix()
            text = path.read_text(encoding='utf-8', errors='replace').lower()
            if 'goatcounter' in text or 'gc.zgo.at' in text:
                self.assertIn(rel, ALLOWED, rel)


if __name__ == '__main__':
    unittest.main()
