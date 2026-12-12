"""Add standalone editorial releases to the packaged site before rendering its homepage."""

from datetime import date, datetime, time, timedelta, timezone
from email.utils import format_datetime
from html import escape
import json
import re
from pathlib import Path
from shutil import copyfile
from xml.etree import ElementTree

DOMAIN = "https://japanirindex.com"
# The top bar's "edition · data as of" line, as the packaged site prints it on every page.
EDITION_LINE = re.compile(r'<span>(?:<span class="rd-ed">[^<]*</span>(?: · )?)+</span>')
JAPAN_TIME = timezone(timedelta(hours=9))


def publish_editorial(site, editorial):
    for manifest in sorted(editorial.glob("*/story.json")):
        story = json.loads(manifest.read_text())
        published = date.fromisoformat(story["published"])
        for language, edition in story["editions"].items():
            publish_edition(site, manifest.parent, language, edition, published, story.get("topic", "events"))


def publish_edition(site, source, language, edition, published, topic):
    if topic not in {"events", "gaps", "capital", "agm"}:
        raise ValueError(f"Invalid editorial topic: {topic}")
    slug = source.name
    path = f"/{language}/insights/{slug}/"
    url = DOMAIN + path
    insights = site / language / "insights"
    page = insights / slug / "index.html"
    archive = insights / "index.html"
    feed = insights / "feed.xml"
    sitemap = site / "sitemap.xml"
    if page.exists():
        # The packaged site has absorbed this release or this build already added it.
        return

    archive_html = archive.read_text()
    first_card = archive_html.index('<article class="cx-card"')
    title = escape(edition["title"])
    summary = escape(edition["description"])
    read_label = "読む →" if language == "ja" else "Read →"
    card = (f'<article class="cx-card" data-topic="{topic}"><span class="tag">{published}</span>'
            f'<h3>{title}</h3><p>{summary}</p><a href="{path}">{read_label}</a></article>')

    feed_xml = feed.read_text()
    first_item = feed_xml.index("<item>")
    pub_date = format_datetime(datetime.combine(published, time.min, JAPAN_TIME))
    item = ElementTree.Element("item")
    for name, value in (("title", edition["title"]), ("link", url), ("guid", url),
                        ("pubDate", pub_date), ("description", edition["description"])):
        ElementTree.SubElement(item, name).text = value
    entry = ElementTree.tostring(item, encoding="unicode")

    sitemap_xml = sitemap.read_text()
    closing_tag = "</urlset>"
    closing = sitemap_xml.index(closing_tag)
    location = f"<loc>{url}</loc>"
    if location not in sitemap_xml:
        sitemap.write_text(sitemap_xml[:closing] +
                           f"<url>{location}<lastmod>{published}</lastmod></url>\n" +
                           sitemap_xml[closing:])

    archive.write_text(archive_html[:first_card] + card + archive_html[first_card:])
    feed.write_text(feed_xml[:first_item] + entry + feed_xml[first_item:])
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(with_site_edition((source / f"{language}.html").read_text(), archive_html))
    if edition.get("cover") is True:
        filename = f"{language}-cover.png"
        copyfile(source / filename, page.parent / filename)


def with_site_edition(html, packaged_page):
    """A stored editorial page carries the edition line of the day it was written. Give it the packaged site's
    line, so every page of a deploy shows the same data date. Left as stored if either page has no such line."""
    current = EDITION_LINE.search(packaged_page)
    if not current or not EDITION_LINE.search(html):
        return html
    return EDITION_LINE.sub(lambda _: current.group(0), html, count=1)
