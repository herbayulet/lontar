<p align="center">
  <img src="assets/wordmark.svg" alt="Lontar: work that proves itself" width="560">
</p>

<p align="center">
  <a href="https://github.com/herbayulet/lontar/actions/workflows/test.yml"><img src="https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg" alt="Status tes"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/idle-23%20MB-2f6f5e" alt="Sekitar 23 MB saat diam">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-e0a15c" alt="Lisensi: MIT"></a>
</p>

<p align="center"><a href="README.md">English</a></p>

Lontar adalah catatan proyek di komputermu yang dipakai bersama oleh asisten AI.
Ia menyimpan catatan, mengindeks berkas, melacak tugas, dan menjalankan
pemeriksaan yang menentukan sebuah tugas sudah selesai atau belum. Semuanya
tersimpan dalam satu berkas SQLite di disk kamu.

Claude Desktop, Claude Code, OpenCode, Cursor, Gemini CLI, dan Zed tersambung
lewat MCP dan membaca keadaan yang sama. Lontar hanya memakai pustaka bawaan
Python. Tidak perlu akun, kunci API, daemon, model embedding, atau GPU. Satu
proses MCP memakai sekitar 23 MB saat diam. Jalan di Windows, macOS, dan Linux.

<p align="center">
  <img src="assets/demo.gif" alt="Demo: tugas gagal, pemeriksa jalan, tugas jadi hijau, satu catatan disimpan dan ditemukan" width="900">
</p>

Alat ingatan obrolan menyimpan apa yang pernah dibicarakan. Lontar juga
menyimpan posisi proyek: tugas mana yang lulus pemeriksaan, dokumen mana yang
masih punya bagian kosong, dan apakah skill hasil tulis ulang skornya lebih baik
dari yang lama.

## Isinya

| Bagian | Fungsinya |
|---|---|
| Ingatan bersama | Catatan dalam satu berkas SQLite, dicari dengan FTS5, dilayani ke semua klien MCP |
| Indeks proyek | Ringkasan beberapa ratus kata tentang repo, jadi asisten tidak perlu membaca 50 berkas |
| Daftar tugas | Tugas jadi `done` kalau pemeriksanya keluar dengan kode 0. `--force` boleh dipakai dan dicatat |
| Dokumen perancangan | Empat belas dokumen. `check` gagal selama ada bagian wajib yang kosong |
| Latihan skill | Menulis ulang skill dari kegagalan yang terukur, dan menyimpannya hanya kalau skor validasi naik |
| Arena | Membandingkan skill dengan versi aslinya, atau dengan alat lain, lewat skor. Keluar 0 hanya kalau menang |
| Dasbor | Satu halaman berisi tugas dan catatan terbaru |
| Ringkasan mingguan | Rangkuman berita dari RSS resmi |

## Mulai cepat

macOS atau Linux, dengan Python 3.10+:

```bash
curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
```

Windows, PowerShell dengan Python 3.10+:

```powershell
irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
```

Tanpa Python, unduh binary dari [Releases](https://github.com/herbayulet/lontar/releases):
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

Di Windows pakai `python`, bukan `python3`. Paket npm sudah disiapkan tapi belum
terbit, jadi pakai salah satu jalur di atas.

Untuk melihat dasbor di browser:

```bash
python3 src/dashboard.py --serve
```

Perintah ini mencetak `http://127.0.0.1:8766/`, membuka browser, dan membuat
ulang halamannya setiap kali dibuka. Tampilannya mengikuti pengaturan terang
atau gelap di sistemmu. Untuk berkas statis, pakai `--out dashboard.html`.

Semua jalur pemasangan, cara menghapus, dan perbaikan untuk galat umum ada di
[docs/INSTALL.md](docs/INSTALL.md).

## Dibandingkan alat ingatan obrolan

| | Alat ingatan obrolan | Lontar |
|---|---|---|
| Yang disimpan | prompt dan ringkasan | keadaan proyek, tugas, pemeriksa, skill |
| Kapan ditulis | setiap giliran, diringkas | prompt apa adanya, ditambah satu catatan pendek saat tugas selesai |
| Bukti | tidak ada | kode keluar, skor, `arena.json` |
| Bisa dipakai di | satu aplikasi | semua klien MCP |
| Tugas yang belum selesai | tidak diperiksa | `report` keluar non-nol sampai semua tugas lulus |

Kalau kamu cuma butuh catatan percakapan, alat yang lebih kecil sudah cukup.
Lontar untuk pekerjaan yang harus selesai dan bisa diperiksa.

<p align="center">
  <img src="assets/architecture.svg" alt="Asisten berbicara ke Lontar lewat MCP; Lontar menyimpan ingatan, indeks proyek, tugas, dan dokumen dalam satu berkas SQLite" width="880">
</p>

## Daftar tugas

Kasih agen lima tugas, dan ia bisa saja menyelesaikan yang paling gampang lalu
bilang semuanya beres. Daftar tugas mengikat tiap tugas ke sebuah perintah, jadi
statusnya datang dari kode keluar, bukan dari omongan agen.

```bash
python3 src/tasks.py add "Laporan klien siap" --check "test -f laporan.pdf"
python3 src/tasks.py add "Telepon akuntan" --manual
python3 src/tasks.py check
python3 src/tasks.py report
```

- `check` menjalankan tiap perintah di folder proyek. Kode keluar 0 berarti lulus.
- `done` tidak mengubah status kalau pemeriksanya gagal.
- `--force` menandai tugas `forced`, jadi jalan pintasnya terlihat di laporan.
- `report` keluar non-nol selama masih ada tugas yang belum selesai.
- Tugas `--manual` tidak bisa diperiksa mesin. Kamu menutupnya sendiri.

Pemeriksaan yang lulus hanya membuktikan sebuah perintah keluar dengan kode 0 di
berkas yang sekarang. Itu tidak membuktikan pekerjaannya benar.

## Latihan skill

<p align="center">
  <img src="assets/coach.svg" alt="Siklus latihan skill: jalankan tugas, kumpulkan kegagalan, tulis beberapa kandidat, gerbang validasi, terima atau tolak, hasilkan skill.card.md" width="900">
</p>

```bash
python3 src/coach.py --skill skill.md --tasks tasks.json --out runs/hari-ini --candidates 2
```

1. Jalankan tugas latih dengan skill yang sekarang.
2. Minta model menulis beberapa versi baru berdasarkan kegagalannya.
3. Beri skor tiap kandidat di tugas latih dan di tugas validasi yang terpisah.
4. Simpan kandidat hanya kalau skor validasinya naik, atau sama tapi tokennya lebih sedikit.
5. Tulis `skill.best.md` dan `skill.card.md`.

Kartunya memuat skor:

```
| Tugas latih            | 8 |
| Tugas validasi         | 3 |
| Kandidat diterima      | 2 |
| Skor latih akhir       | 0.88 |
| Skor validasi akhir    | 0.67 |
```

Untuk membandingkan hasilnya dengan skill asli dan, kalau ada, alat lain:

```bash
python3 src/arena.py --skill skill.md --tasks tasks.json --out runs/arena --opponent-cmd "alat-lawan"
```

`arena.py` keluar 0 hanya kalau skill hasil latihan mengalahkan skill asli
minimal sebesar `--min-gain` dan tidak kalah dari lawan.

## Dokumen perancangan

```bash
python3 src/blueprint.py new --out docs/blueprint --name "Aplikasi Saya" --profile light
python3 src/blueprint.py check --dir docs/blueprint
```

Profil: `light` (5 dokumen), `standard` (10), `full` (14, bawaan). `new` mencatat
profil yang dipilih, jadi `check` hanya memeriksa dokumen yang kamu pilih. Proyek
kecil tidak perlu memaksakan empat belas dokumen.

| Berkas | Kepanjangan | Menjawab apa |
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
| `RUNBOOK.md` | Operations Runbook | Deploy, rollback, pemantauan, alarm, insiden umum |
| `DRP.md` | Disaster Recovery Plan | RTO dan RPO, backup, uji pemulihan, komunikasi |

Setiap bagian wajib diperiksa. Satu bagian kosong membuat pemeriksaan gagal.

## Perintah lain

| Perintah | Fungsinya |
|---|---|
| `memory.py` | Catatan, pencarian FTS5, MCP lewat stdio dan HTTP dengan token |
| `project.py` | Indeks folder berisi simbol, judul, dan ringkasan. `allow` mengatur akses MCP |
| `dashboard.py` | Tugas dan catatan terbaru dalam satu halaman. `--serve` memberi URL lokal |
| `news.py` | Ringkasan RSS mingguan, tanpa duplikat, enam berita per sumber |
| `local.py`, `setup.py` | Baca RAM dan VRAM, sarankan model Ollama yang muat |
| `install.py` | Tulis konfigurasi Claude Desktop, dengan cadangan dan tanpa hak admin |

## Model lokal

<p align="center">
  <img src="assets/brain.svg" alt="Model dense menyalakan semua bobot; MoE memuat semua bobot tetapi hanya mengaktifkan sebagian per token" width="900">
</p>

`python3 src/local.py` membaca RAM dan VRAM, lalu mencetak kelas ukuran model dan
perintah Ollama. Laptop 16 GB tanpa GPU khusus dapat model 4B sampai 8B pada Q4,
bukan model dengan satu triliun parameter.

Parameter adalah satu angka hasil belajar, disebut bobot. Model dense memakai
semua bobot untuk setiap token. Model mixture of experts memuat semua bobot tapi
hanya melewatkan tiap token ke beberapa ahli, jadi hemat komputasi dan tidak
hemat memori. Parameter yang lebih banyak belum tentu membuat model lebih baik.
Data latih dan arsitektur juga berpengaruh.

## Asisten mana yang bisa membaca folder lokal

| Asisten | Folder lokal | Caranya |
|---|---|---|
| Claude Desktop | ya | `python src/install.py --claude`, lalu restart |
| Claude Code, Cursor, Gemini CLI | ya | `lontar install --claude-code`, `--cursor`, `--gemini` |
| OpenCode | ya | tambahkan entri MCP |
| Zed | ya | perintah stdio yang sama |
| Claude web, ChatGPT web, Gemini app | tidak | unggah hasil ekspor |
| ChatGPT desktop | hanya dari jarak jauh | terowongan HTTPS dan paket berbayar |

`python src/memory.py serve --http` mencetak URL dan token. Layanan ini hanya
mengikat `127.0.0.1` dan menolak permintaan tanpa header `Authorization: Bearer`.

## Kesadaran sesi

Tanya "kamu ingat keputusan kita sebelumnya?" dan asisten mencarinya sendiri,
tanpa kamu menyebut nama tool. `session_context` mengembalikan klien yang
tersambung, folder, catatan terakhir, dan transkrip lokal terakhir yang bisa
dibaca. Ia tidak bisa membaca riwayat obrolan di dalam Claude Desktop, ChatGPT,
atau Gemini, karena aplikasi itu tidak menyediakan API resmi. Lihat
[docs/SESSIONS.md](docs/SESSIONS.md).

## Privasi

- Semuanya tersimpan di SQLite dan berkas lokal. Tidak ada telemetri.
- Catatan bersifat privat kecuali kamu tandai `public`.
- MCP hanya bisa membaca folder yang kamu daftarkan lewat `project.py allow`.
- Pengindeks melewati berkas `.env`, kunci privat, `node_modules`, dan hasil build.
- Jangan commit `memory.db`.

## Tes

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
```

Rangkaian tes yang sama berjalan di Linux, macOS, dan Windows lewat CI.

## Status

Tahap awal. Ingatan, indeks proyek, tugas, dasbor, latihan skill, arena,
blueprint, dan berita sudah jalan dan diuji. Arena belum pernah dijalankan
melawan alat optimasi skill lain, jadi repo ini tidak membuat klaim perbandingan.

Apa yang sudah diuji, diukur, dan masih terbuka: [docs/QA.md](docs/QA.md).

## Lisensi

MIT.
