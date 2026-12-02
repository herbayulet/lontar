"""Tes pembaca RSS tanpa jaringan. usage: python3 -I harness/test_news.py"""
import importlib.util, json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
spec = importlib.util.spec_from_file_location("news_under_test", HERE / "news.py")
news = importlib.util.module_from_spec(spec)
spec.loader.exec_module(news)

RSS = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Model baru rilis</title><link>https://example.com/a</link>
<pubDate>Tue, 02 Dec 2026 10:00:00 +0000</pubDate><description>Ringkas &lt;b&gt;berita&lt;/b&gt;</description></item>
<item><title>Lama</title><link>https://example.com/b</link>
<pubDate>Tue, 01 Jan 2020 10:00:00 +0000</pubDate><description>lama</description></item>
</channel></rss>"""

ATOM = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Rilis v2</title><link href="https://example.com/c"/>
<published>2026-12-02T09:00:00Z</published><summary>catatan</summary></entry>
</feed>"""


def main():
    items = news.parse_feed(RSS)
    assert len(items) == 2 and items[0]["title"] == "Model baru rilis", items
    assert "berita" in items[0]["summary"], items[0]

    atom = news.parse_feed(ATOM)
    assert atom and atom[0]["link"] == "https://example.com/c", atom

    fresh = news.recent(items, 7)
    assert len(fresh) == 1 and fresh[0]["link"].endswith("/a"), fresh

    seen = set()
    assert len(news.dedupe(fresh, seen)) == 1
    assert len(news.dedupe(fresh, seen)) == 0

    text, total = news.digest({"Sumber": fresh}, "2026-12-03")
    assert total == 1 and "Model baru rilis" in text and "## Sumber" in text

    text2, total2 = news.digest({"Sumber": fresh}, "2026-12-03", keywords=["tidakada"])
    assert total2 == 0 and "Tidak ada berita" in text2
    print("selftest news lulus")


if __name__ == "__main__":
    main()
