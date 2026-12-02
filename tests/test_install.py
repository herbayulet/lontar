"""Tes pemasang Claude Desktop. usage: python3 -I harness/test_install.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
INSTALL = str(HERE / "install.py")


def run(args):
    return subprocess.run([sys.executable, "-I", INSTALL] + args, text=True, capture_output=True)


def setup_entry_for_test():
    import importlib.util
    spec = importlib.util.spec_from_file_location("install_under_test", HERE / "install.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.server_entry()


def main():
    with tempfile.TemporaryDirectory() as d:
        cfg = Path(d)
        r = run(["--check", "--dir", str(cfg)])
        assert r.returncode == 1, r.stdout

        # konfigurasi lama harus dipertahankan
        p = cfg / "claude_desktop_config.json"
        p.write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}}), encoding="utf-8")
        r = run(["--claude", "--dir", str(cfg)])
        assert r.returncode == 0, r.stderr
        data = json.loads(p.read_text(encoding="utf-8"))
        assert "other" in data["mcpServers"] and "lontar" in data["mcpServers"], data
        assert list(cfg.glob("*.bak-*")), "cadangan tidak dibuat"

        # jalankan dua kali tetap satu entri
        run(["--claude", "--dir", str(cfg)])
        data = json.loads(p.read_text(encoding="utf-8"))
        assert len([k for k in data["mcpServers"] if k == "lontar"]) == 1

        r = run(["--check", "--dir", str(cfg)])
        assert r.returncode == 0 and "SIAP" in r.stdout, r.stdout

        r = run(["--uninstall", "--dir", str(cfg)])
        data = json.loads(p.read_text(encoding="utf-8"))
        assert "lontar" not in data["mcpServers"] and "other" in data["mcpServers"], data

        # mode biner: perintah harus memakai biner itu sendiri
        sys.frozen = True
        try:
            assert setup_entry_for_test()["args"] == ["serve"]
        finally:
            del sys.frozen
    print("selftest install lulus")


if __name__ == "__main__":
    main()
