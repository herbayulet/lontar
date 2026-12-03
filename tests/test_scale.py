"""Tes skala: indeks ratusan berkas, pencarian, dan batas ukuran.
usage: python3 -I tests/test_scale.py
"""
import importlib.util, os, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"


def load(home):
    os.environ["AGENT_HARNESS_HOME"] = str(home)
    spec = importlib.util.spec_from_file_location("project_scale", HERE / "project.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        proj = load(d / "home")
        root = d / "repo"
        root.mkdir()
        for i in range(300):
            body = "\n".join(f"def fungsi_{i}_{j}(x):\n    return x + {j}" for j in range(8))
            (root / f"mod_{i:03d}.py").write_text(f"# modul {i}\n{body}\n", encoding="utf-8")
        (root / "README.md").write_text("# Proyek skala\n\n" + "baris\n" * 500, encoding="utf-8")
        (root / "huge.txt").write_text("x" * (3 * 1024 * 1024), encoding="utf-8")

        t0 = time.perf_counter()
        proj.index(root, force=True, quiet=True)
        first = time.perf_counter() - t0

        t0 = time.perf_counter()
        proj.index(root, quiet=True)
        second = time.perf_counter() - t0

        t0 = time.perf_counter()
        rows = proj.search(root, "fungsi_150_3", 10)
        search = time.perf_counter() - t0

        text = proj.brief(root)
        con = proj.connect(root)
        n_files = con.execute("select count(*) from files").fetchone()[0]
        db_mb = (Path(proj.db_path(root)).stat().st_size) / (1024 * 1024)

        assert n_files >= 300, n_files
        assert not any("huge" in r["path"] for r in con.execute("select path from files")), "berkas besar lolos"
        assert rows and rows[0]["path"].startswith("mod_150"), rows
        assert len(text) <= 6000, len(text)
        assert first < 60, f"indeks awal terlalu lama: {first:.1f}s"
        assert second < 15, f"indeks ulang terlalu lama: {second:.1f}s"
        assert search < 5, f"pencarian terlalu lama: {search:.1f}s"
        assert db_mb < 30, f"database indeks terlalu besar: {db_mb:.1f} MB"
        con.close()
        print(f"indeks {first:.2f}s, ulang {second:.2f}s, cari {search:.2f}s, db {db_mb:.1f} MB")
    print("selftest skala lulus")


if __name__ == "__main__":
    main()
