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
/* Paper by default, ink when the system asks for dark. Palette from docs/BRAND.md;
   text tones are darkened or lightened per theme so each one clears 4.5:1. */
:root { color-scheme: light dark;
        --bg:#f2ede4; --fg:#0f1115; --dim:#5b6376; --line:#d9d1c2;
        --ok:#2f6f5e; --warn:#8a5a1e; --bad:#a8412f; --copper:#e0a15c;
        --serif:ui-serif,Georgia,serif; --sans:ui-sans-serif,system-ui,sans-serif;
        --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#0f1115; --fg:#f2ede4; --dim:#98a0b3; --line:#2a303c;
          --ok:#6fbf9f; --warn:#e0a15c; --bad:#e58a7e; }
}
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--fg); font:16px/1.6 var(--sans); }
main { max-width:52rem; margin:0 auto; padding:3rem 1.25rem 5rem; }
header { border-bottom:1px solid var(--copper); padding-bottom:1.5rem; margin-bottom:2.5rem; }
h1 { display:flex; align-items:center; gap:.6rem; font:600 2rem/1.1 var(--serif); margin:0 0 .35rem; letter-spacing:-.01em; }
.mark { width:1.5rem; height:1.7rem; flex:none; }
.built { color:var(--dim); font:.8125rem var(--mono); margin:0; }
.verdict { font:600 1.375rem/1.3 var(--serif); margin:1.5rem 0 .25rem; }
.verdict.ok { color:var(--ok); } .verdict.bad { color:var(--bad); } .verdict.warn { color:var(--warn); }
.counts { color:var(--dim); margin:0; }
h2 { font:600 1.125rem/1.3 var(--serif); margin:3rem 0 1rem; }
section + section { margin-top: 4rem; }
table { width:100%; border-collapse:collapse; margin:0 0 2rem; }
caption { text-align:left; font:600 1rem var(--serif); padding:0 0 .5rem; }
th, td { text-align:left; padding:.6rem .75rem .6rem 0; border-bottom:1px solid var(--line); vertical-align:top; }
th { color:var(--dim); font:600 .75rem var(--sans); letter-spacing:.04em; }
td.id, td.st { font-family:var(--mono); font-size:.875rem; white-space:nowrap; }
.st { display:inline-block; padding:.05rem .55rem; border-radius:999px; font-size:.75rem; }
.st.passed, .st.done { color:var(--ok); background:rgba(47,111,94,.14); }
.st.forced { color:var(--warn); background:rgba(224,161,92,.16); }
.st.open { color:var(--bad); background:rgba(168,65,47,.13); }
.st.manual { color:var(--dim); background:rgba(91,99,118,.13); }
.ev { color:var(--dim); font:.8125rem/1.5 var(--mono); overflow-wrap:anywhere; }
.note { padding:.9rem 0; border-bottom:1px solid var(--line); }
.note summary { cursor:pointer; font:600 1rem/1.4 var(--sans); }
.note summary::marker { color:var(--copper); }
.note .meta { display:block; color:var(--dim); font:.8125rem var(--mono); margin:.15rem 0 .35rem; font-weight:400; }
.note .body { white-space:pre-wrap; overflow-wrap:anywhere; font-size:.9375rem; margin:.5rem 0 .25rem; }
#q { width:100%; margin:0 0 1rem; padding:.6rem .75rem; border:1px solid var(--line);
     border-radius:6px; background:transparent; color:var(--fg); font:inherit; }
.empty { color:var(--dim); margin:0; }
code { font-family:var(--mono); font-size:.9em; }
footer { color:var(--dim); font:.8125rem var(--mono); border-top:1px solid var(--line);
         margin-top:4rem; padding-top:1rem; }
@media (max-width: 40rem) {
  thead { position:absolute; left:-9999px; }
  tr { display:block; padding:.7rem 0; border-bottom:1px solid var(--line); }
  td { display:block; padding:.1rem 0; border:0; white-space:normal; }
  td.id::before { content:"Task "; color:var(--dim); }
}
"""


def esc(x):
    return html.escape(str(x or ""))


def short_path(path):
    """Tampilkan folder rumah sebagai ~ supaya jalur tidak memenuhi layar."""
    text = str(path or "")
    home = str(Path.home())
    return ("~" + text[len(home):]) if text.startswith(home) else text


def human_slug(slug):
    """Slug penyimpanan berakhir dengan hash; buang dan rapikan untuk dibaca."""
    parts = str(slug).split("-")
    if parts and len(parts[-1]) == 6 and all(c in "0123456789abcdef" for c in parts[-1]):
        parts = parts[:-1]
    return " ".join(parts).capitalize() or "Project"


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


def load_notes(limit=500):
    db = HOME / "memory.db"
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute("select title,body,project,visibility,created_at from notes order by id desc limit ?",
                       (limit,)).fetchall()
    con.close()
    return [dict(r) for r in rows]


def build(project=""):
    projects = load_tasks()
    notes = load_notes()
    tasks = [t for p in projects for t in p["tasks"]]
    total = len(tasks)
    done = sum(1 for t in tasks if t["status"] == "done")
    forced = sum(1 for t in tasks if t["status"] == "forced")
    open_ = total - done - forced
    if not total:
        verdict, tone = "No tasks yet.", "warn"
    elif open_:
        verdict, tone = f"Not finished: {open_} still open.", "bad"
    elif forced:
        verdict, tone = f"Finished, but {forced} forced.", "warn"
    else:
        verdict, tone = f"All {done} checks passed.", "ok"
    built = datetime.now().strftime("%d %b %Y, %H:%M")
    mark = ('<svg class="mark" viewBox="0 0 44 50" aria-hidden="true">'
            '<rect x="0" y="0" width="44" height="50" rx="5" fill="#e0a15c" opacity=".16"/>'
            '<rect x="5" y="5" width="34" height="40" rx="3" fill="none" stroke="#e0a15c" stroke-width="2"/>'
            '<path d="M13 16h18M13 24h18M13 32h11" stroke="#e0a15c" stroke-width="2" stroke-linecap="round"/></svg>')
    parts = [f'<header><h1>{mark}Lontar</h1><p class="built">Built {esc(built)}</p>'
             f'<p class="verdict {tone}">{esc(verdict)}</p>'
             f'<p class="counts">{done} passed, {forced} forced, {open_} open.</p></header>',
             '<section><h2>Tasks</h2>']

    if not projects:
        parts.append('<p class="empty">No task lists yet. Add one with '
                     '<code>tasks.py add "title" --check "command"</code>.</p>')
    for p in projects:
        if not p["tasks"]:
            parts.append(f'<p class="empty">{esc(human_slug(p["slug"]))} has no tasks yet.</p>')
            continue
        parts.append(f'<table><caption>{esc(human_slug(p["slug"]))}</caption>'
                     '<thead><tr><th>#</th><th>Status</th><th>Task</th><th>Evidence</th></tr></thead><tbody>')
        for t in p["tasks"]:
            st = t["status"]
            if st == "done":
                label = "done" if t.get("manual") else "passed"
            elif st == "todo" and t.get("manual"):
                label = "manual"
            else:
                label = "open" if st == "todo" else st
            ev = t.get("evidence") or t.get("note") or ""
            parts.append(f'<tr><td class="id">{esc(t["id"])}</td>'
                         f'<td class="st {esc(label)}">{esc(label)}</td>'
                         f'<td>{esc(t["title"])}</td><td class="ev">{esc(ev[:80])}</td></tr>')
        parts.append("</tbody></table>")
    parts.append("</section>")

    parts.append(f"<section><h2>Notes ({len(notes)})</h2>")
    parts.append('<input id="q" type="search" placeholder="Cari catatan..." aria-label="Cari catatan">')
    if not notes:
        parts.append('<p class="empty">No notes yet.</p>')
    for n in notes:
        vis = "" if n["visibility"] == "private" else " / public"
        where = short_path(n["project"])
        where = where if where not in ("", ".") else "this folder"
        meta = f'{where} / {n["created_at"][:10]}{vis}'
        blob = f'{n["title"]} {n["body"]} {n["project"]}'.lower()
        parts.append(f'<details class="note" data-text="{esc(blob)}">'
                     f'<summary>{esc(n["title"])}<span class="meta">{esc(meta)}</span></summary>'
                     f'<div class="body">{esc(n["body"])}</div></details>')
    parts.append("</section>")
    parts.append('<footer>Local only: one SQLite file and this page. No account, no telemetry.</footer>')
    parts.append("""<script>
const q = document.getElementById('q');
if (q) q.addEventListener('input', () => {
  const v = q.value.toLowerCase();
  for (const d of document.querySelectorAll('details.note')) {
    d.style.display = d.dataset.text.includes(v) ? '' : 'none';
  }
});
</script>""")

    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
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
