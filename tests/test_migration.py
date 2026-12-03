"""Tes migrasi skema. usage: python3 -I tests/test_migration.py"""
import importlib.util, os, sqlite3, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"


def load():
    spec = importlib.util.spec_from_file_location("memory_migration", HERE / "memory.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        os.environ["AGENT_HARNESS_HOME"] = str(d)
        mem = load()
        db = d / "memory.db"

        # Database versi lama: prompts tanpa kolom redacted, user_version 1
        con = sqlite3.connect(db)
        con.executescript("""
        CREATE TABLE prompts (
          id INTEGER PRIMARY KEY, session TEXT NOT NULL DEFAULT '', client TEXT NOT NULL DEFAULT '',
          project TEXT NOT NULL DEFAULT '', body TEXT NOT NULL, content_hash TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL);
        """)
        con.execute("insert into prompts(session,client,project,body,content_hash,created_at)"
                    " values('s','c','p','prompt lama','x','2026-01-01')")
        con.execute("PRAGMA user_version = 1")
        con.commit()
        con.close()

        con = mem.connect(db)
        version = con.execute("PRAGMA user_version").fetchone()[0]
        cols = {r[1] for r in con.execute("PRAGMA table_info(prompts)")}
        assert version == mem.SCHEMA_VERSION, version
        assert "redacted" in cols, cols
        assert con.execute("select body from prompts").fetchone()[0] == "prompt lama"

        mem.capture_prompt(con, "token=rahasia123")
        row = con.execute("select body, redacted from prompts order by id desc limit 1").fetchone()
        assert row["redacted"] == 1 and "rahasia123" not in row["body"], dict(row)
        con.close()

        backups = list(d.glob("memory.db.bak-*"))
        assert len(backups) == 1, backups

        # Koneksi berikutnya tidak membuat cadangan baru
        con = mem.connect(db)
        con.close()
        assert len(list(d.glob("memory.db.bak-*"))) == 1

        # Database baru langsung versi terbaru dan tanpa cadangan
        fresh = d / "fresh.db"
        con = mem.connect(fresh)
        assert con.execute("PRAGMA user_version").fetchone()[0] == mem.SCHEMA_VERSION
        con.close()
        assert not list(d.glob("fresh.db.bak-*"))
    print("selftest migrasi lulus")


if __name__ == "__main__":
    main()
