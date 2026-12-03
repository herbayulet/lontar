"""Tes batas keamanan dan data. usage: python3 -I tests/test_security.py"""
import importlib.util, json, os, sqlite3, stat, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"


def load(name, home):
    os.environ["AGENT_HARNESS_HOME"] = str(home)
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name.split('_')[0]}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        home = d / "home"

        # --- memori: permission, capture opt-out, batas baris
        mem = load("memory_under_test", home)
        con = mem.connect()
        if os.name != "nt":
            assert stat.S_IMODE(home.stat().st_mode) == 0o700, oct(home.stat().st_mode)
            assert stat.S_IMODE((home / "memory.db").stat().st_mode) == 0o600, oct((home / "memory.db").stat().st_mode)

        os.environ["LONTAR_CAPTURE"] = "0"
        assert mem.capture_prompt(con, "rahasia") is None, "capture opt-out gagal"
        del os.environ["LONTAR_CAPTURE"]
        assert mem.capture_prompt(con, "  ") is None
        for i in range(6):
            mem.capture_prompt(con, f"prompt {i}", keep=3)
        n = con.execute("select count(*) from prompts").fetchone()[0]
        assert n <= 3, f"prune gagal: {n}"
        mem.capture_prompt(con, "x" * 5000)
        longest = con.execute("select max(length(body)) from prompts").fetchone()[0]
        assert longest <= 2000, longest

        # Rahasia umum disensor sebelum disimpan
        mem.capture_prompt(con, "api_key=supersecret123 token: abcdef123456 "
                               "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig "
                               "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ012345")
        stored = con.execute("select body from prompts order by id desc limit 1").fetchone()[0]
        assert "supersecret123" not in stored and "abcdef123456" not in stored, stored
        assert "ghp_ABCDEF" not in stored and "[REDACTED]" in stored, stored

        # Bukti check juga disensor sebelum masuk traces
        mem.record_trace(con, project="/tmp/p", task_id=1, title="cek",
                         check_cmd="curl -H 'Authorization: Bearer abcdef1234567890'",
                         ok=False, evidence="token=supersecret123")
        tr = con.execute("select * from traces order by id desc limit 1").fetchone()
        assert "supersecret123" not in tr["evidence"], dict(tr)
        assert "abcdef1234567890" not in tr["check_cmd"], dict(tr)

        # Catatan yang ditulis agen juga disensor: rahasia tidak boleh tersimpan.
        mem.put(con, "password=hunter2secret", title="api_key=abcdef123456789")
        note = con.execute("select title, body from notes order by id desc limit 1").fetchone()
        assert "hunter2secret" not in note["body"] and "abcdef123456789" not in note["title"], dict(note)

        # --- privasi ekspor
        mem.put(con, "publik", visibility="public")
        mem.put(con, "privat", visibility="private")
        n_export, md, _ = mem.export(con, d / "exp")
        text = md.read_text(encoding="utf-8")
        assert n_export == 1 and "privat" not in text and "publik" in text

        # Bukti check di penyimpanan tugas ikut disensor, bukan hanya di traces.
        proj = d / "taskproj"
        proj.mkdir()
        (proj / "marker.txt").write_text("ada", encoding="utf-8")
        env = dict(os.environ, AGENT_HARNESS_HOME=str(home))
        run = lambda *a: subprocess.run([sys.executable, str(HERE / "tasks.py"), *a],
                                        cwd=proj, env=env, text=True, capture_output=True)
        assert run("add", "cek rahasia", "--project", str(proj),
                   "--check", "echo token=supersecret999").returncode == 0
        assert run("check", "--project", str(proj)).returncode == 0
        saved = json.loads(next((home / "projects").glob("*/tasks.json")).read_text(encoding="utf-8"))
        evidence = saved["tasks"][0]["evidence"]
        assert "supersecret999" not in evidence and "[REDACTED]" in evidence, evidence

        # kueri FTS rusak tidak boleh melempar exception
        assert mem.search(con, '"tidak seimbang') == []
        assert mem.search(con, "*") == []

        # unicode utuh sampai keluar
        assert mem.put(con, "emoji 🚀 dan aksen ñ", title="Unicode 🚀", visibility="public")
        got = mem.search(con, "Unicode")[0]
        assert "🚀" in got["title"] and "ñ" in got["body"]
        con.close()

        # --- indeks: berkas sensitif dan folder agen tidak masuk
        proj = load("project_under_test", home)
        p = d / "proj"
        (p / ".claude").mkdir(parents=True)
        (p / ".claude" / "settings.md").write_text("# rahasia agen\n", encoding="utf-8")
        (p / "app.py").write_text("def ok():\n    pass\n", encoding="utf-8")
        (p / ".env").write_text("TOKEN=abc\n", encoding="utf-8")
        (p / "server.pem").write_text("private\n", encoding="utf-8")
        (p / "big.txt").write_text("x" * 10, encoding="utf-8")
        outside = d / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("token=LUAR\n", encoding="utf-8")
        have_link = True
        try:
            (p / "link.txt").symlink_to(outside / "secret.txt")
        except OSError:
            have_link = False
        proj.index(p, force=True, quiet=True)
        pc = proj.connect(p)
        rows = {r["path"] for r in pc.execute("select path from files")}
        pc.close()
        assert "app.py" in rows
        assert ".env" not in rows and "server.pem" not in rows, rows
        if have_link:
            assert "link.txt" not in rows, "symlink bocor ke luar folder"
        assert not any(x.startswith(".claude/") for x in rows), rows

        # --- allow: proyek tetangga dengan awalan sama ditolak
        proj.allow(p)
        assert proj.allowed(p), "proyek sendiri harus boleh"
        assert not proj.allowed(str(p) + "2"), "prefiks tetangga bocor"
        allow_file = home / "allow.txt"
        if os.name != "nt":
            assert stat.S_IMODE(allow_file.stat().st_mode) & 0o077 == 0, oct(allow_file.stat().st_mode)

        # --- transkrip: proyek mirip tidak tercampur
        tr = load("transcripts_under_test", home)
        claude = d / "claude"
        for name, cwd, msg in (("a", "/tmp/app", "milik app"), ("b", "/tmp/app2", "milik app2")):
            f = claude / name / "s.jsonl"
            f.parent.mkdir(parents=True)
            f.write_text(json.dumps({"type": "user", "cwd": cwd,
                                     "message": {"role": "user", "content": msg}}), encoding="utf-8")
        rows = tr.claude_texts(claude, "/tmp/app", 5, 5)
        joined = tr.digest(rows)
        assert "milik app" in joined and "app2" not in joined, joined

    print("selftest keamanan lulus")


if __name__ == "__main__":
    main()
