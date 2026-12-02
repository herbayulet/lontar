"""Tes penyiapan Ollama. usage: python3 -I harness/test_setup.py"""
import importlib.util, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
spec = importlib.util.spec_from_file_location("setup_under_test", HERE / "setup.py")
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


def main():
    assert setup.pick(["qwen3:4b", "llama3:8b"], "llama3.1:8b").startswith("llama")
    assert setup.pick([], "x") == ""
    data = json.loads(setup.snippet("qwen3:4b"))
    assert data["provider"]["ollama"]["models"]["qwen3:4b"]
    assert data["provider"]["ollama"]["options"]["baseURL"].endswith("/v1")

    r = subprocess.run([sys.executable, "-I", str(HERE / "setup.py"), "--json"],
                       text=True, capture_output=True)
    assert r.returncode == 0, r.stderr
    rep = json.loads(r.stdout)
    assert rep["ram_gb"] > 0 and "saran" in rep and "dipakai" in rep
    print("selftest setup lulus")


if __name__ == "__main__":
    main()
