"""Generate additional track stories into the static site from an append-only JSON list.

The source array is chronological (oldest -> newest). Append new entries at the
end. Do not sort it: reversing the array is the display order, including ties.
"""
from datetime import date
import html
import json
from pathlib import Path
import re
from urllib.parse import urlparse

BASE = "https://lyntra-b.github.io/dj-lyntra/"
LANGUAGES = {"ja": "日本語", "en": "English", "ko": "한국어", "pt": "Português", "es": "Español"}
UI = {
    "ja": {"archive": "その他の曲のストーリー", "more": "その他の曲 →", "intro": "DJ LYNTRAの楽曲が生まれた背景や、音の聴きどころを紹介します。新しく追加したストーリーから順に掲載しています。", "added": "ストーリー追加日", "release": "正式配信日", "read": "曲のストーリーを読む →", "home": "公式トップへ戻る", "back": "その他の曲の一覧へ戻る", "listen": "▶ YouTubeで聴く", "stream": "配信先を見る", "source": "公式noteで制作背景を読む ↗", "credits": "関連情報", "related": "関連曲のストーリー", "skip": "本文へ移動", "langs": "言語を選択", "cover": "の公式ジャケット", "genre": "ジャンル", "listmeta": "DJ LYNTRAの楽曲制作背景・聴きどころを、ストーリー追加日の新しい順に紹介。"},
    "en": {"archive": "More track stories", "more": "More tracks →", "intro": "Discover the inspiration and listening highlights behind DJ LYNTRA's music. The most recently added stories appear first.", "added": "Story added", "release": "Official release", "read": "Read the track story →", "home": "Back to the official homepage", "back": "Back to more track stories", "listen": "▶ Listen on YouTube", "stream": "Streaming and download", "source": "Read the official production note ↗", "credits": "Related information", "related": "Related track story", "skip": "Skip to content", "langs": "Select language", "cover": " official cover artwork", "genre": "Genre", "listmeta": "Explore DJ LYNTRA's track stories and listening highlights, with the newest stories first."},
    "ko": {"archive": "다른 곡 이야기", "more": "다른 곡 →", "intro": "DJ LYNTRA의 곡에 담긴 제작 배경과 감상 포인트를 소개합니다. 새로 추가된 이야기부터 볼 수 있습니다.", "added": "이야기 추가일", "release": "정식 발매일", "read": "곡 이야기 읽기 →", "home": "공식 홈페이지로 돌아가기", "back": "다른 곡 목록으로 돌아가기", "listen": "▶ YouTube에서 듣기", "stream": "음원 서비스 보기", "source": "공식 note에서 제작 배경 읽기 ↗", "credits": "관련 정보", "related": "관련 곡 이야기", "skip": "본문으로 이동", "langs": "언어 선택", "cover": " 공식 재킷", "genre": "장르", "listmeta": "DJ LYNTRA 음악의 제작 배경과 감상 포인트를 새로 추가된 이야기순으로 소개합니다."},
    "pt": {"archive": "Mais histórias das faixas", "more": "Outras faixas →", "intro": "Conheça a inspiração e os detalhes de DJ LYNTRA. As histórias adicionadas mais recentemente aparecem primeiro.", "added": "História adicionada", "release": "Lançamento oficial", "read": "Ler a história da faixa →", "home": "Voltar à página oficial", "back": "Voltar à lista de histórias", "listen": "▶ Ouvir no YouTube", "stream": "Ouvir nas plataformas", "source": "Leia a história no note oficial ↗", "credits": "Informações relacionadas", "related": "História de uma faixa relacionada", "skip": "Ir ao conteúdo", "langs": "Selecionar idioma", "cover": " — capa oficial", "genre": "Gênero", "listmeta": "Conheça as histórias e os detalhes das faixas de DJ LYNTRA, começando pelas mais recentes."},
    "es": {"archive": "Más historias de las canciones", "more": "Otras canciones →", "intro": "Descubre la inspiración y los detalles de las canciones de DJ LYNTRA. Las historias añadidas más recientemente aparecen primero.", "added": "Historia añadida", "release": "Lanzamiento oficial", "read": "Leer la historia de la canción →", "home": "Volver a la página oficial", "back": "Volver a la lista de historias", "listen": "▶ Escuchar en YouTube", "stream": "Escuchar en plataformas", "source": "Lee el contexto en el note oficial ↗", "credits": "Información relacionada", "related": "Historia de una canción relacionada", "skip": "Ir al contenido", "langs": "Elegir idioma", "cover": " — portada oficial", "genre": "Género", "listmeta": "Descubre las historias y detalles de las canciones de DJ LYNTRA, comenzando por las historias añadidas más recientemente."},
}
VERSION_HEADINGS = {"ja":"収録バージョン・聴き比べ", "en":"Versions to explore", "ko":"버전별 감상", "pt":"Versões para conhecer", "es":"Versiones para escuchar"}
FIXED_TRACKS = {"ignis", "llama", "sobe", "ame"}
TRANSLATION_KEYS = {"summary", "lead", "story_title", "story", "listening_title", "listening"}

def esc(value):
    return html.escape(str(value), quote=True)

def filename(stem, lang):
    return stem + ("" if lang == "ja" else "-" + lang) + ".html"

def home(lang):
    return filename("index", lang)

def iso_day(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError(f"Invalid ISO date: {value!r}")
    return value

def safe_local(path, root):
    if not isinstance(path, str) or not re.fullmatch(r"[-a-zA-Z0-9_./]+", path):
        raise ValueError(f"Invalid local path: {path!r}")
    root = root.resolve()
    asset = (root / path).resolve()
    if not asset.is_relative_to(root) or not asset.is_file():
        raise ValueError(f"Missing local resource: {path}")
    return path

def https_url(url, allowed):
    u = urlparse(url)
    if u.scheme != "https" or u.hostname not in allowed or u.username or u.password or u.port:
        raise ValueError(f"Invalid source URL: {url}")
    return url

def load_track_stories(path, root):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("entries"), list):
        raise ValueError("Unknown track story schema")
    seen = set()
    previous = ""
    for row in data["entries"]:
        slug = row["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in seen or slug in FIXED_TRACKS or slug in {"index","music","track-stories"}:
            raise ValueError(f"Invalid, duplicate or reserved slug: {slug}")
        seen.add(slug)
        for key in ("title", "genre", "duration"):
            if not isinstance(row[key], str) or not row[key].strip():
                raise ValueError(f"Missing {key}: {slug}")
        added = iso_day(row["added_on"])
        if added < previous:
            raise ValueError("Stories must be appended oldest to newest; do not reorder or sort.")
        previous = added
        iso_day(row["release_date"])
        iso_day(row["source_note_date"])
        cover = row["cover"]
        if cover["width"] <= 0 or cover["height"] <= 0 or not cover["variants"]:
            raise ValueError("Invalid jacket dimensions or variants")
        safe_local(cover["src"], root)
        last_width = 0
        for variant in cover["variants"]:
            if variant["width"] <= last_width:
                raise ValueError("Cover sizes must be ascending")
            last_width = variant["width"]
            safe_local(variant["src"], root)
            if not variant["src"].endswith(".webp"):
                raise ValueError("Story images must be WebP")
        https_url(row["youtube"], {"www.youtube.com", "youtube.com", "youtu.be"})
        https_url(row["distribution"], {"linkco.re", "tunecore.co.jp", "www.tunecore.co.jp"})
        if row.get("distribution_ja"):
            https_url(row["distribution_ja"], {"linkco.re", "tunecore.co.jp", "www.tunecore.co.jp"})
        https_url(row["source_note"], {"note.com"})
        if row.get("series") and not row.get("versions"):
            raise ValueError("Series must contain verified versions")
        for version in row.get("versions", []):
            if not isinstance(version["title"], str) or not version["title"].strip():
                raise ValueError("Missing version title")
            iso_day(version["release_date"])
            https_url(version["youtube"], {"www.youtube.com", "youtube.com", "youtu.be"})
            https_url(version["distribution"], {"linkco.re", "tunecore.co.jp", "www.tunecore.co.jp"})
            if version.get("distribution_ja"):
                https_url(version["distribution_ja"], {"linkco.re", "tunecore.co.jp", "www.tunecore.co.jp"})
            if not re.fullmatch(r"PT(?:[0-9]+M)?[0-9]+S",version["duration"]):
                raise ValueError("Missing version duration")
            if version.get("cover"):
                safe_local(version["cover"], root)
                if not version["cover"].endswith(".webp"):
                    raise ValueError("Version image must be WebP")
        if set(row["related"]["paths"]) != set(LANGUAGES):
            raise ValueError("Related track links must specify all languages")
        for p in row["related"]["paths"].values():
            safe_local(p, root)
        if set(row["translations"]) != set(LANGUAGES):
            raise ValueError(f"Missing localized story: {slug}")
        for lang, tr in row["translations"].items():
            if not TRANSLATION_KEYS.issubset(tr) or not isinstance(tr["story"], list) or not tr["story"]:
                raise ValueError(f"Invalid localized story {slug}/{lang}")
            if any(not isinstance(tr[k], str) or not tr[k].strip() for k in TRANSLATION_KEYS - {"story"}) or any(not isinstance(p,str) or not p.strip() for p in tr["story"]):
                raise ValueError(f"Empty localized story {slug}/{lang}")
    return data["entries"]

def alternate_links(stem):
    return "\n".join(f'<link rel="alternate" hreflang="{lang}" href="{BASE}{filename(stem, lang)}">' for lang in LANGUAGES) + f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{filename(stem,"ja")}">'

def language_nav(stem, lang):
    links = []
    for code, label in LANGUAGES.items():
        current = ' aria-current="page"' if code == lang else ""
        links.append(f'<a href="{filename(stem,code)}" hreflang="{code}" lang="{code}"{current}>{label}</a>')
    return f'<nav class="track-languages" aria-label="{esc(UI[lang]["langs"])}">{"".join(links)}</nav>'

def schema_text(data):
    # Prevent a text value from escaping a JSON-LD script element.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")

def page_shell(stem, lang, title, description, body, schema, image, footer_path, footer_label):
    u = UI[lang]
    canonical = BASE + filename(stem, lang)
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
{alternate_links(stem)}
<link rel="icon" href="assets/logo.jpg">
<link rel="stylesheet" href="track-stories.css">
<meta name="theme-color" content="#100e15">
<meta name="robots" content="max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="DJ LYNTRA">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}{esc(image)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{BASE}{esc(image)}">
<script type="application/ld+json">{schema_text(schema)}</script>
</head>
<body>
<a class="skip-link" href="#main-content">{esc(u["skip"])}</a>
<header class="shell site-top"><a class="brand" href="{home(lang)}">DJ LYNTRA</a><a href="{footer_path}">{esc(footer_label)}</a></header>
<main class="shell" id="main-content" tabindex="-1">
{language_nav(stem,lang)}
{body}
</main>
<footer class="shell site-bottom"><span>© DJ LYNTRA</span><a href="{footer_path}">{esc(footer_label)}</a></footer>
</body>
</html>
'''

def localized_title(row, lang):
    return row["translations"][lang].get("display_title",row["title"])

def release_markup(row):
    dates = sorted({v["release_date"] for v in row["versions"]}) if row.get("series") else [row["release_date"]]
    return " – ".join(f'<time datetime="{day}">{day}</time>' for day in (dates if len(dates)<3 else [dates[0],dates[-1]]))

def version_markup(row,lang):
    if not row.get("versions"):
        return ""
    u=UI[lang]
    items=[]
    for v in row["versions"]:
        dist=v.get("distribution_ja",v["distribution"]) if lang=="ja" else v["distribution"]
        image=f'<img src="{esc(v["cover"])}" width="100" height="100" loading="lazy" decoding="async" alt="{esc(v["title"]+u["cover"])}">' if v.get("cover") else ""
        items.append(f'<div>{image}<h3>{esc(v["title"])}</h3><p class="dates">{esc(u["release"])}: <time datetime="{v["release_date"]}">{v["release_date"]}</time></p><div class="actions"><a class="cta main" href="{esc(v["youtube"])}">{esc(u["listen"])}</a><a class="cta" href="{esc(dist)}">{esc(u["stream"])}</a></div></div>')
    return f'<section class="prose"><h2>{esc(VERSION_HEADINGS[lang])}</h2>{"".join(items)}</section>'

def image_markup(row, lang, *, detail=False, lazy=False):
    cover = row["cover"]
    src = cover["variants"][1]["src"] if detail and len(cover["variants"]) > 1 else cover["src"]
    # IBUKI's heavyweight 960px cover remains available for social metadata,
    # but the detail hero is capped at 640px to reduce its initial image payload.
    candidates = cover["variants"]
    if detail and row["slug"] == "ibuki":
        candidates = [item for item in candidates if item["width"] <= 640]
    variants = ", ".join(f'{item["src"]} {item["width"]}w' for item in candidates)
    sizes = "(max-width:700px) 90vw, 400px" if detail else "(max-width:480px) 86px, 144px"
    attrs = ' fetchpriority="high"' if detail else (' loading="lazy"' if lazy else "")
    cls = ' class="track-cover"' if detail else ""
    return f'<img{cls} src="{esc(src)}" srcset="{esc(variants)}" sizes="{sizes}" width="{cover["width"]}" height="{cover["height"]}" alt="{esc(cover.get("alt_title",row["title"])+UI[lang]["cover"])}" decoding="async"{attrs}>'

def render_archive(entries, lang):
    u = UI[lang]
    # The JSON itself remains oldest-first for safe append-only maintenance.
    cards = []
    items = []
    for position, row in enumerate(reversed(entries), start=1):
        detail = filename(row["slug"], lang)
        tr = row["translations"][lang]
        cards.append(f'''<li><a class="story-card" href="{detail}">
{image_markup(row,lang,lazy=position>1)}
<div><p class="dates">{esc(u["added"])}: <time datetime="{row["added_on"]}">{row["added_on"]}</time></p>
<h2>{esc(localized_title(row,lang))}</h2><p class="genre">{esc(row["genre"])}</p>
<p class="summary">{esc(tr["summary"])}</p>
<p class="dates">{esc(u["release"])}: {release_markup(row)}</p>
<span class="more">{esc(u["read"])}</span></div></a></li>''')
        items.append({"@type":"ListItem","position":position,"url":BASE+detail,"name":localized_title(row,lang)})
    body = f'''<section class="intro"><p class="tag" lang="en">DJ LYNTRA / TRACK STORIES</p>
<h1>{esc(u["archive"])}</h1><p class="sub">{esc(u["intro"])}</p></section>
<ol class="story-list">{"".join(cards)}</ol>'''
    schema = {"@context":"https://schema.org","@type":"CollectionPage","name":u["archive"]+" | DJ LYNTRA","url":BASE+filename("track-stories",lang),"inLanguage":lang,"description":u["listmeta"],"mainEntity":{"@type":"ItemList","itemListElement":items,"numberOfItems":len(items)}}
    return page_shell("track-stories",lang,u["archive"]+" | DJ LYNTRA",u["listmeta"],body,schema,"assets/city.jpg",home(lang),u["home"])

def render_detail(row, lang):
    u, tr = UI[lang], row["translations"][lang]
    distribution = row.get("distribution_ja",row["distribution"]) if lang == "ja" else row["distribution"]
    paragraphs = "<p>"+esc(tr["summary"])+"</p>"
    shown_title=localized_title(row,lang)
    actions = "" if row.get("series") else f'<div class="actions"><a class="cta main" href="{esc(row["youtube"])}">{esc(u["listen"])}</a><a class="cta" href="{esc(distribution)}">{esc(u["stream"])}</a></div>'
    distribution_source = "" if row.get("series") else f'<p><a href="{esc(distribution)}">TuneCore Japan ↗</a></p>' 
    extra_versions = version_markup(row,lang)
    body = f'''<section class="detail-hero" aria-labelledby="title">
<div><p class="tag" lang="en">DJ LYNTRA / TRACK STORY</p><h1 id="title">{esc(shown_title)}</h1>
<p class="lead">{esc(tr["lead"])}</p><p class="genre">{esc(row["genre"])}</p>
<dl class="meta"><div><dt>{esc(u["release"])}</dt><dd>{release_markup(row)}</dd></div>
<div><dt>{esc(u["added"])}</dt><dd><time datetime="{row["added_on"]}">{row["added_on"]}</time></dd></div></dl>
{actions}</div>
{image_markup(row,lang,detail=True)}</section>
<section class="prose" id="production-background"><p class="tag" lang="en">BEHIND THE TRACK</p><h2>{esc(tr["story_title"])}</h2>{paragraphs}<p><a href="{esc(row["source_note"])}">{esc(u["source"])}</a> · <time datetime="{row["source_note_date"]}">{row["source_note_date"]}</time></p></section>
<section class="prose"><p class="tag" lang="en">LISTENING GUIDE</p><h2>{esc(tr["listening_title"])}</h2><p>{esc(tr["listening"])}</p></section>
{extra_versions}
<section class="prose source"><h2>{esc(u["credits"])}</h2>
{distribution_source}
<h3>{esc(u["related"])}</h3><p><a href="{esc(row["related"]["paths"][lang])}">{esc(row["related"]["title"])}</a></p></section>'''
    title = shown_title+" | "+tr["story_title"]+" | DJ LYNTRA"
    canonical=BASE+filename(row["slug"],lang)
    schema={"@context":"https://schema.org","@graph":[{"@type":"WebPage","@id":canonical+"#page","name":title,"description":tr["summary"],"url":canonical,"inLanguage":lang,"datePublished":row["added_on"],"mainEntity":{"@id":BASE+filename(row["slug"],"ja")+"#recording"}},{"@type":"MusicRecording","@id":BASE+filename(row["slug"],"ja")+"#recording","name":row["title"],"genre":row["genre"],"datePublished":row["release_date"],"duration":row["duration"],"byArtist":{"@type":"MusicGroup","@id":BASE+"#dj-lyntra","name":"DJ LYNTRA","url":BASE},"image":BASE+row["cover"]["variants"][-1]["src"],"sameAs":[row["youtube"],row["distribution"]]}]}
    if row.get("versions"):
        recordings=[]
        for i,v in enumerate(row["versions"],start=1):
            recordings.append({"@type":"MusicRecording","@id":BASE+filename(row["slug"],"ja")+f"#version-{i}","name":v["title"],"genre":v.get("genre",row["genre"]),"datePublished":v["release_date"],"duration":v["duration"],"byArtist":{"@type":"MusicGroup","@id":BASE+"#dj-lyntra","name":"DJ LYNTRA","url":BASE},"sameAs":[v["youtube"],v["distribution"]],**({"image":BASE+v["cover"]} if v.get("cover") else {})})
        if row.get("series"):
            series_id=BASE+filename(row["slug"],"ja")+"#series"
            schema["@graph"][0]["mainEntity"]={"@id":series_id}
            schema["@graph"][1]={"@type":"CreativeWorkSeries","@id":series_id,"name":shown_title,"hasPart":[{"@id":rec["@id"]} for rec in recordings]}
        schema["@graph"]+=recordings
    return page_shell(row["slug"],lang,title,tr["summary"],body,schema,row["cover"]["variants"][-1]["src"],filename("track-stories",lang),u["back"])

def add_story_archive_link(page, lang):
    pattern = r'(<nav\b(?=[^>]*\bclass="music-story-track-links")[^>]*>[\s\S]*?)(</nav>)'
    links = list(re.finditer(pattern,page))
    target = filename("track-stories",lang)
    if len(links) != 1 or f'href="{target}"' in links[0].group(1):
        raise ValueError(f"Unexpected track stories navigation in {lang} homepage")
    anchor = f'<a href="{target}" hreflang="{lang}">{esc(UI[lang]["more"])}</a>'
    return re.sub(pattern,lambda m:m.group(1)+anchor+m.group(2),page,count=1)

def generate_track_stories(source, root, out):
    entries=load_track_stories(source,root)
    locations={}
    if not entries:
        raise ValueError("At least one additional story is required before linking the archive")
    for lang in LANGUAGES:
        archive=filename("track-stories",lang)
        if (out/archive).exists():
            raise ValueError("Generated archive filename collision")
        (out/archive).write_text(render_archive(entries,lang),encoding="utf-8")
        locations[archive]=entries[-1]["added_on"]
        for row in entries:
            name=filename(row["slug"],lang)
            if (out/name).exists():
                raise ValueError(f"Generated detail filename collision: {name}")
            (out/name).write_text(render_detail(row,lang),encoding="utf-8")
            locations[name]=row["added_on"]
        homepage=out/home(lang)
        page=homepage.read_text(encoding="utf-8")
        homepage.write_text(add_story_archive_link(page,lang),encoding="utf-8")
    return locations
