"""Tes jaringan saraf kecil di src/learn.py. usage: python3 -I tests/test_learn.py"""
import os, subprocess, sys, tempfile
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))
LEARN = str(SRC / "learn.py")

import learn  # noqa: E402


def synthetic(n=200):
    """Skill 'good' lulus ~90%, skill 'bad' lulus ~10%. Label seimbang keseluruhan."""
    rows = []
    for i in range(n):
        good = i % 2 == 0
        rows.append({
            "agent": "producer" if i % 3 else "reviewer",
            "model": "m1" if i % 2 else "m2",
            "skill": "good" if good else "bad",
            "title": f"task {i % 7}",
            "check_cmd": "test -f out.txt" if i % 5 else "",
            "ok": 1 if (good != (i % 10 == 0)) else 0,
        })
    return rows


def test_signal():
    rows = synthetic()
    res = learn.evaluate(rows)
    assert res["acc"] > 0.75, res
    assert res["acc"] > res["baseline"] + 0.15, res
    assert res["brier"] < 0.25, res


def test_deterministic():
    rows = synthetic(120)
    a = learn.fit(rows)
    b = learn.fit(rows)
    probe = {"agent": "producer", "model": "m1", "skill": "good", "title": "task 1"}
    assert abs(learn.predict_proba(a, probe) - learn.predict_proba(b, probe)) < 1e-12
    assert learn.predict_proba(a, probe) > learn.predict_proba(a, dict(probe, skill="bad"))


def test_roundtrip():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "learn.json"
        model = learn.fit(synthetic(60))
        learn.save(model, path)
        back = learn.load(path)
        probe = {"agent": "producer", "model": "m1", "skill": "good", "title": "task 3"}
        assert abs(learn.predict_proba(model, probe) - learn.predict_proba(back, probe)) < 1e-12
        assert learn.load(Path(d) / "missing.json") is None


def test_refuses_thin_data():
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, AGENT_HARNESS_HOME=str(Path(d) / "home"))
        r = subprocess.run([sys.executable, "-I", LEARN, "train"], env=env,
                           text=True, capture_output=True)
        assert r.returncode == 1, r.stdout
        assert "butuh minimal" in r.stdout, r.stdout
        r = subprocess.run([sys.executable, "-I", LEARN, "info"], env=env,
                           text=True, capture_output=True)
        assert r.returncode == 0, r.stderr
        assert "belum ada model" in r.stdout, r.stdout


def test_empty_fit_raises():
    try:
        learn.fit([])
    except ValueError:
        return
    raise AssertionError("fit([]) harus menolak")


def main():
    test_signal()
    test_deterministic()
    test_roundtrip()
    test_refuses_thin_data()
    test_empty_fit_raises()
    print("ok")


if __name__ == "__main__":
    main()
