"""Bungkus satu biner Windows jadi .mcpb untuk Claude Desktop.

usage: python packaging/build_mcpb.py --exe lontar-windows.exe --out lontar-windows.mcpb
"""
import argparse
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "mcpb" / "manifest.json"


def build(exe, out):
    exe, out = Path(exe), Path(out)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(MANIFEST, "manifest.json")
        z.write(exe, manifest["server"]["entry_point"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--out", default="lontar-windows.mcpb")
    a = ap.parse_args()
    print(build(a.exe, a.out))


if __name__ == "__main__":
    main()
