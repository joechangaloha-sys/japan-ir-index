import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from rss_times import sync_feed, verify_feeds


class FeedTimes(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name)
        for lang, when in [('ja', '2026-12-29T03:38:59Z'), ('en', '2026-12-29T15:00:01+09:00')]:
            root = self.site / lang / 'insights'
            items = []
            for slug, stamp in [('first', '2026-12-29T00:01:00+09:00'), ('second', when)]:
                (root / slug).mkdir(parents=True)
                (root / slug / 'index.html').write_text(
                    f'<meta content="{stamp}" property="article:published_time">'
                    '<meta property="article:modified_time" content="2027-01-01T10:00:00+09:00">')
                items.append(f'<item><link>https://japanirindex.com/{lang}/insights/{slug}/</link>'
                             f'<guid>{slug}</guid><pubDate>Tue, 29 Dec 2026 00:00:00 +0900</pubDate></item>')
            (root / 'feed.xml').write_text('<?xml-stylesheet href="rss.xsl"?><rss><channel>'
                                           + ''.join(items) + '</channel></rss>')

    def test_both_editions_and_same_day_order(self):
        with self.assertRaises(ValueError):
            verify_feeds(self.site)
        for lang, clock in [('ja', '12:38:59'), ('en', '15:00:01')]:
            sync_feed(self.site, lang)
            feed = self.site / lang / 'insights/feed.xml'
            first = feed.read_bytes()
            self.assertIn(b'xml-stylesheet', first)
            items = ElementTree.parse(feed).findall('channel/item')
            self.assertEqual([i.findtext('guid') for i in items], ['second', 'first'])
            self.assertEqual(items[0].findtext('pubDate'), f'Tue, 29 Dec 2026 {clock} +0900')
            sync_feed(self.site, lang)
            self.assertEqual(feed.read_bytes(), first)
        verify_feeds(self.site)

    def test_reject_bad_new_metadata(self):
        page = self.site / 'en/insights/first/index.html'
        for stamp in [None, '2026-12-29', '2026-12-29T10:00:00', '2026-12-29T18:00:00Z', 'invalid']:
            with self.subTest(stamp=stamp):
                page.write_text(f'<meta property="article:published_time" content="{stamp}">' if stamp else '')
                with self.assertRaises(ValueError):
                    sync_feed(self.site, 'en')
