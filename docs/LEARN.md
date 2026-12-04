# Jaringan saraf kecil

`src/learn.py` adalah satu-satunya bagian Lontar yang "belajar". Bentuknya
sengaja kecil: dua lapis bobot, 16 unit tersembunyi, dilatih dengan RMSprop di
atas tabel `traces`. Tanpa GPU, tanpa PyTorch, tanpa unduhan model, tanpa
dependensi di luar pustaka standar Python.

Ini bukan model bahasa. Ini pengklasifikasi biner: dari jejak kerja yang sudah
ada, ia menebak peluang sebuah kombinasi (agent, model, skill, jenis tugas)
lulus check berikutnya.

## Kenapa ada

`coach.py` memilih kandidat skill dengan mencoba semuanya. Kalau riwayatmu sudah
cukup, tebakan awal yang lebih baik menghemat percobaan. Model ini mengisi satu
kotak itu saja.

Ia tidak menggantikan check. Check tetap satu-satunya sumber kebenaran; model
hanya menebak lebih awal.

## Pakai

```bash
python3 src/learn.py train --project .
python3 src/learn.py eval  --project .
python3 src/learn.py predict --agent producer --model gpt --skill playbook
python3 src/learn.py info
```

Atau dari jejak yang sudah tercatat:

```bash
python3 src/traces.py stats --model
```

`stats --model` melatih, menguji di data terbaru, dan hanya menyimpan bobot
kalau model mengalahkan tebakan terbanyak. Bobot ada di
`$AGENT_HARNESS_HOME/learn.json` — data turunan, boleh dihapus dan dilatih ulang.

## Batas yang harus kamu tahu

- **Butuh minimal 40 trace.** Di bawah itu modul menolak melatih dan Lontar
  kembali ke perilaku lamanya. Belajar dari sepuluh contoh adalah menebak dengan
  kostum.
- **Uji di masa depan, bukan acak.** Data dibelah berdasarkan urutan waktu:
  latih di jejak lama, uji di jejak baru. Belah acak akan membocorkan masa depan
  dan membuat angkanya terlalu bagus.
- **Skornya untuk mengurutkan, bukan peluang terkalibrasi.** Gunanya memilih
  kandidat mana yang dicoba dulu. Jangan dilaporkan sebagai persentase
  keberhasilan.
- **Fitur dari kolom, bukan isi kode.** Yang dilihat model: agent, model, skill,
  kata di judul, dan kata di perintah check. Ia tidak membaca isi repo.
- **Tidak ada unduhan.** Berbeda dari `docs/ML-SKILLS.md` yang menyambung tool
  luar, modul ini berjalan offline penuh.

## Kapan naik ke PyTorch

Kalau kamu ingin reranker untuk `recall` (pasangan query–catatan), itu model
lain dengan data lain. Di situ ONNX Runtime lebih hemat 19× daripada PyTorch
untuk inference, dan PyTorch baru masuk kalau kamu benar-benar melatih bobot
sendiri. Lihat `docs/ML-SKILLS.md` untuk urutan yang tidak membengkakkan core.
