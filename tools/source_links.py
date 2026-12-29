"""Repair reviewed external links after rendering the historical source package.

Only rewrite exact anchor URLs. Preserve dated citations and scoring evidence.
An archive link must never be presented as the document originally reviewed.
"""
import json
import re
from html import escape, unescape
from pathlib import Path

RULES = json.loads(Path(__file__).with_suffix('.json').read_text())
ANCHOR = re.compile(r'(<a\b[^>]*?\shref=")(https?://[^"]+)("[^>]*>)(.*?)</a>', re.S)
GENERIC = re.compile(r'(Source document|The document we checked|当調査が確認した資料|出典資料(?:を開く（原文）)?)[\d ↗→]*')


def repair(text, lang):
    def replace(match):
        start, url, end, title = match.groups()
        key = unescape(url)
        if key not in RULES:
            return match[0]
        mode, target = RULES[key]
        opening = start + escape(target, quote=True) + end
        if mode == 'direct':
            return opening + title + '</a>'
        if mode == 'withdrawn':
            # The adjacent JPX delisting archive is already linked.
            return 'LIMO「' + title + '」（公開終了。上場廃止銘柄は前掲の東証一覧を参照）'
        ja = lang == 'ja'
        if mode == 'filing':
            # Keep the reference even if the original viewer no longer opens.
            number = escape(key.split('?')[-1])
            label = 'EDINETで検索' if ja else 'Search EDINET'
            return title + '<br><small>' + number + ' · ' + opening + label + '</a></small>'
        if mode == 'meeting':
            title += '（第118回、78ページ）' if ja else ' (118th meeting, p. 78)'
            label = '株主総会の公式ページ ↗' if ja else 'Official meeting page ↗'
        elif mode == 'language':
            label = '企業サイト（英語は「ENG」を選択） ↗' if ja else 'Company website (select ENG for English) ↗'
        elif mode == 'ir':
            label = '企業のIR情報 ↗' if ja else 'Company IR page ↗'
        elif mode == 'archive':
            label = '公式の資料一覧 ↗' if ja else 'Official archive ↗'
        else:
            raise ValueError(mode)
        if GENERIC.fullmatch(unescape(title).strip()) or '英文サイト' in title or 'English site' in title:
            title = ''
        # The link label is in the page language even for a Japanese source.
        opening = re.sub(r' lang="(?:ja|en)"', '', opening)
        return (title + ' · ' if title else '') + opening + label + '</a>'
    return ANCHOR.sub(replace, text)


def apply_links(root):
    count = 0
    for lang in ('en', 'ja'):
        for page in (root / lang).rglob('*.html'):
            text = page.read_text(encoding='utf-8')
            updated = repair(text, lang)
            if updated != text:
                page.write_text(updated, encoding='utf-8')
                count += 1
    print('Updated external sources on', count, 'pages')
