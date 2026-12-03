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

        # OpenCode: tambah entri MCP dan plugin, lalu lepas lagi
        oc = Path(d) / "opencode"
        oc.mkdir()
        cfg = oc / "opencode.jsonc"
        cfg.write_text('{\n  // catatan: lontar jangan dobel\n  "mcp": {}\n}\n', encoding="utf-8")
        r = run(["--opencode", "--dir", str(oc)])
        assert r.returncode == 0, r.stderr
        r = run(["--opencode", "--dir", str(oc)])
        assert r.returncode == 0, r.stderr
        text = cfg.read_text(encoding="utf-8")
        assert "lontar jangan dobel" in text, "komentar JSONC hilang"
        assert text.count('"lontar": {') == 1, text
        data = json.loads("\n".join(l for l in text.splitlines() if not l.strip().startswith("//")))
        assert "lontar" in data["mcp"], data
        assert (oc / "plugins" / "lontar" / "index.js").exists(), "plugin tidak dipasang"

        r = run(["--uninstall", "--dir", str(oc)])
        assert r.returncode == 0, r.stderr
        data = json.loads("\n".join(l for l in cfg.read_text(encoding="utf-8").splitlines()
                                    if not l.strip().startswith("//")))
        assert "lontar" not in data["mcp"], data
        assert not (oc / "plugins" / "lontar").exists()

        # mode biner: perintah harus memakai biner itu sendiri
        sys.frozen = True
        try:
            assert setup_entry_for_test()["args"] == ["serve"]

            import importlib.util
            spec = importlib.util.spec_from_file_location("install_frozen", HERE / "install.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            frozen_cfg = Path(d) / "opencode-frozen"
            frozen_cfg.mkdir()
            ffile = frozen_cfg / "opencode.jsonc"
            ffile.write_text('{"mcp": {}}\n', encoding="utf-8")
            config, plugin = mod.install_opencode(directory=str(frozen_cfg))
            assert plugin is None, "binary tidak boleh memasang hook yang butuh src"
            data = json.loads(ffile.read_text(encoding="utf-8"))
            assert data["mcp"]["lontar"]["command"] == [sys.executable, "serve"], data
        finally:
            del sys.frozen
    print("selftest install lulus")


if __name__ == "__main__":
    main()
