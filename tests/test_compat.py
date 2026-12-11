# Cross-platform compatibility tests. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Run from the repository root: python3 -m unittest discover -s tests -v
#
# These check the rules each agent's official docs state for SKILL.md files
# (checked 6 December 2026): Agent Skills spec (agentskills.io), Claude Code,
# OpenAI Codex, GitHub Copilot, Grok Build (formerly Cursor), Gemini CLI and
# OpenCode. They don't start the agents; docs/COMPATIBILITY.md records the
# live install tests.
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'skills' / 'humanize'
SPEC_FIELDS = {'name', 'description', 'license', 'compatibility', 'metadata', 'allowed-tools'}
# Install paths from each agent's docs; the skill must work unchanged in all of them.
AGENT_PATHS = [
    '.claude/skills', '.agents/skills', '.github/skills', '.cursor/skills',
    '.gemini/skills', '.opencode/skills', '.config/opencode/skills', '.copilot/skills',
]


def frontmatter():
    text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    front = text.split('---', 2)[1]
    fields, meta, current = {}, {}, None
    for line in front.strip('\n').split('\n'):
        if line.startswith('  ') and current == 'metadata':
            k, v = line.strip().split(':', 1)
            meta[k.strip()] = v.strip()
        else:
            k, v = line.split(':', 1)
            current = k.strip()
            fields[current] = v.strip()
    return text, fields, meta


class CompatibilityTests(unittest.TestCase):
    def test_only_spec_frontmatter_fields(self):
        # Claude Code says its extra fields fail outside Claude Code; OpenCode and
        # Codex read only the spec fields. Keep the skill to the spec.
        _, fields, _ = frontmatter()
        self.assertTrue(set(fields) <= SPEC_FIELDS, set(fields) - SPEC_FIELDS)
        self.assertIn('name', fields)
        self.assertIn('description', fields)

    def test_spec_limits(self):
        _, fields, meta = frontmatter()
        self.assertRegex(fields['name'], r'^[a-z0-9]+(-[a-z0-9]+)*$')
        self.assertEqual(fields['name'], SKILL.name)
        self.assertLessEqual(len(fields['description']), 1024)
        self.assertLessEqual(len(fields['description']), 200)  # claude.ai upload
        self.assertLessEqual(len(fields['compatibility']), 500)
        # OpenCode and the spec expect metadata as a string-to-string map.
        for k, v in meta.items():
            self.assertRegex(k, r'^[a-z][a-z0-9_-]*$')
            self.assertTrue(v, k)

    def test_description_is_one_plain_line(self):
        _, fields, _ = frontmatter()
        d = fields['description']
        self.assertFalse(d.startswith(('>', '|', '"', "'")))
        self.assertNotIn(': ', d)  # a bare colon-space would break plain YAML scalars
        self.assertRegex(d, r'^Use when')

    def test_no_agent_specific_wording(self):
        text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        for word in ('Claude Code', 'Claude directory', '/plugin', 'claude.ai', 'Copilot', 'Codex', 'Gemini'):
            self.assertNotIn(word, text, word)

    def test_relative_links_resolve(self):
        text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        for ref in set(re.findall(r'\b((?:references|scripts|examples)/[\w.-]+)', text)):
            self.assertTrue((SKILL / ref).is_file(), ref)

    def test_folder_is_portable(self):
        for p in SKILL.rglob('*'):
            if '__pycache__' in p.parts:
                continue
            self.assertFalse(p.is_symlink(), p)
            self.assertRegex(p.name, r'^[A-Za-z0-9._-]+$', p)  # safe on Windows and in ZIPs
            if p.is_file():
                self.assertLess(p.stat().st_size, 1_000_000, p)
        top = {p.name for p in SKILL.iterdir() if p.name != '__pycache__'}
        self.assertTrue(top <= {'SKILL.md', 'README.md', 'LICENSE', 'references', 'scripts', 'examples'}, top)

    def test_installs_into_every_documented_path(self):
        # Copy the folder into each agent's documented location the way a manual
        # install would, then run the checker from there.
        with tempfile.TemporaryDirectory() as tmp:
            for rel in AGENT_PATHS:
                dest = Path(tmp) / rel / 'humanize'
                shutil.copytree(SKILL, dest, ignore=shutil.ignore_patterns('__pycache__'))
                self.assertTrue((dest / 'SKILL.md').is_file())
                r = subprocess.run([sys.executable, 'scripts/check_patterns.py'], cwd=dest,
                                   input='A plain sentence.\n', capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(r.returncode, 0, rel + r.stderr)

    def test_checker_survives_non_utf8_console(self):
        # Agents on Windows often pipe output through a cp1252 code page.
        env = dict(os.environ, PYTHONIOENCODING='cp1252')
        script = str(SKILL / 'scripts' / 'check_patterns.py')
        for text in ('¿Sabías que la innovación juega un papel fundamental en la región?\n', '人工智能发挥着至关重要的作用。\n', 'Juega un papel fundamental en la región.\n'):
            r = subprocess.run([sys.executable, script], input=text.encode('utf-8'), capture_output=True, env=env)
            self.assertEqual(r.returncode, 1, r.stderr.decode('utf-8', 'replace'))
            self.assertNotIn(b'Traceback', r.stderr)
            self.assertIn(b'to fix', r.stdout)

    def test_versions_match(self):
        _, _, meta = frontmatter()
        version = meta['version'].strip('"')
        plugin = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertEqual(plugin['version'], version)
        changelog = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
        # An optional '## Unreleased' section may sit above the newest released version.
        self.assertEqual(re.search(r'^## (?!Unreleased\b)(\S+)', changelog, re.M).group(1), version)
        for page in ('docs/index.html', 'docs/es/index.html', 'docs/zh/index.html'):
            html = (ROOT / page).read_text(encoding='utf-8')
            self.assertIn('"version": "' + version + '"', html, page)

    def test_marketplace_manifest(self):
        m = json.loads((ROOT / '.claude-plugin' / 'marketplace.json').read_text(encoding='utf-8'))
        self.assertEqual(m['name'], 'humanize')
        self.assertTrue(m.get('description') or m.get('metadata', {}).get('description'))
        self.assertEqual([p['name'] for p in m['plugins']], ['humanize'])

    def test_readmes_list_the_same_install_commands(self):
        commands = ('/plugin marketplace add nudarofficial/humanize', '/plugin install humanize@humanize',
                    'npx skills add nudarofficial/humanize', 'gh skill install nudarofficial/humanize humanize',
                    'gemini skills install https://github.com/nudarofficial/humanize --path skills/humanize')
        for name in ('README.md', 'README.es.md', 'README.zh-CN.md'):
            text = (ROOT / name).read_text(encoding='utf-8')
            for c in commands:
                self.assertIn(c, text, name + ': ' + c)


if __name__ == '__main__':
    unittest.main()
