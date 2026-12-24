"""Render public profile news from the single JSON source.

No external fetches; URLs are validated syntactically, and must be source-verified
by the editor before entry. The same source renders the profile and archive.
"""
import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

BASE = "https://lyntra-b.github.io/dj-lyntra/"
PROFILES = {
    "rintra": ("麟虎（リントラ）", "rintra.html", "one-line-news", {"ONE_LINE_NEWS": None}),
    "dj": ("DJ LYNTRA", "dj-lyntra-profile.html", "profile-news", {"AI_NEWS": "ai", "MUSIC_TREND": "music"}),
}
CATEGORIES = {"ai": "AIニュース", "music": "音楽トレンド", "general": "ニュース"}
FIELDS = {"profile", "date", "category", "headline", "summary", "source", "source_date", "source_url", "comment"}

def esc(s):
    return html.escape(s, quote=True)

def day(s):
    d = date.fromisoformat(s)
    if d.isoformat() != s:
        raise ValueError("Expected YYYY-MM-DD: " + s)
    return d

def japanese_date(s, year=True):
    d = day(s)
    return (str(d.year) + "年" if year else "") + str(d.month) + "月" + str(d.day) + "日"

def valid_url(url):
    if any(ord(c) <= 32 or ord(c) >= 127 for c in url) or "\\" in url:
        return False
    try:
        u = urlsplit(url)
        return (u.scheme == "https" and bool(u.hostname)
                and bool(re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,63}", u.hostname))
                and u.username is None and u.password is None and u.port is None
                and not u.fragment and not u.hostname.endswith((".local", ".internal")))
    except ValueError:
        return False

def load_news(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("News must be a JSON array")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != FIELDS or any(not isinstance(v,str) for v in row.values()):
            raise ValueError("Invalid news fields")
        p,c = row["profile"],row["category"]
        if p not in PROFILES or c not in CATEGORIES or (p == "dj" and c == "general"):
            raise ValueError("Unknown profile/category")
        if any(not row[k].strip() for k in ("summary", "source")) or not valid_url(row["source_url"]):
            raise ValueError("Required summary/source or invalid URL")
        if day(row["source_date"]) > day(row["date"]):
            raise ValueError("Source date later than posting date")
        identity = (p, row["date"], c, row["source_url"])
        if identity in seen:
            raise ValueError("Duplicate news: " + str(identity))
        seen.add(identity)
    return sorted(rows, key=lambda r:(r["date"],r["category"],r["source_url"]), reverse=True)

def li(row, profile, archive=False):
    d = esc(row["date"])
    head = '<strong>'+esc(row["headline"])+'</strong><br>' if row["headline"] else ''
    label = '<span class="category">'+esc(CATEGORIES[row["category"]])+'</span><br>' if archive else ''
    comment = '<br><strong>ひとこと：</strong>'+esc(row["comment"]) if row["comment"] else ''
    date_label = japanese_date(row["source_date"], year=(profile=="rintra" or archive))
    css = ' class="link"' if profile=="dj" and not archive else ''
    return ('<li><time datetime="'+d+'">'+japanese_date(d)+'</time><br>'+label+head+esc(row["summary"])+comment
            +'<br><a'+css+' href="'+esc(row["source_url"])+'">出典：'+esc(row["source"])+'（'+date_label+'発表） ↗</a></li>')

def replace_marker(page, key, content):
    start,end="<!-- "+key+"_START -->","<!-- "+key+"_END -->"
    if page.count(start)!=1 or page.count(end)!=1:
        raise ValueError("Missing or duplicate news marker: "+key)
    before,rest=page.split(start,1)
    _,after=rest.split(end,1)
    return before+start+content+end+after

ARCHIVE_META = {
    "rintra": ("AI・小説・IT・社会復帰の活動", "rintra-author-hero.webp",
               "創作机と未来都市をモチーフにした麟虎のキービジュアル", 1600, 900),
    "dj": ("AI音楽・音楽トレンド", "assets/city.jpg",
           "DJ LYNTRA公式サイトのキービジュアル", 1774, 887),
}

def archive_page(profile, filename, title, body, back, count=None):
    name,profile_file,anchor,_=PROFILES[profile]
    canonical=BASE+filename
    subject,image,image_alt,width,height=ARCHIVE_META[profile]
    full_title=title+'｜'+name
    # Give every monthly archive a distinct, truthful description.
    description=(name+'の'+subject+'に関する'+title+'の記録（'+str(count)+'件）。日付・出典付き。'
                 if count is not None else name+'の'+subject+'に関するニュースを年月別に閲覧できる一覧。日付・出典付き。')
    image_url=BASE+image
    def meta(key,value,is_property=False):
        return '<meta '+('property' if is_property else 'name')+'="'+esc(key)+'" content="'+esc(str(value))+'">'
    cards=''.join(meta(k,v,p) for k,v,p in [
        ('og:type','website',True),('og:locale','ja_JP',True),('og:site_name','DJ LYNTRA',True),
        ('og:title',full_title,True),('og:description',description,True),('og:url',canonical,True),
        ('og:image',image_url,True),('og:image:width',width,True),('og:image:height',height,True),
        ('og:image:alt',image_alt,True),('twitter:card','summary_large_image',False),
        ('twitter:title',full_title,False),('twitter:description',description,False),
        ('twitter:image',image_url,False),('twitter:image:alt',image_alt,False),
    ])
    return ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            +'<title>'+esc(full_title)+'</title><meta name="description" content="'+esc(description)+'">'
            +'<link rel="canonical" href="'+esc(canonical)+'"><meta name="robots" content="index,follow">'+cards
            +'<style>:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;color:#f1f0e9;background:#101115;font-family:system-ui,-apple-system,sans-serif;line-height:1.85}main{width:min(760px,calc(100% - 36px));margin:auto;padding:32px 0 64px}a{color:#e3c69f;overflow-wrap:anywhere;text-underline-offset:.25em;display:inline-block;min-height:44px;padding:.4rem 0}a:focus-visible{outline:2px solid #e3c69f;outline-offset:3px}h1{font-size:clamp(28px,5vw,42px);line-height:1.3}h2{margin-top:2rem;font-size:1.4rem}ul{padding-left:1.3rem}li{margin-bottom:1.25rem;overflow-wrap:anywhere}time,.category{color:#c3c4c8;font-size:.9rem}nav{margin-bottom:1.2rem}</style></head><body><main>'
            +'<nav aria-label="関連ページ"><a href="'+profile_file+'#'+anchor+'">← '+esc(name)+'のプロフィールへ</a>'+back+'</nav>'
            +'<h1>'+esc(title)+'</h1>'+body+'</main></body></html>\n')

def generate_news(path, out):
    rows=load_news(path)
    locations={}
    for profile,(name,filename,anchor,markers) in PROFILES.items():
        group=[r for r in rows if r["profile"]==profile]
        days=sorted({r["date"] for r in group},reverse=True)[:3]
        recent=[r for r in group if r["date"] in days]
        p=out/filename
        page=p.read_text(encoding="utf-8")
        for marker,category in markers.items():
            # A missing category leaves an empty list rather than fabricated news.
            current=[r for r in recent if category is None or r["category"]==category]
            page=replace_marker(page,marker,"\n"+"\n".join(li(r,profile) for r in current)+"\n")
        p.write_text(page,encoding="utf-8")
        index_name="news-"+profile+".html"
        months=sorted({r["date"][:7] for r in group},reverse=True)
        index_body=""
        for year in sorted({m[:4] for m in months},reverse=True):
            index_body+="<h2>"+year+"年</h2><ul>"
            for month in [m for m in months if m[:4]==year]:
                month_name="news-"+profile+"-"+month+".html"
                current=[r for r in group if r["date"].startswith(month)]
                month_title=year+"年"+str(int(month[5:]))+"月のニュース"
                index_body+='<li><a href="'+month_name+'">'+month_title+'（'+str(len(current))+'件）</a></li>'
                content='<ul>'+"\n".join(li(r,profile,archive=True) for r in current)+'</ul>'
                back='　<a href="'+index_name+'">ニュース一覧へ</a>'
                (out/month_name).write_text(archive_page(profile,month_name,month_title,content,back,count=len(current)),encoding="utf-8")
                locations[month_name]=max(r["date"] for r in current)
            index_body+="</ul>"
        (out/index_name).write_text(archive_page(profile,index_name,"過去のニュース",index_body or '<p>まだ記録はありません。</p>',""),encoding="utf-8")
        if days:
            locations[index_name]=days[0]
            locations[filename]=days[0]
        else:
            locations[index_name]=None
    return locations

def update_sitemap(data,base,locations):
    # Preserve formatting and all unrelated existing sitemap entries.
    ns="{http://www.sitemaps.org/schemas/sitemap/0.9}"
    doc=ET.fromstring(data)
    existing={node.findtext(ns+"loc") for node in doc.findall(ns+"url")}
    extra=[]
    for filename,lastmod in sorted(locations.items()):
        url=base+filename
        if url in existing:
            pattern=r"(<url>\s*<loc>"+re.escape(url)+r"</loc>\s*)(?:<lastmod>[^<]*</lastmod>\s*)?(</url>)"
            if lastmod:
                data,n=re.subn(pattern,lambda m:m.group(1)+"<lastmod>"+lastmod+"</lastmod>"+m.group(2),data)
                if n!=1:
                    raise ValueError("Cannot update profile sitemap: "+filename)
        else:
            extra.append("  <url><loc>"+esc(url)+"</loc>"+("<lastmod>"+lastmod+"</lastmod>" if lastmod else "")+"</url>")
    if data.count("</urlset>")!=1:
        raise ValueError("Unexpected sitemap")
    return data.replace("</urlset>","\n".join(extra)+"\n</urlset>")
