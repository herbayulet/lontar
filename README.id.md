# Lontar

**Satu ingatan lokal untuk semua asisten AI.** Claude Desktop, OpenCode, Cursor, Zed, dan apa pun yang mendukung MCP bisa membaca dan menulis catatan yang sama.

Tanpa cloud. Tanpa akun. Tanpa kunci API. Hanya pustaka bawaan Python.

[![test](https://github.com/herbayulet/lontar/actions/workflows/test.yml/badge.svg)](https://github.com/herbayulet/lontar/actions/workflows/test.yml)
[![licensi: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](https://www.python.org/downloads/)

English: [README.md](README.md)

## Masalahnya

Tiap asisten menyimpan ingatannya sendiri. Claude ingat satu hal, ChatGPT lain, editor ketiga. Kamu mengulang hal yang sama, dan konteks yang susah payah dibangun bulan lalu hilang.

## Solusinya

Satu berkas SQLite di mesinmu, disajikan ke semua asisten lewat server MCP lokal.

- **Pencarian yang benar.** Teks penuh, bukan tebak-tebakan potongan kata.
- **Privat secara bawaan.** Tiap catatan `private` kecuali kamu tandai `public`.
- **Ekspor yang aman.** Satu perintah menghasilkan Markdown untuk manusia dan JSONL untuk impor ulang. Catatan privat tidak pernah keluar.
- **Tidak terkunci.** SQLite biasa, Markdown biasa, JSON biasa. Bisa dibaca alat apa pun.
- **Tanpa dependensi.** Tidak perlu pip install, tidak perlu virtualenv. Cukup Python 3.10 ke atas.

## Mulai cepat

```bash
git clone https://github.com/herbayulet/lontar
cd lontar
python3 memory.py init
python3 memory.py add "Keputusan: terbit tiap Selasa" --tags posting --project drama
python3 memory.py search "terbit"
```

Di Windows pakai `python`, bukan `python3`.

Selesai. Catatanmu ada di `~/.agent-harness/memory.db` (`%USERPROFILE%\.agent-harness\memory.db` di Windows).

## Sambungkan ke asisten

Perintah servernya:

```
python3 /path/penuh/lontar/memory.py serve
```

### Claude Desktop

Edit `claude_desktop_config.json`:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "memory": {
      "command": "python3",
      "args": ["/path/penuh/lontar/memory.py", "serve"]
    }
  }
}
```

Tutup dan buka ulang Claude Desktop. Empat alat muncul: `memory_add`, `memory_search`, `memory_get`, `memory_stats`.

### OpenCode

Di `~/.config/opencode/opencode.jsonc`:

```jsonc
{
  "mcp": {
    "memory": {
      "type": "local",
      "command": ["python3", "/path/penuh/lontar/memory.py", "serve"]
    }
  }
}
```

### Cursor dan Zed

Perintah stdio yang sama. Cursor: `~/.cursor/mcp.json`. Zed: `settings.json`, bagian `context_servers`.

### ChatGPT desktop

ChatGPT desktop memakai MCP jarak jauh, bukan proses lokal. Sementara pakai ekspor Markdown lalu tempel ke percakapan. Jembatan HTTP ada di rencana.

### Asisten jarak jauh (HTTP)

```bash
python3 memory.py serve --http
```

Perintah ini menampilkan URL dan token. Token tersimpan di `~/.agent-harness/http_token` dan harus dikirim sebagai `Authorization: Bearer <token>`. Bawaannya hanya mengikat `127.0.0.1`, jadi tidak terbuka ke jaringanmu.

ChatGPT desktop tidak bisa menjangkau localhost. Untuk memakainya, pasang terowongan HTTPS publik di depan server ini (misalnya `cloudflared tunnel --url http://127.0.0.1:8765`), lalu daftarkan URL HTTPS itu sebagai connector dengan bearer token.

## Daftar tugas yang tidak bisa bohong

Beri agen lima tugas, dia bisa menyelesaikan yang paling gampang lalu bilang selesai semua. Daftar ini mencegahnya: tugas ditandai selesai hanya kalau pemeriksa mesin bilang lulus.

```bash
python3 tasks.py add "Laporan klien siap" --check "test -f laporan.pdf" --project .
python3 tasks.py add "Telepon akuntan" --manual --project .
python3 tasks.py check
python3 tasks.py report
```

- `check` menjalankan perintah di dalam proyek. Keluar 0 berarti lulus.
- `done` menolak mengubah status kalau pemeriksanya gagal.
- `--force` mencatat `forced`, bukan `done`, jadi jalan pintas karena terburu-buru tetap terlihat.
- `report` menampilkan semua tugas dengan bukti dan keluar non-nol selama masih ada yang belum selesai.

Agen sebaiknya membaca tabel itu dan mengulanginya, bukan menulis "semua selesai".

## Mengenali proyek tanpa menyalin seluruhnya

```bash
python3 project.py index --project .
python3 project.py search "build_prompt"
python3 project.py brief --project .
python3 project.py allow --project .    # izinkan alat MCP membaca folder ini
```

- Indeks menyimpan path, simbol, heading Markdown, dan ringkasan pendek. Bukan seluruh isi.
- `brief` mencetak beberapa ratus kata: jenis berkas, titik masuk, dokumen penting, berkas terbaru, tugas yang belum selesai.
- Penyegaran otomatis. Setiap `brief` atau `search` memeriksa waktu ubah berkas dan hanya memproses yang berubah. Tanpa penjadwal, tanpa cron, tanpa Actions.
- Hanya folder yang ditambahkan lewat `allow` bisa dibaca lewat MCP. `.env`, kunci privat, `node_modules`, dan hasil build dilewati.

## Dashboard

```bash
python3 dashboard.py --out dashboard.html
```

Satu berkas statis berisi tabel tugas tiap proyek dan catatan terbaru. Buka di peramban apa pun. Tanpa server, tanpa aset luar, semua nilai di-escape.

## Model lokal apa yang cocok untuk mesin ini?

```bash
python3 local.py
```

Membaca RAM dan VRAM, lalu mencetak kelas ukuran dan perintah Ollama yang masuk akal. Tidak mengunduh apa pun. Model MoE disebut terpisah karena semua bobot tetap dimuat, walaupun hanya sebagian aktif per token.

## Pelatih: perbaiki skill lewat uji

```bash
python3 coach.py --skill skill.md --tasks tasks.json --out runs/hari-ini
```

Menjalankan tugas dengan skill sekarang, meminta model menulis ulang skill dari kegagalannya, lalu menyimpan hanya kalau skor validasi naik. Tugas latih dan validasi dipisah, jadi skill tidak bisa menghafal pemeriksa. Hasilnya `skill.best.md` plus riwayat skor.

CLI agen apa pun bisa dipakai: berikan `--cmd` dan taruh `$COACH_PROMPT` di posisi prompt.

## Arena: klaim menang hanya dengan angka

```bash
python3 arena.py --skill skill.md --tasks tasks.json --out runs/arena --repeat 2
```

Membandingkan tiga hal di tugas validasi yang sama: skill asli, skill hasil pelatih ini, dan opsional skill hasil alat lain. Kode keluar 0 hanya kalau pelatih menang minimal `--min-gain` dan tidak kalah dari lawan. Angkanya disimpan di `arena.json`.

Lawan adalah perintah apa pun yang membaca `COACH_TASKS` dan `COACH_SKILL` lalu menulis hasilnya ke `COACH_OUT`, jadi adapter SkillOpt bisa dipasang tanpa mengubah repo ini. Uji kepala-kepala belum dijalankan; README baru boleh mengklaim menang setelah `arena.json` mengatakannya.

## Dokumen perancangan dengan gerbang kelengkapan

```bash
python3 blueprint.py new --out docs/blueprint --name "Aplikasi Saya"
python3 blueprint.py check --dir docs/blueprint
```

Membuat empat belas kerangka: BRD, PRD, SRS, SAD, HLD, LLD, DDD, API, UIUX, TDD, TESTPLAN, DEVPLAN, RUNBOOK, DRP. Tiap dokumen punya bagian wajib. `check` gagal selama ada bagian yang hilang atau kosong, jadi "dokumen sudah selesai" jadi jawaban mesin, bukan pendapat. Sambungkan ke daftar tugas:

```bash
python3 tasks.py add "Dokumen perancangan lengkap" --check "python3 blueprint.py check --dir docs/blueprint"
```

## Ringkasan berita mingguan tanpa API berbayar

```bash
python3 news.py --out research --days 7
```

Membaca RSS resmi di `news-sources.json`, membuang duplikat, mengambil maksimal enam berita per sumber, dan menulis `research/YYYY-MM-DD.md`. Tanpa scraping, tanpa API berbayar, tanpa akun.

Workflow GitHub Actions yang disertakan menjalankannya tiap Senin dan menyimpan hasilnya. Itu satu-satunya otomatisasi yang butuh mesin awan, karena laptopmu tidak harus menyala.

## Platform

| | Linux | macOS | Windows |
|---|---|---|---|
| Diuji di CI | ya | ya | ya |
| Python 3.10+ | ya | ya | ya |
| MCP stdio | ya | ya | ya |

## Perintah harian

```bash
python3 memory.py add "teks" --tags a,b --project kerja --visibility public
python3 memory.py search "kueri" --project kerja --limit 5
python3 memory.py list --limit 20
python3 memory.py get 12
python3 memory.py stats
```

## Ekspor

```bash
python3 memory.py export --out ./memori
```

Menghasilkan `catatan.md` dan `catatan.jsonl` berisi catatan publik saja.

```bash
python3 memory.py export --out ./cadangan --all    # cadangan lokal, jangan dipublikasikan
python3 memory.py import-jsonl ./memori/catatan.jsonl
```

## Privasi

- Semua tersimpan di mesinmu. Tanpa telemetri.
- Catatan privat kecuali ditandai `public`.
- Jangan commit `memory.db`. Biner, dan bisa memuat catatan pribadi.
- Periksa folder ekspor sebelum di-push ke mana pun.

## Rencana

- Filter tag dan pencarian tersimpan.
- Pencarian embedding opsional yang tetap jalan offline.
- Pemasang satu berkas untuk orang yang tidak pernah membuka terminal.

## Uji

```bash
python3 test_memory.py
```

Tes yang sama berjalan di Linux, macOS, dan Windows lewat CI.

## Lisensi

MIT.
