# Links from the READMEs to the project website carry campaign tags, so visits can be attributed.
# Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
import re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = {'README.md': 'readme-en', 'README.es.md': 'readme-es', 'README.zh-CN.md': 'readme-zh'}


class ReadmeSiteLinkTests(unittest.TestCase):
    def test_site_links_are_tagged(self):
        for name, campaign in CAMPAIGNS.items():
            links = re.findall(r'https://nudarofficial\.github\.io/humanize/[^)\s]*', (ROOT / name).read_text(encoding='utf-8'))
            # The English README also links the two English guides.
            self.assertEqual(len(links), 5 if name == 'README.md' else 3, name)
            for link in links:
                # GoatCounter reads utm_campaign (required) and utm_source; utm_medium is kept for consistency.
                self.assertTrue(link.endswith(f'?utm_source=github&utm_medium=readme&utm_campaign={campaign}'), link)
