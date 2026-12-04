"""Tes bundel .mcpb: manifest sah, versi ikut package.json, zip bisa dibuka Claude.

usage: python3 -I tests/test_mcpb.py
"""
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "packaging" / "mcpb" / "manifest.json"
BUILD = ROOT / "packaging" / "build_mcpb.py"


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    version = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]

    assert manifest["manifest_version"] == "0.3", manifest["manifest_version"]
    assert manifest["version"] == version, (manifest["version"], version)
    for key in ("name", "description", "author"):
        assert manifest.get(key), key

    server = manifest["server"]
    assert server["type"] == "binary", server["type"]
    assert server["entry_point"] == "server/lontar.exe", server["entry_point"]
    assert server["mcp_config"]["command"].endswith("/server/lontar"), server["mcp_config"]
    assert server["mcp_config"]["args"] == ["serve"], server["mcp_config"]
    assert manifest["compatibility"]["platforms"] == ["win32"], manifest["compatibility"]

    # Biner tiruan: zip harus berisi manifest di root dan exe di entry_point.
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "lontar-windows.exe"
        exe.write_bytes(b"MZ fake")
        out = Path(d) / "lontar-windows.mcpb"
        r = subprocess.run([sys.executable, "-I", str(BUILD), "--exe", str(exe), "--out", str(out)],
                           text=True, capture_output=True)
        assert r.returncode == 0, r.stderr
        with zipfile.ZipFile(out) as z:
            assert sorted(z.namelist()) == ["manifest.json", "server/lontar.exe"], z.namelist()
            assert json.loads(z.read("manifest.json"))["server"]["entry_point"] == "server/lontar.exe"
            assert z.read("server/lontar.exe") == b"MZ fake"

    print("selftest mcpb lulus")


if __name__ == "__main__":
    main()
