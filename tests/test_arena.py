"""Tes arena tanpa memanggil model. usage: python3 -I harness/test_arena.py"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
spec = importlib.util.spec_from_file_location("arena_under_test", HERE / "arena.py")
arena = importlib.util.module_from_spec(spec)
spec.loader.exec_module(arena)


def main():
    base = {"pass": 0.50, "tokens": 900}
    ours = {"pass": 0.90, "tokens": 800}
    opp_weak = {"pass": 0.70, "tokens": 850}
    opp_strong = {"pass": 0.95, "tokens": 700}
    opp_equal_cheaper = {"pass": 0.90, "tokens": 700}

    assert arena.verdict(ours, base) == ("menang", arena.verdict(ours, base)[1])
    assert arena.verdict(ours, base, opp_weak)[0] == "menang"
    assert arena.verdict(ours, base, opp_strong)[0] == "kalah"
    assert arena.verdict(ours, base, opp_equal_cheaper)[0] == "kalah"

    # sama-sama sempurna, token lebih boros: seri hanya kalau token sama
    p = {"pass": 1.0, "tokens": 500}
    q = {"pass": 1.0, "tokens": 600}
    assert arena.verdict(p, p)[0] == "seri"
    assert arena.verdict(q, p)[0] == "seri"

    # kenaikan terlalu kecil
    small = {"pass": 0.52, "tokens": 900}
    assert arena.verdict(small, base, min_gain=0.1)[0] == "kalah"

    assert arena.summarise([{"pass": 1.0, "tokens": 10}, {"pass": 0.0, "tokens": 30}]) == \
        {"pass": 0.5, "tokens": 20, "n": 2}
    print("selftest arena lulus")


if __name__ == "__main__":
    main()
