import unittest
from html import escape
from source_links import RULES, repair


class SourceLinks(unittest.TestCase):
    def test_all_reviewed_targets(self):
        for key, (mode, target) in RULES.items():
            self.assertTrue(target.startswith('https://'))
            self.assertNotIn(target, RULES)
            for lang in ('ja', 'en'):
                sample = f'<a href="{escape(key)}" rel="noopener">2026 Report</a>'
                result = repair(sample, lang)
                self.assertIn('2026 Report', result)
                self.assertNotIn(f'href="{escape(key)}"', result)
                self.assertEqual(repair(result, lang), result)
                if mode != 'withdrawn':
                    self.assertIn(escape(target), result)
                if mode == 'archive':
                    self.assertIn('公式の資料一覧' if lang == 'ja' else 'Official archive', result)

    def test_similar_urls_untouched(self):
        sample = '<a href="' + escape(next(iter(RULES))) + '?version=2">Report</a>'
        self.assertEqual(repair(sample, 'en'), sample)
