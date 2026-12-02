"""Tes pelatih skill tanpa memanggil model. usage: python3 -I harness/test_coach.py"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
spec = importlib.util.spec_from_file_location("coach_under_test", HERE / "coach.py")
coach = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coach)

TRAIN = [{"id": "a", "prompt": "tulis alpha", "expect": ["alpha"]},
         {"id": "b", "prompt": "tulis beta", "expect": ["beta"]}]
VAL = [{"id": "v", "prompt": "tulis gamma", "expect": ["gamma"]}]


def runner(prompt, cwd):
    if "MODE=good" in prompt:
        return "alpha beta gamma", 100
    return "alpha saja", 100


def mutator(prompt):
    return "```markdown\nMODE=good\nSelalu jawab lengkap dan jelas.\n```"


def bad_mutator(prompt):
    return "MODE=bad\nJawab dengan tebakan singkat."


def main():
    assert coach.parse_skill("```markdown\nMODE=good\n```") == "MODE=good"
    assert coach.passes({"expect": ["alpha"]}, "ALPHA beta")
    assert not coach.passes({"expect": ["alpha", "z"]}, "alpha")

    best, hist = coach.optimise(runner, mutator, TRAIN, VAL, "MODE=bad. Jawab singkat.", iters=3, log=lambda *_: None)
    assert best["val"] == 1.0 and best["train"] == 1.0, best
    assert len(hist) == 2 and hist[1]["accepted"], hist

    best2, hist2 = coach.optimise(runner, bad_mutator, TRAIN, VAL, "MODE=bad. Jawab singkat.", iters=1, log=lambda *_: None)
    assert best2["val"] == 0.0 and not hist2[1]["accepted"], hist2

    text = coach.card(best, hist, TRAIN, VAL, 2, 3)
    assert "Skor validasi akhir" in text and "1.00" in text, text[:200]
    print("selftest coach lulus")


if __name__ == "__main__":
    main()
