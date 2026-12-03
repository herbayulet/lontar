"""Tes daftar tugas. usage: python3 -I harness/test_tasks.py"""
import os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
TASKS = str(HERE / "tasks.py")


def run(args, cwd, env, ok=True):
    r = subprocess.run([sys.executable, "-I", TASKS] + args, cwd=cwd, env=env,
                       text=True, capture_output=True)
    if ok is not None and (r.returncode == 0) != ok:
        raise AssertionError(f"{args} keluar {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r


def main():
    with tempfile.TemporaryDirectory() as d:
        home = Path(d) / "home"
        proj = Path(d) / "proj"
        proj.mkdir()
        env = dict(os.environ, AGENT_HARNESS_HOME=str(home))

        run(["add", "Buat berkas hasil", "--check", "test -f hasil.txt"], proj, env)
        run(["add", "Rapat klien", "--manual"], proj, env)

        r = run(["check"], proj, env, ok=False)
        assert "FAILED" in r.stdout, r.stdout

        r = run(["done", "1"], proj, env, ok=False)
        assert "has not passed" in r.stderr, r.stderr

        (proj / "hasil.txt").write_text("ok", encoding="utf-8")
        r = run(["done", "1"], proj, env, ok=True)
        assert "done" in r.stdout, r.stdout

        run(["done", "2"], proj, env, ok=True)
        r = run(["report"], proj, env, ok=True)
        assert "2 clean" in r.stdout, r.stdout

        # tugas ketiga: belum selesai, report harus gagal
        run(["add", "Belum dikerjakan", "--manual"], proj, env)
        r = run(["report"], proj, env, ok=False)
        assert "1 open" in r.stdout, r.stdout

        # selesai paksa dicatat terpisah
        run(["done", "3", "--force", "--note", "mepet deadline"], proj, env, ok=True)
        r = run(["report"], proj, env, ok=False)
        assert "1 forced" in r.stdout, r.stdout

        # bukti basi: file berubah setelah check lulus
        proj2 = Path(d) / "proj2"
        proj2.mkdir()
        run(["add", "Hasil ada", "--check", "test -f out.txt"], proj2, env)
        (proj2 / "out.txt").write_text("ok", encoding="utf-8")
        run(["check"], proj2, env)
        r = run(["report"], proj2, env, ok=True)
        assert "0 stale" in r.stdout, r.stdout
        (proj2 / "lain.txt").write_text("ubah", encoding="utf-8")
        r = run(["report"], proj2, env, ok=False)
        assert "1 stale" in r.stdout and "stale" in r.stdout, r.stdout
        r = run(["list"], proj2, env)
        assert "[stale]" in r.stdout, r.stdout
        run(["check"], proj2, env)
        r = run(["report"], proj2, env, ok=True)
        assert "0 stale" in r.stdout, r.stdout
    print("selftest tugas lulus")


if __name__ == "__main__":
    main()
