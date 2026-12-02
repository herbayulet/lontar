"""Tes satu pintu masuk. usage: python3 -I harness/test_cli.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"


def run(args, cwd=None):
    return subprocess.run([sys.executable, "-I", str(HERE / "lontar.py")] + args,
                          text=True, capture_output=True, cwd=cwd)


def main():
    r = run(["--help"])
    assert r.returncode == 0 and "serve" in r.stdout, r.stdout

    r = run(["local", "--json"])
    assert r.returncode == 0 and json.loads(r.stdout)["ram_gb"] > 0, r.stdout

    with tempfile.TemporaryDirectory() as d:
        r = run(["tasks", "list", "--project", d])
        assert r.returncode == 0 and "no tasks yet" in r.stdout, r.stdout

    r = run(["tidakada"])
    assert r.returncode == 1 and "tidak dikenal" in r.stdout
    print("selftest cli lulus")


if __name__ == "__main__":
    main()
