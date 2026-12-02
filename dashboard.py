"""Dashboard HTML dari tugas dan catatan. Satu berkas, tanpa server, tanpa aset luar.

usage:
  python3 harness/dashboard.py --out dashboard.html [--project .]

Membaca semua proyek di $AGENT_HARNESS_HOME/projects/ dan catatan di memory.db.
Hasilnya bisa dibuka dengan peramban mana pun, di Linux, macOS, atau Windows.
"""
import argparse, html, json, os, sqlite3, sys
from datetime import datetime
from pathlib import Path

HOME = Path(os.environ.get("AGENT_HARNESS_HOME", Path.home() / ".agent-harness"))
CSS = """
:root { --bg:#0f1115; --card:#171a21; --line:#242a35; --text:#e6e8ee; --dim:#98a0b3;
        --ok:#5fbf8a; --warn:#e0a15c; --bad:#e07a7a; --acc:#e0a15c; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--text); font:15px/1.55 system-ui,sans-serif; }
main { max-width:1000px; margin:0 auto; padding:32px 20px 60px; }
h1 { font-size:26px; margin:0 0 4px; }
h2 { font-size:17px; margin:32px 0 10px; color:var(--dim); text-transform:uppercase; letter-spacing:.08em; }
.sub { color:var(--dim); margin:0 0 24px; }
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }
.card b { display:block; font-size:24px; }
.card span { color:var(--dim); font-size:13px; }
table { width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line); border-radius:10px; overflow:hidden; }
th, td { text-align:left; padding:9px 12px; border-bottom:1px solid var(--line); vertical-align:top; }
th { color:var(--dim); font-size:12px; text-transform:uppercase; letter-spacing:.06em; }
tr:last-child td { border-bottom:none; }
.badge { font-size:12px; padding:2px 9px; border-radius:99px; border:1px solid var(--line); }
.done { color:var(--ok); border-color:var(--ok); }
.forced { color:var(--warn); border-color:var(--warn); }
.todo { color:var(--bad); border-color:var(--bad); }
.ev { color:var(--dim); font-size:13px; }
.note { margin-bottom:8px; }
.note small { color:var(--dim); }
.empty { color:var(--dim); }
"""


def esc(x):
    return html.escape(str(x or ""))


def load_tasks():
    out = []
    base = HOME / "projects"
    if not base.exists():
        return out
    for d in sorted(base.iterdir()):
        f = d / "tasks.json"
        if not f.exists():
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        out.append({"slug": d.name, "tasks": data.get("tasks", [])})
    return out


def load_notes(limit=20):
    db = HOME / "memory.db"
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute("select title,body,project,visibility,created_at from notes order by id desc limit ?",
                       (limit,)).fetchall()
    return [dict(r) for r in rows]


def build(project=""):
    projects = load_tasks()
    notes = load_notes()
    total = sum(len(p["tasks"]) for p in projects)
    done = sum(1 for p in projects for t in p["tasks"] if t["status"] == "done")
    forced = sum(1 for p in projects for t in p["tasks"] if t["status"] == "forced")
    parts = [f"<h1>Lontar</h1>",
             f'<p class="sub">Dashboard lokal, dibuat {esc(datetime.now().strftime("%d %b %Y %H:%M"))}</p>',
             '<div class="grid">'
             f'<div class="card"><b>{total}</b><span>tugas</span></div>'
             f'<div class="card"><b>{done}</b><span>selesai bersih</span></div>'
             f'<div class="card"><b>{forced}</b><span>selesai paksa</span></div>'
             f'<div class="card"><b>{len(notes)}</b><span>catatan terbaru</span></div>'
             '</div>']

    parts.append("<h2>Proyek dan tugas</h2>")
    if not projects:
        parts.append('<p class="empty">Belum ada daftar tugas.</p>')
    for p in projects:
        parts.append(f"<h3>{esc(p['slug'])}</h3>")
        if not p["tasks"]:
            parts.append('<p class="empty">Belum ada tugas.</p>')
            continue
        parts.append("<table><tr><th>#</th><th>Status</th><th>Judul</th><th>Bukti</th></tr>")
        for t in p["tasks"]:
            st = t["status"]
            ev = t.get("evidence") or t.get("note") or ""
            parts.append(f'<tr><td>{t["id"]}</td><td><span class="badge {esc(st)}">{esc(st)}</span></td>'
                         f'<td>{esc(t["title"])}</td><td class="ev">{esc(ev[:80])}</td></tr>')
        parts.append("</table>")

    parts.append("<h2>Catatan terbaru</h2>")
    if not notes:
        parts.append('<p class="empty">Belum ada catatan.</p>')
    for n in notes:
        vis = "" if n["visibility"] == "private" else " &middot; publik"
        parts.append(f'<div class="card note"><div>{esc(n["title"])}</div>'
                     f'<small>{esc(n["project"] or "-")} &middot; {esc(n["created_at"][:10])}{vis}</small>'
                     f'<div class="ev">{esc(n["body"][:180])}</div></div>')

    return f"""<!doctype html>
<html lang="id"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lontar</title>
<style>{CSS}</style>
<main>{''.join(parts)}</main>
</html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dashboard.html")
    ap.add_argument("--project", default="")
    a = ap.parse_args()
    out = Path(a.out)
    out.write_text(build(a.project), encoding="utf-8")
    print(f"dashboard ditulis ke {out.resolve()}")


if __name__ == "__main__":
    main()
