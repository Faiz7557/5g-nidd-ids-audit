# Kelompok 4: UAS Manajemen Jaringan

## 1. Identitas kelompok

| | |
|---|---|
| **Nomor kelompok** | 4 |
| **Mata kuliah** | Manajemen Jaringan (UAS / Final Project) |
| **Program studi** | Teknologi Sains Data, FTMM, Universitas Airlangga |
| **Judul project** | *Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset* |
| **Prototype** | **NIDD Gate**, dashboard kesiapan deploy detektor intrusi ML ke base station lain |

| Nama | NIM |
|---|---|
| Arya Putra Permana | 164231106 |
| Bunga Amanda Aurora | 164231098 |
| Faiz Iqbal I'tishom | 164231059 |
| Muhammad Firdaus | 164241030 |
| Ryan Zufar Ahmadi | 164231096 |

## 2. Ringkasan temuan (run final Kaggle, 243 run)

| Temuan | Angka |
|---|---|
| Penanda posisi membocorkan label | Decision Tree hanya pada `Seq` + `Offset`: akurasi 98,12% |
| Label salah | 281.529 record Benign di BS1 adalah salinan UDP Flood BS2; batas atas akurasi 76,85% |
| Baris bukan flow | 88,26% baris uji split acak berbagi flow dengan data latih |
| Pindah base station | XGBoost macro-F1 0,9964 (acak) menjadi 0,9023 (latih BS2, uji BS1); peringkat berbalik DT 0,9683 > RF 0,9586 > XGB 0,9023 |
| Shortcut TTL | Deteksi SYN Flood biner BS2→BS1: 40,09% dengan TTL/hop, 99,96% tanpa |

## 3. Isi repository

| Path | Isi |
|---|---|
| `paper/output/` | Laporan akhir (`Paper_UAS_Manajemen_Jaringan_5G-NIDD.docx` dan `.pdf`) |
| `paper/script/` | Generator paper (`build.py`), gambar, dan hasil Kaggle sumber angka paper (`kaggle_results/`) |
| `notebook/` | Notebook eksperimen inti (sumber angka paper) dan notebook model zoo, beserta panduannya |
| `notebook/results.zip` | Output lengkap run Kaggle eksperimen inti |
| `results/model_zoo/<anggota>/` | Hasil run model zoo per anggota: metrik (`results_*.jsonl`), confusion matrix, explainability, figur. File model dan prediksi (± 2,7 GB) tidak disertakan karena terlalu besar; keduanya bisa dibuat ulang dengan notebook |
| `audit_resmi_5gnidd/` | Skrip dan log audit data resmi (`01`–`05`) |
| `data/5gnidd_resmi/raw/` | **Data yang digunakan**: paket zip resmi 5G-NIDD dari Etsin |
| `dashboard/` | Prototype NIDD Gate: pipeline data (`pipeline/`), API FastAPI (`api/`), UI Next.js (`web/`), deploy (`deploy/`) |
| `docs/prototype/` | PRD, TRD, App Flow, Design Brief, Backend Schema, Implementation Plan |
| `docs/KNOWLEDGE_BASE.md` | Ringkasan teknis dan statistik seluruh proyek: data, temuan, hasil paper, vonis, model zoo, prototype, status |
| `*.md` di root | Catatan riset: elaborasi topik, audit data resmi, audit model zoo |

## 4. Data

Dataset: **5G-NIDD** (Samarakoon dkk., 2022), Etsin/Fairdata, DOI [10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361](https://doi.org/10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361), lisensi CC BY 4.0.

Paket asli ada di `data/5gnidd_resmi/raw/`:

| File | Isi setelah diekstrak |
|---|---|
| `pkg_fields_preserved.zip` (45 MB) | `BTS1_BTS2_fields_preserved.csv` (451 MB): data utama eksperimen, sejajar 1:1 dengan `Combined.csv` ditambah IP dan port |
| `pkg_combined.zip` (27 MB) | `Combined.csv` (263 MB) |
| `pkg_csv_each.zip` (41 MB) | CSV per serangan untuk BS1 dan BS2 |
| `pkg_readme.zip` | Dokumentasi resmi dataset |

CSV hasil ekstrak lebih dari 100 MB, jadi tidak di-commit. Ekstrak sendiri (langkah 6.2). Kalau paket tidak ditemukan, notebook mengunduhnya otomatis dari Etsin dan mengecek SHA-256.

## 5. Library yang digunakan

**Python 3.11+** (`requirements.txt` di root):

| Kelompok | Library |
|---|---|
| Data dan statistik | numpy, pandas, scipy |
| Machine learning klasik | scikit-learn (LR, SVM, KNN, DT, RF), xgboost, lightgbm, catboost |
| Deep learning tabular | torch (MLP, CNN-1D/2D, ResNet, FT-Transformer, RealMLP, DCNv2), pytorch-tabnet, tabpfn |
| Tuning dan explainability | optuna, shap |
| Visualisasi | matplotlib |
| Utilitas | joblib, jupytext |
| Paper | python-docx, docx2pdf, Pillow, pymupdf |

**Dashboard API** (`dashboard/requirements.txt`): fastapi, uvicorn, pydantic, python-multipart, openai, httpx, huggingface_hub, pytest, serta pandas, numpy, scikit-learn, xgboost, joblib.

**Dashboard web** (`dashboard/web/package.json`, Node.js 20+): next, react, echarts, lucide-react, tailwindcss, typescript, vitest, @playwright/test.

## 6. Tata cara penggunaan

### 6.1 Persiapan

```powershell
git clone https://github.com/Faiz7557/UASManjarKelompok4.git
cd UASManjarKelompok4
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 6.2 Ekstrak data

```powershell
Expand-Archive data/5gnidd_resmi/raw/pkg_fields_preserved.zip data/5gnidd_resmi/extract
Expand-Archive data/5gnidd_resmi/raw/pkg_combined.zip data/5gnidd_resmi/extract
Expand-Archive data/5gnidd_resmi/raw/pkg_csv_each.zip data/5gnidd_resmi/extract
```

Di dalamnya ada zip lagi (`BTS1_BTS2_fields_preserved.zip`, `Combined.zip`, `BS1_each_attack_csv.zip`, `BS2_each_attack_csv.zip`). Notebook bisa membaca zip bagian dalam langsung. Skrip audit butuh CSV-nya, jadi ekstrak juga zip bagian dalam ke folder `data/5gnidd_resmi/extract`.

### 6.3 Notebook eksperimen inti (sumber angka paper)

Cara yang dipakai tim: unggah `notebook/pipeline_eksperimen_inti.ipynb` ke Kaggle (GPU T4), tambahkan dataset 5G-NIDD sebagai input, lalu *Run All*. Output tersimpan di `/kaggle/working`.

Lokal:

```powershell
$env:PIPELINE_DATA="data/5gnidd_resmi/extract"; $env:PIPELINE_MODE="SMOKE"; python notebook/pipeline_eksperimen_inti.py
```

`PIPELINE_MODE=SMOKE` adalah uji cepat dengan sampel kecil; pakai `FULL` untuk run penuh. Output ke folder `out/`.

### 6.4 Notebook model zoo

Panduan lengkap: `notebook/PANDUAN_MODEL_ZOO.md` dan `notebook/Tutorial_Model_Zoo.pdf`. Pekerjaan dibagi per shard lewat environment variable:

```powershell
$env:PIPELINE_DATA="data/5gnidd_resmi/extract"; $env:PIPELINE_STAGE="RUN"; $env:PIPELINE_SHARD="classic"; $env:PIPELINE_MODE="SMOKE"; python notebook/pipeline_model_zoo.py
```

| Variabel | Nilai |
|---|---|
| `PIPELINE_STAGE` | `RUN`, `TUNE`, `ANALYZE` |
| `PIPELINE_SHARD` | `gbdt`, `nn`, `classic`, `gpu`, `all` |
| `PIPELINE_MODELS` | daftar model kustom, mis. `realmlp,dcnv2` |
| `PIPELINE_PART` | bagian shard, mis. `1/3` |
| `PIPELINE_MODE` | `FULL` atau `SMOKE` |

Output ke folder `out_zoo/`. Hasil run penuh per anggota tim ada di `results/model_zoo/`.

### 6.5 Skrip audit data resmi

Dari root repo, setelah langkah 6.2:

```powershell
$X="data/5gnidd_resmi/extract"
python audit_resmi_5gnidd/01_audit_combined.py $X/Combined.csv
python audit_resmi_5gnidd/02_cek_segmen_dan_salinan.py $X
python audit_resmi_5gnidd/03_audit_csv_mentah.py $X
python audit_resmi_5gnidd/04_pilot_sumber_vs_tujuan.py $X/Combined.csv audit_resmi_5gnidd/grupA_idx.npy
python audit_resmi_5gnidd/05_struktur_flow_dan_ttl.py $X/BTS1_BTS2_fields_preserved.csv audit_resmi_5gnidd/grupA_idx.npy
```

Log hasil run tim ada di `audit_resmi_5gnidd/log/`.

### 6.6 Membangun ulang paper

```powershell
cd paper/script
pip install -r requirements.txt
python build.py            # gambar, cek, DOCX, PDF
python build.py --no-pdf   # hanya DOCX (kalau Microsoft Word tidak ada)
python readiness.py        # self-check aturan vonis NIDD Gate
```

Angka paper dibaca dari `paper/script/kaggle_results/`. Jangan mengedit `paper/output/` secara manual.

### 6.7 Dashboard NIDD Gate

```powershell
cd dashboard
pip install -r requirements.txt
uvicorn api.app.main:app --port 8000        # API: http://localhost:8000/health
```

Terminal kedua:

```powershell
cd dashboard/web
npm ci
npm run dev                                 # UI: http://localhost:3000
```

Opsional: salin `dashboard/api/.env.example` ke `dashboard/api/.env` dan isi `OPENAI_API_KEY` untuk jawaban AI. Tanpa key, dashboard memakai mode templat. Jangan commit `.env`.

Tes: `pytest` (dari `dashboard/`), `npm test` dan `npm run test:e2e` (dari `dashboard/web/`).

Docker (port 7860):

```powershell
cd dashboard
docker build -f api/Dockerfile -t nidd-api .
docker run --rm -p 7860:7860 nidd-api
```

Membangun ulang `dashboard/artifacts/nidd.db` (butuh data hasil langkah 6.2): `python -m pipeline.build` dari `dashboard/` (sekitar 5 menit, melatih 8 model live). `--skip-models` hanya memperbarui hasil, temuan audit, dan model zoo; model live dan replay disalin dari `nidd.db` lama.

Deploy:
1. Space Hugging Face (SDK Docker) dan token *write* dibuat sendiri. Dari `dashboard/`: `$env:HF_TOKEN="..."; python -m deploy.push_space --space <owner>/nidd-gate-api`.
2. Di *Settings → Variables and secrets* Space: secret `OPENAI_API_KEY` (opsional) dan variabel `CORS_ORIGINS` berisi URL Vercel.
3. Import repo di Vercel. Root Directory `dashboard/web`; env `NEXT_PUBLIC_API_URL` dan `API_URL` berisi URL Space.
4. Cek `<URL Space>/health`, lalu buka URL Vercel.

## 7. Sitasi dataset

Samarakoon, S. et al. (2022). *5G-NIDD: A Comprehensive Network Intrusion Detection Dataset Generated over 5G Wireless Network.* Etsin/Fairdata. https://doi.org/10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361
