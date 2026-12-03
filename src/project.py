"""Indeks proyek dan ringkasan singkat, supaya agen tidak membaca seluruh folder.

usage:
  python3 harness/project.py index [--project .] [--force]
  python3 harness/project.py search "kueri" [--project .] [--limit 8]
  python3 harness/project.py brief [--project .]
  python3 harness/project.py allow [--project .]     # izinkan lewat MCP
  python3 harness/project.py stats [--project .]

Indeks disimpan lokal di $AGENT_HARNESS_HOME/projects/<slug>/index.db.
Penyegaran otomatis: setiap brief atau search memeriksa mtime berkas dan hanya
memproses yang berubah. Tidak perlu penjadwal.
"""
import argparse, json, os, re, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path

HOME = Path(os.environ.get("AGENT_HARNESS_HOME", Path.home() / ".agent-harness"))
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             ".next", ".tokensave", "jobs", ".cache", "target", "vendor", ".idea", ".vscode",
             "graphify-out", ".opencode", "coverage", ".claude", ".serena", ".cursor", ".codex",
             ".agent"}
TEXT_EXT = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".md", ".txt", ".json",
            ".yml", ".yaml", ".toml", ".ini", ".cfg", ".css", ".html", ".sql", ".sh",
            ".go", ".rs", ".java", ".php", ".rb", ".csv", ".xml", ".env.example"}
MAX_BYTES = 2_000_000
SYMBOL_RX = {
    "py": re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+(\w+)", re.M),
    "js": re.compile(r"^\s*(?:export\s+)?(?:async\s+)?(?:function|class|const|let)\s+(\w+)", re.M),
    "md": re.compile(r"^#{1,3}\s+(.+)$", re.M),
}
SUMMARY_LINES = 3


def slug_for(path):
    import hashlib
    p = Path(path).resolve()
    clean = re.sub(r"[^a-z0-9]+", "-", p.name.lower()).strip("-")[:32] or "project"
    return f"{clean}-{hashlib.sha256(str(p).encode()).hexdigest()[:6]}"


def db_path(project):
    d = HOME / "projects" / slug_for(project)
    d.mkdir(parents=True, exist_ok=True)
    for target, mode in ((HOME, 0o700), (d, 0o700)):
        try:
            os.chmod(target, mode)
        except OSError:
            pass
    return d / "index.db"


def connect(project):
    path = db_path(project)
    con = sqlite3.connect(path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    con.row_factory = sqlite3.Row
    con.executescript("""
    CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, kind TEXT, size INT, mtime REAL,
      symbols TEXT, headings TEXT, summary TEXT);
    CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(path, symbols, headings, summary);
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
    """)
    return con


def kind_of(p):
    ext = p.suffix.lower()
    if ext == ".xlsx":
        return "xlsx"
    return ext.lstrip(".") or "txt"


def read_text(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def summarise(text):
    lines = [x.strip() for x in text.splitlines() if x.strip() and not x.strip().startswith(("import ", "from "))]
    return " | ".join(lines[:SUMMARY_LINES])[:300]


def symbols_for(path, text):
    ext = path.suffix.lower().lstrip(".")
    if ext == "md":
        key = "md"
    elif ext in ("js", "ts", "tsx", "jsx", "mjs", "cjs"):
        key = "js"
    elif ext == "py":
        key = "py"
    else:
        return "", ""
    found = SYMBOL_RX[key].findall(text)
    joined = " ; ".join(dict.fromkeys(x.strip() for x in found))[:500]
    return ("", joined) if key == "md" else (joined, "")


def xlsx_info(p):
    try:
        from openpyxl import load_workbook
    except ImportError:
        return "", "xlsx: install openpyxl to read sheet names"
    try:
        wb = load_workbook(p, read_only=True, data_only=True)
    except Exception as e:
        return "", f"xlsx unreadable: {e}"
    parts = []
    for ws in wb.worksheets[:20]:
        head = next(ws.iter_rows(values_only=True), None) or ()
        cols = ", ".join(str(c) for c in head if c is not None)[:160]
        parts.append(f"{ws.title} ({ws.max_row}x{ws.max_column}) kolom: {cols}")
    return " ; ".join(parts)[:900], ""


def iter_files(root):
    for p in root.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_symlink():
            # Jangan ikuti symlink: bisa membaca berkas di luar folder yang diizinkan.
            continue
        if not p.is_file():
            continue
        if p.name.startswith(".env") or p.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
            continue
        try:
            st = p.stat()
        except OSError:
            continue
        if st.st_size > MAX_BYTES:
            continue
        yield p, st


def index(project, force=False, quiet=False):
    root = Path(project).resolve()
    con = connect(root)
    seen, changed = set(), 0
    for p, st in iter_files(root):
        rel = str(p.relative_to(root))
        seen.add(rel)
        row = con.execute("select mtime from files where path=?", (rel,)).fetchone()
        if row and abs(row["mtime"] - st.st_mtime) < 1 and not force:
            continue
        kind = kind_of(p)
        if kind == "xlsx":
            syms, summ = xlsx_info(p)
            heads = ""
        else:
            if kind not in {x.lstrip(".") for x in TEXT_EXT}:
                continue
            text = read_text(p)
            if "\x00" in text[:8000]:
                continue
            syms, heads = symbols_for(p, text)
            summ = summarise(text)
        con.execute("insert or replace into files(path,kind,size,mtime,symbols,headings,summary)"
                    " values(?,?,?,?,?,?,?)",
                    (rel, kind, st.st_size, st.st_mtime, syms, heads, summ))
        changed += 1
    gone = [r["path"] for r in con.execute("select path from files") if r["path"] not in seen]
    for rel in gone:
        con.execute("delete from files where path=?", (rel,))
    con.execute("delete from files_fts")
    con.execute("insert into files_fts(path,symbols,headings,summary) "
                "select path,symbols,headings,summary from files")
    con.execute("insert or replace into meta(k,v) values('last_index',?)",
                (datetime.now(timezone.utc).isoformat(timespec="seconds"),))
    con.commit()
    total = con.execute("select count(*) from files").fetchone()[0]
    con.close()
    if not quiet:
        print(f"index {root}: {total} files, {changed} updated, {len(gone)} removed")
    return total, changed


def maybe_refresh(project):
    """Segarkan kalau ada berkas berubah sejak indeks terakhir. Murah, tanpa penjadwal."""
    con = connect(project)
    try:
        row = con.execute("select v from meta where k='last_index'").fetchone()
        if not row:
            return index(project, quiet=True)
        last = datetime.fromisoformat(row["v"]).timestamp()
        root = Path(project).resolve()
        for _p, st in iter_files(root):
            if st.st_mtime > last:
                return index(project, quiet=True)
        return None
    finally:
        con.close()


def search(project, q, limit=8):
    maybe_refresh(project)
    con = connect(project)
    try:
        rows = con.execute("select f.path,f.kind,f.symbols,f.headings,f.summary "
                           "from files_fts join files f on f.path=files_fts.path "
                           "where files_fts match ? limit ?", (q, limit)).fetchall()
        if not rows:
            rows = con.execute("select path,kind,symbols,headings,summary from files "
                               "where path like ? or symbols like ? or summary like ? limit ?",
                               (f"%{q}%", f"%{q}%", f"%{q}%", limit)).fetchall()
    except sqlite3.OperationalError:
        rows = con.execute("select path,kind,symbols,headings,summary from files "
                           "where path like ? or summary like ? limit ?",
                           (f"%{q}%", f"%{q}%", limit)).fetchall()
    finally:
        con.close()
    return rows


def entry_points(root):
    out = []
    pj = root / "package.json"
    if pj.exists():
        try:
            data = json.loads(pj.read_text(encoding="utf-8"))
            scripts = data.get("scripts") or {}
            if scripts:
                out.append("package.json: " + ", ".join(f"{k} -> {v}" for k, v in list(scripts.items())[:8]))
        except Exception:
            pass
    for name in ("Makefile", "pyproject.toml", "Cargo.toml", "go.mod", "requirements.txt", "docker-compose.yml"):
        if (root / name).exists():
            out.append(f"ada {name}")
    return out


def brief(project):
    root = Path(project).resolve()
    index(root, quiet=True)
    con = connect(root)
    rows = con.execute("select * from files").fetchall()
    con.close()
    if not rows:
        return f"# {root.name}\n\nNo text files to index."
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    top = {}
    for r in rows:
        head = r["path"].split("/")[0] if "/" in r["path"] else "(akar)"
        top[head] = top.get(head, 0) + 1
    todos = sum(1 for r in rows if r["summary"] and re.search(r"\b(TODO|FIXME|BUG)\b", r["summary"], re.I))
    recent = sorted(rows, key=lambda r: r["mtime"], reverse=True)[:5]
    docs = [r for r in rows if r["kind"] == "md"][:3]

    lines = [f"# {root.name}", "", f"Location: {root}", f"Indexed files: {len(rows)}"]
    lines.append("Types: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items(), key=lambda x: -x[1])))
    lines.append("Top folders: " + ", ".join(f"{k} ({v})" for k, v in sorted(top.items(), key=lambda x: -x[1])[:8]))
    if todos:
        lines.append(f"TODO/FIXME markers: {todos}")
    ep = entry_points(root)
    if ep:
        lines += ["", "## Entry points"] + [f"- {x}" for x in ep]
    if docs:
        lines += ["", "## Documents"]
        for r in docs:
            lines.append(f"- {r['path']}: {(r['headings'] or r['summary'] or '')[:180]}")
    lines += ["", "## Recent files"] + [f"- {r['path']}" for r in recent]
    tasks_file = HOME / "projects" / slug_for(root) / "tasks.json"
    if tasks_file.exists():
        data = json.loads(tasks_file.read_text(encoding="utf-8"))
        open_tasks = [t for t in data.get("tasks", []) if t["status"] != "done"]
        if open_tasks:
            lines += ["", "## Open tasks"]
            lines += [f"- #{t['id']} {t['title']}" for t in open_tasks[:10]]
    text = "\n".join(lines)
    return text[:6000]


def allow(project):
    f = HOME / "allow.txt"
    HOME.mkdir(parents=True, exist_ok=True)
    root = str(Path(project).resolve())
    lines = set(f.read_text(encoding="utf-8").splitlines()) if f.exists() else set()
    lines.add(root)
    f.write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")
    try:
        os.chmod(f, 0o600)
    except OSError:
        pass
    return root


def allowed(project):
    f = HOME / "allow.txt"
    if not f.exists():
        return False
    root = str(Path(project).resolve())
    return any(root == x or root.startswith(x.rstrip("/") + "/") for x in f.read_text(encoding="utf-8").splitlines())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--project", default=".")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "index":
        index(a.project, force=a.force)
    elif a.cmd == "search":
        for r in search(a.project, a.arg or "", a.limit):
            print(f"{r['path']}  [{r['kind']}]")
            if r["symbols"]:
                print(f"  simbol: {r['symbols'][:200]}")
            if r["headings"]:
                print(f"  heading: {r['headings'][:200]}")
            if r["summary"]:
                print(f"  {r['summary'][:200]}")
    elif a.cmd == "brief":
        print(brief(a.project))
    elif a.cmd == "allow":
        print("allowed for MCP:", allow(a.project))
    elif a.cmd == "stats":
        con = connect(a.project)
        n = con.execute("select count(*) from files").fetchone()[0]
        last = con.execute("select v from meta where k='last_index'").fetchone()
        con.close()
        print(f"{n} files, last index {last['v'] if last else 'never'}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
