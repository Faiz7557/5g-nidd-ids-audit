# Panduan menjalankan `pipeline_model_zoo` di Kaggle (paralel + estafet)

Notebook: `notebook/pipeline_model_zoo.ipynb`. Sumber teksnya `notebook/pipeline_model_zoo.py` (format jupytext; buat ulang `.ipynb` dengan `jupytext --to ipynb notebook/pipeline_model_zoo.py`).

Notebook lama `pipeline_eksperimen_inti.*` **tidak diubah**: angka paper v2 berasal dari sana.

## 1. Gambaran singkat

Notebook ini menjalankan semua eksperimen inti (E1, E3, E4, E5, E8, E10) untuk 14 model, lalu studi tuning E12, explainability, dan analisis kesalahan. Pekerjaannya dibagi menjadi beberapa tahap dan shard:

| Tahap | `STAGE` | `SHARD` | Model | Mesin | Run (FULL) |
|---|---|---|---|---|---|
| 1a | `RUN` | `gbdt` | xgb, lgbm, cat, ens | GPU | 580 |
| 1b | `RUN` | `nn` | mlp, cnn1d, cnn2d | GPU | 435 |
| 1c | `RUN` | `classic` | majority, random, lr, svm, knn, dt, rf | CPU | 747 |
| 2 | `TUNE` | – | 2 model terbaik: default vs Grid vs Random vs Optuna-TPE | GPU | 2 model × 2 skenario × 4 metode × 3 seed |
| 3 | `ANALYZE` | – | gabung, uji statistik, grafik, explainability, analisis kesalahan | CPU | – |

Tahap 1a, 1b, dan 1c **independen** dan bisa jalan bersamaan. Tahap 2 menunggu ketiganya selesai, karena "2 model terbaik" dipilih dari hasil mereka. Tahap 3 paling akhir.

Setiap tahap boleh **diestafet**: satu sesi Kaggle maksimal 12 jam. Notebook berhenti memulai run baru setelah 10,5 jam (`budget_h`), menyimpan semua yang sudah selesai, lalu sesi berikutnya melanjutkan dari situ.

### Perkiraan waktu (kasar, belum diukur di Kaggle)

| Shard | Perkiraan total | Sesi 12 jam |
|---|---|---|
| `gbdt` | 15–25 jam GPU | 2–3 |
| `nn` | 25–50 jam GPU | 3–5 |
| `classic` | 30–50 jam CPU | 3–5 |

Perkiraan ini disusun dari waktu latih notebook lama (243 run, total `fit_s` ≈ 0,93 jam) ditambah perkiraan per model baru. Angka sebenarnya terlihat di log sesi pertama: baris `[i/n] ... t=…m` menunjukkan menit berjalan. Hitung ulang setelah sesi pertama tiap shard.

**Kuota GPU Kaggle sekitar 30 jam per minggu per akun.** Shard `nn` bisa menghabiskan kuota satu akun sendirian. Jadi:
- Jalankan `gbdt` dan `nn` di **akun anggota yang berbeda**.
- `classic` memakai CPU, jadi tidak memakai kuota GPU dan bisa di akun mana saja.
- Bila shard terlalu lama, pecah lagi dengan `PIPELINE_MODELS` (§6).

### Pembagian yang disarankan: 5 notebook paralel dengan waktu yang rata

Pembagian per anggota dan langkah-langkahnya: `notebook/PANDUAN_TIM_MODEL_ZOO.md`.

Shard `gbdt`, `nn`, dan `classic` tidak sama berat. Untuk meratakan, pakai `PIPELINE_PART='k/n'`: run shard dibagi menjadi `n` bagian, dan setiap bagian mendapat porsi yang sama dari **setiap** model. Bobotnya jumlah rep × jumlah baris data. Karena isinya sama, waktu tiap bagian mirip walaupun kecepatan tiap model belum diketahui. Semua rep dari satu setelan tuning selalu masuk bagian yang sama, jadi tuning tidak dihitung dua kali.

| Notebook | `PIPELINE_SHARD` | `PIPELINE_PART` | Mesin | Tag file | Perkiraan |
|---|---|---|---|---|---|
| `zoo-gpu-1` | `gpu` (gbdt + nn) | `1/3` | GPU, akun A | `gpu-p1of3` | 13–25 jam |
| `zoo-gpu-2` | `gpu` | `2/3` | GPU, akun B | `gpu-p2of3` | 13–25 jam |
| `zoo-gpu-3` | `gpu` | `3/3` | GPU, akun C | `gpu-p3of3` | 13–25 jam |
| `zoo-cpu-1` | `classic` | `1/2` | CPU, akun mana saja | `classic-p1of2` | 15–25 jam |
| `zoo-cpu-2` | `classic` | `2/2` | CPU, akun mana saja | `classic-p2of2` | 15–25 jam |

Tambahkan sel ini paling atas di tiap notebook (contoh untuk `zoo-gpu-2`):

```python
import os
os.environ['PIPELINE_SHARD'] = 'gpu'
os.environ['PIPELINE_PART'] = '2/3'
```

- Setiap bagian butuh sekitar 2 sesi 12 jam (estafet §4). Satu bagian GPU muat dalam kuota mingguan satu akun, jadi tiga bagian GPU dijalankan di **tiga akun berbeda**.
- **Jangan mengubah `PIPELINE_SHARD`/`PIPELINE_PART` di tengah estafet.** Tag file ikut berubah, dan run yang sudah selesai akan diulang.
- Rata di dalam kelompok GPU dan di dalam kelompok CPU sudah dijamin pembagian ini. Rata **antar** kelompok (GPU vs CPU) masih bergantung pada perkiraan kasar di atas. Bila log sesi pertama (`t=…m`) menunjukkan selisih besar, ganti jumlah bagiannya (misalnya `gpu` 4 bagian, `classic` 1 bagian) **sebelum** mulai estafet.
- `TUNE` dan `ANALYZE` membaca semua `results_*.jsonl`, jadi cukup lampirkan output kelima notebook.

## 2. Persiapan (sekali)

1. **Unggah notebook.** Di Kaggle: *Create → New Notebook → File → Import Notebook*, pilih `notebook/pipeline_model_zoo.ipynb`. Buat **satu notebook per tahap/shard**, misalnya `zoo-gbdt`, `zoo-nn`, `zoo-classic`, `zoo-tune`, `zoo-analyze`. Notebook yang sama tidak bisa menjalankan dua sesi sekaligus.
2. **Data.** Pilih salah satu:
   - Aktifkan *Settings → Internet → On*. Notebook mengunduh `BTS1_BTS2_fields_preserved.csv` dari Etsin dan mengecek SHA-256.
   - Atau lampirkan dataset Kaggle yang berisi file itu (*Add Input*). Notebook mencarinya di `/kaggle/input/**`.
3. **Accelerator.** `zoo-gbdt`, `zoo-nn`, `zoo-tune`: *Settings → Accelerator → GPU T4 x1* (atau P100). `zoo-classic` dan `zoo-analyze`: CPU (*None*).
4. **(Disarankan) Lampirkan hasil notebook lama.** Buat dataset privat, misalnya `5gnidd-hasil-v2`, dari isi folder `paper/script/kaggle_results/` (minimal `tuned_params.json` dan `results.jsonl`). Lampirkan ke `zoo-gbdt`, `zoo-classic`, dan `zoo-analyze`. Dengan begitu:
   - dt/rf/xgb memakai setelan tuning yang sama dengan paper v2, sehingga angkanya bisa dibandingkan.
   - `ANALYZE` §10.1 memeriksa apakah run dt/rf/xgb terulang dengan angka yang sama (`reproduksi_vs_lama.csv`).
   - **Jangan** mengunggah folder `data/`, `Dataset/`, atau `.env`.
5. **Atur tahap.** Di sel kode pertama, ubah tiga baris ini:

   ```python
   STAGE = os.environ.get('PIPELINE_STAGE') or 'RUN'      # RUN | TUNE | ANALYZE
   SHARD = os.environ.get('PIPELINE_SHARD') or 'gbdt'     # gbdt | nn | classic | all
   MODE = os.environ.get('PIPELINE_MODE') or 'FULL'       # FULL | SMOKE
   ```

   Contoh untuk `zoo-nn`: `STAGE ... or 'RUN'`, `SHARD ... or 'nn'`.

## 3. Menjalankan satu shard (tahap 1a/1b/1c)

1. Klik **Save Version → Save & Run All (Commit)**. Sesi berjalan di latar belakang, jadi browser boleh ditutup.
2. Setelah selesai, buka versi itu dan lihat bagian akhir log sel §8:
   - `>>> SHARD SELESAI.` berarti shard ini selesai. Lanjut ke §5.
   - `>>> BELUM SELESAI. ...` berarti masih ada run tersisa (jumlahnya ada di `skipped_<shard>.json`). Lanjutkan dengan estafet (§4).
3. Grafik progres ada di tab *Output → figures/* (`plan_<shard>.png`, `run_<shard>_progres.png`, dan grafik data `data_0*.png`).

## 4. Estafet (melanjutkan sesi yang terputus atau kehabisan waktu)

Prinsipnya, output versi terakhir dilampirkan sebagai input ke versi berikutnya. Saat mulai, notebook (§0 *Estafet*) melakukan hal berikut:
- Menggabungkan `results_<shard>.jsonl`, `tuned_<shard>.json`, `confusions_*`, `synflood_*`, dan `explain_*` dari input ke folder kerja.
- Menyalin `models/` dan `preds/` dari input. Output versi baru selalu **kumulatif** (berisi semua run sejauh ini).
- Melewati run yang kuncinya sudah ada di `results_<shard>.jsonl`.

Langkah:

1. Di notebook yang sama, klik **Add Input → Your Work → Notebooks** (atau tab *Notebook Output Files*), pilih notebook ini sendiri, **versi terakhir**.
2. Bila input versi lama masih terpasang, lepas saja. Tidak berbahaya kalau tetap ada (duplikat dibuang menurut kunci), tetapi menambah waktu salin.
3. **Save Version → Save & Run All** lagi.
4. Ulangi sampai log menulis `>>> SHARD SELESAI.`

Sesi yang mati di tengah jalan (error, listrik, kuota habis) juga aman. Sebuah run baru dicatat di `results_<shard>.jsonl` **setelah** model, prediksi, dan explainability-nya tersimpan. Run yang terpotong akan diulang dari awal.

**Estafet lintas akun.** Bila sesi lanjutan dijalankan dari akun lain:
1. Di versi terakhir, buka *Output → New Dataset* untuk membuat dataset dari output itu.
2. Bagikan dataset ke anggota tim (*Settings → Sharing*).
3. Anggota itu melampirkannya sebagai input di salinan notebooknya, dengan `SHARD` yang sama.

## 5. Tahap 2: `TUNE` (E12)

1. Buka `zoo-tune` dan set `STAGE = 'TUNE'`. Pakai GPU.
2. Lampirkan **output versi terakhir semua shard** (ketiga shard, atau kelima notebook bila memakai `PIPELINE_PART`) sebagai input. Notebook memilih 2 model terbaik menurut rata-rata macro-F1 per flow pada data B, F2, BS2→BS1, 9 kelas. Untuk memaksa pilihan, tambahkan sel paling atas: `import os; os.environ['PIPELINE_TOP2'] = 'xgb,cat'`. Jangan pakai `lgbm` (§6.1).
3. Save & Run All. Estafetnya sama seperti §4: lampirkan output versi terakhir `zoo-tune` sendiri. Trial yang sudah selesai disimpan di `trials_tune.jsonl`, dan studi Optuna dilanjutkan dari trial itu.
4. Selesai bila log menulis `>>> TUNE SELESAI.`

## 6. Memecah shard lebih kecil (opsional)

Bila satu shard terlalu lama, jalankan sebagian modelnya di notebook lain. Tambahkan sel paling atas:

```python
import os
os.environ['PIPELINE_MODELS'] = 'knn'          # contoh: KNN sendirian
```

Tag shard otomatis menjadi `custom-knn`. File-nya `results_custom-knn.jsonl` dan seterusnya, dan estafetnya pakai tag yang sama. Supaya tidak ada run yang dobel, **keluarkan model itu dari shard asalnya** dengan mengisi `PIPELINE_MODELS` di notebook asal dengan sisa modelnya, misalnya `'majority,random,lr,svm,dt,rf'`. Run yang terlanjur dobel tidak merusak hasil, karena `ANALYZE` membuang duplikat menurut kunci.

### 6.1 LightGBM dikeluarkan dari analisis (keputusan 9 Desember 2026)

Di versi awal notebook, `lgbm` multikelas runtuh secara acak, dengan selisih macro-F1 antar-seed sampai 0,6 dan FPR sampai 99,9%. Penyebabnya nilai daun yang meledak (skor mentah sampai 10⁷), karena `min_sum_hessian_in_leaf` bawaan LightGBM (1e-3) terlalu longgar. Revisi kode 2 menambahkan `min_child_weight=1.0` di `make_model`. Bukti dan angkanya ada di `AUDIT_model_zoo.md` §3.

**Keputusan tim: `lgbm` tidak dijalankan ulang dan tidak masuk paper.** Boosting di paper diwakili `xgb` dan `cat`.

- Setiap run mencatat kolom `rev`. Run lama tidak punya kolom ini dan dianggap rev 1.
- `TUNE` dan `ANALYZE` otomatis membuang semua run `lgbm` dengan rev < 2, termasuk baris explainability-nya. Semua run `lgbm` dari shard GPU termasuk rev 1, jadi `lgbm` hilang sendiri dari analisis. Shard GPU yang masih berjalan tidak perlu dihentikan.
- **Jangan jalankan notebook `PIPELINE_MODELS='lgbm'`.** Hasil rev 2 akan otomatis dipakai lagi oleh `TUNE` dan `ANALYZE`.
- `ANALYZE` mengambil file prediksi (`preds/*.npz`) dari folder output yang sama dengan baris hasil yang dipakai, bukan menurut urutan nama dataset.

### 6.2 Sisa run CPU tidak dijalankan (keputusan 10 Desember 2026)

Bagian classic berhenti di 243 dari 747 run. Sisa 504 run (`knn` 145, `dt` 145, `rf` 145, `svm` 69) **tidak dijalankan dan tidak masuk analisis zoo**. Sebagai gantinya dipakai 580 run model tabular dari notebook `custom-*` (`results/model_zoo/manjar/`): `resnet`, `tabnet`, `realmlp`, `dcnv2`, masing-masing 145 run, GPU, tanpa tuning, data sama (`audit.json` identik).

- Zoo efektif: **1.693 run**. Sumbernya shard `gpu-p1of3`, `gpu-p2of3`, `gpu-p3of3`, `classic-p1of2`, `classic-p2of2` (output versi 10 Desember), `custom-resnet-tabnet`, `custom-realmlp`, dan `custom-dcnv2`. Model penuh (145 run): `xgb`, `cat`, `ens`, `mlp`, `cnn1d`, `cnn2d`, `lr`, `resnet`, `tabnet`, `realmlp`, `dcnv2`. Tanpa key ganda.
- `tabm` hanya punya 1 run (sesi dihentikan). Run ini dibuang dan tidak disalin ke `results/model_zoo/manjar/`. Bila memakai output Kaggle langsung, jangan lampirkan `results_custom-tabm-realmlp.jsonl`.
- `dt` dan `rf` tetap tersedia dari 243 run paper v2 (`paper/script/kaggle_results/`). `reproduksi_vs_lama.csv` hanya berisi `xgb`.
- `svm` parsial (76 run). `ANALYZE` membuang model yang mencakup kurang dari 90% konfigurasi dari uji Friedman, jadi `svm` hanya muncul di leaderboard, tidak di `rank_friedman.csv`. Kode tidak perlu diubah.
- Langkah "setiap key dari 1.617 run ada" di `AUDIT_model_zoo.md` §6 tidak berlaku lagi. Cukup pastikan tidak ada key ganda.
- **Jangan jalankan notebook `zoo-knn-*`, `zoo-dtrf`, atau estafet `classic-*`.**

## 7. Tahap 3: `ANALYZE`

1. Buka `zoo-analyze`, set `STAGE = 'ANALYZE'`, pakai CPU.
2. Lampirkan output terakhir semua notebook RUN (`zoo-gbdt`, `zoo-nn`, `zoo-classic`, atau kelima `zoo-gpu-*`/`zoo-cpu-*`), `zoo-tune`, dan dataset hasil lama (§2.4).
3. Save & Run All. Isi output:

| File | Isi |
|---|---|
| `results_all.jsonl` | Gabungan semua run (1 baris per run) |
| `leaderboard.csv` | Papan peringkat per model: P1, P2flow, P3a, P3b, per flow, recall SYN, TTL F2 vs F3, ECE, waktu, ukuran |
| `summary_E*.csv`, `summary_recall_per_class.csv` | Rata-rata ± simpangan baku per konfigurasi |
| `rank_friedman.csv` | Peringkat rata-rata (uji Friedman + Nemenyi) |
| `summary_E12.csv` | Hasil studi tuning: skor validasi vs uji lintas BS per metode |
| `perm_importance_P3b.csv`, `recall_per_kelas_P3b.csv`, `hard_examples_top.csv` | Explainability dan analisis kesalahan |
| `reproduksi_vs_lama.csv` | Selisih dt/rf/xgb terhadap paper v2 |
| `headline_zoo.json` | Angka ringkas untuk paper |
| `figures/data_*.png` | EDA: kelas, versi data, nilai kosong, pergeseran KS, sTtl, PCA, korelasi, batas akurasi |
| `figures/an_01…an_15*.png` | Heatmap model × skenario, penurunan lintas BS, sebaran per keluarga, efek TTL, Pareto, diagram CD, kalibrasi, permutation importance, SHAP per kelas, matriks konfusi semua model, hard examples, P4, SYN per sTtl, konvergensi tuning |

4. Unduh output (*Output → Download*) dan taruh di `paper/script/kaggle_results_zoo/`. Folder `paper/script/kaggle_results/` tidak diubah. Sesuai `CLAUDE.md`, sebelum angka baru masuk paper: perbarui `02_TRD.md` §5.6 dan `01_PRD.md` §7, jalankan `python paper/script/readiness.py`, lalu bangun ulang paper lewat `paper/script/build.py`.

## 8. Apa yang disimpan per run

| Lokasi | Isi |
|---|---|
| `results_<tag>.jsonl` | Satu baris JSON per run: kunci `data\|fitur\|skenario\|rep\|model\|target`, setelan, metrik per record dan per flow, recall/presisi per kelas, P4, ECE/Brier, waktu, ukuran |
| `models/<kunci>.joblib` | **Setiap model** (preprocessing + model, `joblib` terkompresi) beserta versi library. KNN disimpan sebagai preprocessing + indeks baris latih. Muat dengan `load_model(path)` di notebook yang sama |
| `preds/<kunci>.npz` | Indeks baris uji (`te`), prediksi (`pred`), dan untuk data B rep 0 skenario P1/P3a/P3b juga probabilitas (`proba`) |
| `explain_<tag>.jsonl` | Permutation importance (semua model) dan SHAP per kelas (model pohon) untuk konfigurasi kunci |
| `confusions_<tag>.jsonl`, `synflood_<tag>.jsonl` | Matriks konfusi (rep 0) dan rincian SYN Flood per State/sTtl |

Perkiraan ukuran output per shard: beberapa GB, di bawah batas `/kaggle/working` (sekitar 20 GB). Bila mendekati batas, pecah shard (§6).

## 9. Uji cepat lokal (sebelum memakai kuota Kaggle)

Mode `SMOKE` memakai 3% data, 1 seed, 2 fold, dan 2 epoch. Gunanya hanya memastikan kode jalan, bukan untuk angka.

```powershell
$env:PIPELINE_MODE='SMOKE'; $env:PIPELINE_DATA='data/5gnidd_resmi/extract'; $env:PIPELINE_EXPS='E4,E5,E10'; $env:MPLBACKEND='Agg'
```

```powershell
$env:PIPELINE_SHARD='gbdt'; $env:PIPELINE_OUT='out_zoo/gbdt'; python -u notebook/pipeline_model_zoo.py
```

Ulangi untuk `nn` dan `classic` (bisa di tiga terminal sekaligus). Untuk menguji estafet, set `$env:PIPELINE_BUDGET_H='0.05'` lalu jalankan ulang dengan `$env:PIPELINE_PREV='out_zoo/gbdt'` dan `PIPELINE_OUT` baru. Tahap berikutnya:

```powershell
$env:PIPELINE_STAGE='TUNE'; $env:PIPELINE_PREV='out_zoo/gbdt,out_zoo/nn,out_zoo/classic'; $env:PIPELINE_OUT='out_zoo/tune'; python -u notebook/pipeline_model_zoo.py
```

```powershell
$env:PIPELINE_STAGE='ANALYZE'; $env:PIPELINE_PREV='out_zoo/gbdt,out_zoo/nn,out_zoo/classic,out_zoo/tune'; $env:PIPELINE_OUT='out_zoo/analyze'; python -u notebook/pipeline_model_zoo.py
```

Folder `out_zoo/` jangan di-commit.

## 10. Masalah umum

| Gejala | Penyebab / solusi |
|---|---|
| `PERINGATAN: shard ini berisi model GPU tetapi GPU tidak aktif` | Accelerator belum GPU. Ubah di *Settings*, lalu jalankan ulang |
| `SHA-256 CSV tidak cocok` | File data berbeda dari rilis resmi Etsin. Pakai file resmi |
| `Hasil shard tidak ditemukan` (TUNE) | Output shard belum dilampirkan. Lampirkan, atau set `PIPELINE_TOP2` |
| Run yang sama terus diulang tiap sesi | Output versi sebelumnya belum dilampirkan sebagai input, atau `SHARD`/`PIPELINE_MODELS` berbeda dari sesi sebelumnya (tag file berubah) |
| CatBoost GPU error | Jalankan `cat` di notebook terpisah dengan `PIPELINE_MODELS='cat'` dan CPU, lalu keluarkan `cat` dari shard `gbdt` |
| Disk penuh | Pecah shard (§6). Lepas input versi lama yang tidak perlu |
