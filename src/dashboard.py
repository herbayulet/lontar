"""Dashboard HTML dari tugas dan catatan. Satu berkas, tanpa server, tanpa aset luar.

usage:
  python3 src/dashboard.py --out dashboard.html [--project .]
  python3 src/dashboard.py --serve [--port 8766] [--no-open]
  python3 src/lontar.py dashboard --serve

Membaca semua proyek di $AGENT_HARNESS_HOME/projects/ dan catatan di memory.db.
Hasilnya bisa dibuka dengan peramban mana pun, di Linux, macOS, atau Windows.
"""
import argparse, html, json, os, sqlite3, sys, threading, webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
             f'<p class="sub">Local dashboard, built {esc(datetime.now().strftime("%d %b %Y %H:%M"))}</p>',
             '<div class="grid">'
             f'<div class="card"><b>{total}</b><span>tasks</span></div>'
             f'<div class="card"><b>{done}</b><span>clean done</span></div>'
             f'<div class="card"><b>{forced}</b><span>forced</span></div>'
             f'<div class="card"><b>{len(notes)}</b><span>recent notes</span></div>'
             '</div>']

    parts.append("<h2>Projects and tasks</h2>")
    if not projects:
        parts.append('<p class="empty">No task lists yet.</p>')
    for p in projects:
        parts.append(f"<h3>{esc(p['slug'])}</h3>")
        if not p["tasks"]:
            parts.append('<p class="empty">No tasks yet.</p>')
            continue
        parts.append("<table><tr><th>#</th><th>Status</th><th>Title</th><th>Evidence</th></tr>")
        for t in p["tasks"]:
            st = t["status"]
            ev = t.get("evidence") or t.get("note") or ""
            parts.append(f'<tr><td>{t["id"]}</td><td><span class="badge {esc(st)}">{esc(st)}</span></td>'
                         f'<td>{esc(t["title"])}</td><td class="ev">{esc(ev[:80])}</td></tr>')
        parts.append("</table>")

    parts.append("<h2>Recent notes</h2>")
    if not notes:
        parts.append('<p class="empty">No notes yet.</p>')
    for n in notes:
        vis = "" if n["visibility"] == "private" else " &middot; public"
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


class _Server(ThreadingHTTPServer):
    """Tanpa getfqdn: reverse DNS bisa menggantung saat offline."""

    def server_bind(self):
        import socketserver
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name = host
        self.server_port = port


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"):
            self.send_error(404)
            return
        body = build().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def serve(host="127.0.0.1", port=8766, open_browser=True):
    srv = None
    for candidate in range(port, port + 20):
        try:
            srv = _Server((host, candidate), _Handler)
            break
        except OSError:
            continue
    if srv is None:
        raise SystemExit(f"tidak ada port kosong di {host}:{port}-{port + 19}")
    url = f"http://{host}:{srv.server_address[1]}/"
    print(f"Lontar dashboard: {url}", flush=True)
    print("Ctrl+C untuk berhenti. Halaman dibuat ulang setiap kali dibuka.", flush=True)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dashboard.html")
    ap.add_argument("--project", default="")
    ap.add_argument("--serve", action="store_true", help="jalankan server lokal dan cetak URL")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--no-open", action="store_true", help="jangan buka peramban otomatis")
    a = ap.parse_args()
    if a.serve:
        serve(a.host, a.port, open_browser=not a.no_open)
        return
    out = Path(a.out)
    out.write_text(build(a.project), encoding="utf-8")
    print(f"dashboard ditulis ke {out.resolve()}")


if __name__ == "__main__":
    main()
