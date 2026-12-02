"""Tes dashboard. usage: python3 -I harness/test_dashboard.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"


def main():
    with tempfile.TemporaryDirectory() as d:
        home = Path(d) / "home"
        env = dict(os.environ, AGENT_HARNESS_HOME=str(home))
        subprocess.run([sys.executable, "-I", str(HERE / "memory.py"), "add",
                        "Catatan <script>alert(1)</script>", "--project", "demo"],
                       env=env, check=True, text=True, capture_output=True)
        proj = home / "projects" / "demo-abc123"
        proj.mkdir(parents=True)
        (proj / "tasks.json").write_text(json.dumps({"tasks": [
            {"id": 1, "title": "Tugas <b>serius</b>", "status": "done", "evidence": "lulus", "note": ""},
            {"id": 2, "title": "Belum", "status": "todo", "evidence": "", "note": ""}]}), encoding="utf-8")

        out = Path(d) / "dash.html"
        r = subprocess.run([sys.executable, "-I", str(HERE / "dashboard.py"), "--out", str(out)],
                           env=env, text=True, capture_output=True)
        assert r.returncode == 0, r.stderr
        text = out.read_text(encoding="utf-8")
        assert "Tugas &lt;b&gt;serius&lt;/b&gt;" in text, "judul tugas tidak di-escape"
        assert "<script>alert" not in text, "skrip bocor"
        assert "clean done" in text and "2</b>" in text, text[:200]
        assert "Catatan" in text
    print("selftest dashboard lulus")


if __name__ == "__main__":
    main()
