# Panduan tim: menjalankan Model Zoo di Kaggle (5 orang, 5 notebook paralel)

Panduan langkah demi langkah untuk setiap anggota. Rincian teknis (estafet, isi output, masalah umum) ada di `notebook/PANDUAN_MODEL_ZOO.md`. Panduan ini merujuk ke bagiannya dengan tanda §.

## 1. Pembagian tugas

| Anggota | Notebook Kaggle | `PIPELINE_SHARD` | `PIPELINE_PART` | Accelerator | Tugas tambahan |
|---|---|---|---|---|---|
| Arya Putra Permana | `zoo-gpu-1` | `gpu` | `1/3` | GPU T4 x1 | – |
| Bunga Amanda Aurora | `zoo-gpu-2` | `gpu` | `2/3` | GPU T4 x1 | – |
| Ryan Zufar Ahmadi | `zoo-gpu-3` | `gpu` | `3/3` | GPU T4 x1 | – |
| Muhammad Firdaus | `zoo-cpu-2` | `classic` | `2/2` | None (CPU) | – |
| Faiz Iqbal I'tishom | `zoo-cpu-1` | `classic` | `1/2` | None (CPU) | Koordinator. Menjalankan `zoo-tune` (GPU) dan `zoo-analyze` (CPU) setelah kelima notebook selesai |

Alasan pembagian:
- Kuota GPU Kaggle sekitar 30 jam per minggu per akun. Satu bagian GPU butuh perkiraan 13–25 jam, jadi tiga bagian GPU dijalankan di tiga akun berbeda.
- Koordinator memegang bagian CPU, sehingga kuota GPU-nya masih utuh untuk `zoo-tune`.
- Setiap notebook perkiraannya 13–25 jam, atau sekitar 2 sesi Kaggle 12 jam. Angka ini kasar dan belum diukur. Waktu sebenarnya terlihat setelah sesi pertama.

Tukar orang boleh, asal **setiap baris tabel dijalankan tepat oleh satu orang** dan nilai `PIPELINE_SHARD`/`PIPELINE_PART`-nya tidak berubah.

## 2. Persiapan akun (sekali, semua anggota)

1. Login Kaggle dan verifikasi nomor HP (*Settings → Phone verification*). Tanpa verifikasi, GPU dan Internet tidak bisa dinyalakan.
2. Anggota GPU: cek sisa kuota di *Settings → Quotas* atau di panel kanan notebook. Pastikan masih ada sekitar 25 jam.

## 3. Membuat notebook (sekali, semua anggota)

1. Unduh `notebook/pipeline_model_zoo.ipynb` dari repo.
2. Di Kaggle: *Create → New Notebook → File → Import Notebook*, lalu pilih file tadi. Beri nama sesuai kolom "Notebook Kaggle" di §1, misalnya `zoo-gpu-2`.
3. Panel kanan *Settings*:
   - **Accelerator**: sesuai tabel §1.
   - **Internet**: On. Notebook mengunduh data resmi 5G-NIDD dari Etsin dan mengecek SHA-256-nya.
4. *Add Input* → dataset privat `5gnidd-hasil-v2` (hasil notebook lama, isi `paper/script/kaggle_results/`). **Semua anggota wajib.** Setiap bagian berisi `xgb` (bagian GPU) atau `dt`/`rf` (bagian CPU). Notebook memakai setelan tuning lama untuk ketiga model itu agar angkanya bisa dibandingkan dengan paper v2 (§2.4). Tanpa dataset ini, model tersebut dituning ulang dan angkanya bisa beda antar bagian. Faiz membuat dataset ini sekali, lalu membagikannya ke keempat anggota (*Settings → Sharing*, Viewer) **sebelum** siapa pun mulai.
5. Klik *+ Code* di **paling atas** notebook, lalu isi sel baru itu. Contoh untuk Bunga:

   ```python
   import os
   os.environ['PIPELINE_SHARD'] = 'gpu'
   os.environ['PIPELINE_PART'] = '2/3'
   ```

   Ganti kedua nilai sesuai baris Anda di §1. **Jangan mengubah apa pun selain sel ini.**

**Jangan** mengunggah folder `data/`, `Dataset/`, atau file `.env` ke Kaggle. Jangan menaruh API key apa pun di notebook.

## 4. Sesi pertama

1. Klik **Save Version → Save & Run All (Commit)**. Sesi berjalan di server Kaggle, jadi browser dan laptop boleh dimatikan.
2. Cek beberapa menit kemudian di tab versi (*Logs*). Pastikan:
   - Baris awal berbunyi `STAGE=RUN TAG=<tag Anda>` (misalnya `TAG=gpu-p2of3`) dan `DEVICE=cuda` untuk notebook GPU.
   - Tidak ada `PERINGATAN: shard ini berisi model GPU tetapi GPU tidak aktif`. Bila muncul, hentikan sesi, nyalakan GPU, lalu jalankan ulang.
   - Ada baris `shard <tag>: N run untuk [...]`.
3. Sesi berhenti sendiri setelah sekitar 10,5 jam. Buka versi itu dan lihat akhir log:
   - `>>> SHARD SELESAI.` berarti bagian Anda selesai. Lanjut ke §6.
   - `>>> BELUM SELESAI. ...` berarti masih ada sisa run. Lanjut ke §5.
4. **Laporkan ke grup tim**: tag Anda, jumlah run selesai, dan nilai `t=…m` di baris log terakhir. Koordinator memakainya untuk memeriksa apakah kelima notebook berjalan seimbang.

## 5. Sesi lanjutan (estafet)

1. Di notebook yang sama: *Add Input → Your Work → Notebooks*, lalu pilih **notebook ini sendiri, versi terakhir**.
2. Bila ada input versi lama, lepas saja supaya proses salin lebih cepat.
3. **Save Version → Save & Run All** lagi. Sel pengaturan di §3.5 **jangan diubah**. Bila diubah, tag-nya berubah dan semua run diulang dari awal.
4. Ulangi sampai log menulis `>>> SHARD SELESAI.`

Sesi yang mati di tengah jalan (error, koneksi, kuota) tetap aman. Run yang belum tersimpan akan diulang di sesi berikutnya.

## 6. Menyerahkan hasil ke koordinator

1. Buka versi terakhir yang berstatus `>>> SHARD SELESAI.`
2. Tab *Output* → **New Dataset**. Beri nama `zoo-hasil-<tag>`, misalnya `zoo-hasil-gpu-p2of3`. Biarkan privat.
3. Di dataset itu: *Settings → Sharing*, tambahkan akun Kaggle Faiz dengan akses **Viewer**.
4. Kirim link dataset ke grup tim.

## 7. Koordinator (Faiz): TUNE dan ANALYZE

1. **Cek keseimbangan** setelah semua anggota melapor sesi pertama (§4.4). Bila satu notebook jauh lebih lambat, misalnya bagian GPU butuh 3 sesi sedangkan bagian CPU 1 sesi, putuskan pembagian ulang **sebelum** sesi kedua dimulai (lihat bagian "Pembagian yang disarankan" di `PANDUAN_MODEL_ZOO.md` §1). Pembagian ulang berarti run dimulai lagi dari awal dengan tag baru, jadi lakukan hanya bila selisihnya besar.
2. **TUNE** (`zoo-tune`, GPU): sel paling atas berisi `os.environ['PIPELINE_STAGE'] = 'TUNE'`. Lampirkan kelima dataset `zoo-hasil-*`, lalu jalankan sampai log menulis `>>> TUNE SELESAI.` Estafetnya sama seperti §5 (§5 PANDUAN_MODEL_ZOO).
3. **ANALYZE** (`zoo-analyze`, CPU): sel paling atas berisi `os.environ['PIPELINE_STAGE'] = 'ANALYZE'`. Lampirkan kelima `zoo-hasil-*`, output terakhir `zoo-tune`, dan `5gnidd-hasil-v2`.
4. Unduh output ANALYZE ke `paper/script/kaggle_results_zoo/`. Sebelum angka baru masuk paper: perbarui `docs/prototype/02_TRD.md` §5.6 dan `01_PRD.md` §7, jalankan `python paper/script/readiness.py`, lalu bangun ulang paper lewat `paper/script/build.py` (§7.4 PANDUAN_MODEL_ZOO).

## 8. Checklist singkat per anggota

- [ ] Nomor HP terverifikasi di Kaggle
- [ ] Notebook diimpor dan diberi nama sesuai §1
- [ ] Accelerator dan Internet diatur
- [ ] Dataset `5gnidd-hasil-v2` dilampirkan sebagai input
- [ ] Sel paling atas berisi `PIPELINE_SHARD` dan `PIPELINE_PART` milik Anda
- [ ] Sesi pertama jalan, `TAG` dan `DEVICE` di log benar
- [ ] Hasil sesi pertama (tag, jumlah run, `t=…m`) dilaporkan ke grup
- [ ] Estafet sampai `>>> SHARD SELESAI.`
- [ ] Output dijadikan dataset `zoo-hasil-<tag>` dan dibagikan ke Faiz
