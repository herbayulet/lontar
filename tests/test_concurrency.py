"""Tes tulis bersamaan ke satu database. usage: python3 -I tests/test_concurrency.py"""
import os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
MEM = str(HERE / "memory.py")


def main():
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, AGENT_HARNESS_HOME=str(Path(d) / "home"))
        procs = []
        for w in range(4):
            for i in range(5):
                procs.append(subprocess.Popen(
                    [sys.executable, "-I", MEM, "add", f"catatan {w}-{i}", "--project", "konkuren"],
                    env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
            # prompt capture ikut menulis ke database yang sama
            procs.append(subprocess.Popen(
                [sys.executable, "-I", MEM, "prompt", f"prompt dari worker {w}", "--project", "konkuren"],
                env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE))

        errors = []
        for p in procs:
            out, err = p.communicate(timeout=120)
            if p.returncode != 0:
                errors.append((p.args[-1], p.returncode, err.strip()[-300:]))
        assert not errors, errors[:3]

        stats = subprocess.run([sys.executable, "-I", MEM, "stats"], env=env,
                               text=True, capture_output=True, timeout=60)
        text = stats.stdout
        assert "20 notes" in text, text
        assert "4 prompts" in text, text
    print("selftest konkurensi lulus")


if __name__ == "__main__":
    main()
