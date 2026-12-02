"""Pasang Lontar untuk pemakai non-developer: sambungkan Claude Desktop, buat pintasan.

usage:
  python install.py --claude          # sambungkan ke Claude Desktop
  python install.py --launcher        # buat pintasan dashboard di Desktop
  python install.py --claude --launcher
  python install.py --uninstall       # lepas dari Claude Desktop
  python install.py --check           # periksa hasil pemasangan

Tidak butuh admin, tidak menyentuh registry Windows. Konfigurasi lama dicadangkan
sebelum diubah, dan hanya entri "lontar" yang ditambah atau dibuang.
"""
import argparse, json, os, platform, shutil, sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "lontar"


def claude_dir():
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(appdata) / "Claude"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Claude"
    return Path.home() / ".config" / "Claude"


def desktop_dir():
    if sys.platform == "win32":
        user = os.environ.get("USERPROFILE") or str(Path.home())
        return Path(user) / "Desktop"
    if sys.platform == "darwin":
        return Path.home() / "Desktop"
    return Path.home() / "Desktop"


def config_path(directory=None):
    return Path(directory or claude_dir()) / "claude_desktop_config.json"


def server_entry():
    # Saat dibungkus jadi .exe, perintahnya adalah biner itu sendiri, bukan python + skrip.
    if getattr(sys, "frozen", False):
        return {"command": sys.executable, "args": ["serve"]}
    return {"command": sys.executable, "args": [str(HERE / "memory.py"), "serve"]}


def backup(p):
    if p.exists():
        b = p.with_suffix(p.suffix + ".bak-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(p, b)
        return b
    return None


def connect_claude(directory=None, entry=None):
    p = config_path(directory)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            raise SystemExit(f"berkas konfigurasi bukan JSON sah: {p}. Perbaiki atau hapus dulu.")
    servers = data.setdefault("mcpServers", {})
    servers[NAME] = entry or server_entry()
    b = backup(p)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p, b


def disconnect_claude(directory=None):
    p = config_path(directory)
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    if NAME in data.get("mcpServers", {}):
        backup(p)
        del data["mcpServers"][NAME]
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def make_launcher(directory=None):
    d = Path(directory or desktop_dir())
    d.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        f = d / "Lontar.bat"
        f.write_text(f'@echo off\r\n"{sys.executable}" "{HERE / "dashboard.py"}" '
                     f'--out "%TEMP%\\lontar.html"\r\nstart "" "%TEMP%\\lontar.html"\r\n',
                     encoding="utf-8")
    elif sys.platform == "darwin":
        f = d / "Lontar.command"
        f.write_text(f'#!/bin/sh\n"{sys.executable}" "{HERE / "dashboard.py"}" '
                     f'--out /tmp/lontar.html\nopen /tmp/lontar.html\n', encoding="utf-8")
        os.chmod(f, 0o755)
    else:
        f = d / "lontar-dashboard.desktop"
        f.write_text("[Desktop Entry]\nType=Application\nName=Lontar\n"
                     f'Exec="{sys.executable}" "{HERE / "dashboard.py"}" --out /tmp/lontar.html\n'
                     "Terminal=false\n", encoding="utf-8")
        os.chmod(f, 0o755)
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", action="store_true")
    ap.add_argument("--launcher", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dir", default="", help="folder konfigurasi Claude, untuk uji atau lokasi khusus")
    a = ap.parse_args()

    if a.check:
        p = config_path(a.dir)
        ok = p.exists() and NAME in json.loads(p.read_text(encoding="utf-8")).get("mcpServers", {})
        print(("SIAP" if ok else "BELUM terpasang") + f": {p}")
        sys.exit(0 if ok else 1)

    if a.uninstall:
        p = disconnect_claude(a.dir)
        print(f"entri {NAME} dilepas dari {p}" if p else "konfigurasi Claude tidak ditemukan")
        return

    if a.claude:
        p, b = connect_claude(a.dir)
        print(f"Claude Desktop disambungkan: {p}")
        if b:
            print(f"cadangan konfigurasi lama: {b}")
        print("Tutup dan buka ulang Claude Desktop. Lalu coba tulis: 'cari catatan soal video'.")

    if a.launcher:
        f = make_launcher()
        print(f"pintasan dashboard dibuat: {f}")

    if not (a.claude or a.launcher):
        print(__doc__)


if __name__ == "__main__":
    main()
