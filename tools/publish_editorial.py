"""Add standalone editorial releases to the packaged site before rendering its homepage."""

from datetime import date, datetime, time
from email.utils import format_datetime, parsedate_to_datetime
from html import escape
import json
import re
from pathlib import Path
from shutil import copyfile
from xml.etree import ElementTree

from rss_times import JAPAN_TIME, publication_time, sync_feed

DOMAIN = "https://japanirindex.com"
# The top bar's "edition · data as of" line, as the packaged site prints it on every page.
EDITION_LINE = re.compile(r'<span>(?:<span class="rd-ed">[^<]*</span>(?: · )?)+</span>')


def publish_editorial(site, editorial):
    for manifest in sorted(editorial.glob("*/story.json")):
        story = json.loads(manifest.read_text())
        published = date.fromisoformat(story["published"])
        for language, edition in story["editions"].items():
            publish_edition(site, manifest.parent, language, edition, published, story.get("topic", "events"))

        # An older package may already contain just one language of this story.
        if set(story["editions"]) == {"ja", "en"}:
            for lang, other in (("ja", "en"), ("en", "ja")):
                page = site / lang / "insights" / manifest.parent.name / "index.html"
                html = page.read_text()
                target = f"/{other}/insights/{manifest.parent.name}/"
                name = "English" if other == "en" else "日本語"
                updated = re.sub(
                    rf'<a (?=[^>]*lang="{other}")(?=[^>]*class="edition-translation-link")[^>]*>[^<]*</a>',
                    f'<a lang="{other}" href="{target}">{name}</a>', html, count=1)
                if f'hreflang="{other}"' not in updated:
                    alternate = f'<link rel="alternate" hreflang="{other}" href="{DOMAIN}{target}">'
                    updated = updated.replace("</head>", alternate + "</head>", 1)
                if updated != html:
                    page.write_text(updated)

    for lang in ("ja", "en"):
        sync_feed(site, lang)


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

    title = escape(edition["title"])
    summary = escape(edition["description"])
    read_label = "読む →" if language == "ja" else "Read →"
    card = (f'<article class="cx-card" data-topic="{topic}"><span class="tag">{published}</span>'
            f'<h3>{title}</h3><p>{summary}</p><a href="{path}">{read_label}</a></article>')

    feed_xml = feed.read_text()
    # Insert backdated translations beside their peers, behind newer stories.
    positions = {}
    first_item = feed_xml.index("</channel>")
    for match in re.finditer(r"<item>.*?</item>", feed_xml, re.S):
        existing = ElementTree.fromstring(match.group())
        day = parsedate_to_datetime(existing.findtext("pubDate")).astimezone(JAPAN_TIME).date()
        positions[existing.findtext("link").removeprefix(DOMAIN)] = day
        if day <= published:
            first_item = min(first_item, match.start())
    cards = list(re.finditer(r'<article class="cx-card".*?</article>', archive_html, re.S))
    first_card = cards[-1].end()
    for match in cards:
        links = re.findall(r'href="([^"]+)"', match.group())
        if any(positions[href] <= published for href in links if href in positions):
            first_card = match.start()
            break
    stamp = publication_time(source / f"{language}.html", published)
    pub_date = format_datetime(stamp or datetime.combine(published, time.min, JAPAN_TIME))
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
