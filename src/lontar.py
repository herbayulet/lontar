"""Satu pintu masuk untuk semua perintah Lontar.

usage:
  python lontar.py serve            # MCP untuk Claude Desktop (dipakai otomatis)
  python lontar.py serve --http     # MCP lewat HTTP
  python lontar.py install --opencode # MCP + hook plugin untuk OpenCode
  python lontar.py install --claude # sambungkan ke Claude Desktop
  python lontar.py dashboard        # buka dashboard
  python lontar.py project --help
  python lontar.py tasks --help
  python lontar.py coach --help
  python lontar.py arena --help
  python lontar.py blueprint --help
  python lontar.py news --help
  python lontar.py demo
  python lontar.py recall --project .
  python lontar.py traces stats
  python lontar.py optimize --help
  python lontar.py local            # saran model sesuai spek mesin
  python lontar.py setup            # siapkan Ollama

Dibuat begini supaya bisa dibungkus jadi satu berkas .exe di Windows.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import arena, blueprint, claims, coach, dashboard, demo, install, local, memory, news, optimize, project, setup, tasks, traces, transcripts

EXPERIMENTAL = {"coach", "arena", "optimize", "blueprint", "news"}

COMMANDS = {
    "serve": memory, "install": install, "dashboard": dashboard,
    "project": project, "tasks": tasks, "coach": coach, "arena": arena,
    "blueprint": blueprint, "news": news, "demo": demo, "recall": transcripts,
    "local": local, "setup": setup, "traces": traces, "optimize": optimize,
    "claims": claims,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    name = sys.argv[1]
    if name not in COMMANDS:
        print(f"perintah tidak dikenal: {name}\n")
        print(__doc__)
        sys.exit(1)
    if name in EXPERIMENTAL:
        print(f"[lontar] {name} is experimental: interfaces and output can change, "
              f"and it has no independent benchmark yet.", file=sys.stderr)
    tail = sys.argv[2:]
    if name == "serve":
        # memory.main butuh nama perintahnya sendiri; modul lain membaca subperintah.
        sys.argv = [f"lontar {name}", "serve"] + tail
    else:
        sys.argv = [f"lontar {name}"] + tail
    COMMANDS[name].main()


if __name__ == "__main__":
    main()
