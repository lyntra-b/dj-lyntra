"""Static YouTube Top 10 carousel source renderer. No browser/API calls."""
import argparse
import datetime as dt
import html
import json
import re
from pathlib import Path

HOMES = {"index.html":"ja","index-en.html":"en","index-ko.html":"ko",
         "index-pt.html":"pt","index-es.html":"es"}

COPY = {
 "ja": ("過去365日間の人気曲 TOP10", "YouTube通常動画の視聴回数順", "YouTubeでこの曲を聴く", "位", "ジャケットまたはサムネイル"),
 "en": ("Popular tracks: Top 10 in the last 365 days", "Ranked by views on YouTube music videos", "Listen on YouTube", "Rank", "cover or thumbnail"),
 "ko": ("최근 365일 인기곡 TOP 10", "YouTube 일반 음악 영상 조회수 순", "YouTube에서 듣기", "순위", "커버 또는 썸네일"),
 "pt": ("Faixas populares: Top 10 dos últimos 365 dias", "Por visualizações dos vídeos musicais no YouTube", "Ouvir no YouTube", "Posição", "capa ou miniatura"),
 "es": ("Canciones populares: Top 10 de los últimos 365 días", "Por visualizaciones de videos musicales de YouTube", "Escuchar en YouTube", "Puesto", "portada o miniatura"),
}
VARIANTS = {
 "brasil": {"ja":"ブラジル版","en":"Brazil version","ko":"브라질 버전","pt":"Versão Brasil","es":"Versión Brasil"},
 "original": {"ja":"通常版","en":"Original","ko":"원곡","pt":"Original","es":"Original"},
 "slowed": {lang:"Slowed" for lang in COPY},
 "thai": {"ja":"タイ版","en":"Thai version","ko":"태국어 버전","pt":"Versão tailandesa","es":"Versión tailandesa"},
 "automotivo": {lang:"Automotivo" for lang in COPY},
 "trumpet": {lang:"Trumpet House × Brazilian Funk" for lang in COPY},
 "phonk": {lang:"Aggressive Brazilian Phonk" for lang in COPY},
 "kpop": {lang:"K-Pop Mix" for lang in COPY},
 "philippines": {"ja":"フィリピン版","en":"Philippines version","ko":"필리핀 버전","pt":"Versão filipina","es":"Versión filipina"},
 "japan": {"ja":"日本版","en":"Japan version","ko":"일본어 버전","pt":"Versão japonesa","es":"Versión japonesa"},
}
RAIL = re.compile(r'(<div\b(?=[^>]*\bid="release-list")[^>]*>)(.*?)(</div>)', re.S)
PERIOD = re.compile(r'<p\b[^>]*\bid="popular-period"[^>]*>.*?</p>(?:\r?\n)?', re.S)
REEL = re.compile(r'(<div\b(?=[^>]*\bclass="reel ready")[^>]*>)')
POSITION = re.compile(r'(<output\b[^>]*\bid="position"[^>]*>).*?(</output>)', re.S)
PROGRESS = re.compile(r'(<div\b[^>]*\bclass="progress"[^>]*>\s*<i\b[^>]*\bstyle="width:)[^";]+%')

def load_popular_tracks(path, root=None):
    """Read and validate 10 ranked standard music-video entries and a 365-day inclusive period."""
    path = Path(path)
    root = Path(root) if root is not None else path.parent
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"period_start","period_end","tracks"}:
        raise ValueError("Unexpected top-10 data schema")
    start, end = (dt.date.fromisoformat(data[key]) for key in ("period_start","period_end"))
    if (end-start).days != 364:
        raise ValueError("Ranking period must be 365 days inclusive")
    tracks=data["tracks"]
    if not isinstance(tracks,list) or len(tracks)!=10:
        raise ValueError("Ranking must contain exactly 10 music videos")
    seen=set()
    for row in tracks:
        if not isinstance(row,dict) or not ({"video_id","title","variant","image","width","height"} <= set(row) <= {"video_id","title","variant","image","width","height","small_image"}):
            raise ValueError("Unexpected track schema")
        vid=row["video_id"]
        if not isinstance(vid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}",vid) or vid in seen:
            raise ValueError("Invalid/duplicate YouTube video ID")
        seen.add(vid)
        if not isinstance(row["title"],str) or not row["title"].strip() or len(row["title"])>160 or any(ord(c)<32 for c in row["title"]):
            raise ValueError("Invalid title")
        variant=row["variant"]
        valid_label=lambda s:isinstance(s,str) and 1<=len(s.strip())<=100 and not any(ord(c)<32 for c in s)
        if not (valid_label(variant) or isinstance(variant,dict) and set(variant)==set(COPY) and all(valid_label(v) for v in variant.values())):
            raise ValueError("Invalid variant label")
        image=row["image"]
        if not isinstance(image,str) or not re.fullmatch(r"(?:assets/|jackets/)?[A-Za-z0-9_-]+\.(?:webp|jpg|jpeg|png)",image) or not (root/image).is_file():
            raise ValueError("Missing or invalid artwork: "+str(image))
        if "small_image" in row:
            small=row["small_image"]
            if row["width"]!=640 or row["height"]!=360 or not isinstance(small,str) or not re.fullmatch(r"assets/[A-Za-z0-9_-]+-320\.webp",small) or not (root/small).is_file():
                raise ValueError("Missing or invalid responsive artwork")
        if any(type(row[k]) is not int or not 1<=row[k]<=3000 for k in ("width","height")):
            raise ValueError("Invalid artwork dimensions")
    return data

def _once(pattern,repl,text):
    result,n=pattern.subn(repl,text,count=0)
    if n!=1:
        raise ValueError("Expected one carousel marker: "+str(pattern.pattern)+", got "+str(n))
    return result

def _card(rank, row, lang):
    e=lambda s:html.escape(str(s),quote=True)
    _,_,listen,rank_label,alt_label=COPY[lang]
    title=row["title"].strip()
    key=row["variant"]
    variant=key[lang] if isinstance(key,dict) else VARIANTS[key][lang] if key in VARIANTS else key
    vid=row["video_id"]
    url="https://www.youtube.com/watch?v="+vid
    label=(f"{rank}{rank_label}" if lang=="ja" else f"{rank_label} {rank}")+" — "+title+" ("+variant+")"
    responsive=""
    if row.get("small_image"):
        responsive=f' srcset="{e(row["small_image"])} 320w, {e(row["image"])} 640w" sizes="(max-width: 650px) 45vw, (max-width: 1080px) 30vw, (max-width: 1366px) 30vw, 300px"'
    return (
      f'<article id="popular-{vid}" data-rank="{rank}">'
      f'<a aria-label="{e(label+" — "+listen)}" class="art" data-popular-link="true" href="{url}" style="cursor:pointer">'
      f'<img alt="{e("DJ LYNTRA "+title+" ("+variant+") — "+alt_label)}" decoding="async" loading="lazy" src="{e(row["image"])}" width="{row["width"]}" height="{row["height"]}"{responsive}/></a>'
      f'<h3><a href="{url}">{rank:02d}. {e(title)}<small style="display:block;font-size:.8em;font-weight:400;color:var(--muted)">{e(variant)}</small></a></h3>'
      f'<a aria-label="{e(title+" ("+variant+") — "+listen)}" class="listen" href="{url}">{e(listen)} <svg aria-hidden="true"><use href="#out"></use></svg></a></article>'
    )

def render_popular_tracks(page, filename, data):
    """Replace only MUSIC reel content, its counter, progress, and a localized period note."""
    lang=HOMES[Path(filename).name]
    section, n = re.subn(r'<section\b(?=[^>]*\bid="music")[^>]*>.*?</section>',lambda m:_render_section(m.group(),lang,data),page,count=0,flags=re.S)
    if n!=1:
        raise ValueError("Expected exactly one MUSIC section in "+str(filename))
    return section

def _render_section(section, lang, data):
    title, source, *_=COPY[lang]
    esc=html.escape
    # Keep the existing heading, navigation, controls, carousel and all music-story content.
    section=PERIOD.sub("",section)
    period=(f'<p id="popular-period" style="font-size:13px;color:var(--muted);margin:0 0 18px">'
            f'<strong style="color:inherit">{esc(title)}</strong><br/>{esc(source)} · '
            f'<time datetime="{data["period_start"]}">{data["period_start"]}</time> – '
            f'<time datetime="{data["period_end"]}">{data["period_end"]}</time></p>')
    section=_once(REEL, lambda m:period+"\n"+m.group(1), section)
    def replace_rail(m):
        tag=m.group(1)
        if 'data-popular-ranking=' not in tag:
            tag=tag[:-1]+' data-popular-ranking="true">'
        markup="\n"+"\n".join(_card(i,row,lang) for i,row in enumerate(data["tracks"],1))+"\n"
        return tag+markup+m.group(3)
    section=_once(RAIL,replace_rail,section)
    section=_once(POSITION,lambda m:m.group(1)+"01 / 10"+m.group(2),section)
    section=_once(PROGRESS,lambda m:m.group(1)+"10%",section)
    return section

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="directory containing site source and artwork")
    parser.add_argument("--out",type=Path,required=True,help="write five generated HTML files into this directory")
    args=parser.parse_args()
    data=load_popular_tracks(args.root/"popular-tracks.json",args.root)
    result={name:render_popular_tracks((args.root/name).read_text(encoding="utf-8"),name,data) for name in HOMES}
    args.out.mkdir(parents=True,exist_ok=True)
    for name,page in result.items():
        (args.out/name).write_text(page,encoding="utf-8",newline="\n")
    print("Rendered",len(result),"homepage variants; 10 videos each")

if __name__=="__main__":
    main()

