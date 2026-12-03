"""Kerangka dokumen perancangan aplikasi, lengkap dengan pemeriksa kelengkapan.

usage:
  python3 harness/blueprint.py new --out docs/blueprint [--name "Nama Aplikasi"]
  python3 harness/blueprint.py check --dir docs/blueprint
  python3 harness/blueprint.py list

Empat belas dokumen, dari BRD sampai DRP. Yang dihasilkan hanya kerangka berisi
judul dan bagian wajib. Isinya tetap pekerjaan manusia atau agen, bukan tebakan.
Pemeriksa memastikan tidak ada dokumen yang bolong bagiannya.
"""
import argparse, json, sys
from datetime import date
from pathlib import Path

DOCS = {
    "BRD": ("Business Requirements Document", [
        "Latar belakang", "Masalah", "Tujuan bisnis", "Ruang lingkup",
        "Pemangku kepentingan", "Asumsi", "Risiko", "Kriteria sukses"]),
    "PRD": ("Product Requirements Document", [
        "Ringkasan", "Pengguna", "Masalah", "Tujuan", "Fitur",
        "Alur utama", "Di luar lingkup", "Metrik", "Rencana rilis"]),
    "SRS": ("Software Requirements Specification", [
        "Tujuan", "Definisi", "Aktor", "Kebutuhan fungsional",
        "Kebutuhan nonfungsional", "Batasan", "Ketergantungan", "Kriteria penerimaan"]),
    "SAD": ("Software Architecture Document", [
        "Konteks", "Keputusan arsitektur", "Komponen", "Data",
        "Integrasi", "Keamanan", "Skalabilitas", "Risiko teknis"]),
    "HLD": ("High Level Design", [
        "Gambaran", "Komponen", "Alur data", "Antarmuka",
        "Penyimpanan", "Deployment", "Observabilitas"]),
    "LLD": ("Low Level Design", [
        "Modul", "Struktur kelas dan fungsi", "Algoritma", "Skema data",
        "Penanganan galat", "Konfigurasi", "Pengujian unit"]),
    "DDD": ("Domain Driven Design", [
        "Bahasa bersama", "Konteks terbatas", "Entitas", "Objek nilai",
        "Agregat", "Peristiwa domain", "Repositori", "Peta konteks"]),
    "API": ("API Specification", [
        "Gaya", "Autentikasi", "Daftar endpoint", "Skema permintaan",
        "Skema respons", "Kode galat", "Batas laju", "Versi"]),
    "UIUX": ("UI UX Specification", [
        "Prinsip", "Persona", "Alur pengguna", "Wireframe",
        "Tipografi", "Warna", "Komponen", "Aksesibilitas",
        "Status kosong dan galat"]),
    "TDD": ("Test Design Document", [
        "Lingkup", "Strategi", "Unit", "Integrasi",
        "End to end", "Data uji", "Lingkungan", "Kriteria keluar"]),
    "TESTPLAN": ("Test Plan", [
        "Lingkup", "Matriks uji", "Kasus uji", "Data uji",
        "Perangkat", "Jadwal", "Peran", "Pelaporan"]),
    "DEVPLAN": ("Development Plan", [
        "Tonggak", "Pembagian kerja", "Urutan", "Ketergantungan",
        "Estimasi", "Risiko", "Definisi selesai"]),
    "RUNBOOK": ("Operations Runbook", [
        "Layanan", "Kontak", "Akses", "Prosedur deploy",
        "Prosedur rollback", "Monitor", "Alarm", "Insiden umum"]),
    "DRP": ("Disaster Recovery Plan", [
        "Aset kritis", "RTO dan RPO", "Skenario", "Prosedur",
        "Backup", "Uji pemulihan", "Komunikasi", "Pasca insiden"]),
}

PROFILES = {
    "light": ["BRD", "PRD", "SRS", "TDD", "RUNBOOK"],
    "standard": ["BRD", "PRD", "SRS", "SAD", "HLD", "API", "UIUX",
                 "TDD", "TESTPLAN", "RUNBOOK"],
    "full": list(DOCS),
}
MANIFEST = ".blueprint.json"


def render(code, name):
    title, sections = DOCS[code]
    head = f"# {title}: {name}\n\nDibuat {date.today().isoformat()}. Isi setiap bagian, jangan biarkan kosong.\n\n"
    body = "".join(f"## {s}\n\n- \n\n" for s in sections)
    return head + body


def active_docs(d, profile=None):
    d = Path(d)
    if profile:
        return PROFILES.get(profile, list(DOCS))
    m = d / MANIFEST
    if m.exists():
        try:
            data = json.loads(m.read_text(encoding="utf-8"))
            codes = [c for c in data.get("documents", []) if c in DOCS]
            if codes:
                return codes
        except (json.JSONDecodeError, OSError):
            pass
    return list(DOCS)


def new(out, name, profile="full"):
    d = Path(out)
    d.mkdir(parents=True, exist_ok=True)
    codes = PROFILES.get(profile, list(DOCS))
    written = []
    for code in codes:
        p = d / f"{code}.md"
        if p.exists():
            continue
        p.write_text(render(code, name), encoding="utf-8")
        written.append(code)
    (d / MANIFEST).write_text(
        json.dumps({"profile": profile if profile in PROFILES else "full", "documents": codes},
                   indent=2), encoding="utf-8")
    return written


PLACEHOLDERS = {"todo", "tbd", "isi", "isi di sini", "diisi", "lorem ipsum",
                "belum", "belum diisi", "contoh", "-", "..."}


def check(d, profile=None):
    d = Path(d)
    missing, empty = [], []
    for code in active_docs(d, profile):
        _title, sections = DOCS[code]
        p = d / f"{code}.md"
        if not p.exists():
            missing.append(code)
            continue
        text = p.read_text(encoding="utf-8")
        if not text.lstrip().startswith("# "):
            empty.append(f"{code}: judul H1 hilang")
        for s in sections:
            if f"## {s}" not in text:
                empty.append(f"{code}: bagian '{s}' hilang")
            else:
                # Satu kalimat utuh, bukan "- todo". Batas 40 karakter cukup
                # untuk menolak pengisi kosong tanpa memaksa esai.
                block = text.split(f"## {s}", 1)[1].split("## ", 1)[0]
                lines = [x.strip("- ").strip() for x in block.splitlines() if x.strip().startswith("- ")]
                if not any(len(x) >= 40 and x.lower().strip(".:!") not in PLACEHOLDERS
                           for x in lines):
                    empty.append(f"{code}: bagian '{s}' belum berisi kalimat")
    return missing, empty


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--out", default="docs/blueprint")
    ap.add_argument("--dir", default="docs/blueprint")
    ap.add_argument("--name", default="Aplikasi")
    ap.add_argument("--profile", default="", choices=["", *PROFILES.keys()])
    a = ap.parse_args()
    if a.cmd == "new":
        profile = a.profile or "full"
        w = new(a.out, a.name, profile)
        print(f"{len(w)} dokumen dibuat di {a.out} (profil {profile}): "
              f"{', '.join(w) if w else 'semua sudah ada'}")
    elif a.cmd == "check":
        missing, empty = check(a.dir, a.profile or None)
        for m in missing:
            print(f"tidak ada: {m}")
        for e in empty:
            print(f"belum lengkap: {e}")
        if missing or empty:
            print(f"\n{len(missing)} dokumen hilang, {len(empty)} bagian belum lengkap")
            sys.exit(1)
        print("lengkap: semua dokumen dan bagiannya terisi")
    elif a.cmd == "list":
        for code, (title, sections) in DOCS.items():
            print(f"{code:9} {title:38} {len(sections)} bagian")
        print()
        for name, codes in PROFILES.items():
            print(f"profil {name}: {len(codes)} dokumen ({', '.join(codes)})")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
