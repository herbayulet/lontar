<p align="center">
  <img src="assets/wordmark.svg" alt="Lontar" width="560">
</p>

<p align="center">
  Tiap asisten punya ingatannya sendiri. Lontar memberi mereka satu buku catatan, di mesinmu.<br>
  Claude Desktop, OpenCode, Cursor, dan Zed membaca serta menulis catatan yang sama.<br>
  Hanya pustaka bawaan Python. Tanpa cloud, tanpa akun, tanpa kunci API.
</p>

<p align="center">
  <a href="https://github.com/herbayulet/lontar/actions/workflows/test.yml"><img alt="test" src="https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="lisensi" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="python" src="https://img.shields.io/badge/python-3.10%2B-3776ab.svg">
  <img alt="platform" src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg">
  <a href="https://github.com/herbayulet/lontar/stargazers"><img alt="bintang" src="https://img.shields.io/github/stars/herbayulet/lontar"></a>
</p>

<p align="center">
  <a href="README.md">English</a> | Bahasa Indonesia
</p>

<p align="center">
  <img src="assets/flow.svg" alt="ringkas, cari, kerja, catat" width="860">
</p>

**Ingat keputusannya, bukan transkripnya.**

```
sesi 1   memory_add     "terbit hari Selasa, antrean kosong sebelum review"  -> #12
sesi 2   memory_search  "terbit"                                            -> #12 ketemu
```

Agen menulis satu catatan pendek saat tugas selesai. Minggu depan, di aplikasi lain, dia mencari catatan itu daripada meminta kamu menjelaskan ulang.

## Kenapa dibuat

- **Satu ingatan, banyak asisten.** Catatan disajikan lewat MCP, jadi Claude Desktop, OpenCode, Cursor, dan Zed memakai berkas yang sama.
- **Hemat sejak desain.** Satu catatan per tugas, di bawah 700 karakter. Tanpa merekam prompt, tanpa menyalin transkrip.
- **Tidak keluar dari mesin.** SQLite lokal, berkas lokal, tanpa telemetri.
- **Tanpa dependensi.** Tidak perlu pip install, virtualenv, Node, atau proses build.

<p align="center">
  <img src="assets/architecture.svg" alt="Asisten berbicara ke Lontar lewat MCP; Lontar menyimpan ingatan, indeks proyek, tugas, dan dokumen dalam satu berkas SQLite" width="880">
</p>

## Mulai cepat

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 memory.py init
python3 memory.py add "Keputusan: terbit hari Selasa" --tags posting --project drama
python3 memory.py search "terbit"
```

Di Windows pakai `python`, bukan `python3`.

Catatan tersimpan di `~/.agent-harness/memory.db` (`%USERPROFILE%\.agent-harness\memory.db` di Windows). Ubah dengan `AGENT_HARNESS_HOME`.

## Sambungkan ke asisten

| Asisten | Bisa baca folder lokal | Cara |
|---|---|---|
| Claude Desktop | ya | `python install.py --claude`, lalu restart |
| OpenCode | ya | tambahkan entri MCP dari dokumentasi |
| Cursor, Zed | ya | perintah stdio yang sama |
| Claude web, ChatGPT web, Gemini app | tidak | unggah hasil ekspor |
| ChatGPT desktop | hanya jarak jauh | terowongan HTTPS plus rencana berbayar |

Konfigurasi Claude Desktop, ditulis otomatis oleh pemasang:

```json
{
  "mcpServers": {
    "lontar": {
      "command": "python3",
      "args": ["/path/penuh/ke/lontar/memory.py", "serve"]
    }
  }
}
```

Untuk klien jarak jauh, `python memory.py serve --http` mencetak URL dan token. Hanya mengikat `127.0.0.1` dan menolak permintaan tanpa `Authorization: Bearer <token>`.

## Isinya

| Perintah | Fungsinya |
|---|---|
| `memory.py` | Catatan dengan pencarian FTS5, MCP stdio dan HTTP |
| `project.py` | Indeks folder: simbol, heading, ringkasan. `brief` mencetak beberapa ratus kata, bukan menyalin berkas |
| `tasks.py` | Tugas selesai hanya kalau pemeriksanya keluar 0. `--force` dicatat terpisah |
| `dashboard.py` | Satu halaman HTML statis berisi tugas dan catatan terbaru |
| `blueprint.py` | 14 dokumen perancangan: BRD, PRD, SRS, SAD, HLD, LLD, DDD, API, UIUX, TDD, TESTPLAN, DEVPLAN, RUNBOOK, DRP |
| `coach.py` | Menulis ulang skill dari kegagalannya, dipakai hanya kalau validasi naik |
| `arena.py` | Adu skill asli, hasil coach, dan lawan. Keluar 0 hanya kalau benar-benar menang |
| `news.py` | Ringkasan mingguan dari RSS resmi. Tanpa scraping, tanpa API berbayar |
| `local.py`, `setup.py` | Baca RAM dan VRAM, sarankan model Ollama yang cocok |
| `install.py` | Menulis konfigurasi Claude Desktop, dengan cadangan, tanpa admin |

### Daftar tugas yang tidak bisa bohong

```bash
python3 tasks.py add "Laporan klien siap" --check "test -f laporan.pdf"
python3 tasks.py check
python3 tasks.py report
```

Model bisa mengklaim lima tugas selesai. Daftar ini tidak bisa: tugas yang belum selesai membuat laporannya tetap merah.

### Dokumen perancangan dengan gerbang

```bash
python3 blueprint.py new --out docs/blueprint --name "Aplikasi Saya"
python3 blueprint.py check --dir docs/blueprint
```

`check` gagal selama bagian wajib masih hilang atau kosong, jadi "dokumen sudah selesai" jadi jawaban mesin.

## Privasi

- Semua tersimpan di mesinmu. Tanpa telemetri.
- Catatan privat kecuali ditandai `public`.
- Hanya folder yang didaftarkan lewat `project.py allow` bisa dibaca lewat MCP.
- `.env`, kunci privat, `node_modules`, dan hasil build dilewati pengindeks.
- Jangan commit `memory.db`. Ekspor ke Markdown dan JSONL.

## Platform

| | Linux | macOS | Windows |
|---|---|---|---|
| Tes di CI | ya | ya | ya |
| Python 3.10+ | ya | ya | ya |
| Biner satu berkas | ya | ya | ya |

## Pertanyaan yang sering muncul

**Ini model?** Bukan. Ini menyimpan dan menyajikan konteks. Modelnya tetap yang sudah kamu pakai.

**Membuat asisten saya lebih pintar?** Menghilangkan kebutuhan menjelaskan ulang. Tidak menaikkan batas penalaran model.

**ChatGPT web bisa baca folder saya?** Tidak. Itu batas produknya, bukan Lontar. Ekspor catatan lalu unggah.

**Kenapa tidak pakai berkas Markdown saja?** Boleh. Lontar menambah pencarian, indeks proyek, pemeriksa tugas, dan satu tempat untuk beberapa aplikasi.

**Soal belajar sendiri?** Dua bentuk nyata: catatan yang menetap, dan `coach.py` yang menulis ulang skill dari kegagalan terukur. Bobot model tidak berubah.

## Berkontribusi

Issues dan pull request terbuka. Jalankan tes sebelum mengirim perubahan:

```bash
for t in test_*.py; do python3 "$t" || break; done
```

## Lisensi

MIT. Lihat [LICENSE](LICENSE).
