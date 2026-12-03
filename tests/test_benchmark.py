"""Tes runner benchmark. usage: python3 -I tests/test_benchmark.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RUN = str(HERE / "benchmarks" / "run.py")


def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "agent.py").write_text("print('ok')\n", encoding="utf-8")
        (d / "tasks.json").write_text(json.dumps({
            "test": [
                {"id": "a", "prompt": "apa saja", "expect": ["ok"]},
                {"id": "b", "prompt": "apa saja", "expect": ["tidak-pernah"]},
            ]
        }), encoding="utf-8")

        r = subprocess.run([sys.executable, "-I", RUN,
                            "--tasks", str(d / "tasks.json"),
                            "--cmd", f"{sys.executable} agent.py",
                            "--label", "uji", "--out", str(d / "out"),
                            "--repeats", "2", "--cwd", str(d)],
                           text=True, capture_output=True)
        assert r.returncode == 0, r.stdout + r.stderr
        data = json.loads((d / "out" / "uji.json").read_text(encoding="utf-8"))
        assert data["summary"]["score"] == 0.5, data["summary"]
        assert len(data["runs"]) == 2 and data["runs"][0]["failures"] == ["b"], data["runs"]
        assert data["split"] == "test"
    print("selftest benchmark lulus")


if __name__ == "__main__":
    main()
