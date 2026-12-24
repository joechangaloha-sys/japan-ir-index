"""Validate the rendered switcher, including editorial pages added after packaging."""
from html.parser import HTMLParser
import re
from urllib.parse import urljoin

BAR = re.compile(r'<span [^>]*class="rd-lang"[^>]*>.*?</span>', re.S)
ORIGIN = 'https://japanirindex.com'


class Switch(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.append(dict(attrs))


def check_languages(site):
    pages = {('/' + p.parent.relative_to(site).as_posix() + '/'): p
             for lang in ('ja', 'en') for p in (site / lang).rglob('index.html')}
    checked = archives = 0
    for path, page in pages.items():
        html = page.read_text()
        if '<meta http-equiv="refresh"' in html:
            continue
        bar = BAR.search(html)
        if not bar:
            raise ValueError(f'{path}: missing language switch')
        switch = Switch()
        switch.feed(bar.group())
        links = switch.links
        if sorted(a.get('lang', '') for a in links) != ['en', 'ja']:
            raise ValueError(f'{path}: expected Japanese and English links')
        for a in links:
            lang = a['lang']
            target = '/' + lang + path[3:]
            current = target == path
            if target not in pages:
                if not path.startswith('/ja/insights/') or a.get('aria-label') != 'English article archive':
                    raise ValueError(f'{path}: missing edition {target}')
                target = '/en/insights/'
                archives += 1
            if target not in pages or urljoin(ORIGIN + path, a['href']) != ORIGIN + target:
                raise ValueError(f'{path}: expected {target}, got {a["href"]}')
            if (a.get('aria-current') == 'true') != current:
                raise ValueError(f'{path}: incorrect active language')
        checked += 1
    print(f'Checked {checked} language switches including {archives} archive fallbacks')
