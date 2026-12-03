"""Tes pemasang klien. usage: python3 -I tests/test_install.py"""
import json, os, subprocess, sys, tempfile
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
        os.environ["CLAUDE_CONFIG"] = str(cfg / "claude.json")
        os.environ["CLAUDE_SETTINGS"] = str(cfg / "claude-settings.json")
        os.environ["CURSOR_CONFIG"] = str(cfg / "cursor" / "mcp.json")
        os.environ["GEMINI_CONFIG"] = str(cfg / "gemini" / "settings.json")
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

        # Klien JSON lain: Claude Code, Cursor, Gemini CLI
        existing = Path(d) / "claude.json"
        existing.write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}, "keep": 1}), encoding="utf-8")
        for flag, path in (("--claude-code", existing),
                           ("--cursor", Path(os.environ["CURSOR_CONFIG"])),
                           ("--gemini", Path(os.environ["GEMINI_CONFIG"]))):
            r = run([flag])
            assert r.returncode == 0, (flag, r.stderr)
            run([flag])
            data = json.loads(path.read_text(encoding="utf-8"))
            assert "lontar" in data["mcpServers"], (flag, data)
            assert len([k for k in data["mcpServers"] if k == "lontar"]) == 1
        data = json.loads(existing.read_text(encoding="utf-8"))
        assert "other" in data["mcpServers"] and data["keep"] == 1, "config lama rusak"

        cs = json.loads(Path(os.environ["CLAUDE_SETTINGS"]).read_text(encoding="utf-8"))
        assert len(cs["hooks"]["UserPromptSubmit"]) == 1, cs
        assert "hook --client claude-code" in json.dumps(cs), cs
        gs = json.loads(Path(os.environ["GEMINI_CONFIG"]).read_text(encoding="utf-8"))
        assert "BeforeAgent" in gs["hooks"] and "hook --client gemini" in json.dumps(gs), gs

        r = run(["--check", "--dir", str(cfg)])
        assert r.returncode == 0 and r.stdout.count("SIAP") >= 3, r.stdout

        r = run(["--uninstall", "--dir", str(cfg)])
        assert r.returncode == 0, r.stderr
        for path in (existing, Path(os.environ["CURSOR_CONFIG"]), Path(os.environ["GEMINI_CONFIG"])):
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                assert "lontar" not in (data.get("mcpServers") or {}), path
        for path in (Path(os.environ["CLAUDE_SETTINGS"]), Path(os.environ["GEMINI_CONFIG"])):
            if path.exists():
                assert "hook --client" not in path.read_text(encoding="utf-8"), path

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
