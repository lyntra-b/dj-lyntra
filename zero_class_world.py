"""Render RINKO's ZERO CLASS companion pages from localized public data.
The build uses Python's standard library only. Unpublished chapters contain numbers
only, never titles, links, descriptions, or hidden future material.
"""
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse

BASE = "https://lyntra-b.github.io/dj-lyntra/"
WORK = "https://kakuyomu.jp/works/11054822668356571875"
FIRST = WORK + "/episodes/11054822668356849496"
PV = "https://www.youtube.com/watch?v=ARq3QS5Yrv4"
PV_NOTE = "https://note.com/joyous_quince503/n/nae569ef716ae"
LANG = {"ja": "日本語", "en": "English", "ko": "한국어", "pt": "Português", "es": "Español"}
STEMS = {"chapters":"zero-class-chapters","foods":"zero-class-foods","places":"zero-class-places"}
UI = {
 "ja": dict(world="ZERO CLASSの世界", chapters="各章の物語ガイド", foods="埼玉の味と記憶", places="埼玉の舞台を歩く",
    chapters_desc="公開済み各章の見どころを、結末や謎の答えを明かさずに紹介します。興味を持った章からカクヨムの本文へ。",
    foods_desc="物語の舞台、埼玉で親しまれてきた味と、作者・麟虎の食の思い出。料理の紹介と実際の体験をお届けします。",
    places_desc="埼玉を舞台にしたZERO CLASSの世界を、実在する土地や景色とともにたどります。現実の場所と物語の設定は区別して紹介します。",
    author="作者のホームページ", read="カクヨムで読む", start="第0章から読む", published="公開済みの章", upcoming="これから公開する章", future="公開後に紹介を追加予定", chapter="第{}章", readpart="本文を読む", first="前編を読む", second="後編を読む", jp="小説の本文は日本語です。本文はブラウザの翻訳機能で読むこともできます。PV・漫画内の文字は自動翻訳されない場合があります。", skip="本文へ移動", language="言語を選択", media="映像と漫画", trailer="作品PVを見る", trailer_note="PVの制作ノート", manga="漫画の試作", artwork="AI制作のイメージイラスト", memory="作者の食の記憶", shop="お店・地域", map="Google マップで場所を見る", source="参考情報", source_link="参照先", related="関連する公開済みの章", top="ページの先頭に戻る", fiction="近未来学園SF・サイバーサスペンス", more="物語をさらに楽しむ"),
 "en": dict(world="The world of ZERO CLASS",chapters="Chapter guide",foods="Flavours and memories of Saitama",places="Explore the setting in Saitama",
    chapters_desc="Discover the highlights of released chapters without revealing their endings or the answers to their mysteries. Follow the links to the full Japanese novel on Kakuyomu.",
    foods_desc="Explore the familiar flavours of Saitama, the novel's setting, through food illustrations and author RINKO's own memories.",
    places_desc="Explore the world of ZERO CLASS through the real landscapes and places of Saitama. The fictional setting is distinguished from real locations.",
    author="Author's homepage",read="Read on Kakuyomu",start="Read from Chapter 0",published="Released chapters",upcoming="Upcoming chapters",future="Guides will be added after release",chapter="Chapter {}",readpart="Read chapter",first="Read Part 1",second="Read Part 2",jp="The novel is in Japanese. Browser translation may help with the text, but may not translate words in the trailer or manga images.",skip="Skip to content",language="Select language",media="Trailer and manga",trailer="Watch the trailer",trailer_note="Behind the trailer",manga="Manga preview",artwork="AI-generated illustration",memory="The author's food memories",shop="Shop or area",map="View location on Google Maps",source="References",source_link="Reference",related="Related released chapters",top="Back to top",fiction="Near-future school SF / Cyber suspense",more="Explore further"),
 "ko": dict(world="ZERO CLASS의 세계",chapters="챕터 가이드",foods="사이타마의 맛과 추억",places="사이타마의 무대를 걷다",
    chapters_desc="공개된 각 장의 볼거리를 결말이나 비밀을 밝히지 않고 소개합니다. 관심 있는 장의 본문은 가쿠요무에서 읽을 수 있습니다.",
    foods_desc="작품의 무대인 사이타마에서 사랑받아 온 음식과 작가 린코의 추억을 소개합니다.",
    places_desc="실제 사이타마의 장소와 풍경을 통해 ZERO CLASS의 세계를 둘러봅니다. 현실의 장소와 소설의 설정을 구분해 소개합니다.",
    author="작가 홈페이지",read="가쿠요무에서 읽기",start="제0장부터 읽기",published="공개된 장",upcoming="공개 예정인 장",future="공개 후 소개가 추가됩니다",chapter="제{}장",readpart="본문 읽기",first="전편 읽기",second="후편 읽기",jp="소설 본문은 일본어입니다. 브라우저 번역 기능으로 본문을 읽을 수 있지만 PV나 만화 이미지 속 글자는 자동 번역되지 않을 수 있습니다.",skip="본문으로 이동",language="언어 선택",media="영상과 만화",trailer="PV 보기",trailer_note="PV 제작 노트",manga="만화 미리보기",artwork="AI 제작 이미지",memory="작가의 음식 추억",shop="가게 및 지역",map="Google 지도에서 보기",source="참고 자료",source_link="참고 링크",related="관련 공개 장",top="맨 위로",fiction="근미래 학원 SF · 사이버 서스펜스",more="더 알아보기"),
 "pt": dict(world="O mundo de ZERO CLASS",chapters="Guia dos capítulos",foods="Sabores e memórias de Saitama",places="Conheça os cenários de Saitama",
    chapters_desc="Conheça os capítulos publicados sem revelar seus desfechos nem as respostas aos mistérios. Leia o romance completo em japonês no Kakuyomu.",
    foods_desc="Conheça os sabores de Saitama, cenário do romance, com ilustrações de pratos e memórias do autor RINKO.",
    places_desc="Explore o universo de ZERO CLASS por meio dos lugares e paisagens reais de Saitama. Os cenários fictícios são diferenciados dos locais reais.",
    author="Página do autor",read="Leia no Kakuyomu",start="Leia desde o capítulo 0",published="Capítulos publicados",upcoming="Próximos capítulos",future="Guias serão adicionados após a publicação",chapter="Capítulo {}",readpart="Ler capítulo",first="Ler parte 1",second="Ler parte 2",jp="O romance está em japonês. A tradução do navegador pode ajudar com o texto, mas talvez não traduza palavras no vídeo ou nas imagens do mangá.",skip="Ir ao conteúdo",language="Selecione o idioma",media="Vídeo e mangá",trailer="Assistir ao trailer",trailer_note="Bastidores do trailer",manga="Prévia do mangá",artwork="Ilustração gerada por IA",memory="Memórias gastronômicas do autor",shop="Loja ou região",map="Ver no Google Maps",source="Referências",source_link="Referência",related="Capítulos publicados relacionados",top="Voltar ao topo",fiction="Ficção científica escolar de futuro próximo / Suspense cibernético",more="Explore mais"),
 "es": dict(world="El mundo de ZERO CLASS",chapters="Guía de capítulos",foods="Sabores y recuerdos de Saitama",places="Explora los escenarios de Saitama",
    chapters_desc="Descubre los capítulos publicados sin revelar sus desenlaces ni las respuestas a los misterios. Lee la novela íntegra en japonés en Kakuyomu.",
    foods_desc="Conoce los sabores de Saitama, el escenario de la novela, a través de ilustraciones y recuerdos del autor RINKO.",
    places_desc="Explora el mundo de ZERO CLASS a través de lugares y paisajes reales de Saitama. Diferenciamos los escenarios ficticios de los lugares reales.",
    author="Página del autor",read="Leer en Kakuyomu",start="Leer desde el capítulo 0",published="Capítulos publicados",upcoming="Próximos capítulos",future="Las guías se añadirán tras la publicación",chapter="Capítulo {}",readpart="Leer capítulo",first="Leer parte 1",second="Leer parte 2",jp="La novela está en japonés. La traducción del navegador puede ayudar con el texto, pero quizá no traduzca las palabras del vídeo o de las imágenes del manga.",skip="Saltar al contenido",language="Elegir idioma",media="Vídeo y manga",trailer="Ver el tráiler",trailer_note="Detrás del tráiler",manga="Avance del manga",artwork="Ilustración generada por IA",memory="Recuerdos gastronómicos del autor",shop="Tienda o región",map="Ver ubicación en Google Maps",source="Referencias",source_link="Referencia",related="Capítulos publicados relacionados",top="Volver al inicio",fiction="Ciencia ficción escolar de futuro próximo / Suspense cibernético",more="Explora más"),
}

def e(value):
    return html.escape(str(value), quote=True)

PART_LABELS={
 "ja":("前編 第0〜19章","後編 第20〜40章"),
 "en":("Part I · Chapters 0–19","Part II · Chapters 20–40"),
 "ko":("전편 · 제0~19장","후편 · 제20~40장"),
 "pt":("Parte I · Capítulos 0–19","Parte II · Capítulos 20–40"),
 "es":("Parte I · Capítulos 0–19","Parte II · Capítulos 20–40"),
}
def chapter_path(lang,part=1):
    return "zero-class-chapters"+("-part2" if part==2 else "")+("" if lang=="ja" else "-"+lang)+".html"
def part_nav(lang,part):
    links=[]
    for n,label in enumerate(PART_LABELS[lang],1):
        active=' aria-current="page"' if n==part else ''
        links.append(f'<a class="button" href="{chapter_path(lang,n)}"{active}>{e(label)}</a>')
    return '<nav class="chapter-parts" aria-label="'+e(UI[lang]["chapters"])+'">'+''.join(links)+'</nav>'

def path(theme, lang):
    return STEMS[theme] + ("" if lang == "ja" else "-" + lang) + ".html"

def profile(lang):
    return "rintra.html" if lang == "ja" else "rintra-" + lang + ".html"

def tr(row, key, lang):
    value = row[key]
    if not isinstance(value, dict) or set(value) != set(LANG) or any(not isinstance(v,str) or not v.strip() for v in value.values()):
        raise ValueError(f"Invalid translation {key}: {row.get('id',row.get('number',''))}")
    return value[lang]

def url(value, allowed=None):
    u = urlparse(value)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.port or (allowed and u.hostname not in allowed):
        raise ValueError(f"Invalid source URL: {value!r}")
    return value

def read_link(value):
    if not re.fullmatch(re.escape(WORK)+r"/episodes/[0-9]+", value):
        raise ValueError("Not an episode of ZERO CLASS: " + value)
    return value

def anchor(href, label, *, button=False, lang=None, aria_label=None):
    css = ' class="button"' if button else ''
    lng = f' hreflang="{lang}"' if lang else ''
    aria = f' aria-label="{e(aria_label)}"' if aria_label else ""
    return f'<a{css}{lng}{aria} href="{e(href)}">{e(label)}</a>'

def read_rows(root, theme):
    source = root / (STEMS[theme] + ".json")
    rows = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(rows,list) or not rows:
        raise ValueError("Expected a JSON array: " + source.name)
    seen = set()
    for row in rows:
        key = row["number" if theme=="chapters" else "id"]
        if key in seen or (theme=="chapters" and (type(key) is not int or not 0 <= key <= 40)) or (theme!="chapters" and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",key)):
            raise ValueError(f"Invalid or duplicate {theme} entry: {key}")
        seen.add(key)
        if theme=="chapters":
            links = row.get("links") or [{"part":"single","url":row["url"]}]
            if not isinstance(links,list) or not links: raise ValueError("Missing episode link")
            for k in links:
                if k.get("part","single") not in ("single","first","second"): raise ValueError("Invalid episode part")
                read_link(k["url"])
        for lang in LANG:
            for f in ("title","summary") if theme=="chapters" else ("name","description", "memory") if theme=="foods" else ("name","description"):
                tr(row,f,lang)
    return rows

def image_size(file):
    with file.open("rb") as f:
        d = f.read(32)
    if d[:4] != b"RIFF" or d[8:12] != b"WEBP":
        raise ValueError("Expected WebP: "+str(file))
    if d[12:16] == b"VP8X":
        return int.from_bytes(d[24:27],"little")+1,int.from_bytes(d[27:30],"little")+1
    if d[12:16] == b"VP8L" and d[20]==0x2f:
        n=int.from_bytes(d[21:25],"little")
        return (n&0x3fff)+1,((n>>14)&0x3fff)+1
    if d[12:16] == b"VP8 " and d[23:26]==b'\x9d\x01\x2a':
        return int.from_bytes(d[26:28],"little")&0x3fff,int.from_bytes(d[28:30],"little")&0x3fff
    raise ValueError("Unsupported WebP header: "+str(file))

def figure(root, row, lang, default, alt):
    img=row.get("image")
    name=img["file"] if img else default
    if not name: return ""
    if not re.fullmatch(r"[-a-zA-Z0-9_/]+\.webp",name) or not (root/name).resolve().is_relative_to(root.resolve()):
        raise ValueError("Invalid illustration path: "+name)
    file=root/name
    if not file.is_file():
        return ""
    if img and img.get("alt"): alt=tr(img,"alt",lang)
    w,h=image_size(file)
    if w<1 or h<1: raise ValueError("Invalid illustration dimensions")
    caption=tr(img,"caption",lang) if img and img.get("caption") else UI[lang]["artwork"]
    return f'<figure><a href="{e(name)}" aria-label="{e(alt)}"><img loading="lazy" decoding="async" src="{e(name)}" width="{w}" height="{h}" alt="{e(alt)}"></a><figcaption>{e(caption)}</figcaption></figure>'

def source_links(row, lang):
    items=[]
    for n, item in enumerate(row.get("sources",[]),1):
        if isinstance(item,str):
            link=url(item)
            label=UI[lang]["source_link"]+" "+str(n)
        else:
            link=url(item["url"])
            label=tr(item,"label",lang) if item.get("label") else UI[lang]["source_link"]+" "+str(n)
        items.append(anchor(link,label+" ↗"))
    return f'<div class="references"><strong>{e(UI[lang]["source"])}</strong><ul>'+''.join(f'<li>{x}</li>' for x in items)+'</ul></div>' if items else ''

def chapter_refs(row,lang,published):
    nums = row.get("chapter_numbers",[])
    if row.get("chapter"): nums = list(nums)+[row["chapter"]["number"]]
    links=[];seen=set()
    for n in nums:
        if n in published and n not in seen:
            links.append(anchor(chapter_path(lang,2 if n>=20 else 1)+"#chapter-"+str(n),UI[lang]["chapter"].format(n)))
            seen.add(n)
    # External episode links (including a documented part) if supplied.
    episode_links=list(row.get("chapter_links",[]))
    if row.get("chapter") and row["chapter"].get("url"):
        episode_links.append(row["chapter"])
    for link in episode_links:
        if link["number"] in published:
            links.append(anchor(read_link(link["url"]),UI[lang]["chapter"].format(link["number"])+" ↗",lang="ja"))
    return f'<div class="related"><strong>{e(UI[lang]["related"])}</strong><div class="actions">{"".join(links)}</div></div>' if links else ""

def media(root,lang):
    u=UI[lang]
    figures=''.join(figure(root,{},lang,f"assets/zero-class/manga-{n:02d}.webp",u["manga"]+" "+str(n)) for n in (1,2))
    poster="assets/zero-class/pv-preview.webp"
    if not (root/poster).is_file(): poster="rintra-zero-class-landscape.webp"
    w,h=image_size(root/poster)
    return f'''<section class="section" aria-labelledby="zc-media"><h2 id="zc-media">{e(u["media"])}</h2>
<div class="media-grid"><a class="trailer" href="{PV}"><img src="{poster}" width="{w}" height="{h}" alt="" loading="lazy" decoding="async"><span>▶ {e(u["trailer"])} ↗</span></a>
<div><p>{e(u["jp"])}</p>{anchor(PV_NOTE,u["trailer_note"]+" ↗",button=True)}</div></div>
{('<h3>'+e(u["manga"])+'</h3><div class="manga-grid">'+figures+'</div>') if figures else ''}
</section>'''

def chapter_range(lang, first, last):
    if first == last:
        return UI[lang]["chapter"].format(first)
    ranges = {
        "ja": f"第{first}〜{last}章",
        "en": f"Chapters {first}–{last}",
        "ko": f"제{first}~{last}장",
        "pt": f"Capítulos {first}–{last}",
        "es": f"Capítulos {first}–{last}",
    }
    return ranges[lang]

RELATED_LABELS={
 "ja":{"foods":"関連する食文化","places":"関連する舞台・着想","model":"（モデル）","mention":"（作中で言及）"},
 "en":{"foods":"Related food culture","places":"Related places and inspiration","model":" (model)","mention":" (mentioned)"},
 "ko":{"foods":"관련 음식 문화","places":"관련 장소와 영감","model":" (모델)","mention":" (작품 속 언급)"},
 "pt":{"foods":"Cultura gastronômica relacionada","places":"Locais e inspirações relacionados","model":" (modelo)","mention":" (mencionado)"},
 "es":{"foods":"Cultura gastronómica relacionada","places":"Lugares e inspiraciones relacionados","model":" (modelo)","mention":" (mencionado)"},
}
def chapter_related(number,lang,data):
    labels=RELATED_LABELS[lang]
    blocks=[]
    for theme in ("foods","places"):
        links=[]
        for item in data.get(theme,[]):
            nums=list(item.get("chapter_numbers",[]))
            if item.get("chapter"): nums.append(item["chapter"]["number"])
            if number not in nums or item.get("kind")=="memory":continue
            title=tr(item,"name",lang)+labels.get(item.get("kind",""),"")
            href=path(theme,lang)+"#"+item["id"]
            links.append(f'<li>{anchor(href,title)}</li>')
        if links:
            blocks.append(f'<div class="chapter-related-group"><strong>{e(labels[theme])}</strong><ul>{"".join(links)}</ul></div>')
    return '<aside class="chapter-related">'+"".join(blocks)+'</aside>' if blocks else ''

def chapters(root,rows,lang,data=None,part=1):
    u=UI[lang]
    rows=sorted(rows,key=lambda r:r["number"])
    released={r["number"] for r in rows}
    members=range(0,20) if part==1 else range(20,41)
    groups={}
    for row in rows:
        if row["number"] not in members: continue
        n=row["number"]
        title=tr(row,"title",lang)
        desc=tr(row,"summary",lang)
        links=row.get("links") or [{"part":"single","url":row["url"]}]
        actions=[]
        for l in links:
            label=u[{"single":"readpart","first":"first","second":"second"}[l.get("part","single")]]
            actions.append(anchor(read_link(l["url"]),label+" ↗",aria_label=u["chapter"].format(n)+" "+title+" "+label))
        actions="".join(actions)
        picture=figure(root,row,lang,f"assets/zero-class/chapter-{n:02d}.webp",title)
        related=chapter_related(n,lang,data or {})
        card=f'<article class="chapter-card{" has-image" if picture else ""}" id="chapter-{n}">{picture}<div class="chapter-copy"><p class="number">{e(u["chapter"].format(n))}</p><h4>{e(title)}</h4><p>{e(desc)}</p><div class="episode-links">{actions}</div>{related}</div></article>'
        groups.setdefault(n//10,[]).append((n,card))
    nums=''.join(f'<li>{e(u["chapter"].format(n))}</li>' for n in members if n not in released)
    nav=[]; lists=[]
    for key, items in groups.items():
        label=chapter_range(lang,items[0][0],items[-1][0])
        ident=f"zc-range-{key*10}"
        nav.append(anchor("#"+ident,label))
        lists.append(f'<section class="chapter-range" aria-labelledby="{ident}"><h3 id="{ident}">{e(label)}</h3><div class="chapter-list">{"".join(card for _,card in items)}</div><div class="range-return">{anchor("#zc-published",u["published"]+" ↑")}</div></section>')
    if nums: nav.append(anchor("#zc-upcoming",u["upcoming"]))
    future=f'<section class="section" aria-labelledby="zc-upcoming"><h2 id="zc-upcoming">{e(u["upcoming"])}</h2><p>{e(u["future"])}</p><ul class="future-grid">{nums}</ul></section>' if nums else ''
    compatibility=''
    if part==1:
        # Keep all prior public fragments usable, without duplicating summaries or images.
        moved=[f"chapter-{n}" for n in sorted(released) if n>=20]
        moved += [f"zc-range-{n}" for n in (20,30,40) if any(n<=v<n+10 for v in released)]
        if any(n not in released for n in range(20,41)) and not nums: moved+=["zc-upcoming"]
        target=chapter_path(lang,2)
        items=[]
        for x in moved:
            label=u["chapter"].format(int(x.split("-")[-1])) if x.startswith("chapter-") else PART_LABELS[lang][1]
            items.append(f'<li id="{x}">{anchor(target+"#"+x,label+" →")}</li>')
        compatibility=f'<section class="section chapter-legacy"><h2>{e(PART_LABELS[lang][1])}</h2><ul>{"".join(items)}</ul></section>'
        # Optional fragment transfer; the real anchor links above work without JavaScript.
        compatibility+=f'<script>(()=>{{const h=location.hash.slice(1);const moved={json.dumps(moved)};if(moved.includes(h))location.replace({json.dumps(target)}+"#"+h);}})();</script>'
    return f'''{media(root,lang) if part==1 else ""}<section class="section" aria-labelledby="zc-published"><h2 id="zc-published">{e(u["published"])}</h2>
<nav aria-label="{e(u["published"])}" class="chapter-index">{"".join(nav)}</nav>{"".join(lists)}</section>
{future}{compatibility}{anchor(chapter_path(lang,1)+"#zc-media",u["media"]+" →",button=True) if part==2 else ""}{part_nav(lang,part)}'''


SHOP_LINK_LABELS={
 "ja":{"official":"公式サイト","map":"Google マップ","directory":"掲載店舗情報","product":"メーカー公式商品ページ"},
 "en":{"official":"Official website","map":"Google Maps","directory":"Shop directory","product":"Official product page"},
 "ko":{"official":"공식 웹사이트","map":"Google 지도","directory":"매장 안내","product":"제조사 공식 제품 페이지"},
 "pt":{"official":"Site oficial","map":"Google Maps","directory":"Informações da loja","product":"Página oficial do produto"},
 "es":{"official":"Sitio oficial","map":"Google Maps","directory":"Información de la tienda","product":"Página oficial del producto"},
}
def render_shop(row,lang):
    text=tr(row,"shop",lang)
    links=[]
    for item in row.get("shop_links",[]):
        label=tr(item,"label",lang)
        if text.count(label)!=1:raise ValueError("Shop label must match once: "+label)
        kind=SHOP_LINK_LABELS[lang][item["kind"]]
        href=url(item["url"])
        a=f'<a class="shop-name-link" href="{e(href)}" title="{e(kind)}" aria-label="{e(label)} — {e(kind)}">{e(label)}</a>'
        start=text.index(label)
        links.append((start,start+len(label),a))
    result=[];last=0
    for start,end,a in sorted(links):
        if start<last:raise ValueError("Overlapping shop links")
        result.extend((e(text[last:start]),a));last=end
    result.append(e(text[last:]))
    return "".join(result)

def cards(root, rows, lang, theme, published):
    u=UI[lang]; cards=[]
    kinds={
      "scene":dict(ja="作中の舞台",en="Story location",ko="작품 속 장소",pt="Cenário da história",es="Escenario de la historia"),
      "mention":dict(ja="作中で言及",en="Mentioned in the story",ko="작품 속 언급",pt="Mencionado na história",es="Mencionado en la historia"),
      "model":dict(ja="着想・モデル",en="Inspiration or model",ko="영감·모델",pt="Inspiração ou modelo",es="Inspiración o modelo"),
      "memory":dict(ja="作者の記憶",en="Author’s memory",ko="작가의 추억",pt="Memória do autor",es="Recuerdo del autor"),
    }
    for row in rows:
        name=tr(row,"name",lang)
        desc=tr(row,"description",lang)
        id=row["id"]
        img=figure(root,row,lang,f"assets/zero-class/{'food' if theme=='foods' else 'place'}-{id}.webp",name)
        extra=""
        if theme=="foods":
            extra=f'<div class="memory"><h3>{e(u["memory"])}</h3><p>{e(tr(row,"memory",lang))}</p></div>'
        if row.get("shop"):
            extra+=f'<p class="shop"><strong>{e(u["shop"])}</strong><br>{render_shop(row,lang)}</p>'
        maps=row.get("map")
        if maps:
            extra+=anchor(url(maps,{"www.google.com","maps.google.com","maps.app.goo.gl","google.com"}),u["map"]+" ↗",button=True)
        extra+=chapter_refs(row,lang,published)+source_links(row,lang)
        badge=f'<p class="number">{e(kinds[row["kind"]][lang])}</p>' if row.get("kind") in kinds else ""
        cards.append(f'<article class="content-card" id="{e(id)}">{img}<div class="content-copy">{badge}<h2>{e(name)}</h2><p>{e(desc)}</p>{extra}</div></article>')
    return '<div class="content-grid">'+''.join(cards)+'</div>'

def theme_nav(theme,lang):
    u=UI[lang]
    return '<nav class="themes" aria-label="'+e(u["world"])+'">'+''.join(f'<a href="{path(t,lang)}"'+(' aria-current="page"' if t==theme else '')+f'>{e(u[t])}</a>' for t in STEMS)+'</nav>'

def page(root,theme,lang,body,part=1):
    u=UI[lang]; page_path=lambda code: chapter_path(code,part) if theme=="chapters" else path(theme,code); canonical=BASE+page_path(lang)
    official={"ja":"ZERO CLASS（第0教室）","en":"ZERO CLASS (Class Zero)","ko":"ZERO CLASS (제0교실)","pt":"ZERO CLASS (Sala Zero)","es":"ZERO CLASS (Aula Cero)"}[lang]
    author="麟虎（リンコ）" if lang=="ja" else "RINKO"
    title=official+" | "+u[theme]+(" · "+PART_LABELS[lang][part-1] if theme=="chapters" else "")+" | "+author
    desc=official+" · "+(PART_LABELS[lang][part-1]+" · " if theme=="chapters" else "")+u[theme+"_desc"]
    jump=anchor("#zc-published",u["published"]+" ↓",button=True) if theme=="chapters" else ""
    alternate="\n".join(f'<link rel="alternate" hreflang="{code}" href="{BASE}{page_path(code)}">' for code in LANG)
    alternate+=f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{page_path("ja")}">'
    languages=''.join(f'<a href="{page_path(code)}" hreflang="{code}" lang="{code}"'+(' aria-current="page"' if code==lang else '')+f'>{e(label)}</a>' for code,label in LANG.items())
    schema={"@context":"https://schema.org","@type":"WebPage","name":title,"url":canonical,"description":desc,"inLanguage":lang,"about":{"@type":"Book","name":"ZERO CLASS（第0教室）","url":WORK,"author":{"@id":BASE+"#rintora"}}}
    ld=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{canonical}">
{alternate}
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{canonical}"><meta property="og:image" content="{BASE}rintra-zero-class-landscape.webp"><meta property="og:image:width" content="1600"><meta property="og:image:height" content="900"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="zero-class-world.css"><script type="application/ld+json">{ld}</script></head>
<body id="top"><a class="skip" href="#main">{e(u["skip"])}</a><div class="wrap"><header><a class="brand" href="{profile(lang)}#works">{e(u["author"])} ←</a><nav class="languages" aria-label="{e(u["language"])}">{languages}</nav></header>
<div class="hero"><p class="kicker">ZERO CLASS / RINKO</p><h1>{e(u[theme])}</h1><p class="sub">{e(u["world"])} · {e(u["fiction"])}</p><p class="lead">{e(desc)}</p>{part_nav(lang,part) if theme=="chapters" else ""}<div class="actions">{anchor(FIRST,u["start"]+" ↗",button=True)} {anchor(WORK,u["read"]+" ↗",button=True)} {jump}</div></div>
{theme_nav(theme,lang)}
<main id="main">{body}<section class="section"><h2>{e(u["more"])}</h2>{theme_nav(theme,lang)}<p class="note">{e(u["jp"])}</p></section></main>
<footer>{anchor(profile(lang)+"#works",u["author"]+" ←")}{anchor("#top",u["top"]+" ↑")}<span>© RINKO / ZERO CLASS</span></footer></div></body></html>'''

def add_profile_links(out):
    marker='<article class="card feature novel-feature v4-feature">'
    for lang in LANG:
        file=out/profile(lang)
        page=file.read_text(encoding="utf-8")
        if page.count(marker)!=1:
            raise ValueError("Missing or ambiguous ZERO CLASS profile card")
        before,rest=page.split(marker,1)
        card,after=rest.split("</article>",1)
        # Insert within the existing .links group; preserve original layout.
        start=card.rfind('<div class="links">')
        end=card.find("</div>",start)
        if start<0 or end<0: raise ValueError("Missing ZERO CLASS profile action group")
        links="".join(f'<a class="action" href="{path(theme,lang)}">{e(UI[lang][theme])} →</a>' for theme in STEMS)
        card=card[:end]+links+card[end:]
        file.write_text(before+marker+card+"</article>"+after,encoding="utf-8")

def generate_zero_class(root,out):
    data={theme:read_rows(root,theme) for theme in STEMS}
    published={r["number"] for r in data["chapters"]}
    locations={}
    for theme in STEMS:
        for lang in LANG:
            body=chapters(root,data[theme],lang,data) if theme=="chapters" else cards(root,data[theme],lang,theme,published)
            filename=path(theme,lang)
            (out/filename).write_text(page(root,theme,lang,body),encoding="utf-8")
            locations[filename]=None
            if theme=="chapters":
                filename=chapter_path(lang,2)
                body=chapters(root,data[theme],lang,data,part=2)
                (out/filename).write_text(page(root,theme,lang,body,part=2),encoding="utf-8")
                locations[filename]=None
    add_profile_links(out)
    print(f"ZERO CLASS: {len(locations)} pages; {len(published)} released chapters, {len(data['foods'])} foods, {len(data['places'])} places")
    return locations
