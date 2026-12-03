"""Pasang Lontar untuk pemakai non-developer: sambungkan Claude Desktop, buat pintasan.

usage:
  python install.py --claude          # sambungkan ke Claude Desktop
  python install.py --claude-code     # sambungkan ke Claude Code (~/.claude.json)
  python install.py --cursor          # sambungkan ke Cursor (~/.cursor/mcp.json)
  python install.py --gemini          # sambungkan ke Gemini CLI (~/.gemini/settings.json)
  python install.py --opencode        # MCP + plugin hook OpenCode
  python install.py --launcher        # buat pintasan dashboard di Desktop
  python install.py --claude --launcher
  python install.py --uninstall       # lepas dari semua klien yang terdeteksi
  python install.py --check           # periksa hasil pemasangan

Tidak butuh admin, tidak menyentuh registry Windows. Konfigurasi lama dicadangkan
sebelum diubah, dan hanya entri "lontar" yang ditambah atau dibuang.
"""
import argparse, json, os, platform, re, shlex, shutil, sys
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


def mcp_command():
    """Perintah MCP. Saat dibungkus jadi .exe, binernya sendiri yang menjalankan serve."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "serve"]
    return [sys.executable, str(HERE / "memory.py"), "serve"]


def server_entry():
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


def opencode_dir():
    return Path(os.environ.get("OPENCODE_CONFIG_DIR") or (Path.home() / ".config" / "opencode"))


def _json_object_end(text, start):
    """Index of the closing brace of the object that starts at `start`, skipping strings and comments."""
    depth, i, in_str, esc = 0, start, False, False
    while i < len(text):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "/" and i + 1 < len(text) and text[i + 1] == "/":
            nl = text.find("\n", i)
            i = len(text) if nl < 0 else nl
            continue
        elif c == "/" and i + 1 < len(text) and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = len(text) if end < 0 else end + 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _mcp_span(text):
    i = text.find('"mcp"')
    if i < 0:
        return None
    open_idx = text.find("{", i)
    if open_idx < 0:
        return None
    end = _json_object_end(text, open_idx)
    return (open_idx, end) if end > 0 else None


def _runtime_root():
    """Folder stabil untuk dipakai MCP, supaya path npm/npx tidak hilang saat update."""
    package = HERE.parent
    if "node_modules" not in package.parts:
        return package
    dest = Path(os.environ.get("LONTAR_RUNTIME")
                or (Path.home() / ".local" / "share" / "lontar" / "runtime"))
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copytree(package / "src", dest / "src", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return dest


def install_opencode(directory=None, python=None):
    """Tambah entri MCP `lontar` dan plugin hook ke OpenCode, tanpa merusak komentar."""
    d = Path(directory or opencode_dir())
    config = next((p for p in (d / "opencode.jsonc", d / "opencode.json") if p.exists()), None)
    if not config:
        raise SystemExit(f"konfigurasi OpenCode tidak ditemukan di {d}. Jalankan OpenCode sekali dulu.")
    text = config.read_text(encoding="utf-8")
    span = _mcp_span(text)
    if span is None:
        raise SystemExit('bagian "mcp" tidak ditemukan. Tambahkan manual, lihat docs/INSTALL.md.')
    open_idx, end = span
    inner = text[open_idx + 1:end]
    if not re.search(r'"lontar"\s*:', inner):
        runtime = _runtime_root()
        entry = f'\n    "lontar": {{"type": "local", "command": {json.dumps(mcp_command() if getattr(sys, "frozen", False) else [python or sys.executable, str(runtime / "src" / "memory.py"), "serve"])}}}'
        if inner.strip():
            pos = end - 1
            while pos > open_idx and text[pos].isspace():
                pos -= 1
            text = text[:pos + 1] + "," + entry + text[end:]
        else:
            text = text[:open_idx + 1] + entry + "\n  " + text[end:]
        backup(config)
        config.write_text(text, encoding="utf-8")

    if getattr(sys, "frozen", False):
        # Binary tidak membawa plugin hook; MCP tetap terpasang.
        return config, None

    plugin_dir = d / "plugins" / "lontar"
    plugin_dir.mkdir(parents=True, exist_ok=True)
    src = HERE.parent / "integrations" / "opencode" / "plugin.js"
    code = src.read_text(encoding="utf-8").replace(
        'const INSTALLED_HOME = "__LONTAR_HOME__";',
        f'const INSTALLED_HOME = {json.dumps(str(_runtime_root()))};')
    (plugin_dir / "index.js").write_text(code, encoding="utf-8")
    (plugin_dir / "package.json").write_text(
        json.dumps({"name": "lontar-opencode-plugin", "type": "module", "private": True}, indent=2),
        encoding="utf-8")
    return config, plugin_dir


def uninstall_opencode(directory=None):
    d = Path(directory or opencode_dir())
    config = next((p for p in (d / "opencode.jsonc", d / "opencode.json") if p.exists()), None)
    removed = False
    if config:
        text = config.read_text(encoding="utf-8")
        span = _mcp_span(text)
        if span:
            open_idx, end = span
            inner = text[open_idx + 1:end]
            m = re.search(r'"lontar"\s*:', inner)
            if m:
                key_start = open_idx + 1 + m.start()
                brace = text.find("{", key_start)
                obj_end = _json_object_end(text, brace)
                if obj_end > 0:
                    before, after = text[:key_start], text[obj_end + 1:]
                    trimmed = before.rstrip()
                    if trimmed.endswith(","):
                        before = trimmed[:-1]
                    else:
                        rest = after.lstrip()
                        if rest.startswith(","):
                            after = rest[1:]
                    text = before + after
                    backup(config)
                    config.write_text(text, encoding="utf-8")
                    removed = True
    plugin_dir = d / "plugins" / "lontar"
    if plugin_dir.exists():
        import shutil as _shutil
        _shutil.rmtree(plugin_dir)
        removed = True
    return removed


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


def install_json_client(path, create=True):
    """Tambah entri lontar ke config JSON klien berbentuk mcpServers."""
    p = Path(path)
    if not p.exists() and not create:
        return None
    p.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            raise SystemExit(f"konfigurasi bukan JSON sah: {p}. Perbaiki atau hapus dulu.")
    servers = data.setdefault("mcpServers", {})
    servers[NAME] = server_entry()
    backup(p)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def claude_code_path():
    return Path(os.environ.get("CLAUDE_CONFIG") or (Path.home() / ".claude.json"))


def claude_settings_path():
    return Path(os.environ.get("CLAUDE_SETTINGS") or (Path.home() / ".claude" / "settings.json"))


def cursor_path():
    return Path(os.environ.get("CURSOR_CONFIG") or (Path.home() / ".cursor" / "mcp.json"))


def gemini_path():
    return Path(os.environ.get("GEMINI_CONFIG") or (Path.home() / ".gemini" / "settings.json"))


def installed_json(path):
    p = Path(path)
    if not p.exists():
        return False
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return NAME in (data.get("mcpServers") or {})


def _quote_path(value):
    return f'"{value}"' if os.name == "nt" else shlex.quote(str(value))


def hook_command(client):
    if getattr(sys, "frozen", False):
        return None
    return f"{_quote_path(sys.executable)} {_quote_path(HERE / 'memory.py')} hook --client {client}"


def install_hooks(path, client):
    """Pasang hook prompt. Tidak menyentuh hook lain yang sudah ada."""
    cmd = hook_command(client)
    if not cmd:
        return None
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            raise SystemExit(f"konfigurasi bukan JSON sah: {p}. Perbaiki atau hapus dulu.")
    hooks = data.setdefault("hooks", {})
    event = "BeforeAgent" if client == "gemini" else "UserPromptSubmit"
    blocks = hooks.setdefault(event, [])
    if " hook --client " in json.dumps(blocks):
        return p
    if client == "gemini":
        blocks.append({"matcher": "*", "hooks": [
            {"name": "lontar", "type": "command", "command": cmd}]})
    else:
        blocks.append({"hooks": [{"type": "command", "command": cmd}]})
    backup(p)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def remove_hooks(path):
    p = Path(path)
    if not p.exists():
        return False
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    hooks = data.get("hooks") or {}
    changed = False
    for event in list(hooks):
        keep = [e for e in hooks[event] if " hook --client " not in json.dumps(e)]
        if len(keep) != len(hooks[event]):
            changed = True
        if keep:
            hooks[event] = keep
        else:
            del hooks[event]
    if changed:
        backup(p)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return changed


def remove_json_client(path):
    p = Path(path)
    if not p.exists():
        return False
    data = json.loads(p.read_text(encoding="utf-8"))
    servers = data.get("mcpServers") or {}
    if NAME not in servers:
        return False
    backup(p)
    del servers[NAME]
    data["mcpServers"] = servers
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return True


def check_opencode(directory=None):
    d = Path(directory or opencode_dir())
    config = next((p for p in (d / "opencode.jsonc", d / "opencode.json") if p.exists()), None)
    if not config:
        return False, d
    text = config.read_text(encoding="utf-8")
    span = _mcp_span(text)
    inside = bool(span and re.search(r'"lontar"\s*:', text[span[0] + 1:span[1]]))
    return inside, config


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", action="store_true")
    ap.add_argument("--claude-code", action="store_true")
    ap.add_argument("--cursor", action="store_true")
    ap.add_argument("--gemini", action="store_true")
    ap.add_argument("--opencode", action="store_true")
    ap.add_argument("--launcher", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dir", default="", help="folder konfigurasi Claude, untuk uji atau lokasi khusus")
    a = ap.parse_args()

    if a.check:
        p = config_path(a.dir)
        cok = p.exists() and NAME in json.loads(p.read_text(encoding="utf-8")).get("mcpServers", {})
        ook, op = check_opencode(a.dir or None)
        print(("SIAP" if cok else "BELUM terpasang") + f": Claude Desktop {p}")
        print(("SIAP" if ook else "BELUM terpasang") + f": OpenCode {op}")
        for label, path in (("Claude Code", claude_code_path()), ("Cursor", cursor_path()),
                            ("Gemini CLI", gemini_path())):
            print(("SIAP" if installed_json(path) else "BELUM terpasang") + f": {label} {path}")
        sys.exit(0 if (cok or ook or installed_json(claude_code_path())
                       or installed_json(cursor_path()) or installed_json(gemini_path())) else 1)

    if a.uninstall:
        p = disconnect_claude(a.dir)
        print(f"entri {NAME} dilepas dari {p}" if p else "konfigurasi Claude tidak ditemukan")
        if uninstall_opencode(a.dir or None):
            print("OpenCode: entri MCP dan plugin lontar dilepas")
        for label, path in (("Claude Code", claude_code_path()), ("Cursor", cursor_path()),
                            ("Gemini CLI", gemini_path())):
            if remove_json_client(path):
                print(f"{label}: entri {NAME} dilepas")
        for label, path in (("Claude Code", claude_settings_path()), ("Gemini CLI", gemini_path())):
            if remove_hooks(path):
                print(f"{label}: hook prompt dilepas")
        return

    if a.opencode:
        config, plugin = install_opencode(a.dir or None)
        print(f"OpenCode disambungkan: {config}")
        if plugin:
            print(f"plugin hook dipasang: {plugin}")
            print("Buka ulang OpenCode. Hook akan menyuntik konteks dan merekam prompt.")
        else:
            print("mode binary: hook dilewati. MCP tetap aktif; auto-inject dan capture tidak.")

    if a.claude:
        p, b = connect_claude(a.dir)
        print(f"Claude Desktop disambungkan: {p}")
        if b:
            print(f"cadangan konfigurasi lama: {b}")
        print("Tutup dan buka ulang Claude Desktop. Lalu coba tulis: 'cari catatan soal video'.")

    if a.claude_code:
        p = install_json_client(claude_code_path())
        h = install_hooks(claude_settings_path(), "claude-code")
        print(f"Claude Code disambungkan: {p}")
        print(f"hook prompt: {h}" if h else "hook dilewati (mode binary)")
        print("Mulai ulang Claude Code. Tool lontar muncul di sesi baru.")

    if a.cursor:
        p = install_json_client(cursor_path())
        print(f"Cursor disambungkan: {p}")
        print("Cursor belum punya hook prompt yang stabil; MCP tools tetap aktif.")
        print("Mulai ulang Cursor.")

    if a.gemini:
        p = install_json_client(gemini_path())
        h = install_hooks(gemini_path(), "gemini")
        print(f"Gemini CLI disambungkan: {p}")
        print(f"hook prompt: {h}" if h else "hook dilewati (mode binary)")

    if a.launcher:
        f = make_launcher()
        print(f"pintasan dashboard dibuat: {f}")

    if not (a.claude or a.claude_code or a.cursor or a.gemini or a.opencode or a.launcher):
        print(__doc__)


if __name__ == "__main__":
    main()
