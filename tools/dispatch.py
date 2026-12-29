"""Run once on the final rendered directory, after feed and readability updates."""
from pathlib import Path
from xml.etree import ElementTree
from urllib.parse import urlsplit
from email.utils import parsedate_to_datetime
from datetime import timezone, timedelta
from html import escape,unescape
import sys,re,json,shutil,hashlib
from source_links import apply_links
from insight_checks import archive_topics, article_schema
from cards import finding,card,meta,title_of
source=Path(__file__).parent
root=Path(sys.argv[1])
assets=root/'assets'
def asset(name):
    p=source/name
    shutil.copyfile(p,assets/name)
    return '/assets/'+name+'?v='+hashlib.sha256(p.read_bytes()).hexdigest()[:10]
css=asset('dispatch.css')
js=asset('pair.js')
comparison_css=asset('comparison-invite.css')
counter=asset('invite-count.js')
(assets/'follow-click').mkdir(exist_ok=True)
for platform in ('note','x'):
    (assets/'follow-click'/(platform+'.txt')).write_text('Aggregate profile clicks only.\n')
(assets/'invite-30d').mkdir(exist_ok=True)
categories=re.search("const channels = '([^']+)'", (source/'invite-count.js').read_text())[1].split()
# Remember the source before automatic language selection and legacy redirects.
entry_script='<script>'+(source/'invite-count.js').read_text()+'</script>'
def capture_entry(html):
    # Keep encoding metadata before script text, then capture before a language redirect.
    return re.sub(r'(<meta charset="utf-8"\s*/?>)',lambda m:m[0]+entry_script,html,count=1,flags=re.I)
neutral=root/'index.html'
neutral.write_text(capture_entry(neutral.read_text()))
data=json.loads((assets/'compare-data.json').read_text())
def article_counter(html, directory, language, slug):
    if not re.fullmatch('[a-z0-9-]+',slug):
        raise ValueError(slug)
    edition=f'{language}-{slug}'
    for platform in ('note','x'):
        folder=directory/'follow-click'/platform
        folder.mkdir(parents=True,exist_ok=True)
        (folder/(edition+'.txt')).write_text('Aggregate article profile clicks only.\n')
    html,n=re.subn(r'(<script defer src="/assets/invite-count[.]js[^"]*")',
                   rf'\1 data-article="{edition}"',html)
    if n!=1:
        raise ValueError(f'Expected one counter for {edition}, got {n}')
    return html

def button(slot):
    if slot == 'nav':
        label = 'フォロー' if lang == 'ja' else 'Follow'
        return f'<a class="journal-mail" data-placement="nav" href="#social-follow">{label}</a>'
    def follow(network, url):
        label = network+'でフォロー' if lang == 'ja' else 'Follow on '+network
        return f'<a class="journal-mail" data-placement="{slot}" href="{url}">{label}</a>'
    return ('<span class="follow-pair" style="display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:center">'+
            follow('note','https://note.com/japanirindex') + follow('X','https://x.com/japanirindex') + '</span>')

def compare():
    options=''
    for c in sorted(data['companies'],key=lambda c:c['t']):
        name=escape(c[lang])
        options+=f'<option value="{c["t"]}" data-score="{c["total"]}" data-date="{c["date"]}">{c["t"]}　{name}</option>'
    selects=''.join(f'<label>{T("企業","Company")} {i}<select name="{key}">'+options.replace(f'value="{ticker}"',f'value="{ticker}" selected')+'</select><output></output></label>' for i,key,ticker in [(1,'a','6103'),(2,'b','6135')])
    return f'''<section class="journal-pair"><div><h2>{T("2社の英文開示を比較","Compare English disclosure")}</h2><p>{T("英文開示スコア（100点満点）と確認日","Disclosure scores out of 100 and review dates")}</p></div>
    <form action="/{lang}/compare/" method="get">{selects}<button type="submit">{T("詳細を比較","Full comparison")} →</button><span aria-live="polite"></span></form></section><script defer src="{js}"></script>'''
def home(s):
    stats=re.findall('<dd class="num">([0-9,]+)',s)[:3]
    assert len(stats)==3 and int(stats[0].replace(',',''))==len(data['companies']) and int(stats[1])==len(data['codes'])
    labels=T(['調査企業','確認項目／社','追跡した約束'],['Companies','Checks per company','Promises tracked'])
    numbers=''.join(f'<a href="/{lang}/{dest}/"><strong>{num}</strong>{label}</a>' for dest,num,label in zip(['companies','scoring-rules','monitor'],stats,labels))
    lead=re.search('<p class="lead">(.*?)</p>',s,re.S)
    actions=re.search('<p class="rd-actions">.*?</p>',s,re.S)[0]
    about=f'<details class="journal-info"><summary>{T("調査の概要","About this research")}</summary><p>{lead[1]}</p>{actions}</details>'
    s=s.replace(lead[0],'').replace(actions,'')
    s=re.sub('<p class="rd-growth">.*?</p>',lambda m:'<div class="journal-stats">'+numbers+'</div>'+about,s,flags=re.S)
    # feed order is shared with update_latest_articles.py. Use only figures supplied by the editor.
    feed=ElementTree.parse(root/lang/'insights/feed.xml').findall('./channel/item')
    current=max(feed,key=lambda item:parsedate_to_datetime(item.findtext("pubDate")))
    link=urlsplit(current.findtext("link")).path
    assert link.startswith(f"/{lang}/insights/") and (root/link.strip("/")/"index.html").is_file()
    date=parsedate_to_datetime(current.findtext("pubDate")).astimezone(timezone(timedelta(hours=9))).date()
    manifest=source.parent/'editorial'/link.strip('/').split('/')[-1]/'story.json'
    edition=json.loads(manifest.read_text())["editions"].get(lang,{}) if manifest.exists() else {}
    feature=edition.get("feature",{})
    heading=escape(current.findtext("title"))
    summary=escape(current.findtext("description") or "")
    if feature.get("figure") and feature.get("caption"):
        content=f'<strong>{escape(feature["figure"])}</strong><span>{escape(feature["caption"])}</span><h2>{escape(feature.get("headline") or current.findtext("title"))}</h2>'
    else:
        content=f'<h2>{heading}</h2><p>{summary}</p>'
    focus=f"""<div class="journal-focus"><section class="journal-feature"><a class="journal-story" href="{escape(link)}">
       <span>{T("注目の調査","IN FOCUS")}　/　{date}</span>
       {content}<b>{T("調査記事を読む","Read the analysis")}　→</b></a></section>{button('feature')}</div>"""
    s,n=re.subn('<section class="rd-section rd-featured-article">.*?</section>',"",s,flags=re.S)
    assert n==1
    block=re.search(r'<section class="rd-section"><div class="rd-section-head"><h2>(?:Latest articles|最新の記事)</h2>.*?</section>',s,re.S)
    if not block:raise ValueError("Missing latest research list")
    latest=block[0].split("<!--follow-->")[0]+"</section>"
    latest=re.sub(r'All [0-9,]+ articles|記事の一覧（[0-9,]+本）',T('調査一覧','All research'),latest)
    latest=latest.replace('Latest articles','More research').replace('最新の記事','最近の調査')
    s=s.replace(block[0],"")
    s=s.replace('<aside class="rd-coverage',compare()+'<div class="journal-reading">'+focus+latest+'</div><aside class="rd-coverage',1)
    assert 'journal-pair' in s
    return s
def simplify_footer(s):
    s=s.replace('<h2>Follow and subscribe</h2>','<h2>Follow us on note and X</h2>').replace('<h2>新しい調査を受け取る</h2>', '<h2>noteとXでフォロー</h2>')
    # The packaged site includes legacy subscription links on About and Contact.
    s=re.sub(r'<li><a href="https://japanirindex[.]substack[.]com/">Substack</a>[^<]*</li>', '', s)
    s=s.replace('<a href="https://japanirindex.substack.com/">Substack</a>','')
    title=T('最新の調査記事はnoteとXでお知らせします。','Follow Japan IR Index on note and X for new research.')
    s=re.sub(r'<aside [^>]*class="jir-mailing"[^>]*>.*?(?=<p class="jir-mailing-secondary">)',
             f'<aside class="jir-mailing"><p>{title}</p>'+button('archive'),s,flags=re.S)
    return re.sub(r'<nav [^>]*class="jir-follow".*?(?=<div class="jir-follow-links">)',
                  f'<nav class="jir-follow" aria-label="{T("フォロー","Follow")}"><p class="jir-follow-title">{title}</p>',s,flags=re.S)

for lang in ('en','ja'):
    def T(ja,en):return ja if lang=='ja' else en
    count=0;articles=0
    for page in (root/lang).rglob('index.html'):
        s=page.read_text()
        if 'rd-mast-row' not in s:
            if 'http-equiv="refresh"' in s:
                page.write_text(capture_entry(s))
            continue
        if page.parent!=root/lang/'compare':
            s=s.replace('</head>',f'<script defer src="{counter}"></script></head>')
        count+=1
        s=re.sub(r'(<a [^>]*href="[^"]*/insights/"[^>]*>)(Articles|記事)(</a>\s*<details class="nav-group"><summary>)\2</summary>',lambda m:m[1]+T("調査記事","Research")+m[3]+T("調査記事","Research")+"</summary>",s)
        s,n=re.subn('(<button [^>]*class="nav-toggle")',lambda m:button('nav')+m[0],s,count=1)
        assert n==1,page
        s=s.replace('</head>',f'<link rel="stylesheet" href="{css}"/></head>')
        if page.parent==root/lang:
            s=home(s)
            head=T('日本企業の英文開示スコアと調査 | Japan IR Index','Japan IR Index | Japanese Company Disclosure Scores & Research')
            s=meta(s,'https://japanirindex.com/assets/share/'+lang+'-site.png',head,head)
        elif page.parent==root/lang/'privacy':
            old=T('このサイトは個人情報を集めません。Cookie、アクセス解析、広告、アカウントはありません。ブラウザに残るのは表示言語の設定だけです。',
                  'This site does not collect personal information. There are no cookies, analytics, ads or accounts; the only thing kept in your browser is your language choice.')
            summary=T('Cloudflareで閲覧状況とフォローボタンのクリック数を集計します。集計にCookieや個人を識別するIDは使いません。',
                      'We use Cloudflare to measure site traffic and follow button clicks in aggregate. These measurements do not use cookies or visitor IDs.')
            detail=T('サイト内の公式プロフィールへのリンクがクリックされた回数を、noteとXに分けて集計します。記事ページでは、記事別・言語別にも集計します。実際にフォローしたかどうかは分かりません。2026年12月29日から2027年1月27日まで（日本時間）、企業比較ページのフォローボタンを押すと、同じサイトに集計用リクエストを送ります。流入元の分類（検索やSNSなど）と有効期限を、このタブ内に最大30分間記憶します。'
                     'フォロー案内のあるページごとに、訪問数、ボタンの表示、クリック、表示後のクリックを集計します。'
                     '表示中のタブでボタンの半分以上が1秒間続けて画面に入った場合、またはそれより早く画面上のボタンを押した場合に、表示と数えます。スクロール履歴は記録しません。'
                     'このタブのsessionStorageに、ページごとの訪問・表示・クリック・表示後のクリックの有無と有効期限を最大30分間記憶し、各割合の計算では重複を除きます。'
                     'フォローボタンを押さない場合も、訪問・表示・クリックの集計用にページ、言語、流入元の分類をこのサイトに送ります。Cloudflareで接続元の国・地域別の集計を確認します。集計に個人を識別するIDやCookieは使わず、参照元のURLや検索語も送りません。比較した企業やメールアドレスは送りません。配信時にCloudflareとGitHub PagesはIPアドレスなどの接続情報を処理します。',
                     'We count clicks to our note and X profiles separately across the site. On article pages we also count these clicks by article and language. We cannot tell whether you follow us. From December 29, 2026 through January 27, 2027 (Tokyo time), clicking the invitation on a comparison page sends a request to this site identifying the page language. This tab remembers a source category (such as search or social) and its expiry for up to 30 minutes. '
                     'For each invitation page we count visits, clicks, times the button comes into view and clicks following a view. '
                     'We count a view when at least half the button is on screen for one continuous second in a visible tab, or when you click the visible button sooner. '
                     'Each visit counts once per rate. This tab stores these flags and their expiry for up to 30 minutes per page in sessionStorage. We do not record scrolling history. '
                     'For visits, button views and clicks we send the page, language and broad source category to this site, even if you never click. We use aggregate network country estimates from Cloudflare. The counter uses no cookies or visitor IDs and sends no referring URLs or search terms. The count excludes your company selections and email address. Cloudflare and GitHub Pages process connection details such as IP addresses to deliver the site.')
            if old in s:
                s=s.replace(old,summary).replace('Nothing else is stored.', 'The temporary source category and visit flags use sessionStorage.').replace('ほかには何も保存しません。','流入元の分類と訪問・表示・クリック・表示後のクリックの有無の一時保存にはsessionStorageを使います。')
                s=s.replace(summary+'</p></div>',summary+'</p><p>'+detail+'</p></div>',1)
                s=s.replace('13 November 2026','28 December 2026').replace('2026年11月13日','2026年12月28日')
                assert detail in s
        elif page.parent==root/lang/'compare':
            code=lang+'-comparison'
            (assets/'invite-30d'/(code+'.txt')).write_text('Follow invitation. No form data.\n')
            for kind in ('visit', 'clicked', 'overnight', 'seen', 'seen-click', 'late-seen', 'late-seen-click'):
                folder=assets/'invite-rate-30d'/kind
                folder.mkdir(exist_ok=True,parents=True)
                (folder/(code+'.txt')).write_text('Aggregate invitation rate. No form data.\n')
                if kind not in ('clicked','overnight'):
                    (folder/code).mkdir(exist_ok=True)
                    for label in categories+['unavailable']:
                        shutil.copyfile(folder/(code+'.txt'),folder/code/(label+'.txt'))
            for category in categories:
                folder=assets/'invite-30d'/category
                folder.mkdir(exist_ok=True)
                shutil.copyfile(assets/'invite-30d'/(code+'.txt'),folder/(code+'.txt'))
            s=s.replace('</head>',f'<script defer src="{counter}" data-panel="{code}"></script></head>')
            s=s.replace('</head>',f'<link rel="stylesheet" href="{comparison_css}"/></head>')
            heading=T("英文開示の差は<wbr>どこに表れるか","What sets two companies apart?")
            desc=T("決算資料や株主総会の招集通知を読み比べ、海外の株主に届く情報の違いを解説します。","See how Japanese companies explain earnings, strategy and shareholder votes in English. Follow us on note or X for new research.")
            link=button("comparison")
            invite=f"""<aside class="reader-invite" aria-labelledby="invitation-title">
              <div><span class="invite-label">{T('Japan IR Index　調査レポート','Japan IR Index Research')}</span>
              <h2 id="invitation-title">{heading}</h2><p>{desc}</p></div>
              <div class="invite-action">{link}</div>
            </aside>"""
            assert s.count('</main>')==1
            s=s.replace('</main>',invite+'</main>')
        elif page.parent==root/lang/'insights':
            s=archive_topics(s,lang)
        elif page.parent.parent==root/lang/'insights':
            articles+=1
            slug=page.parent.name
            s=article_counter(s,assets,lang,slug)
            title=title_of(s)
            path=card(root,lang,slug,title,False,finding(s))
            image='https://japanirindex.com'+path
            s=article_schema(meta(s,image,title),image)
            msg=T('企業の開示を追うJapan IR Indexの最新記事は、noteとXでお知らせします。','I follow company filings to see what changed after the announcement. Follow me on note or X for the next analysis. — Joe Chang')
            def invitation(m):
                if invitation.used:return ''
                invitation.used=True
                links=re.search('<p class="jir-mailing-secondary">.*?</p>',m[0],re.S)
                return '<aside class="jir-mailing journal-end"><p>'+msg+'</p>'+button('article')+(links[0] if links else '')+'</aside>'
            invitation.used=False
            s=re.sub('<aside [^>]*class="jir-mailing".*?</aside>',invitation,s,flags=re.S)
            if not invitation.used:s=s.replace('</main>',invitation([''])+'</main>',1)
        s=s.replace('utm_content=article"',f'utm_content=article-{page.parent.name}"')
        s=simplify_footer(s).replace('<nav class="jir-follow"', '<nav id="social-follow" class="jir-follow"')
        assert 'japanirindex.substack.com' not in s and s.count('id="social-follow"')==1, page
        page.write_text(s)
    print(lang,count,'navigation links,',articles,'article cards')

apply_links(root)
