"""Tes skrip demo. usage: python3 -I harness/test_demo.py"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
r = subprocess.run([sys.executable, "-I", str(HERE / "demo.py"), "--fast"],
                   text=True, capture_output=True, timeout=300)
assert r.returncode == 0, r.stderr[-500:]
out = r.stdout
assert "passed, marked done" in out, out[-400:]
assert "1 clean, 0 forced, 0 open" in out, out[-400:]
assert "That is the loop" in out, out[-200:]
print("selftest demo lulus")
