"""Demo 20 detik: tugas gagal, pemeriksa jalan, tugas jadi hijau.

usage:
  python3 harness/demo.py [--fast]

Tidak menyentuh data aslimu. Semua berjalan di folder sementara dan basis data
sementara, jadi aman dijalankan kapan saja, di Linux, macOS, atau Windows.
"""
import argparse, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def say(text, color=""):
    codes = {"green": "\033[32m", "red": "\033[31m", "dim": "\033[2m", "bold": "\033[1m"}
    end = "\033[0m" if color else ""
    print(f"{codes.get(color, '')}{text}{end}")


def step(n, text, pause):
    say(f"\n[{n}] {text}", "bold")
    time.sleep(pause)


MASK = []


def run(args, env, cwd, expect=0):
    r = subprocess.run([sys.executable, "-I", str(HERE / args[0])] + args[1:],
                       env=env, cwd=cwd, text=True, capture_output=True)
    out = (r.stdout + r.stderr).strip()
    for real, shown in MASK:
        out = out.replace(real, shown)
    ok = (r.returncode == 0) == (expect == 0)
    say(out if out else "(tanpa keluaran)", "dim" if ok else "red")
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    pause = 0 if a.fast else 0.7

    with tempfile.TemporaryDirectory() as d:
        home = Path(d) / "home"
        proj = Path(d) / "project"
        proj.mkdir()
        env = dict(os.environ, AGENT_HARNESS_HOME=str(home))
        MASK[:] = [(str(home), "~/.lontar"), (str(proj), "~/demo/project")]
        (proj / "check.py").write_text(
            "import pathlib, sys\n"
            "ok = pathlib.Path('report.txt').exists()\n"
            "print('report.txt found' if ok else 'report.txt missing')\n"
            "sys.exit(0 if ok else 1)\n",
            encoding="utf-8")

        say("LONTAR: a task is done only when its check passes", "bold")
        time.sleep(pause)

        step(1, "Create a task with a machine check", pause)
        run(["tasks.py", "add", "Ship the client report", "--check",
             f'"{sys.executable}" check.py', "--project", "."], env, proj)

        step(2, "Run the check. It fails, so the task stays open", pause)
        run(["tasks.py", "check", "--project", "."], env, proj, expect=1)

        step(3, "Report is red", pause)
        run(["tasks.py", "report", "--project", "."], env, proj, expect=1)

        step(4, "Do the actual work: create report.txt", pause)
        (proj / "report.txt").write_text("done\n", encoding="utf-8")
        say("report.txt created", "green")

        step(5, "Run the check again", pause)
        run(["tasks.py", "check", "--project", "."], env, proj)

        step(6, "Report is green", pause)
        run(["tasks.py", "report", "--project", "."], env, proj)

        step(7, "Save one short note, then find it", pause)
        run(["memory.py", "add", "Decision: ship the report on Tuesday", "--project", "demo",
             "--visibility", "public"], env, proj)
        run(["memory.py", "search", "Tuesday"], env, proj)

        say("\nThat is the loop: claim, check, prove, remember.", "green")
        say("Full docs: README.md | Tasks: tasks.py | Memory: memory.py", "dim")


if __name__ == "__main__":
    main()
