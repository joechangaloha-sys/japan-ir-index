"""Render both homepage story lists from the published feeds before deployment.

The newest story is the featured article; the list shows the three after it."""

from datetime import timezone, timedelta
from email.utils import parsedate_to_datetime
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree

from publish_editorial import publish_editorial


class ArchiveLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_card = False
        self.links = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            self.in_card = "cx-card" in attrs.get("class", "").split()
        if tag == "a" and self.in_card and "href" in attrs:
            self.links.add(urlsplit(attrs["href"]).path)

    def handle_endtag(self, tag):
        if tag == "article":
            self.in_card = False


def update_home(site, lang):
    insights = site / lang / "insights"
    items = ElementTree.parse(insights / "feed.xml").findall("./channel/item")
    dated = sorted(items, key=lambda item: parsedate_to_datetime(item.findtext("pubDate")), reverse=True)
    paths = [urlsplit(item.findtext("link")).path for item in dated]
    if not paths or len(paths) != len(set(paths)):
        raise ValueError(f"{lang}: empty feed or duplicate story links")
    archive = ArchiveLinks()
    archive.feed((insights / "index.html").read_text())
    # a retired story keeps its address as a forwarding page (meta refresh); it is not a story
    stories = {f"/{lang}/insights/{p.parent.name}/" for p in insights.glob("*/index.html")
               if 'http-equiv="refresh"' not in p.read_text()}
    missing = (stories - set(paths)) | (stories - archive.links)
    if missing:
        raise ValueError(f"{lang}: stories missing from the archive or feed: {sorted(missing)}")

    rows = []
    for item, path in zip(dated[1:4], paths[1:4]):
        if not path.startswith(f"/{lang}/") or not (site / path.strip("/") / "index.html").is_file():
            raise ValueError(f"{lang}: invalid story link {path}")
        date = parsedate_to_datetime(item.findtext("pubDate")).astimezone(timezone(timedelta(hours=9))).date()
        rows.append(f'<li><a href="{escape(path, quote=True)}"><span class="date">{date}</span>'
                    f'<strong>{escape(item.findtext("title"))}</strong>'
                    f'<span class="muted">{escape(item.findtext("description"))}</span></a></li>')
    home = site / lang / "index.html"
    html, count = re.subn(r'(<ul class="rd-articles">).*?(</ul>)',
                          lambda match: match[1] + "".join(rows) + match[2], home.read_text(), flags=re.S)
    if count != 1:
        raise ValueError(f"{lang}: expected one homepage article list, found {count}")
    featured_title = escape(dated[0].findtext("title"))
    featured_summary = escape(dated[0].findtext("description"))
    featured_path = escape(paths[0], quote=True)
    featured_pattern = (
        r'(<section class="rd-section rd-featured-article">\s*<p class="overline">.*?</p>)'
        r'\s*<h2><a href="[^"]*">.*?</a></h2>'
        r'\s*<p class="rd-intro">.*?</p>\s*<p><a class="btn" href="[^"]*">(.*?)</a></p>'
        r'(\s*<div class="sf" data-fig="([^"]*)">.*?</div>)?'
        r'\s*</section>'
    )
    # the package may carry the featured story's figure panel; it stays only if it belongs to the story featured here
    featured_slug = paths[0].strip("/").split("/")[-1]
    html, count = re.subn(
        featured_pattern,
        lambda match: f'{match[1]}<h2><a href="{featured_path}">{featured_title}</a></h2>'
                      f'<p class="rd-intro">{featured_summary}</p>'
                      f'<p><a class="btn" href="{featured_path}">{match[2]}</a></p>'
                      f'{match[3] if match[4] == featured_slug else ""}</section>',
        html, flags=re.S,
    )
    if count != 1:
        raise ValueError(f"{lang}: expected one featured article, found {count}")
    home.write_text(html)
    print(f"{lang}: {len(rows)} homepage stories, newest {paths[0]}")


if __name__ == "__main__":
    site = Path(sys.argv[1])
    publish_editorial(site, Path(__file__).resolve().parents[1] / "editorial")
    for language in ("ja", "en"):
        update_home(site, language)
    from prepare_readability import prepare
    prepare(site)

    from check_languages import check_languages
    check_languages(site)
