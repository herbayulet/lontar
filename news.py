"""Ringkasan berita mingguan dari RSS resmi. Tanpa API berbayar, tanpa scraping.

usage:
  python3 harness/news.py --out research [--days 7] [--keywords ai,agent]
  python3 harness/news.py --list
  python3 harness/news.py --dry-run

Sumber diatur di news-sources.json. Yang gagal diambil dilaporkan, bukan dihentikan.
Hasil: research/YYYY-MM-DD.md plus research/seen.json untuk menghindari duplikat.
"""
import argparse, json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "news-sources.json"
STATE = "seen.json"


def load_sources(path=SOURCES):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "lontar/0.1 (+rss reader)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def text_of(node, tags):
    for child in node:
        if child.tag.split("}")[-1] in tags and child.text and child.text.strip():
            return child.text.strip()
    return ""


def link_of(node):
    for child in node:
        if child.tag.split("}")[-1] != "link":
            continue
        if child.text and child.text.strip():
            return child.text.strip()
        if child.get("href"):
            return child.get("href").strip()
    return ""


def parse_feed(xml_text):
    """Kembalikan daftar item dari RSS 2.0 atau Atom."""
    root = ET.fromstring(xml_text)
    items = []
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        title = text_of(node, ["title"])
        link = link_of(node)
        published = text_of(node, ["pubDate", "published", "updated"])
        summary = text_of(node, ["description", "summary", "content"])
        summary = re.sub(r"<[^>]+>", "", summary)[:300]
        if title and link:
            items.append({"title": title, "link": link, "published": published, "summary": summary})
    return items


def parse_date(value):
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z",
                "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(value.strip(), fmt)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except (ValueError, AttributeError):
            continue
    return None


def news_date(item):
    return parse_date(item.get("published", ""))


def recent(items, days):
    cut = datetime.now(timezone.utc) - timedelta(days=days)
    out = []
    for it in items:
        d = parse_date(it.get("published", ""))
        if d is None or d >= cut:
            out.append(it)
    return out


def dedupe(items, seen):
    out = []
    for it in items:
        key = re.sub(r"[?#].*$", "", it["link"]).rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def digest(groups, day, keywords=()):
    lines = [f"# Ringkasan berita {day}", ""]
    total = 0
    for source, items in groups.items():
        picked = [x for x in items if not keywords or any(
            k.lower() in (x["title"] + " " + x["summary"]).lower() for k in keywords)]
        if not picked:
            continue
        lines.append(f"## {source}")
        for x in picked:
            date = (parse_date(x.get("published", "")) or datetime.now(timezone.utc)).strftime("%d %b")
            lines.append(f"- {date}: [{x['title']}]({x['link']})")
            total += 1
        lines.append("")
    if not total:
        lines.append("Tidak ada berita baru pada rentang ini.")
    return "\n".join(lines), total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="research")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--keywords", default="", help="pisahkan dengan koma")
    ap.add_argument("--per-source", type=int, default=6, help="maksimal berita per sumber")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    sources = load_sources()
    if a.list:
        for s in sources:
            print(f"{s['name']:30} {s['url']}")
        return

    out = Path(a.out)
    state_path = out / STATE
    seen = set(json.loads(state_path.read_text(encoding="utf-8"))) if state_path.exists() else set()
    keywords = [x.strip() for x in a.keywords.split(",") if x.strip()]

    groups, errors = {}, []
    for s in sources:
        try:
            items = recent(parse_feed(fetch(s["url"])), a.days)
            items = dedupe(items, seen)
            items.sort(key=lambda x: news_date(x) or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
            groups[s["name"]] = items[:a.per_source]
        except Exception as e:
            errors.append(f"{s['name']}: {type(e).__name__} {e}"[:160])

    day = datetime.now().strftime("%Y-%m-%d")
    text, total = digest(groups, day, keywords)
    if errors:
        text += "\n## Sumber gagal diambil\n" + "\n".join(f"- {e}" for e in errors) + "\n"

    if a.dry_run:
        print(text[:2000])
        print(f"\n{total} berita baru, {len(errors)} sumber gagal")
        return

    out.mkdir(parents=True, exist_ok=True)
    (out / f"{day}.md").write_text(text, encoding="utf-8")
    state_path.write_text(json.dumps(sorted(seen), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{total} berita baru ditulis ke {out / f'{day}.md'}")
    if errors:
        print(f"{len(errors)} sumber gagal, dicatat di berkas")


if __name__ == "__main__":
    main()
