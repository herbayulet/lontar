"""Tes gerbang promosi optimizer. usage: python3 -I tests/test_optimize.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
OPT = str(HERE / "optimize.py")


def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "skill.md").write_text("Jawab singkat.", encoding="utf-8")
        (d / "tasks.json").write_text(json.dumps({
            "tasks": [{"id": "t1", "prompt": "contoh", "expect": ["ok"]}],
            "validation": [{"id": "v1", "prompt": "contoh lain", "expect": ["ok"]}],
        }), encoding="utf-8")
        (d / "agent.py").write_text(
            "import os\n"
            "print('ok' if 'TAMBAHAN' in os.environ.get('COACH_PROMPT','') else 'tidak')\n",
            encoding="utf-8")
        (d / "opt_good.py").write_text(
            "import json,sys\n"
            "d=json.load(sys.stdin)\n"
            "print(d['skill'] + '\\nTAMBAHAN: selalu jawab ok')\n",
            encoding="utf-8")
        (d / "opt_bad.py").write_text(
            "import json,sys\n"
            "d=json.load(sys.stdin)\n"
            "print(d['skill'])\n",
            encoding="utf-8")

        base = [sys.executable, "-I", OPT, "--skill", str(d / "skill.md"),
                "--tasks", str(d / "tasks.json"), "--cwd", str(d),
                "--cmd", f"{sys.executable} agent.py"]

        r = subprocess.run(base + ["--optimizer-cmd", f"{sys.executable} opt_good.py",
                                   "--out", str(d / "good")],
                           text=True, capture_output=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert (d / "good" / "skill.best.md").exists(), r.stdout
        rep = json.loads((d / "good" / "result.json").read_text(encoding="utf-8"))
        assert rep["promoted"] and rep["gain"] >= 0.05, rep

        r = subprocess.run(base + ["--optimizer-cmd", f"{sys.executable} opt_bad.py",
                                   "--out", str(d / "bad")],
                           text=True, capture_output=True)
        assert r.returncode == 1, r.stdout + r.stderr
        assert not (d / "bad" / "skill.best.md").exists()
        rep = json.loads((d / "bad" / "result.json").read_text(encoding="utf-8"))
        assert not rep["promoted"], rep
    print("selftest optimizer lulus")


if __name__ == "__main__":
    main()
