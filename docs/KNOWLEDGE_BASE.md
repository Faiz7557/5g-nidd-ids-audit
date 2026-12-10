# Knowledge Base: Audit Forensik 5G-NIDD dan Prototype NIDD Gate

> Ringkasan teknis dan statistik seluruh proyek UAS Manajemen Jaringan (Kelompok 4). Disusun 10 Desember 2026.
> Sumber angka: `paper/script/kaggle_results/` (243 run paper v2), `results/model_zoo/` (model zoo), `dashboard/artifacts/nidd.db`.
> Dokumen ini ringkasan. Bila ada beda angka, sumber di atas yang benar.

## 1. Ringkasan satu paragraf

Paper *Beyond 99% Accuracy* mengaudit dataset 5G-NIDD (Samarakoon dkk., 2022; DOI 10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361, CC BY 4.0). Akurasi 99% di literatur adalah ilusi berlapis. Penanda posisi (`Seq`, `Offset`) membocorkan label. 281.529 record Benign di BS1 ternyata salinan paket UDP Flood dari BS2. Pembagian acak membuat skor terlalu tinggi. Saat model dipindah ke base station lain, rata-rata yang tinggi menyembunyikan kegagalan satu kelas, terutama SYN Flood. Kegagalan itu terkait jalan pintas TTL pada XGBoost. Prototype **NIDD Gate** mengubah temuan ini menjadi alat keputusan: "Siapkah IDS ini dipasang di base station lain?". Jawabannya keluar sebagai vonis Siap / Validasi dulu / Tidak siap dari lima gate.

## 2. Data dan audit

### 2.1 Versi data

| Versi | Baris | Isi | Batas atas akurasi 9 kelas |
|---|---|---|---|
| A | 1.215.890 | Data resmi apa adanya, termasuk 281.529 salinan Benign di BS1 | 0,7685 |
| B | 934.361 | Data utama: grup A (salinan UDP Flood BS2 di BS1) dibuang; label lain tidak diubah | 1,0000 |
| C | 374.947 | Data B tanpa baris berpola fitur identik | – |
| S1 | 1.215.890 | Uji sensitivitas: grup A diberi label UDP Flood | – |
| S2 | 652.832 | Uji sensitivitas: grup A dan pasangannya dibuang | – |

- Grup A dan grup B masing-masing 281.529 baris, dalam 20 blok.
- Batas atas akurasi data A adalah 0,7685, baik untuk 9 kelas maupun biner. Artinya, tidak ada model yang bisa melampaui angka itu di data A karena labelnya saling bertentangan.
- Durasi tangkapan per BS: 4,38 jam.
- Laju Benign data B: BS1 28.637 record/jam (1.832 flow/jam), BS2 16.159 record/jam (1.134 flow/jam).

### 2.2 Delapan temuan audit (F1–F8)

| ID | Gate | Temuan |
|---|---|---|
| F1 | G1 | Penanda posisi membocorkan label |
| F2 | G2 | 281.529 record Benign di BS1 adalah salinan paket UDP Flood BS2 |
| F3 | G2 | Label ditentukan dari IP, bukan dari isi trafik |
| F4 | G4 | Server target tidak pernah menerima trafik normal |
| F5 | G3 | Satu flow dipecah menjadi banyak baris |
| F6 | G3 | Sampel efektif jauh lebih kecil dari jumlah baris |
| F7 | G3 | Banyak pola fitur yang identik |
| F8 | G5 | TTL menjadi jalan pintas SYN Flood pada XGBoost |

Pendukung lain di `nidd.db`: 6 jebakan evaluasi (`pitfalls`), protokol 6 langkah (`protocol_steps`), dan datasheet 7 baris. Skrip dan log audit ada di `audit_resmi_5gnidd/`.

## 3. Desain eksperimen

| Dimensi | Nilai |
|---|---|
| Skenario | P1 acak; P2pola (pembagian per pola fitur); P2flow (uji per flow); P3a BS1→BS2; P3b BS2→BS1 |
| Set fitur | F0 (semua termasuk penanda posisi), Seq, Offset, F1, F2 (46 fitur), F3 (F2 tanpa TTL/hop), Fsrc (sisi sumber), Fdst (sisi tujuan) |
| Target | `9c` (Benign + 8 serangan) dan `bin` |
| Kelas | Benign, HTTPFlood, ICMPFlood, SYNFlood, SYNScan, SlowrateDoS, TCPConnectScan, UDPFlood, UDPScan |
| Seed | 3 seed (P1, P3); 5 fold (P2) |
| Metrik | macro-F1, macro-F1 tanpa ICMP, FPR, deteksi per kelas, macro-F1 per flow, ECE, MCC |

ICMP Flood hanya punya 2 flow, jadi kelas ini tidak bisa dinilai dengan andal.

## 4. Hasil inti paper (243 run, Kaggle T4)

### 4.1 Angka utama (`headline.json`)

| Eksperimen | Konfigurasi | Nilai |
|---|---|---|
| E1 | DT, Seq+Offset, data A, acak, 9 kelas | macro-F1 0,8597 ± 0,0035 |
| E3 | XGB, data B, acak | macro-F1 0,9964 ± 0,0004 |
| E3 | XGB, data B, per pola | macro-F1 0,9942 ± 0,0046 |
| E3 | XGB, data B, per flow | macro-F1 0,9715 ± 0,0547 |
| E4 | XGB, data A, F2, BS2→BS1 | FPR 0,6918 ± 0,0001 |
| E4 | XGB, data B, F2, BS2→BS1 | macro-F1 0,9023 ± 0,0003 |
| E5 | XGB biner, data B, F2, BS2→BS1 | SYN Flood terdeteksi 0,4009 |
| E5 | XGB biner, data B, F3, BS2→BS1 | SYN Flood terdeteksi 0,9996 |
| E10 | XGB, data B, Fsrc, BS2→BS1 | macro-F1 0,9065 |
| E10 | XGB, data B, Fdst, BS2→BS1 | FPR 0,7548 |

### 4.2 Lintas base station (E4, F2, 9 kelas, rata-rata ± simpangan baku)

| Data | Arah | DT | RF | XGB |
|---|---|---|---|---|
| A | BS1→BS2 (P3a) | 0,8103 | 0,8102 | 0,8093 |
| A | BS2→BS1 (P3b) | 0,8603, FPR 0,692 | 0,8564, FPR 0,692 | 0,7951, FPR 0,692 |
| B | BS1→BS2 (P3a) | 0,9426 | 0,9957 | 0,9942 |
| B | BS2→BS1 (P3b) | 0,9683 | 0,9586 ± 0,0112 | **0,9023** |

Bacaan: di data A, FPR sekitar 0,69 karena salinan berlabel Benign. Di data B, XGB adalah yang terendah untuk arah BS2→BS1 di ketiga seed. Tidak ada peringkat tetap DT vs RF.

### 4.3 Angka yang dilarang

Angka uji awal di deck proposal (XGBoost B BS2→BS1 99,33% / 0,9686) **tidak tereproduksi** dan tidak boleh dipakai.

## 5. Mesin vonis NIDD Gate

- **Lima gate:**
  - G1 penanda posisi;
  - G2 integritas label;
  - G3 unit evaluasi;
  - G4 penurunan pindah BS;
  - G5 jalan pintas (TTL).
  
  Ambang diberi tag *Heuristik* karena belum dikalibrasi dengan pengguna.
- **Implementasi:** acuannya `paper/script/readiness.py`. Prototype memakai `dashboard/api/app/readiness.py`, dijaga oleh tes paritas 16 konfigurasi (NFR-09).
- **Aturan tambahan prototype:** gate N/A membuat vonis paling baik "Validasi dulu".
- **Alarm/jam:** hanya dihitung untuk data B, per flow di BS uji. Untuk data A ditampilkan "tidak dihitung".
- **Ruang hero:** 120 kombinasi, 34 tersedia. Dengan anggaran 10 alarm/jam: **0 Siap, 11 Validasi dulu, 23 Tidak siap.**

### 5.1 Vonis 16 konfigurasi (Tabel 5.1 paper, anggaran 10 alarm/jam)

| Model | Fitur | Data | Arah | G1–G5 | Kelas terburuk (deteksi) | Alarm/jam | Vonis |
|---|---|---|---|---|---|---|---|
| XGB | F1 | A | BS1→BS2 | fail fail pass na fail | UDPFlood 0,6401 | – | Tidak siap |
| XGB | F1 | A | BS2→BS1 | fail fail warn na fail | SYNFlood 0,4009 | – | Tidak siap |
| XGB | F2 | A | BS1→BS2 | pass fail warn fail fail | UDPFlood 0,0000 | – | Tidak siap |
| XGB | F2 | A | BS2→BS1 | pass fail warn fail fail | SYNFlood 0,4114 | – | Tidak siap |
| DT | F2 | B | BS1→BS2 | pass pass pass warn warn | UDPScan 0,9999 | 24,7 | Validasi dulu |
| DT | F2 | B | BS2→BS1 | pass pass pass warn warn | SlowrateDoS 0,9943 | 4,3 | Validasi dulu |
| RF | F2 | B | BS1→BS2 | pass pass pass na warn | HTTPFlood 0,9999 | 0,9 | Validasi dulu |
| RF | F2 | B | BS2→BS1 | pass pass pass na warn | UDPFlood 0,9121 | 0,6 | Validasi dulu |
| XGB | F2 | B | BS1→BS2 | pass pass warn pass warn | HTTPFlood 1,0000 | 1,4 | Validasi dulu |
| XGB | F2 | B | BS2→BS1 | pass pass warn fail fail | SYNFlood 0,4114 | 0,3 | **Tidak siap** (layar default) |
| XGB | F1 | B | BS1→BS2 | fail pass warn na warn | UDPScan 0,9999 | 1,4 | Tidak siap |
| XGB | F1 | B | BS2→BS1 | fail pass pass na fail | SYNFlood 0,4009 | 0,3 | Tidak siap |
| XGB | F3 | B | BS1→BS2 | pass pass warn na pass | HTTPFlood 0,9990 | 3,4 | Validasi dulu |
| XGB | F3 | B | BS2→BS1 | pass pass warn na pass | SlowrateDoS 0,9943 | 8,7 | Validasi dulu |
| XGB | Fsrc | B | BS1→BS2 | pass pass warn pass warn | HTTPFlood 0,9994 | 18,2 | Validasi dulu |
| XGB | Fsrc | B | BS2→BS1 | pass pass pass fail fail | SYNFlood 0,4109 | 3,5 | Tidak siap |

Trade-off TTL: membuang TTL (F3) memulihkan deteksi SYN Flood (dari 0,41 ke 0,99). Harganya, alarm palsu naik dari 0,3 ke 8,7 per jam pada BS2→BS1. Kedua sisi ini selalu disebut bersama.

## 6. Model zoo (1.693 run)

- **Sumber:** `results/model_zoo/` dari 8 shard: `gpu-p1..p3of3`, `classic-p1/p2of2`, `custom-resnet-tabnet`, `custom-realmlp`, `custom-dcnv2`.
- **Model dengan 145 run penuh:** xgb, cat, ens, mlp, cnn1d, cnn2d, lr, resnet, tabnet, realmlp, dcnv2.
- **Parsial atau baseline:** svm 76 run, majority 11, random 11.
- **Dibuang:**
  - `lgbm` (145 run): runtuh pada multikelas karena nilai daun meledak (`AUDIT_model_zoo.md` §3).
  - `tabm` (1 run).
  - knn, dt, rf, dan 69 svm tidak dijalankan. Sebagai gantinya dipakai model neural tabular (keputusan 10 Desember 2026).
- **Reproduksi:** xgb dan majority zoo identik dengan paper (selisih 0,000000).
- **Di `nidd.db`:** 1.555 run zoo dan 471 konfigurasi zoo (key yang sudah ada di paper dibuang). Kesiapan dan paritas tidak membaca zoo.

| Data B, F2, 9 kelas | P1 acak | P3b BS2→BS1 | Penurunan | Recall SYN Flood P3b | FPR data A P3b |
|---|---|---|---|---|---|
| ens | 0,9965 | **0,9702** | 0,026 | 0,709 | 0,692 |
| lr | 0,9937 | 0,9685 | 0,025 | 0,708 | 0,692 |
| svm | – | 0,9649 | – | 0,710 | 0,693 |
| cat | 0,9963 | 0,9415 | 0,055 | 0,453 | 0,692 |
| cnn2d | 0,9942 | 0,9357 | 0,059 | 0,710 | 0,698 |
| xgb | 0,9964 | 0,9023 | 0,094 | 0,134 | 0,692 |
| realmlp | 0,9957 | 0,8984 | 0,097 | 0,112 | 0,692 |
| mlp | 0,9953 | 0,8949 | 0,100 | 0,511 | 0,697 |
| cnn1d | 0,9946 | 0,8935 | 0,101 | 0,113 | 0,693 |
| dcnv2 | 0,9955 | 0,8855 | 0,110 | 0,456 | 0,704 |
| resnet | 0,9951 | 0,8634 | 0,132 | 0,113 | 0,696 |
| tabnet | 0,9941 | 0,8588 | 0,135 | 0,311 | 0,700 |

**Temuan zoo:**
1. Ilusi skor acak berlaku untuk semua model: P1 selalu 0,994–0,997.
2. SYN Flood adalah recall terendah di **semua** model pada P3b. Jadi klaim paper tentang kegagalan satu kelas berlaku umum, bukan khusus XGBoost.
3. Biner F2 P3b: lr mendeteksi SYN Flood 0,999, sedangkan model pohon 0,401. Dengan F3, semua model mendeteksi ≥ 0,98.
4. FPR data A sekitar 0,69 di semua model. Masalahnya ada di label, bukan di model.
5. Model neural tabular modern (resnet, tabnet, realmlp, dcnv2) tidak lebih tahan pindah BS. Keempatnya termasuk yang paling turun.

TUNE dan ANALYZE (peringkat Friedman, `headline_zoo.json`) **belum dijalankan**. Zoo belum masuk paper.

## 7. Prototype NIDD Gate

### 7.1 Arsitektur

| Lapis | Teknologi | Isi |
|---|---|---|
| Pipeline offline | Python 3.12, pandas, scikit-learn 1.7.1, xgboost 3.0.5 | `dashboard/pipeline/`: import 243 run + zoo, seed audit, laju trafik, 8 model live, replay, sampel CSV → `nidd.db` |
| API | FastAPI 0.136, SQLite read-only `nidd.db` + `app.db` (tulis) | `dashboard/api/app/`: 25 endpoint, mesin readiness murni, upload, AI |
| Web | Next.js 16, React 19, TypeScript, Tailwind 4, Apache ECharts 6 | `dashboard/web/`: 7 halaman bilingual ID/EN, gaya Glyph Fan |
| Deploy (disiapkan) | Docker `python:3.12-slim` di HF Spaces (port 7860) + Vercel | `dashboard/api/Dockerfile`, `dashboard/deploy/push_space.py` |

### 7.2 Halaman

| Route | Fungsi |
|---|---|
| `/` | Kesiapan (hero): pilih model/fitur/data/arah/target, anggaran alarm, 5 gate, vonis, sign-off Manager, unduh JSON, cetak |
| `/illusion` | Ilusi 99%: cerita *scroll* 6 adegan dan mode kartu |
| `/trust` | Data Trust: 8 temuan, protokol 6 langkah, jebakan, keterbatasan |
| `/evidence`, `/evidence/[key]` | Bukti: 79 konfigurasi paper + zoo (filter sumber), detail run, nilai per seed, confusion matrix, tabel vonis 16 baris |
| `/models/[id]` | Kartu model live: data latih, metrik lintas BS, kelemahan |
| `/replay` | Replay NOC: putar sampel ±25.000 flow/BS, feed alarm, triase per peran, perbandingan TTL |
| `/check`, `/check/[id]` | Cek data: upload CSV, 8 cek U1–U8, vonis, unduh JSON |

Fitur lintas halaman:
- panel **Tanya** (OpenAI dengan fakta dari server, atau templat tanpa key);
- pencarian **Ctrl K**;
- tur per halaman;
- PWA (manifest dan service worker);
- pemilih peran Manager/Operator/Analyst lewat cookie;
- chip Offline.

### 7.3 API (25 endpoint)

- **Baca:**
  - `GET /health`, `/meta`;
  - `/readiness`, `/readiness/all`, `/readiness/report`;
  - `/evidence/configs?source=paper|zoo|all`, `/evidence/runs/{key}`;
  - `/illusion`;
  - `/audit/findings|pitfalls|protocol|datasheet`;
  - `/models`, `/models/{id}`;
  - `/replay/stream`, `/replay/summary`;
  - `/triage/summary`, `/signoff`;
  - `/check/{id}`, `/samples/{bs}.csv`.
- **Tulis:**
  - `POST /ai/ask`;
  - `/triage` (Operator/Analyst);
  - `/signoff` (Manager);
  - `/check`, `/check/sample/{bs}`.
- **Keamanan:**
  - file upload disimpan dengan nama UUID;
  - batas ukuran dicek dari `Content-Length` dan saat streaming;
  - file sementara dihapus di `finally`;
  - rate limit per IP (`--proxy-headers`);
  - key OpenAI hanya di env server;
  - `ai_log` menyimpan hash pertanyaan, bukan teksnya;
  - penjaga angka menolak jawaban AI yang memuat angka di luar fakta.

### 7.4 Model live (data B, seed 0, dilatih di satu BS dan diuji di BS lain)

| Model | macro-F1 lintas BS | FPR | Deteksi SYN Flood |
|---|---|---|---|
| dt-F2-bs1 | 0,9426 | 0,0043 | 1,000 |
| dt-F2-bs2 | 0,9676 | 0,0029 | 1,000 |
| dt-F3-bs1 | 0,8556 | 0,0004 | 1,000 |
| dt-F3-bs2 | 0,8582 | 0,0006 | 1,000 |
| xgb-F2-bs1 | 0,9940 | 0,0003 | 1,000 |
| xgb-F2-bs2 | 0,8996 | 0,0005 | **0,394** |
| xgb-F3-bs1 | 0,8845 | 0,0004 | 1,000 |
| xgb-F3-bs2 | 0,8595 | 0,0013 | **0,999** |

DT F3 memakai setelan bawaan karena paper tidak menuning DT F3. Replay berisi 24.822 baris BS1, 24.379 baris BS2, dan 196.804 prediksi. Seluruh artefak berukuran 18–25 MB; `nidd.db` sekitar 20 MB.

### 7.5 Kualitas (cek terakhir, 10 Desember 2026)

| Cek | Hasil |
|---|---|
| pytest (pipeline + API) | 110 lulus, termasuk paritas 16 konfigurasi dan `test_zoo_never_reaches_readiness` |
| vitest | 15 lulus |
| ESLint, `tsc --noEmit` | bersih |
| Playwright e2e dev (desktop 1440×900 + mobile 375×812) | 127 lulus, 3 skip sah |
| Playwright e2e build produksi | 115 lulus |
| NFR-02 ganti konfigurasi | 108–128 ms (target < 300 ms) |
| Lighthouse mobile `/` | Accessibility 100, Best Practices 96, SEO 100 |
| CI | `.github/workflows/ci.yml`: job Python dan web |

Catatan: beberapa e2e Replay kadang gagal acak di dev server saat mesin sibuk, lalu lulus saat diulang.

## 8. Keputusan dan aturan penting

- **Sumber angka:** hanya `nidd.db` lewat API. Angka statis di copy wajib diberi komentar `// source:`.
- **Copy mengikuti pembingkaian paper v2:**
  - "per flow", bukan "per sesi";
  - "salinan dibuang", bukan "label diperbaiki";
  - TTL selalu disebut dua sisinya (deteksi naik, alarm palsu naik);
  - tidak ada peringkat tetap DT/RF;
  - tidak menyalahkan geografi.
- **Batas tafsir:** klaim hanya berlaku untuk 5G-NIDD dan dua BS ini. Ambang gate heuristik. Alarm/jam adalah proyeksi.
- **Vonis dan paritas:** Kesiapan, Ilusi, dan paritas hanya membaca run `source='paper'`.
- **Data ber-PII:** file yang memuat username Kaggle anggota (`HANDOFF_`/`BRIEF_model_zoo_GPU.md`) tidak di-commit dan sudah dibuang dari riwayat sebelum push.
- **Commit:** tanpa baris atribusi AI (hook lokal menolaknya).
- **Log lengkap:** `docs/prototype/README.md` §4.

## 9. Status dan sisa pekerjaan

| Bagian | Status |
|---|---|
| Eksperimen inti, paper v2 | Selesai |
| Model zoo | Terkumpul (1.693 run); TUNE + ANALYZE dan integrasi ke paper belum |
| Prototype M1–M3 (Task 1–24, 2b, review 26) | Selesai, di branch `main` (GitHub `Faiz7557/5g-nidd-ids-audit`) |
| Deploy (Task 25) | Kode siap; tidak di-deploy (keputusan pengguna 10 Desember 2026). Image Docker belum diuji lokal |
| Gladi jalur demo 03 §6 | Belum |

## 10. Peta file penting

| Path | Isi |
|---|---|
| `paper/script/kaggle_results/` | 243 run paper, ringkasan E1–E10, `headline.json`, `audit.json` |
| `paper/script/readiness.py` | Implementasi acuan vonis |
| `results/model_zoo/` | Hasil model zoo per shard |
| `AUDIT_model_zoo.md`, `notebook/PANDUAN_MODEL_ZOO.md` | Audit dan panduan zoo, keputusan lgbm dan penggantian shard CPU |
| `docs/prototype/01–06` | PRD, TRD, App Flow, Design Brief, Backend Schema, Implementation Plan |
| `dashboard/` | Pipeline, API, web, artefak, deploy |
| `README.md` §6 | Cara menjalankan semuanya |
