"""Build the public DJ LYNTRA site and refresh only verified public note entries."""
import html
import os
import re
import shutil
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from news_archive import generate_news, update_sitemap
from popular_tracks import load_popular_tracks, render_popular_tracks
from track_stories import generate_track_stories
from zero_class_world import generate_zero_class

BASE = "https://lyntra-b.github.io/dj-lyntra/"
ACCOUNTS = {"DJ": "dj_lyntra", "RIN": "joyous_quince503"}
HOMES = ("index.html", "index-en.html", "index-ko.html", "index-pt.html", "index-es.html")
PROFILES = ("dj-lyntra-profile.html", "rintra.html", "rintra-en.html", "rintra-ko.html", "rintra-pt.html", "rintra-es.html", "dj-lyntra-profile-en.html", "dj-lyntra-profile-ko.html", "dj-lyntra-profile-de.html")
EXTENSIONS = {".html", ".css", ".js", ".json", ".jpg", ".jpeg", ".png", ".webp", ".svg", ".ico", ".gif", ".woff2"}

def fetch(url, limit=2_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": "LYNTRA published site RSS reader/1.0", "Accept": "application/rss+xml, application/xml, text/html"})
    with urllib.request.urlopen(req, timeout=25) as response:
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("Response too large")
        return raw, response.geturl()

def latest(account):
    raw, final_url = fetch("https://note.com/" + account + "/rss")
    if urllib.parse.urlparse(final_url).hostname != "note.com":
        raise ValueError("Unexpected feed redirect")
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("Invalid XML feed")
    rows = []
    for item in ET.fromstring(raw).findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        u = urllib.parse.urlparse((item.findtext("link") or "").strip())
        if not title or u.scheme != "https" or u.netloc != "note.com" or not re.fullmatch("/" + re.escape(account) + "/n/n[0-9a-fA-F]+/?", u.path):
            continue
        try:
            date = parsedate_to_datetime(item.findtext("pubDate")).astimezone(timezone(timedelta(hours=9)))
        except (TypeError, ValueError, OverflowError):
            continue
        link = "https://note.com" + u.path.rstrip("/")
        rows.append((date, link, title))
    if not rows:
        raise ValueError("No matching published article: " + account)
    date, link, title = max(rows, key=lambda row: row[0])
    d = date.date().isoformat()
    print(account, link, d)
    return '<a href="' + html.escape(link, quote=True) + '" lang="ja">' + html.escape(title) + '</a><time datetime="' + d + '">' + d + '</time>'

def replace_entry(page, key, entry):
    start, end = "<!-- LATEST_" + key + "_START -->", "<!-- LATEST_" + key + "_END -->"
    if page.count(start) != 1 or page.count(end) != 1:
        raise ValueError("Missing/duplicate note markers: " + key)
    before, rest = page.split(start, 1)
    _, after = rest.split(end, 1)
    return before + start + entry + end + after

def build():
    root = Path(".")
    out = Path("_site")
    if out.exists():
        raise ValueError("Build output already exists; use a clean checkout")
    entries = {key: latest(account) for key, account in ACCOUNTS.items()}
    out.mkdir()
    for p in root.iterdir():
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in EXTENSIONS and not p.name.startswith(".") and p.name not in {"profile-news.json", "popular-tracks.json", "track-stories.json", "zero-class-chapters.json", "zero-class-foods.json", "zero-class-places.json"}:
            shutil.copy2(p, out / p.name)
    for dirname in ("assets", "jackets"):
        for p in (root / dirname).rglob("*"):
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in EXTENSIONS:
                target = out / p
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, target)
    popular = load_popular_tracks(root / "popular-tracks.json", root)
    for filename in HOMES + PROFILES:
        p = out / filename
        page = p.read_text(encoding="utf-8")
        keys = list(ACCOUNTS) if filename in HOMES else [key for key in ACCOUNTS if "<!-- LATEST_" + key + "_START -->" in page]
        for key in keys:
            page = replace_entry(page, key, entries[key])
        if filename in HOMES:
            page = render_popular_tracks(page, filename, popular)
        p.write_text(page, encoding="utf-8")
    news_locations = generate_news(root / "profile-news.json", out)
    story_locations = generate_track_stories(root / "track-stories.json", root, out)
    world_locations = generate_zero_class(root, out)
    for filename in ("sitemap.xml", "robots.txt"):
        data = (root / filename).read_text(encoding="utf-8")
        data = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", data, count=1, flags=re.S)
        data = re.sub(r"\{\{\s*'(/[^']*)'\s*\|\s*absolute_url(?:\s*\|\s*xml_escape)?\s*\}\}", lambda m: BASE + m[1][1:], data)
        if "{{" in data or "{%" in data:
            raise ValueError("Unrendered template: " + filename)
        if filename == "sitemap.xml":
            data = update_sitemap(data, BASE, {**news_locations, **story_locations, **world_locations})
            doc = ET.fromstring(data)
            for node in doc.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
                if not node.text or not node.text.startswith(BASE):
                    raise ValueError("Invalid sitemap location")
                local = node.text[len(BASE):] or "index.html"
                if not (out / local).is_file():
                    raise ValueError("Sitemap points to missing file " + local)
        (out / filename).write_text(data, encoding="utf-8")
    (out / ".nojekyll").touch()
    changed = True
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule":
        # A scheduled check only publishes if the note article content genuinely changed.
        live, final_url = fetch(BASE)
        if urllib.parse.urlparse(final_url).hostname != "lyntra-b.github.io":
            raise ValueError("Unexpected live page redirect")
        live = live.decode("utf-8")
        changed = any(("<!-- LATEST_" + key + "_START -->" + entry + "<!-- LATEST_" + key + "_END -->") not in live for key, entry in entries.items())
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("changed=" + str(changed).lower() + "\n")
    print("Build check complete; deploy:", changed)

if __name__ == "__main__":
    build()
