"""Klaim README yang bisa diperiksa, beserta perintah yang membuktikannya.

Setiap baris di CLAIMS adalah satu klaim dan satu perintah. `verify` menjalankan
semuanya; keluar non-nol kalau ada yang gagal. Tujuannya supaya pembaca tidak
perlu percaya kata-kata README: perintahnya bisa dijalankan sendiri.

usage:
  python3 src/claims.py            # jalankan semua
  python3 src/claims.py --md       # cetak tabel untuk docs/CLAIMS.md
"""
import ast
import argparse
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# (id, klaim, argumen). Awalan "tests/" berarti berkas tes; selain itu flag
# yang dijalankan oleh berkas ini sendiri.
CLAIMS = [
    ("stdlib",
     "The core uses only the Python standard library.",
     ["--check-stdlib"]),
    ("offline-core",
     "Memory, tasks, traces, and the dashboard never open a network connection.",
     ["--check-network"]),
    ("one-file",
     "Notes live in one SQLite file.",
     ["--check-sqlite"]),
    ("no-false-done",
     "A failing check cannot mark a task done.",
     ["tests/test_tasks.py"]),
    ("stale",
     "A pass goes stale when the project files change.",
     ["tests/test_tasks.py"]),
    ("redaction",
     "Common secrets are redacted before they are stored.",
     ["tests/test_security.py"]),
]

LOCAL = {p.stem for p in HERE.glob("*.py")}
NETWORK_MODULES = {"news", "setup"}


def _imports(path, top_level_only=False):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    if not top_level_only:
        return roots
    # Impor di dalam fungsi dipakai sebagai fitur opsional (mis. openpyxl untuk
    # membaca judul xlsx) dan tidak boleh dihitung sebagai kebutuhan.
    nested = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Import):
                    nested |= {a.name.split(".")[0] for a in inner.names}
                elif isinstance(inner, ast.ImportFrom) and inner.level == 0 and inner.module:
                    nested.add(inner.module.split(".")[0])
    return roots - nested


def check_stdlib():
    bad = {}
    for path in sorted(HERE.glob("*.py")):
        extra = {m for m in _imports(path, top_level_only=True)
                 if m not in sys.stdlib_module_names and m not in LOCAL}
        if extra:
            bad[path.name] = sorted(extra)
    if bad:
        raise AssertionError(f"bukan pustaka bawaan: {bad}")


def check_network():
    offenders = set()
    for path in sorted(HERE.glob("*.py")):
        if path.stem in NETWORK_MODULES:
            continue
        if {"socket", "urllib", "ftplib", "smtplib", "telnetlib", "xmlrpc"} & _imports(path):
            offenders.add(path.name)
    if offenders:
        raise AssertionError(f"modul inti membuka jaringan: {sorted(offenders)}")


def check_sqlite():
    with tempfile.TemporaryDirectory() as d:
        home = Path(d)
        old = os.environ.get("AGENT_HARNESS_HOME")
        os.environ["AGENT_HARNESS_HOME"] = str(home)
        sys.path.insert(0, str(HERE))
        try:
            import memory
            con = memory.connect(home / "memory.db")
            memory.put(con, "isi catatan", title="bukti satu berkas")
            con.close()

            dbs = [p for p in home.iterdir() if p.suffix == ".db"]
            assert dbs == [home / "memory.db"], dbs
            con = sqlite3.connect(home / "memory.db")
            row = con.execute("select title from notes").fetchone()
            con.close()
            assert row and row[0] == "bukti satu berkas", row
            if os.name == "posix":
                assert (home / "memory.db").stat().st_mode & 0o077 == 0
        finally:
            if old is None:
                os.environ.pop("AGENT_HARNESS_HOME", None)
            else:
                os.environ["AGENT_HARNESS_HOME"] = old


CHECKS = {
    "--check-stdlib": check_stdlib,
    "--check-network": check_network,
    "--check-sqlite": check_sqlite,
}


def command_for(arg):
    return [sys.executable, str(ROOT / arg)] if arg.startswith("tests/") \
        else [sys.executable, str(HERE / "claims.py"), arg]


def run_one(arg):
    if arg in CHECKS:
        try:
            CHECKS[arg]()
            return True, ""
        except AssertionError as e:
            return False, str(e)
    r = subprocess.run(command_for(arg), cwd=ROOT, text=True, capture_output=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()[-600:]


def verify():
    failed = 0
    for cid, claim, args in CLAIMS:
        ok, detail = run_one(args[0])
        failed += 0 if ok else 1
        print(f"{'ok  ' if ok else 'GAGAL'} {cid}: {claim}")
        if not ok:
            print(f"      {detail}")
    print(f"\n{len(CLAIMS) - failed}/{len(CLAIMS)} klaim terbukti")
    return failed


def markdown():
    print("| Klaim | Perintah |")
    print("|---|---|")
    for _, claim, args in CLAIMS:
        target = args[0] if args[0].startswith("tests/") else f"src/claims.py {args[0]}"
        print(f"| {claim} | `python3 {target}` |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", action="store_true", help="cetak tabel markdown")
    ap.add_argument("--check-stdlib", action="store_true")
    ap.add_argument("--check-network", action="store_true")
    ap.add_argument("--check-sqlite", action="store_true")
    a = ap.parse_args()
    if a.md:
        markdown()
        return 0
    for flag, fn in CHECKS.items():
        if getattr(a, flag[2:].replace("-", "_")):
            try:
                fn()
            except AssertionError as e:
                print(f"gagal: {e}")
                return 1
            print(f"{flag} lulus")
            return 0
    return 1 if verify() else 0


if __name__ == "__main__":
    sys.exit(main())
