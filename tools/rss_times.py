"""Use the published page as the source of truth for insight feed timestamps."""
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime, parsedate_to_datetime
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree

JAPAN_TIME = timezone(timedelta(hours=9))
# Through this edition some articles recorded only a calendar date.
LAST_DATE_ONLY_EDITION = date(2026, 12, 20)


class PublicationMeta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.times = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == 'meta' and fields.get('property') == 'article:published_time':
            self.times.append((fields.get('content') or '').strip())


def publication_time(page, day):
    meta = PublicationMeta()
    meta.feed(page.read_text(encoding='utf-8'))
    if day <= LAST_DATE_ONLY_EDITION and meta.times in ([], [day.isoformat()]):
        return None
    if len(meta.times) != 1:
        raise ValueError(f'{page}: expected one article:published_time with time and offset')
    raw = meta.times[0]
    try:
        stamp = datetime.fromisoformat(raw[:-1] + '+00:00' if raw.endswith('Z') else raw)
    except ValueError as error:
        raise ValueError(f'{page}: invalid article:published_time {raw!r}') from error
    if stamp.utcoffset() is None:
        raise ValueError(f'{page}: article:published_time requires a time and UTC offset')
    local = stamp.astimezone(JAPAN_TIME).replace(microsecond=0)
    if local.date() != day:
        raise ValueError(f'{page}: publication date in Japan differs from {day}')
    return local


def sync_feed(site, lang):
    """Also cover articles included in the base package or a repeated build."""
    path = site / lang / 'insights' / 'feed.xml'
    original = path.read_text(encoding='utf-8')
    items = ElementTree.fromstring(original).findall('channel/item')
    entries = []
    for item in items:
        link = urlsplit(item.findtext('link')).path
        if not re.fullmatch(rf'/{lang}/(?:[a-zA-Z0-9_-]+/)+', link):
            raise ValueError(f'{path}: unexpected article path {link}')
        previous = parsedate_to_datetime(item.findtext('pubDate')).astimezone(JAPAN_TIME)
        stamp = publication_time(site / link.strip('/') / 'index.html', previous.date())
        entries.append(stamp or previous)

    # Keep the XML declaration, stylesheet, GUIDs and item text byte-for-byte.
    pattern = re.compile(r'<item>.*?</item>', re.S)
    blocks = pattern.findall(original)
    if len(blocks) != len(entries):
        raise ValueError(f'{path}: unexpected RSS item markup')
    ordered = sorted(zip(entries, blocks), key=lambda row: row[0], reverse=True)
    corrected = iter(re.sub(r'<pubDate>[^<]*</pubDate>', f'<pubDate>{format_datetime(stamp)}</pubDate>', block)
                     for stamp, block in ordered)
    result = pattern.sub(lambda _: next(corrected), original)
    actual = ElementTree.fromstring(result).findall('channel/item')
    for item, (expected, _) in zip(actual, ordered):
        if item.findtext('pubDate') != format_datetime(expected):
            raise ValueError(f'{path}: wrong publication time for {item.findtext("link")}')
    if result != original:
        path.write_text(result, encoding='utf-8')


def verify_feeds(site):
    """Check the finished output independently, after all publishing steps."""
    for lang in ('ja', 'en'):
        feed = site / lang / 'insights' / 'feed.xml'
        items = ElementTree.parse(feed).findall('channel/item')
        if not items:
            raise ValueError(f'{feed}: empty feed')
        last = None
        for item in items:
            link = urlsplit(item.findtext('link')).path
            if not re.fullmatch(rf'/{lang}/(?:[a-zA-Z0-9_-]+/)+', link):
                raise ValueError(f'{feed}: unexpected article path {link}')
            stamp = parsedate_to_datetime(item.findtext('pubDate'))
            expected = publication_time(site / link.strip('/') / 'index.html',
                                        stamp.astimezone(JAPAN_TIME).date())
            if expected and item.findtext('pubDate') != format_datetime(expected):
                raise ValueError(f'{link}: RSS must use {format_datetime(expected)}')
            if last is not None and stamp > last:
                raise ValueError(f'{link}: RSS is out of order')
            last = stamp
        print(f'{lang}: checked {len(items)} RSS publication times')


if __name__ == '__main__':
    from pathlib import Path
    import sys
    verify_feeds(Path(sys.argv[1]))
