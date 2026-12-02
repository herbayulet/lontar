"""Tes pembaca transkrip. usage: python3 -I tests/test_transcripts.py"""
import importlib.util, json, sqlite3, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
spec = importlib.util.spec_from_file_location("tr", HERE / "transcripts.py")
tr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)


def make_db(path):
    c = sqlite3.connect(path)
    c.executescript("""
    CREATE TABLE session(id TEXT, directory TEXT, title TEXT, time_updated INTEGER);
    CREATE TABLE message(id TEXT, session_id TEXT, data TEXT);
    CREATE TABLE part(id TEXT, session_id TEXT, message_id TEXT, data TEXT, time_created INTEGER);
    """)
    c.execute("insert into session values('s1','/tmp/proj','Title',2)")
    c.execute("insert into message values('m1','s1',?)", (json.dumps({"role": "user"}),))
    c.execute("insert into message values('m2','s1',?)", (json.dumps({"role": "assistant"}),))
    c.execute("insert into part values('p1','s1','m1',?,1)", (json.dumps({"type": "text", "text": "halo"}),))
    c.execute("insert into part values('p2','s1','m2',?,2)", (json.dumps({"type": "text", "text": "hai juga"}),))
    c.commit()
    c.close()


def main():
    with tempfile.TemporaryDirectory() as d:
        db = Path(d) / "opencode.db"
        make_db(db)
        rows = tr.opencode_texts(db, "/tmp/proj", 1, 5)
        assert rows and rows[0]["lines"] == ["user: halo", "assistant: hai juga"], rows

        claude = Path(d) / "projects" / "p" / "s.jsonl"
        claude.parent.mkdir(parents=True)
        claude.write_text("\n".join([
            json.dumps({"type": "user", "message": {"role": "user", "content": "apa kabar"}}),
            json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "baik"}]}}),
        ]), encoding="utf-8")
        rows2 = tr.claude_texts(claude.parent.parent, "", 1, 5)
        assert rows2 and "user: apa kabar" in rows2[0]["lines"], rows2

        text = tr.digest(rows + rows2)
        assert "[opencode]" in text and "[claude-code]" in text
    print("selftest transkrip lulus")


if __name__ == "__main__":
    main()
