"""Build local, language-specific 1200x630 editorial cards. Pillow + Hiragino or Noto CJK."""
import re,glob,html,hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def font(size,jp=False,bold=False):
    files=('/System/Library/Fonts/*角* W6.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc') if jp else ('/System/Library/Fonts/Supplemental/Georgia'+(' Bold' if bold else '')+'.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSerif'+('-Bold' if bold else '')+'.ttf')
    return ImageFont.truetype(next(p for mask in files for p in glob.glob(mask)),size)
def title_of(s):
    return html.unescape(re.sub(r'<[^>]+>','',re.search('<title>(.*?)</title>',s,re.S)[1]).split(' | ')[0].strip())
def finding(s):
    for tag in re.findall(r'<meta [^>]+>',s):
        if 'name="description"' in tag:
            m=re.search(r'content="([^"]+)"',tag)
            if m:
                text=html.unescape(m[1]).strip()
                sentence=re.split(r'(?<=[。？])|(?<=[.?]) +',text)[0]
                if len(sentence)>125 or len(sentence)>62 and any(ord(c)>10000 for c in sentence):
                    return ''
                return sentence
    return ''

def card(root,lang,slug,title,cjd,detail=''):
    ja=lang=='ja'
    brand='China Japan Deals' if cjd else 'Japan IR Index'
    ink='#0B2545'; paper='#FAF7F0' if cjd else '#EDF4F8'; accent='#B43827' if cjd else '#006D68'
    bg,fg=(ink,paper) if cjd else (paper,ink)
    im=Image.new('RGB',(1200,630),bg);d=ImageDraw.Draw(im)
    d.rectangle((0,0,1200,13),accent)
    d.rectangle((62,58,81,99),accent)
    d.text((101,48),brand,font=font(44,False,True),fill=fg)
    d.text((1138,64),lang.upper()+'   /   '+('M&A' if cjd else 'RESEARCH'),font=font(23),fill=fg,anchor='ra')
    d.line((62,143,1138,143),fill='#A38550' if cjd else '#91B2C4',width=2)
    if slug=='kajima-fudo-tetra-tender-offer' and not cjd:
        title='なぜ26.21％で成立するのか' if ja else 'Why 26.21% is enough'
        detail='鹿島の不動テトラTOBとエフィッシモの議決権' if ja else 'Kajima’s tender offer for Fudo Tetra and Effissimo’s vote'
    if slug.startswith('thermos-'):
        title='約230億円の利益見込み' if ja else '¥23 billion estimated gain'
        detail='サーモス再編で、現金はいくら入るのか' if ja else 'Thermos • How much cash changes hands?'
    if slug.startswith('heiwado-'):
        title='平和堂、中国子会社を譲渡へ' if ja else 'Heiwado’s China sale'
        detail='平和堂 95% ＋ 小泉アパレル 5% → 湖南道生広場商業管理' if ja else 'Heiwado 95% + Koizumi Apparel 5%   /   Buyer: Hunan Daosheng Plaza'
    for size in range(84,23,-2):
        f=font(size,ja,True); lines=[];line=''
        for tok in (title if ja else title.split()):
            cand=(line+('' if ja else ' ')+tok).strip()
            if d.textlength(cand,font=f)>1064 and line:
                if ja and tok in '、。）」？':lines.append(line[:-1]);line=line[-1]+tok
                else:lines.append(line);line=tok
            else:line=cand
        lines.append(line)
        if len(lines)>1 and d.textlength(lines[-1],font=f)<365 and size>36:
            continue
        if len(lines)*size*1.32<=320 and max(d.textlength(l,font=f) for l in lines)<1080:break
    for i,l in enumerate(lines): d.text((62,315+(i-(len(lines)-1)/2)*size*1.32),l,anchor='lm',font=f,fill=fg)
    d.line((62,502,1138,502),fill='#A38550' if cjd else '#91B2C4',width=2)
    detail=detail.replace('→',' to ') if not ja else detail
    detail=detail or ('Joe Chang   /   chinajapandeals.com' if cjd else 'Independent research   /   japanirindex.com')
    for n in range(32,12,-1):
        f=font(n,ja and not detail.isascii())
        if d.textlength(detail,font=f)<1070:break
    if d.textlength(detail,font=f)>1070:
        detail='chinajapandeals.com' if cjd else 'japanirindex.com'
        f=font(29)
    d.text((62,558),detail,anchor='lm',font=f,fill=fg if cjd else accent)
    path=root/'assets'/'dispatch'/f'{lang}-{slug}.png'
    path.parent.mkdir(exist_ok=True);im.save(path)
    return '/'+path.relative_to(root).as_posix()+'?v='+hashlib.sha256(path.read_bytes()).hexdigest()[:10]

def meta(s,url,title,heading=None,desc=None):
    fields={'og:image':url,'og:image:width':'1200','og:image:height':'630','og:image:type':'image/png','og:image:alt':title,'twitter:card':'summary_large_image','twitter:image':url,'twitter:image:alt':title}
    if heading:
        s=re.sub('<title>.*?</title>',lambda m:'<title>'+html.escape(heading)+'</title>',s,flags=re.S)
        fields.update({'og:title':heading,'twitter:title':heading})
    if desc:fields.update({'description':desc,'og:description':desc,'twitter:description':desc})
    keys=set(fields)|{'og:image:url','og:image:secure_url','twitter:image:src'}
    def remove(m):
        k=re.search(r'(?:name|property)=["\x27]([^"\x27]+)',m[0])
        return '' if k and k[1] in keys else m[0]
    s=re.sub('<meta [^>]*>',remove,s)
    tags=''.join('<meta %s="%s" content="%s"/>'%('property' if k.startswith('og:') else 'name',k,html.escape(v,quote=True)) for k,v in fields.items())
    return s.replace('</head>',tags+'</head>')
