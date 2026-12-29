"""Normalize legacy article data at build time without rewriting the source package."""
from html.parser import HTMLParser
import json
import re


class ArticleFields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dates = {}

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        fields = dict(attrs)
        key = {"article:published_time": "datePublished",
               "article:modified_time": "dateModified"}.get(fields.get("property"))
        if key and fields.get("content"):
            self.dates[key] = fields["content"]


def article_schema(html, image):
    """Prefer article-specific dates over the site-wide package date or synthetic midnight."""
    fields = ArticleFields()
    fields.feed(html)

    def align(match):
        data = json.loads(match[2])
        if not isinstance(data, dict) or data.get("@type") not in ("Article", "NewsArticle", "Report"):
            return match[0]
        original = data.copy()
        data.update(fields.dates)
        if not data.get("image"):
            data["image"] = image
        if data == original:
            return match[0]
        payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
        return match[1] + payload + match[3]

    return re.sub(r'(<script\b[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)',
                  align, html, flags=re.S)


def archive_topics(html, lang):
    """Every insight must participate in topic filtering and mobile pagination."""
    available = set(re.findall(r'data-topic-filter="([^"]+)"', html))

    def check(match):
        card = match[0]
        if 'data-topic=' not in match[1] and f'href="/{lang}/insights/regional-profit/"' in card:
            card = card.replace('<article ', '<article data-topic="gaps" ', 1)
        topic = re.search(r'data-topic="([^"]+)"', card.split('>', 1)[0])
        if not topic or topic[1] not in available:
            raise ValueError(f'{lang}: missing or invalid archive topic: {card[:160]}')
        return card

    return re.sub(r'(<article\b[^>]*class="cx-card"[^>]*>).*?</article>', check, html, flags=re.S)
