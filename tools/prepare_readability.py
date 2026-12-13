"""Apply source PR 15 to prebuilt releases, including separately supplied stories."""
import hashlib
import re
from pathlib import Path


def prepare(site):
    css = Path(__file__).with_name('readability.css').read_bytes()
    name = 'readability-' + hashlib.sha256(css).hexdigest()[:12] + '.css'
    (site / 'assets' / name).write_bytes(css)
    link = f'<link rel="stylesheet" href="/assets/{name}">'
    # Once the source change ships in the bundles, only older templates need the link.
    updated = {p.name for p in (site / 'assets').glob('*.css')
               if p.name != name and b'.rd-co-table td.score:not(:has(.tag))' in p.read_bytes()}
    count = 0
    for page in site.rglob('*.html'):
        text = page.read_text(encoding='utf-8')
        head, sep, body = text.partition('</head>')
        if not sep or '<!--seo-->' not in head:
            continue
        if 'class="rd-inner' in body and link not in head and not any(n in head for n in updated):
            head += link
        before, block = head.split('<!--seo-->', 1)
        if 'rel="canonical"' in block:
            before = re.sub(r'<link\s+[^>]*?\brel="canonical"[^>]*>', '', before, flags=re.I)
        if not re.search(r'"@type"\s*:\s*"Article"', block):
            block = block.replace('property="og:type" content="article"', 'property="og:type" content="website"')
        fields = dict(re.findall(r'<meta property="og:([^"]+)" content="([^"]*)"', block))
        extra = []
        for key in ('title', 'description', 'image:alt'):
            if key in fields and f'name="twitter:{key}"' not in head:
                extra.append(f'<meta name="twitter:{key}" content="{fields[key]}">')
        if 'image' in fields and 'image:type' not in fields:
            mime = 'image/png' if fields['image'].endswith('.png') else 'image/jpeg'
            extra.append(f'<meta property="og:image:type" content="{mime}">')
        lang, *rest = page.relative_to(site).parts
        other = 'ja' if lang == 'en' else 'en'
        if lang in ('en', 'ja') and 'locale:alternate' not in fields and site.joinpath(other, *rest).is_file():
            locale = 'ja_JP' if other == 'ja' else 'en_US'
            extra.append(f'<meta property="og:locale:alternate" content="{locale}">')
        block = block.replace('<!--/seo-->', ''.join(extra) + '<!--/seo-->')
        result = before + '<!--seo-->' + block + sep + body
        if result != text:
            page.write_text(result, encoding='utf-8')
            count += 1
    print(f'Readability and metadata updated on {count} pages using {name}')
