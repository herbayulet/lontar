# Lontar

<p align="center">
  <img src="assets/demo.gif" alt="Demo: tugas gagal, pemeriksa jalan, tugas jadi hijau, satu catatan disimpan dan ditemukan" width="900">
</p>


**Project control plane untuk asisten AI.** Bukan plugin ingatan obrolan.

Kebanyakan alat sejenis merekam apa yang kamu ucapkan. Lontar melacak apa proyekmu *sebenarnya*: indeks berkas, daftar tugas yang baru hijau kalau pemeriksa mesin lulus, dokumen perancangan yang wajib lengkap, dan siklus latihan yang memperbaiki skill lalu membuktikannya dengan angka.

Ingatan hanyalah satu modul di sini, bukan seluruh produk. Karena semuanya disajikan lewat MCP, Claude Desktop, Claude Code, OpenCode, Cursor, Gemini CLI, dan Zed membaca state yang sama.

Hanya pustaka bawaan Python. Windows, macOS, Linux. Tanpa cloud, tanpa akun, tanpa kunci API.

[![test](https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg)](https://github.com/herbayulet/lontar/actions/workflows/test.yml)
[![lisensi](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)

[English](README.md)

## Yang benar-benar dilakukan

| Kemampuan | Intinya |
|---|---|
| **Indeks dan ringkasan proyek** | Beberapa ratus kata tentang repo, bukan menyalin 50 berkas |
| **Daftar tugas** | `done` hanya kalau pemeriksanya keluar 0. `--force` dicatat, tidak disembunyikan |
| **Gerbang dokumen** | Empat belas dokumen; `check` gagal selama ada bagian kosong |
| **Siklus latihan skill** | Tulis ulang skill dari kegagalan terukur, simpan hanya kalau validasi naik |
| **Arena** | Angka adu kepala. Keluar 0 hanya kalau benar-benar menang |
| **Ingatan bersama** | Satu berkas SQLite untuk semua klien MCP |
| **Ringkasan mingguan** | RSS resmi, tanpa scraping, tanpa API berbayar |

## Mulai cepat

macOS / Linux, dengan Python 3.10+:

```bash
curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
```

Windows, PowerShell dengan Python 3.10+:

```powershell
irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
```

Tanpa Python? Unduh binary dari [Releases](https://github.com/herbayulet/lontar/releases):
`lontar-windows.exe`, `lontar-macos`, atau `lontar-linux`.

Dari source:

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 src/memory.py init
python3 src/project.py index --project .
python3 src/project.py brief --project .
python3 src/demo.py --fast
```

Di Windows pakai `python`, bukan `python3`. Paket npm sudah disiapkan tetapi belum
diterbitkan; gunakan salah satu jalur di atas.

Semua jalur pemasangan, uninstall, dan masalah umum: [docs/INSTALL.md](docs/INSTALL.md).

## Kenapa bukan sekadar ingatan obrolan

| | Alat ingatan obrolan | Lontar |
|---|---|---|
| Yang disimpan | prompt dan ringkasan | state proyek, tugas, pemeriksa, skill |
| Kapan ditulis | setiap giliran | saat tugas selesai, satu catatan pendek |
| Bukti berhasil | tidak ada | kode keluar, skor, `arena.json` |
| Cakupan | satu aplikasi | semua klien MCP |
| Bisa salah bilang "semua tugas selesai" | ya | tidak, laporannya tetap merah |

Kalau kamu hanya butuh buku catatan percakapan, alat yang lebih kecil sudah cukup. Lontar untuk pekerjaan yang harus selesai dan bisa diperiksa.

<p align="center">
  <img src="assets/architecture.svg" alt="Asisten berbicara ke Lontar lewat MCP; Lontar menyimpan ingatan, indeks proyek, tugas, dan dokumen dalam satu berkas SQLite" width="880">
</p>

## Tugas yang tidak bisa bohong

Memberi agen lima tugas dan hanya yang paling mudah selesai itu masalah harness, bukan model. Daftar ini memperbaikinya.

```bash
python3 src/tasks.py add "Laporan klien siap" --check "test -f laporan.pdf"
python3 src/tasks.py add "Telepon akuntan" --manual
python3 src/tasks.py check
python3 src/tasks.py report
```

- `check` menjalankan perintah di dalam proyek. Keluar 0 berarti lulus.
- `done` menolak mengubah status kalau pemeriksa gagal.
- `--force` mencatat `forced`, jadi jalan pintas tetap terlihat.
- `report` keluar non-nol selama masih ada yang belum selesai.

## Siklus latihan untuk skill

<p align="center">
  <img src="assets/coach.svg" alt="Siklus latihan skill: jalankan tugas, kumpulkan kegagalan, tulis beberapa kandidat, gerbang validasi, terima atau tolak, hasilkan skill.card.md" width="900">
</p>

```bash
python3 src/coach.py --skill skill.md --tasks tasks.json --out runs/hari-ini --candidates 2
```

1. Jalankan tugas latih dengan skill sekarang.
2. Minta model menulis beberapa versi baru berdasarkan kegagalannya.
3. Nilai setiap kandidat di tugas latih dan tugas validasi terpisah.
4. Simpan hanya kalau validasi naik, atau seri dengan token lebih sedikit.
5. Hasilkan `skill.best.md` dan `skill.card.md`.

Kartunya jadi bukti:

```
| Tugas latih            | 8 |
| Tugas validasi         | 3 |
| Kandidat diterima      | 2 |
| Skor latih akhir       | 0.88 |
| Skor validasi akhir    | 0.67 |
```

Lalu adu dengan skill asli dan, kalau ada, alat lain:

```bash
python3 src/arena.py --skill skill.md --tasks tasks.json --out runs/arena --opponent-cmd "alat-lawan"
```

`arena.py` keluar 0 hanya kalau skill hasil latihan menang minimal `--min-gain` dan tidak kalah dari lawan. Tanpa angka, tanpa klaim.

## Dokumen yang wajib lengkap

```bash
python3 src/blueprint.py new --out docs/blueprint --name "Aplikasi Saya"
python3 src/blueprint.py check --dir docs/blueprint
```

| Berkas | Kepanjangan | Untuk apa |
|---|---|---|
| `BRD.md` | Business Requirements Document | Kenapa proyek ini ada, untuk siapa, dan apa arti berhasil |
| `PRD.md` | Product Requirements Document | Apa yang dibangun, untuk pengguna mana, dengan metrik apa |
| `SRS.md` | Software Requirements Specification | Kebutuhan fungsional dan nonfungsional yang bisa diuji |
| `SAD.md` | Software Architecture Document | Keputusan arsitektur, komponen, keamanan, risiko |
| `HLD.md` | High Level Design | Gambaran besar, alur data, deployment, observabilitas |
| `LLD.md` | Low Level Design | Modul, fungsi, algoritma, penanganan galat |
| `DDD.md` | Domain Driven Design | Bahasa bersama, entitas, agregat, batas domain |
| `API.md` | API Specification | Endpoint, autentikasi, skema permintaan dan respons, galat |
| `UIUX.md` | UI dan UX Specification | Alur, wireframe, tipografi, warna, aksesibilitas |
| `TDD.md` | Test Design Document | Strategi unit, integrasi, end to end, dan kriteria keluar |
| `TESTPLAN.md` | Test Plan | Matriks kasus, data, perangkat, jadwal, peran, pelaporan |
| `DEVPLAN.md` | Development Plan | Tonggak, urutan, estimasi, definisi selesai |
| `RUNBOOK.md` | Operations Runbook | Deploy, rollback, monitor, alarm, insiden umum |
| `DRP.md` | Disaster Recovery Plan | RTO dan RPO, backup, uji pemulihan, komunikasi |

Setiap bagian wajib diperiksa; bagian kosong membuat pemeriksaan gagal.

## Parameter, dengan bahasa sederhana

<p align="center">
  <img src="assets/brain.svg" alt="Model dense menyalakan semua bobot; MoE memuat semua bobot tetapi hanya mengaktifkan sebagian per token" width="900">
</p>

Parameter adalah bobot: satu angka hasil belajar. Gambar di atas menggambarkan kelompok bobot sebagai titik dan koneksi sebagai garis.

- **Dense** memakai semua bobot untuk setiap token.
- **Mixture of experts** memuat semua bobot, tetapi tiap token hanya lewat beberapa ahli. Hemat komputasi, bukan memori.
- Lebih banyak parameter tidak otomatis lebih pintar. Data latih dan arsitektur lebih menentukan.

Jalankan `python3 src/local.py` untuk melihat kemampuan mesin ini. Dia membaca RAM dan VRAM, lalu mencetak kelas ukuran dan perintah Ollama. Di laptop 16 GB tanpa GPU khusus hasilnya kelas 4B sampai 8B pada Q4, bukan model satu triliun parameter.

## Sisanya

| Perintah | Fungsinya |
|---|---|
| `memory.py` | Catatan, pencarian FTS5, MCP stdio dan HTTP dengan token |
| `project.py` | Indeks folder: simbol, heading, ringkasan. `allow` mengatur akses MCP |
| `dashboard.py` | Satu halaman HTML statis: tabel tugas dan catatan terbaru |
| `news.py` | Ringkasan RSS mingguan, tanpa duplikat, enam berita per sumber |
| `local.py`, `setup.py` | Baca RAM dan VRAM, sarankan model Ollama yang cocok |
| `install.py` | Menulis konfigurasi Claude Desktop, dengan cadangan, tanpa admin |

## Asisten mana yang bisa membaca folder lokal

| Asisten | Folder lokal | Cara |
|---|---|---|
| Claude Desktop | ya | `python src/install.py --claude`, lalu restart |
| OpenCode | ya | tambahkan entri MCP |
| Cursor, Zed | ya | perintah stdio yang sama |
| Claude web, ChatGPT web, Gemini app | tidak | unggah hasil ekspor |
| ChatGPT desktop | hanya jarak jauh | terowongan HTTPS plus rencana berbayar |

`python src/memory.py serve --http` mencetak URL dan token; hanya mengikat `127.0.0.1` dan menolak permintaan tanpa `Authorization: Bearer`.

## Kesadaran sesi

Tanya saja "kamu ingat keputusan kita sebelumnya?" dan asisten yang mencarinya
sendiri; kamu tidak perlu menyebut nama tool. Di belakang layar `session_context`
mengembalikan klien yang terhubung, folder, catatan terakhir, dan transkrip lokal
terakhir yang bisa dibaca. Dia tidak bisa membaca riwayat obrolan Claude Desktop,
ChatGPT, atau Gemini: itu tersimpan di dalam aplikasi tanpa API resmi. Lihat
[docs/SESSIONS.md](docs/SESSIONS.md).

## Privasi

- SQLite dan berkas lokal. Tanpa telemetri.
- Catatan privat kecuali ditandai `public`.
- Hanya folder yang didaftarkan lewat `project.py allow` bisa dibaca lewat MCP.
- Pengindeks melewati `.env`, kunci privat, `node_modules`, dan hasil build.
- Jangan commit `memory.db`.

## Uji

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
```

Tes yang sama berjalan di Linux, macOS, dan Windows lewat CI.

## Status

Tahap awal. Ingatan, indeks proyek, tugas, dashboard, coach, arena, blueprint, dan berita sudah jalan dan diuji. Arena belum pernah dijalankan melawan alat optimasi skill lain, jadi tidak ada klaim perbandingan di repo ini.

## Lisensi

MIT.
