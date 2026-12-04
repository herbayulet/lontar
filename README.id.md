<p align="center">
  <img src="assets/hero.svg" alt="Lontar: kerja yang membuktikan dirinya. Ingat, periksa, buktikan." width="1100">
</p>

<p align="center">
  <a href="https://github.com/herbayulet/lontar/actions/workflows/test.yml"><img src="https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg" alt="Status tes"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/idle-23%20MB-2f6f5e" alt="Sekitar 23 MB saat diam">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-e0a15c" alt="Lisensi: MIT"></a>
</p>

<p align="center"><a href="README.md">English</a></p>

Asistenmu lupa isi proyek setiap kali sesi baru. Ia bilang tugas selesai padahal
belum. Keputusan minggu lalu tenggelam di riwayat obrolan.

Lontar menyimpan satu catatan lokal yang dipakai semua asistenmu: catatan,
ringkasan proyek, tugas yang terikat ke perintah nyata, dan hasil perintah itu.
Semuanya di disk kamu, dalam satu berkas SQLite. Tanpa akun, tanpa daemon, tanpa
model awan, tanpa GPU. Satu proses MCP memakai sekitar 23 MB saat diam.

Lontar tidak membuat asistenmu lebih pintar. Lontar membuat pekerjaan bisa
diperiksa.

## Pemasangan

macOS atau Linux, Python 3.10+:

```bash
curl -fsSL https://raw.githubusercontent.com/herbayulet/lontar/main/install.sh | sh
```

Windows dengan Claude Desktop, satu berkas, tanpa Python:

[Unduh `lontar-windows.mcpb`](https://github.com/herbayulet/lontar/releases/latest/download/lontar-windows.mcpb)
lalu buka. Claude Desktop menampilkan dialog pemasangan dan menulis entri MCP
sendiri. Pasang berkas yang sama lagi untuk memperbarui.

Windows, PowerShell, untuk klien lain:

```powershell
irm https://raw.githubusercontent.com/herbayulet/lontar/main/install.ps1 | iex
```

Tanpa Python? Unduh `lontar-windows.exe`, `lontar-macos`, atau `lontar-linux`
dari [Releases](https://github.com/herbayulet/lontar/releases). Binary itu dari
0.4.1; skrip di atas memasang `main` terbaru. Binary belum ditandatangani, jadi
siap-siap peringatan SmartScreen atau Gatekeeper.

Lalu sambungkan klien:

```bash
lontar install --opencode      # OpenCode, dengan hook prompt
lontar install --claude        # Claude Desktop
lontar install --claude-code   # Claude Code, dengan hook prompt
lontar install --cursor
lontar install --gemini
```

Tiap perintah mencadangkan konfigurasi klien lebih dulu. Mulai ulang klien
setelahnya. Rincian dan masalah umum ada di [docs/INSTALL.md](docs/INSTALL.md).

Dari source:

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 src/memory.py init
python3 src/project.py index --project .
python3 src/project.py brief --project .
python3 src/demo.py --fast
```

Di Windows pakai `python`, bukan `python3`. Paket npm sudah disiapkan tetapi
belum terbit.

## Melihat isinya

```bash
python3 src/dashboard.py --serve
```

Perintah ini mencetak `http://127.0.0.1:8766/`, membuka browser, dan membuat
ulang halaman setiap kali dibuka. Semua catatan tampil penuh, dengan kotak
pencarian. Untuk berkas statis, pakai `--out dashboard.html`.

<p align="center">
  <img src="assets/dashboard.png" alt="Dasbor Lontar: satu tugas lulus, dua terbuka, tiga catatan dengan pencarian" width="1000">
</p>

Demo menjalankan seluruh alur di folder sementara.

<p align="center">
  <img src="assets/demo.gif" alt="Tugas gagal, pemeriksa jalan, tugas jadi hijau, satu catatan disimpan dan ditemukan" width="900">
</p>

## Yang kamu dapat

| Bagian | Fungsinya |
|---|---|
| Ingatan bersama | Catatan di satu SQLite, dicari dengan FTS5, dibaca semua klien MCP |
| Indeks proyek | Ringkasan pendek repo, jadi asisten tidak membaca 50 berkas dulu |
| Daftar tugas | Tugas jadi `done` kalau pemeriksanya keluar 0. `--force` dicatat, tidak disembunyikan |
| Bukti basi | Hasil lulus ditandai stale saat berkas berubah, dan `report` gagal sampai dijalankan ulang |
| Jejak kegagalan | Setiap check meninggalkan label lulus/gagal beserta agent, model, dan skill |
| Model kecil (eksperimental) | Jaringan 16 unit yang dilatih dari jejak itu, untuk mengurutkan skill mana yang dicoba dulu |
| Latihan skill (eksperimental) | Skill hasil tulis ulang hanya disimpan kalau skornya naik di tugas yang tidak dipakai menulisnya |
| Gerbang ML (eksperimental) | GEPA, DSPy, atau optimizer apa pun boleh mengusulkan; Lontar yang memutuskan |
| Dokumen perancangan (eksperimental) | 5, 10, atau 14 dokumen dengan bagian wajib. Bagian kosong menggagalkan check |
| Dasbor | Satu halaman lokal berisi tugas dan semua catatan, bisa dicari |
| Jangkauan klien | Claude Desktop, Claude Code, OpenCode, Cursor, Gemini CLI, Zed |

<p align="center">
  <img src="assets/architecture.svg" alt="Klien berbicara MCP ke satu proses lokal; memory, indeks proyek, tugas, traces, klaim, dan dasbor membaca satu berkas SQLite" width="880">
</p>

"Eksperimental" berarti perintah dan keluarannya bisa berubah, dan belum ada
benchmark independen. Inti tidak bergantung padanya.

## Biaya yang dipakai

Dua angka penting setiap sesi: yang disuntik ke konteks, dan yang berjalan di
mesinmu.

- Blok sesi dibatasi 2.600 karakter, sekitar 650 token.
- Brief proyek di sini 623 karakter; indeks yang diringkasnya 21.479 karakter
  dari 83 berkas.
- Menyimpan prompt satu insert SQLite. Plugin OpenCode memakai satu worker Python
  per sesi, jadi dua puluh prompt memakai 114 ms, bukan 2.002 ms dari dua puluh
  proses terpisah.
- Hasil `project_search` 160 karakter per berkas.
- Tidak ada model embedding, dan tidak ada panggilan model untuk menyimpan atau
  mencari catatan.
- `learn.py` hanya melatih saat kamu memanggilnya. Tidak ada yang berjalan di
  latar belakang.
- Kedua klaim ukuran diperiksa: `python3 src/claims.py --check-budget` dan
  `--check-brief`.

## Bedanya dengan alat ingatan obrolan

Alat ingatan obrolan menyimpan apa yang pernah dibicarakan. Lontar menyimpan
posisi proyek: tugas mana yang lulus, dokumen mana yang belum lengkap, apakah
skill baru benar-benar lebih baik. Itu penting saat pekerjaan harus diserahkan
ke agent lain, atau saat kamu perlu bukti bahwa pekerjaan sudah selesai.

| | Ingatan obrolan | Lontar |
|---|---|---|
| Yang disimpan | prompt dan ringkasan | keadaan proyek, tugas, pemeriksa, skill |
| Kapan ditulis | setiap giliran, diringkas | prompt dengan rahasia umum disensor, plus satu catatan saat tugas selesai |
| Bukti | tidak ada | kode keluar, skor, `arena.json` |
| Jangkauan | satu aplikasi | semua klien MCP |
| "Selesai" | kata model | perintah keluar 0 |

Kalau kamu hanya butuh catatan percakapan, alat yang lebih kecil cukup. Lontar
untuk pekerjaan yang harus selesai.

## Daftar tugas

Kasih agen lima tugas, dan ia bisa menyelesaikan yang paling gampang lalu bilang
semuanya beres. Daftar tugas mengikat tiap tugas ke perintah, jadi statusnya
datang dari kode keluar.

```bash
python3 src/tasks.py add "Laporan klien siap" --check "test -f laporan.pdf"
python3 src/tasks.py add "Telepon akuntan" --manual
python3 src/tasks.py check
python3 src/tasks.py report
```

- `check` menjalankan tiap perintah di folder proyek. Kode keluar 0 berarti lulus.
- `done` menolak mengubah status kalau pemeriksa gagal.
- `--force` menandai tugas `forced`, dan laporan menampilkannya.
- `report` keluar non-nol selama ada tugas belum selesai atau buktinya stale.
- Tugas `--manual` tidak bisa diperiksa mesin. Kamu menutupnya sendiri.

Lulus berarti sebuah perintah keluar 0 untuk berkas saat itu. Itu bukan bukti
pekerjaannya bagus. Setiap lulus menyimpan sidik jari proyek, jadi saat berkas
berubah hasilnya menjadi `stale` dan laporan gagal sampai `check` dijalankan lagi.

## Jejak kegagalan

Setiap check mesin menulis satu baris: proyek, tugas, agent, model, skill,
perintah, lulus atau gagal, bukti. Tidak ada model yang menilai.

```bash
python3 src/traces.py stats
python3 src/traces.py list --only fail
python3 src/traces.py export --out dataset.jsonl
```

Isi kolomnya saat menambah tugas:

```bash
python3 src/tasks.py add "Eval 01" --check "python3 eval/run.py --only 01" \
  --agent producer --model qwen3:8b --skill playbook
```

Rahasia di perintah dan bukti disensor sebelum disimpan. Jejak ini label, bukan
dataset latih untuk model obrolan.

## Model kecil dari jejakmu sendiri

`src/learn.py` satu-satunya bagian Lontar yang melatih bobot. Dua lapis, 16 unit
tersembunyi, RMSprop, hanya pustaka standar. Ia membaca `traces` dan menebak
seberapa besar peluang kombinasi agent, model, dan skill lulus check berikutnya.
Tanpa GPU, tanpa unduhan, tanpa PyTorch.

```bash
python3 src/learn.py train   --project .
python3 src/learn.py eval    --project .
python3 src/learn.py predict --agent producer --model qwen3:8b --skill playbook
python3 src/traces.py stats  --model
```

Contoh keluaran pada 120 trace (sintetis, jadi angkanya ilustrasi, bukan
benchmark):

```text
$ python3 src/traces.py stats --model
120 traces, 48 pass, 72 fail
...
model: 96 latih / 24 uji, akurasi 0.88 vs tebakan terbanyak 0.59 (+0.28), brier 0.117
bobot disimpan di ~/.agent-harness/learn.json

$ python3 src/learn.py predict --agent producer --model qwen3:8b --skill playbook
0.742
```

- Di bawah 40 trace ia menolak melatih dan Lontar kembali ke perilaku lamanya.
- Belah datanya menurut waktu: latih di jejak lama, uji di jejak baru, supaya
  skornya tidak dibesar-besarkan oleh masa depan.
- Bobot hanya disimpan kalau model mengalahkan tebakan terbanyak. Kalau tidak,
  berkas tidak disentuh dan kamu diberi tahu.
- Skornya untuk mengurutkan kandidat. Bukan peluang terkalibrasi, dan tidak
  pernah menggantikan check.

Batas dan detail: [docs/LEARN.md](docs/LEARN.md).

## Latihan skill dan ML

<p align="center">
  <img src="assets/coach.svg" alt="Siklus latihan skill: jalankan tugas, kumpulkan kegagalan, tulis kandidat, gerbang validasi, terima atau tolak, hasilkan skill.card.md" width="900">
</p>

```bash
python3 src/coach.py --skill skill.md --tasks tasks.json --out runs/hari-ini --candidates 2
```

1. Jalankan tugas latih dengan skill sekarang.
2. Minta model menulis beberapa versi baru dari kegagalannya.
3. Beri skor tiap kandidat di tugas latih dan di tugas validasi terpisah.
4. Simpan kandidat hanya kalau validasi naik, atau sama dengan token lebih sedikit.
5. Tulis `skill.best.md` dan `skill.card.md`.

Optimizer eksternal boleh mengambil langkah 2. Gerbangnya tetap di Lontar:

```bash
python3 src/optimize.py --skill skill.md --tasks tasks.json \
  --cmd "python3 agent.py" --optimizer-cmd "python3 gepa_wrap.py" \
  --out runs/gepa --min-gain 0.05
```

Optimizer membaca JSON dari stdin dan mencetak kandidat skill. GEPA, DSPy, atau
skrip shell semuanya bisa. `optimize.py` keluar 0 hanya kalau validasi naik
minimal `--min-gain`; kandidat yang ditolak tetap disimpan untuk ditinjau. Lontar
tidak mengimpor pustaka ML. Satu jaringan yang ia latih adalah miliknya sendiri,
dari jejakmu; lihat bagian di atas.

Bandingkan hasilnya dengan skill asli atau alat lain:

```bash
python3 src/arena.py --skill skill.best.md --tasks tasks.json \
  --out runs/arena --opponent-cmd "alat-lain"
```

`arena.py` keluar 0 hanya kalau menang. Belum ada benchmark publik, jadi repo ini
tidak mengklaim mengalahkan optimizer lain.

## Benchmark

Belum ada benchmark publik, dan tidak ada klaim bahwa Lontar mengalahkan alat
lain. Runner-nya sudah ada supaya klaim bisa diuji nanti:

```bash
python3 benchmarks/run.py --tasks benchmarks/example/tasks.json \
  --cmd 'python3 agent.py' --label baseline --out runs/bench --repeats 3
```

Hasilnya mencatat pass rate, token, dan waktu per run, termasuk kegagalan. Aturan
run yang adil, dan arti "independen": [benchmarks/README.md](benchmarks/README.md).

## Dokumen perancangan

```bash
python3 src/blueprint.py new --out docs/blueprint --name "Aplikasi Saya" --profile light
python3 src/blueprint.py check --dir docs/blueprint
```

Profil: `light` (5 dokumen), `standard` (10), `full` (14, bawaan). `new` mencatat
profil yang dipilih, jadi `check` hanya memeriksa dokumen yang kamu pilih. Proyek
kecil tidak perlu empat belas dokumen.

Set lengkapnya dari BRD sampai DRP. Setiap bagian butuh satu kalimat minimal 40
karakter; `todo`, `tbd`, dan pengisi kosong lain menggagalkan perintah.

## Klien

| Klien | Tool MCP | Hook prompt |
|---|---|---|
| OpenCode | ya | ya |
| Claude Code | ya | ya |
| Gemini CLI | ya | ya |
| Claude Desktop | ya | tidak |
| Cursor | ya | tidak |
| Zed, Codex | ya, entri manual | tidak |
| Claude web, ChatGPT web, Gemini web | tidak ada akses lokal | tidak |

"Hook prompt" berarti prompt pertama di sesi mendapat konteks lokal singkat, dan
prompt disimpan lokal dengan rahasia umum disensor. Klien tanpa hook tetap
memakai instruksi MCP dan memanggil tool konteks saat kamu bertanya soal
pekerjaan sebelumnya.

Tanya biasa saja: "kamu ingat keputusan kita sebelumnya?" Kamu tidak perlu
menyebut nama tool.

## Privasi

- Semua di SQLite dan berkas lokal. Tidak ada telemetri.
- Catatan privat kecuali kamu tandai `public`.
- MCP hanya membaca folder yang kamu daftarkan lewat `project.py allow`. Symlink dilewati.
- Pengindeks melewati `.env`, kunci privat, `node_modules`, hasil build, dan folder konfigurasi agent.
- Prompt, catatan, dan bukti disensor untuk rahasia umum sebelum disimpan. Perintah check disimpan apa adanya karena harus dijalankan ulang. Sensor ini usaha terbaik; matikan capture dengan `LONTAR_CAPTURE=0`.
- Naik versi skema menyalin `memory.db` ke berkas `.bak-` bertanggal sebelum mengubah apa pun.
- Jangan commit `memory.db`.

## Batas

- Lulus check adalah bukti, bukan jaminan kualitas.
- Sidik jari memakai path, ukuran, dan mtime. Perubahan yang mempertahankan keduanya bisa lolos.
- Prompt injection lewat teks repo belum tuntas.
- Installer Windows dan macOS diuji di CI, belum di mesin fisik.
- Coach dan arena belum punya benchmark independen.

## Tes

```bash
for t in tests/test_*.py; do python3 "$t" || break; done
node integrations/opencode/plugin.test.mjs
```

Rangkaian yang sama berjalan di Linux, macOS, dan Windows, Python 3.10 dan 3.12.
Apa yang diuji, diukur, dan masih terbuka: [docs/QA.md](docs/QA.md).

Sembilan klaim tentang repo ini punya perintah di belakangnya:
`python3 src/claims.py` menjalankan semuanya dan keluar 0 hanya selama masih
benar. Daftarnya di [docs/CLAIMS.md](docs/CLAIMS.md). Tidak ada yang meminta kamu
percaya begitu saja pada README — jalankan sendiri, lalu nilai.

## Status

Tahap awal. Intinya adalah ingatan, indeks proyek, tugas, traces, dasbor, dan
pemeriksa klaim; semuanya diuji di Linux, macOS, dan Windows. Coach, arena,
optimize, blueprint, dan berita eksperimental dan ditandai begitu di CLI. Arena
belum dijalankan melawan optimizer skill lain, jadi tidak ada klaim perbandingan.
Untuk siapa ini siap hari ini, dan apa yang menahan rilis lebih luas:
[docs/READINESS.md](docs/READINESS.md). Apa yang harus dibuktikan tiap versi:
[docs/ROADMAP.md](docs/ROADMAP.md). Pakai ini kalau kamu ingin pekerjaan AI-mu
diperiksa, bukan sebagai platform yang sudah selesai.

## Lisensi

MIT.
