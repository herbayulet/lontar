"""Tes papan klaim. usage: python3 -I tests/test_claims.py"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAIMS = ROOT / "src" / "claims.py"


def main():
    r = subprocess.run([sys.executable, str(CLAIMS)], cwd=ROOT, text=True, capture_output=True)
    assert r.returncode == 0, r.stdout + r.stderr
    sys.path.insert(0, str(ROOT / "src"))
    import claims
    n = len(claims.CLAIMS)
    assert f"{n}/{n} klaim terbukti" in r.stdout, r.stdout

    # Jalur gagal harus benar-benar gagal, bukan selalu hijau.
    ok, detail = claims.run_one("tests/tidak_ada.py")
    assert ok is False and detail, (ok, detail)
    ids = [c[0] for c in claims.CLAIMS]
    assert len(ids) == len(set(ids)), ids

    # Tabel markdown yang dipakai docs/CLAIMS.md harus memuat setiap klaim.
    r = subprocess.run([sys.executable, str(CLAIMS), "--md"], cwd=ROOT,
                       text=True, capture_output=True)
    assert r.returncode == 0, r.stderr
    for _, claim, _ in claims.CLAIMS:
        assert claim in r.stdout, claim

    # docs/CLAIMS.md tidak boleh melenceng dari daftar yang dijalankan.
    generated = [x for x in r.stdout.splitlines() if x.startswith("| ") and "---" not in x][1:]
    documented = [x for x in (ROOT / "docs" / "CLAIMS.md").read_text(encoding="utf-8").splitlines()
                  if x.startswith("| ") and "---" not in x][1:]
    assert generated == documented, (generated, documented)
    # Gambar lokal di README harus ada; tautan putus membuat halaman terlihat rusak.
    for readme in ("README.md", "README.id.md"):
        text = (ROOT / readme).read_text(encoding="utf-8")
        for part in text.split('src="')[1:]:
            path = part.split('"', 1)[0]
            if path.startswith("assets/"):
                assert (ROOT / path).exists(), f"{readme}: {path} tidak ada"
    print("selftest klaim lulus")


if __name__ == "__main__":
    main()
