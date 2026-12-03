"""Tes jejak hasil tugas. usage: python3 -I tests/test_traces.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
TASKS = str(HERE / "tasks.py")
TRACES = str(HERE / "traces.py")


def run(args, cwd, env, ok=True):
    r = subprocess.run([sys.executable, "-I"] + args, cwd=cwd, env=env,
                       text=True, capture_output=True)
    if ok is not None and (r.returncode == 0) != ok:
        raise AssertionError(f"{args} -> {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r


def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        env = dict(os.environ, AGENT_HARNESS_HOME=str(d / "home"))
        proj = d / "proj"
        proj.mkdir()

        run([TASKS, "add", "Berkas hasil ada", "--check", "test -f hasil.txt",
             "--agent", "producer", "--model", "test-model", "--skill", "playbook"], proj, env)

        r = run([TASKS, "check"], proj, env, ok=False)
        assert "FAILED" in r.stdout, r.stdout

        r = run([TRACES, "list", "--project", str(proj), "--only", "fail"], proj, env)
        assert "FAIL" in r.stdout and "producer" in r.stdout, r.stdout

        (proj / "hasil.txt").write_text("ok", encoding="utf-8")
        run([TASKS, "check"], proj, env)

        out = d / "dataset.jsonl"
        r = run([TRACES, "export", "--project", str(proj), "--out", str(out)], proj, env)
        assert "2 traces" in r.stdout, r.stdout
        rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
        assert [x["ok"] for x in rows] == [False, True], rows
        assert rows[0]["agent"] == "producer" and rows[0]["skill"] == "playbook", rows[0]

        r = run([TRACES, "stats", "--project", str(proj)], proj, env)
        assert "1 pass" in r.stdout and "1 fail" in r.stdout, r.stdout
    print("selftest jejak lulus")


if __name__ == "__main__":
    main()
