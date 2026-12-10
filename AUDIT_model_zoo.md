# Audit hasil Model Zoo (9 Desember 2026)

Sumber: `Result/results {faiz_1,firdaus,putra,ryan}.zip`, `BRIEF_model_zoo_GPU.md`, `HANDOFF_model_zoo_GPU.md`, `notebook/pipeline_model_zoo.py` (commit `a9a26c4`), `paper/script/kaggle_results/`. Rencana run direkonstruksi ulang dari kode (1.762 run), lalu dicocokkan dengan setiap file hasil. Hipotesis LightGBM diuji ulang di data resmi lokal (SHA-256 cocok) dengan fungsi pipeline yang sama.

## 1. Status per bagian

| Tag | Pemilik | Rencana | Diterima | Sisa | Status |
|---|---|---|---|---|---|
| `classic-p1of2` | Faiz (sesi 1) | 365 | 105 | 260: svm 47, knn 71, dt 71, rf 71 | Belum selesai, perlu estafet |
| `classic-p2of2` | Firdaus (sesi 1) | 382 | 113 | 269: svm 47, knn 74, dt 74, rf 74 | Belum selesai, perlu estafet |
| `gpu-p1of3` | Ryan (bagian Arya) | 350 | 0 | 350 | Sedang jalan di akun Ryan, belum diterima |
| `gpu-p2of3` | Ryan (bagian Bunga) | 343 | 0 | 343 | Sedang jalan di akun Ryan, belum diterima |
| `gpu-p3of3` | Ryan | 322 | 322 | 0 | Selesai |
| **Total** | | **1.762** | **540 (30,6%)** | **1.222** | |

**`results putra.zip` bukan hasil baru.** File ini identik byte demi byte dengan `results firdaus.zip` (SHA-256 `79752146…4670155`), dan isinya `classic-p2of2`. Arya tidak menjalankan apa pun, karena bagiannya (`gpu-p1of3`) dijalankan Ryan. Abaikan file ini. Pastikan tidak ada orang kedua yang ikut mengestafet `classic-p2of2`: satu tag harus dijalankan oleh satu rantai estafet saja.

## 2. Yang sudah sinkron (terverifikasi)

- **Pembagian run benar.** Kelima bagian tidak beririsan dan gabungannya tepat 1.762 run. Jumlah per bagian dari rekonstruksi (350/343/322) sama dengan log Ryan. Semua key yang diterima ada di bagiannya sendiri. Key yang belum ada sama persis dengan isi `skipped_<tag>.json`. Tidak ada key ganda.
- **Data sama di semua sesi.** `audit.json` dan `shift_ks.csv` identik di keempat zip: 1.215.890 baris, A/B/C/S1/S2 = 1.215.890 / 934.361 / 374.947 / 1.215.890 / 652.832, batas akurasi A 0,7685.
- **Angka paper v2 tereproduksi persis.** 34 run `xgb` (Ryan, GPU) dan 11 run `majority` memberi macro-F1 yang sama dengan `paper/script/kaggle_results/results.jsonl`, selisih 0,000000.
- **Setelan tuning v2 termuat.** Semua kunci `dt` (23), `rf` (8), dan `xgb` (37) dari `tuned_params.json` ada di file `tuned_*` setiap bagian dengan nilai yang sama.
- **Kode yang dijalankan sama dengan repo.** Ke-26 sel kode `pipeline_model_zoo.ipynb` sama dengan `pipeline_model_zoo.py`.
- **Perangkat benar.** Bagian classic tercatat `cpu`, bagian gpu tercatat `cuda`. T4 x2 tidak mengubah hasil, karena kode hanya memakai GPU 0.
- **`explain_gpu-p3of3.jsonl` memang tidak ada.** `gpu-p3of3` tidak memuat konfigurasi explainability (B F2/F3 P1/P3b, rep 0), jadi ini benar.

## 3. Masalah 1 (kritis): LightGBM multikelas runtuh. Dugaan Ryan terbukti

**Gejala** di `gpu-p3of3`: 7 dari 8 konfigurasi `lgbm` 9 kelas punya selisih macro-F1 antar seed > 0,1 (maksimum 0,597). Semua konfigurasi biner stabil (selisih ≤ 0,001). Model lain stabil: `xgb` paling besar 0,002, `cat` 0,014, `ens` 0,005. Selisih NN sampai 0,13 di skenario lintas BS, dan itu wajar untuk jaringan saraf.

**Uji ulang lokal** (data resmi, fungsi `fit_predict` asli, tiga seed):

| Konfigurasi | Varian | macro-F1 seed 0 / 1 / 2 | FPR | Skor mentah maks. |
|---|---|---|---|---|
| B Fsrc P3b | asli | 0,219 / 0,140 / 0,410 | 6,5–99,1% | ~2×10⁷ |
| B Fsrc P3b | `min_child_weight=1` | **0,903 / 0,907 / 0,905** | 0,02% | 11 |
| B Fsrc P3b | `learning_rate=0.05` | 0,801 / 0,785 / 0,895 | 0,5–18,9% | ~7×10⁴ |
| B F1 P3b | asli | 0,581 / 0,266 / 0,367 | 9–58% | ~3×10⁷ |
| B F1 P3b | `min_child_weight=1` | **0,880 / 0,913 / 0,877** | 0,03–0,04% | 116–1.044 |
| B F1 P3b | `learning_rate=0.05` | 0,665 / 0,648 / 0,840 | 1–6% | ~10⁶ |

Setelah diperbaiki, `lgbm` setara model boosting lain di konfigurasi yang sama: `xgb` 0,906/0,844, `cat` 0,898/0,911.

**Kesimpulan:**
- Penyebabnya nilai daun yang meledak. Skor mentah mencapai 10⁷, padahal normalnya puluhan. Ini terjadi karena `min_sum_hessian_in_leaf` bawaan (1e-3) terlalu longgar untuk softmax 9 kelas yang timpang.
- `min_child_weight=1.0`, nilai yang sama dengan bawaan XGBoost, menyelesaikannya. Menurunkan `learning_rate` saja tidak cukup.
- Satu koreksi untuk catatan Ryan: penyebabnya bukan hanya `subsample`. `B|Fsrc|P3b` memakai `subsample=1.0` dan split P3b yang tetap, tetapi hasilnya tetap berubah per seed (seed juga memengaruhi sampling pembentukan bin). Seed yang sama bahkan memberi angka berbeda antarmesin (Kaggle 0,569, lokal 0,219). Artinya angka `lgbm` 9 kelas saat ini **tidak bisa direproduksi** dan tidak layak masuk paper.

**Koreksi beban rerun:** run `lgbm` totalnya **145** (50/49/46 per bagian GPU), bukan 145 per bagian. `LGBMClassifier` di pipeline berjalan di CPU, jadi rerun bisa dilakukan di notebook CPU tanpa memakai kuota GPU. Perkiraannya 1 sesi.

**Rekomendasi: opsi 1 (perbaiki lalu jalankan ulang `lgbm` saja).** Poin 1 dan 3 di bawah sudah diterapkan di `notebook/pipeline_model_zoo.py` (revisi 2, kolom `rev`) dan lolos uji SMOKE. Run `lgbm` palsu tanpa `rev`, yang ditaruh di path yang urut belakangan, dibuang dari hasil, explainability, dan prediksi. Petunjuk rerun ada di `PANDUAN_MODEL_ZOO.md` §6.1. Perubahan kode yang dibutuhkan:
1. `make_model` untuk `lgbm`: tambahkan `min_child_weight=1.0`. Perbaikan ini otomatis berlaku juga untuk E12 (`TUNE`), karena TUNE memanggil `make_model` yang sama.
2. Jalankan `PIPELINE_MODELS='lgbm'` (tag `custom-lgbm`). Setelan `lgbm` dituning ulang dari awal, karena tag baru tidak memuat `tuned_gpu-*`. Ini memang yang diinginkan.
3. **ANALYZE wajib membuang baris `lgbm` lama.** `load_all` memakai `drop_duplicates(keep='last')` menurut urutan path file, dan `PRED_FILES` juga menimpa menurut urutan path. Akibatnya, versi lama bisa menang tergantung nama dataset. Buang `lgbm` dari tag `gpu-*` di `results`, `explain`, dan `preds`.
4. Catat perubahan ini di `PANDUAN_MODEL_ZOO.md` dan di paper (bagian metode): "LightGBM memakai `min_child_weight=1` karena nilai bawaan runtuh pada multikelas timpang".

**Keputusan koordinator (9 Desember 2026): opsi 2, `lgbm` dikeluarkan dari paper.** Rerun `custom-lgbm` tidak dijalankan. Boosting diwakili `xgb` dan `cat`. Kode tidak perlu diubah lagi: semua run `lgbm` dari shard GPU tidak punya `rev`, sehingga filter poin 3 membuang semuanya dari `TUNE` dan `ANALYZE`. Rencana run efektif menjadi 1.617 run (1.762 − 145). Pemeriksaan statis menunjukkan ANALYZE melewati model yang tidak punya hasil. Uji SMOKE end-to-end tanpa `lgbm` belum dijalankan karena RAM mesin lokal habis.

## 4. Masalah 2 (kritis untuk jadwal): bagian CPU jauh lebih lambat dari perkiraan

- Panduan memperkirakan 15–25 jam per bagian CPU. Kenyataannya, sesi 1 (10,5 jam) baru menyelesaikan 29% bagian, dan isinya baru lr dan sebagian svm.
- `svm` paling lama: median 7–10 menit per run, maksimum 36 menit (dibatasi 300 ribu baris). Sisa 47 `svm` per bagian butuh sekitar 8–11 jam.
- Uji 4 thread di data B P3b (set uji terbesar): `knn` sekitar 3,6 menit per run, `dt` 0,1 menit, `rf` 0,3 menit. CPU Kaggle kira-kira 1,5–2 kali lebih lambat, ditambah waktu tuning.
- Perkiraan sisa per bagian: sekitar 20–25 jam, atau 2–3 sesi lagi. Ini perkiraan kasar.

**Usulan percepatan.** Pembagian `PIPELINE_PART` dihitung **per model secara terpisah** (`load` direset untuk setiap model). Jadi notebook `PIPELINE_MODELS='knn'` dengan `PIPELINE_PART='1/2'` menghasilkan key `knn` yang **sama persis** dengan `classic-p1of2`. Duplikat aman, karena ANALYZE membuang key ganda. Arya dan Bunga sekarang tidak punya tugas, dan notebook CPU tidak memakai kuota GPU.

| Notebook | Pemilik usulan | Sel pengaturan | Isi |
|---|---|---|---|
| `zoo-cpu-1`, `zoo-cpu-2` | Faiz, Firdaus | tetap (jangan diubah) | Lanjutkan estafet untuk sisa `svm`. **Hentikan** setelah log mulai menjalankan `knn` |
| `zoo-knn-1` | Arya | `PIPELINE_MODELS='knn'`, `PIPELINE_PART='1/2'` | 71 run knn |
| `zoo-knn-2` | Bunga | `PIPELINE_MODELS='knn'`, `PIPELINE_PART='2/2'` | 74 run knn |
| `zoo-dtrf` | Ryan (CPU) | `PIPELINE_MODELS='dt,rf'` | 290 run, setelan v2 dimuat |
| ~~`zoo-lgbm`~~ | dibatalkan | `lgbm` dikeluarkan (§3) | 0 run |

Semua notebook baru wajib melampirkan `5gnidd-hasil-v2` sebagai input. Kalau usulan ini diambil, sisa pekerjaan CPU selesai dalam sekitar 1 sesi paralel, bukan 2–3 sesi berurutan.

## 5. Temuan kecil

- `Result/` (1,3 GB, berisi model) belum masuk `.gitignore`, padahal repo publik. **Sudah ditambahkan.**
- `BRIEF_model_zoo_GPU.md` dan `HANDOFF_model_zoo_GPU.md` memuat username Kaggle anggota. Jangan di-commit ke repo publik tanpa persetujuan yang bersangkutan.
- ANALYZE tidak membaca `confusions_*.jsonl` dan `synflood_*.jsonl`. Matriks konfusi dan grafik SYN dihitung ulang dari `preds/`. Kedua file itu hanya arsip; tidak berbahaya.
- `docs/prototype/` dan paper belum memakai angka zoo, dan memang belum perlu. Setelah ANALYZE selesai, ikuti `CLAUDE.md` langkah 6: perbarui `02_TRD.md` §5.6 dan `01_PRD.md` §7, jalankan `readiness.py`, lalu `build.py`.

## 6. Urutan kerja agar semua hasil sinkron

1. ~~Koordinator memutuskan LightGBM~~ (sudah: `lgbm` dikeluarkan, §3). Koordinator memutuskan pembagian CPU (§4).
2. ~~Perbaiki `make_model` dan filter `lgbm` lama di ANALYZE~~ (sudah, commit `b3fb899`).
3. Jalankan notebook CPU tambahan. Faiz dan Firdaus melanjutkan estafet `svm`.
4. Ryan menyimpan `gpu-p1of3` dan `gpu-p2of3` sebagai dataset `zoo-hasil-*` dan membagikannya ke Faiz.
5. Periksa kelengkapan: setiap key dari 1.617 run non-`lgbm` ada tepat di satu hasil yang dipakai.
6. Jalankan `TUNE`, lalu `ANALYZE`.
