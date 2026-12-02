"""Tes saran model lokal. usage: python3 -I harness/test_local.py"""
import importlib.util, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
spec = importlib.util.spec_from_file_location("local_under_test", HERE / "local.py")
loc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loc)


def main():
    assert loc.recommend(8, 0)["contoh"] == "llama3.2:3b"
    assert loc.recommend(16, 0)["contoh"] == "llama3.1:8b"
    assert loc.recommend(32, 0)["contoh"] == "qwen3:14b"
    assert loc.recommend(64, 0)["contoh"] == "qwen3:32b"
    assert loc.recommend(16, 24)["contoh_moe"] == "qwen3:30b-a3b"
    assert "VRAM" not in loc.estimate(16, 0) or "CPU" in loc.estimate(16, 0)

    r = subprocess.run([sys.executable, "-I", str(HERE / "local.py"), "--json"],
                       text=True, capture_output=True)
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    for k in ("os", "ram_gb", "vram_gb", "saran", "kecepatan"):
        assert k in data, data
    print("selftest lokal lulus")


if __name__ == "__main__":
    main()
