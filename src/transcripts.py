"""Ringkasan transkrip lokal, supaya obrolan sebelumnya bisa diingat.

usage:
  python3 src/transcripts.py recall [--project PATH] [--sessions 2] [--lines 8]
  python3 src/transcripts.py recall --save        # simpan sebagai catatan Lontar
  python3 src/transcripts.py sources

Yang dibaca hanya berkas lokal milik klien yang menyimpannya di disk:
- OpenCode: ~/.local/share/opencode/opencode.db
- Claude Code: ~/.claude/projects/*/*.jsonl

Claude Desktop, ChatGPT, dan Gemini web tidak menyimpan riwayat yang bisa dibaca
dari luar. Untuk mereka, yang bisa dilakukan hanya mencatat ringkasan manual.
"""
import argparse, json, os, sqlite3, sys
from pathlib import Path

OPENCODE_DB = Path(os.environ.get("OPENCODE_DB", Path.home() / ".local/share/opencode/opencode.db"))
CLAUDE_DIR = Path(os.environ.get("CLAUDE_PROJECTS", Path.home() / ".claude/projects"))


def opencode_texts(db, project="", sessions=2, lines=8):
    """Ambil potongan teks dari sesi terbaru OpenCode."""
    if not Path(db).exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        q = "select id, directory, title from session"
        args = []
        if project:
            q += " where directory like ?"
            args.append(f"{project.rstrip('/')}%")
        q += " order by time_updated desc limit ?"
        args.append(sessions)
        out = []
        for s in con.execute(q, args):
            rows = con.execute(
                "select m.data as md, p.data as pd from part p join message m on m.id=p.message_id "
                "where p.session_id=? order by p.time_created desc limit ?", (s["id"], lines * 3)).fetchall()
            picked = []
            for r in reversed(rows):
                m, p = json.loads(r["md"]), json.loads(r["pd"])
                if p.get("type") != "text":
                    continue
                text = (p.get("text") or "").strip().replace("\n", " ")
                if not text:
                    continue
                picked.append(f"{m.get('role', '?')}: {text[:200]}")
                if len(picked) >= lines:
                    break
            if picked:
                out.append({"source": "opencode", "when": s["title"], "project": s["directory"], "lines": picked})
        return out
    finally:
        con.close()


def read_tail(path, limit=262_144):
    """Baca ekor berkas saja. Transkrip bisa puluhan MB; kita hanya butuh baris terakhir."""
    try:
        size = path.stat().st_size
        with path.open("rb") as f:
            if size > limit:
                f.seek(size - limit)
                f.readline()  # buang baris pertama yang mungkin terpotong
            return f.read().decode("utf-8", errors="ignore")
    except OSError:
        return ""


def claude_texts(root, project="", sessions=2, lines=8):
    """Ambil potongan teks dari transkrip JSONL Claude Code."""
    root = Path(root)
    if not root.exists():
        return []
    files = sorted(root.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for f in files:
        if project:
            needle = json.dumps(project.rstrip("/"))
            if needle not in str(f) and needle not in read_tail(f, 8192):
                continue
        rows = []
        for line in read_tail(f).splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = ev.get("message") or {}
            role = msg.get("role") or ev.get("type")
            content = msg.get("content")
            text = ""
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                text = " ".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")
            text = text.strip().replace("\n", " ")
            if role in ("user", "assistant") and text:
                rows.append(f"{role}: {text[:200]}")
        if rows:
            out.append({"source": "claude-code", "when": f.stem, "project": f.parent.name, "lines": rows[-lines:]})
        if len(out) >= sessions:
            break
    return out


def digest(items):
    if not items:
        return ""
    out = []
    for it in items:
        out.append(f"[{it['source']}] {it['when']}")
        out.extend(f"  {x}" for x in it["lines"])
    return "\n".join(out)


def recall(project="", sessions=2, lines=8):
    return (opencode_texts(OPENCODE_DB, project, sessions, lines)
            + claude_texts(CLAUDE_DIR, project, sessions, lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="recall")
    ap.add_argument("--project", default=os.getcwd())
    ap.add_argument("--sessions", type=int, default=2)
    ap.add_argument("--lines", type=int, default=8)
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.cmd == "sources":
        print(f"opencode: {OPENCODE_DB} {'ada' if OPENCODE_DB.exists() else 'tidak ada'}")
        print(f"claude  : {CLAUDE_DIR} {'ada' if CLAUDE_DIR.exists() else 'tidak ada'}")
        return
    if a.cmd != "recall":
        sys.exit(__doc__)

    items = recall(a.project, a.sessions, a.lines)
    text = digest(items)
    if a.json:
        print(json.dumps(items, ensure_ascii=False, indent=1))
        return
    print(text or "Tidak ada transkrip lokal untuk folder ini.")
    if a.save and text:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import memory
        nid = memory.put(memory.connect(), text[:2000], title=f"Session digest: {Path(a.project).name}",
                         project=Path(a.project).name, tags="transcript,session", source="transcript")
        print(f"\ntersimpan #{nid}" if nid else "\nsudah ada, dilewati")


if __name__ == "__main__":
    main()
