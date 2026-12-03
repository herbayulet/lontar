"""Tes kerangka dokumen. usage: python3 -I harness/test_blueprint.py"""
import importlib.util, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "src"
spec = importlib.util.spec_from_file_location("bp", HERE / "blueprint.py")
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)


def fill(d):
    for p in Path(d).glob("*.md"):
        t = p.read_text(encoding="utf-8")
        for _code, (_title, sections) in bp.DOCS.items():
            for s in sections:
                t = t.replace(f"## {s}\n\n- \n", f"## {s}\n\n- keputusan untuk bagian ini ditulis lengkap dengan alasan dan batasnya\n")
        p.write_text(t, encoding="utf-8")


def main():
    with tempfile.TemporaryDirectory() as d:
        written = bp.new(d, "Aplikasi Uji")
        assert len(written) == len(bp.DOCS) == 14, written
        missing, empty = bp.check(d)
        assert not missing and empty, (missing, empty)

        fill(d)
        missing, empty = bp.check(d)
        assert not missing and not empty, (missing[:3], empty[:3])

        # Pengisi kosong tidak boleh dianggap selesai.
        brd = Path(d) / "BRD.md"
        sentence = "keputusan untuk bagian ini ditulis lengkap dengan alasan dan batasnya"
        brd.write_text(brd.read_text(encoding="utf-8").replace(sentence, "todo", 1), encoding="utf-8")
        missing, empty = bp.check(d)
        assert any("belum berisi kalimat" in e for e in empty), empty
        brd.write_text(brd.read_text(encoding="utf-8").replace("todo", sentence), encoding="utf-8")
        missing, empty = bp.check(d)
        assert not missing and not empty, (missing[:3], empty[:3])

        # Bagian yang hilang tetap terdeteksi.
        brd.write_text(brd.read_text(encoding="utf-8").replace("## Kriteria sukses", "## Sukses"), encoding="utf-8")
        missing, empty = bp.check(d)
        assert any("Kriteria sukses" in e for e in empty), empty

        (Path(d) / "DRP.md").unlink()
        missing, _ = bp.check(d)
        assert "DRP" in missing, missing

    with tempfile.TemporaryDirectory() as d:
        written = bp.new(d, "Kecil", "light")
        assert len(written) == 5 and "BRD" in written and "DRP" not in written, written
        missing, empty = bp.check(d)
        assert not missing and empty, (missing, empty)
        fill(d)
        missing, empty = bp.check(d)
        assert not missing and not empty, (missing, empty)
        missing, _ = bp.check(d, "full")
        assert "SAD" in missing, missing
    print("selftest blueprint lulus")


if __name__ == "__main__":
    main()
