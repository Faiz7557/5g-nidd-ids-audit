# 02 · Technical Requirement Document: NIDD Gate

> **Agent-driven.**
>
> | Peran | Model · effort | Hak atas dokumen ini | Bagian yang dibaca |
> |---|---|---|---|
> | Orkestrator | Claude Opus 5.5 · High | Pemilik arsitektur (§1), mesin readiness (§5), keamanan (§7). Perubahan di tiga bagian itu hanya lewat Orkestrator dan dicatat di README §4 | Seluruh dokumen |
> | Eksekutor (`nidd-executor`) | Claude Sonnet 5.5 · Medium | Baca saja; mengimplementasikan bagian yang dirujuk task | §2–§7 sesuai task; §5 wajib dibaca utuh untuk Task 6 dan 8 |
> | Ringan (`nidd-light`) | Claude Haiku 5.5 · High | Baca saja | §3 (struktur folder), §8 (env) untuk task dokumentasi/konfigurasi |
>
> Kontrak data dan API ada di [05](05_BACKEND_SCHEMA.md). Dokumen ini menjelaskan *bagaimana* sistem bekerja; 05 menjelaskan *bentuk* datanya.
>
> **Versi 2 (1 Des 2026):** mesin readiness disamakan dengan implementasi acuan paper (`paper/script/readiness.py`), alarm/jam hanya data B per flow, gate N/A membatasi vonis, dan tes paritas Tabel 5.1 (§5.6).

---

## 1. Arsitektur

```
 OFFLINE (laptop tim, sekali)                          ONLINE
 ───────────────────────────                           ──────
 paper/script/kaggle_results/* ─┐                      ┌──────────── Vercel ─────────────┐
   (243 run, confusions, audit) │                      │ Next.js 16 (App Router, TS)     │
                                ├─► pipeline ─► arti-  │  - Server Components fetch API  │
 data/5gnidd_resmi/extract/     │   (Python)    facts  │  - Client fetch langsung ke API │
   BTS1_BTS2_fields_preserved   ┘               │      │  - PWA, i18n cookie, tour       │
   (1,2 juta baris, TIDAK di repo)              │      └──────────────┬──────────────────┘
                                                │                     │ HTTPS (CORS allowlist)
 artifacts/                                     ▼      ┌──────────────▼── HF Spaces (Docker) ──┐
   nidd.db (SQLite, read-only)  ───────────────────────► FastAPI + uvicorn                      │
   models/*.joblib (8 model live)                      │  - baca nidd.db (read-only)           │
   samples/sample_bs1.csv, sample_bs2.csv              │  - tulis app.db (triase, sign-off,    │
                                                       │    upload, log AI)                    │
                                                       │  - inferensi model live               │
                                                       │  - OpenAI (server-side saja) ─────────┼─► api.openai.com
                                                       └───────────────────────────────────────┘
```

Prinsip yang diambil dari caliber-final:
- **Pipeline berat offline, app membaca hasilnya.** Semua angka penelitian dipra-hitung ke `nidd.db`. API tidak melatih ulang eksperimen.
- **Dua database.** `nidd.db` read-only (analitik, dibundel). `app.db` writable (aksi pengguna), boleh hilang saat restart; UI memberi label `Demo`.
- **LLM sebagai penulis, bukan kalkulator.** Fakta disusun server dari DB; model hanya merangkai kalimat; jawaban yang memuat angka di luar fakta ditolak (§6.3).

Beda dari caliber-final: inferensi butuh Python (XGBoost/scikit-learn), jadi API dipisah ke FastAPI, bukan Route Handler Next.js.

## 2. Stack

| Lapisan | Pilihan | Catatan |
|---|---|---|
| Web | Next.js 16 (App Router) + React 19 + TypeScript | Sama dengan caliber-final (16.4.5). **Versi ini punya breaking changes**: eksekutor wajib membaca `node_modules/next/dist/docs/` sebelum menulis routing, caching, atau `proxy.ts` |
| Styling | Tailwind CSS 4 + CSS variables (token di 04 §3) | Tanpa UI kit besar |
| Chart | Apache ECharts 6 (impor modular `echarts/core`, wrapper `'use client'` sendiri, tanpa `echarts-for-react`) | Heatmap confusion matrix tetap dibuat dengan CSS grid (`ConfusionGrid`) |
| Ikon | lucide-react | |
| Tipe API | `openapi-typescript` (dev dependency) menghasilkan `web/lib/api-types.ts` dari `/openapi.json` | Mencegah drift kontrak |
| E2E | Playwright | Satu suite smoke (06 Task 21) |
| API | Python 3.12, FastAPI, uvicorn, pydantic v2, python-multipart | |
| ML | pandas, numpy, scikit-learn, xgboost | Versi **dipin persis** di `dashboard/requirements.txt`; pipeline dan API memakai file yang sama agar model joblib bisa dibuka |
| LLM | `openai` Python SDK, Chat Completions | Model dari env `OPENAI_MODEL` |
| DB | SQLite (stdlib `sqlite3`) | Tanpa ORM |
| Deploy | Vercel (web), Hugging Face Spaces Docker CPU basic (API) | |
| CI | GitHub Actions: pytest + `npm run lint` + `npm run build` | P1 |

Tidak ditambahkan: ORM, state manager global, library i18n, library tour, auth. Masing-masing diganti pola kecil yang sudah terbukti di caliber-final (`t(en, id)`, komponen tour sendiri, cookie peran).

## 3. Struktur folder

```
UAS/                                   (root repo)
├─ CLAUDE.md                           aturan orkestrasi untuk sesi Claude Code
├─ .claude/agents/                     nidd-executor.md (Sonnet), nidd-light.md (Haiku)
├─ docs/prototype/                     dokumen 01–06 + README
├─ paper/, notebook/, audit_resmi_5gnidd/   penelitian (sudah ada)
└─ dashboard/
   ├─ requirements.txt                 pin bersama pipeline + API
   ├─ pyproject.toml                   konfigurasi pytest (pythonpath = ".")
   ├─ pipeline/                        paket Python: build nidd.db + model + sampel
   │  ├─ build.py                      entry: python -m pipeline.build [--skip-models]
   │  ├─ paths.py load.py results_import.py audit_seed.py rates.py live_models.py replay.py samples.py
   │  └─ tests/                        fixture CSV kecil + tes
   ├─ api/
   │  ├─ app/
   │  │  ├─ main.py settings.py db.py appdb.py schemas.py readiness.py i18n.py ratelimit.py
   │  │  ├─ routers/  meta.py readiness.py evidence.py audit.py replay.py actions.py check.py ai.py models.py
   │  │  ├─ upload/   validate.py checks.py predict.py jobs.py
   │  │  └─ ai/       facts.py client.py guard.py templates.py
   │  ├─ tests/
   │  ├─ Dockerfile  .env.example
   ├─ artifacts/                       hasil pipeline (di-commit, lihat §10)
   ├─ deploy/                          push_space.py
   └─ web/                             Next.js (app/, components/, lib/, public/, e2e/)
```

## 4. Pipeline offline

Perintah: `python -m pipeline.build` dari folder `dashboard/`.

| Tahap | Modul | Input | Output | Butuh data mentah? |
|---|---|---|---|---|
| 1 | `results_import` | `paper/script/kaggle_results/{results.jsonl, confusions.jsonl, synflood_breakdown.jsonl, tuned_params.json, audit.json, headline.json}` | `runs`, `run_class`, `run_summary`, `confusions`, `synflood_breakdown`, `tuned_params`, `headline` | Tidak |
| 2 | `audit_seed` | teks temuan bilingual di modul; rujukan ke `audit_resmi_5gnidd/log/*.txt` | `audit_findings`, `pitfalls`, `feature_sets`, `classes`, `datasheet` | Tidak |
| 3 | `rates` | `BTS1_BTS2_fields_preserved.csv` | `meta.benign_*_per_hour_B_bs{1,2}` | Ya. Tanpa data: nilai `rates.FALLBACK`, ditandai `meta.rates_source = fallback` |
| 4 | `live_models` | sama | 8 model + `model_registry` | Ya (`--skip-models` melewati tahap 4–6) |
| 5 | `replay` | sama + model tahap 4 | `replay_rows`, `replay_preds` | Ya |
| 6 | `samples` | sama | `artifacts/samples/sample_bs{1,2}.csv` (5.000 baris, format `Combined`) | Ya |

Turunan kolom diport dari `notebook/pipeline_eksperimen_inti.py`. Jangan menulis ulang dengan logika berbeda:
- `bs`: naik 1 setiap kolom indeks (kolom pertama tanpa nama) turun, mulai 1.
- `flow`: hash `(bs, SrcAddr, DstAddr, Sport, Dport, Proto)`.
- `grupA`: `bs == 1 & Label == 'Benign' & DstAddr == '10.41.150.68'`.
- Data **B** = semua baris kecuali `grupA`.
- `F46`, `CAT = ['Proto','State','Cause','sDSb','dDSb']`, dan `FEATS` (F1, F2, F3, Fsrc, Fdst) disalin persis dari notebook ke `pipeline/load.py`.

**Model live (tahap 4).** 8 model = {XGBoost, Decision Tree} × {F2, F3} × {latih BS1, latih BS2}, data B, target 9 kelas, seed 0. Parameter diambil dari `tuned_params.json`. Urutan kunci: `xgb|B|P3a|9c|F2`; bila tidak ada, kunci arah sebaliknya; bila tetap tidak ada, default notebook. Preprocessor sama dengan notebook (`make_pre`: imputer + one-hot untuk `CAT`). Setiap model disimpan sebagai `Pipeline` joblib dengan ukuran tercatat. Random Forest **tidak** dijadikan model live karena ukurannya besar; angkanya tetap ada di Evidence. Pasangan F2/F3 XGBoost memperlihatkan efek TTL (SYN Flood tertangkap, alarm palsu naik); pada DT efek itu kecil karena khas XGBoost, dan copy Replay tidak boleh menyiratkan sebaliknya.

**Waktu relatif (`t`).** `StartTime`/`LastTime` di CSV resmi berformat `MM:SS.f`; jamnya hilang (artefak ekspor spreadsheet), contoh `30:02.6`. Rekonstruksi di `load.py`:
1. `blk` = naik 1 setiap kolom `Offset` turun. Ada 20 blok, 10 per BS; satu blok = satu sesi capture.
2. Di dalam setiap `(bs, blk)`, menurut urutan baris file: `s = menit × 60 + detik`. Tambahkan 3600 ke offset blok setiap kali `s + offset < maksimum_berjalan − 1800`.
3. `t_blk = s + offset − min(blok)`. Durasi blok = `max − min`.
4. Garis waktu BS = blok-blok disambung berurutan (blok berikutnya mulai di akhir blok sebelumnya).

Hasil yang sudah dicek (1 Des 2026): total durasi **4,38 jam per BS**, blok 0,145–0,93 jam.

**Sampel replay (tahap 5).** Per BS, data B, urutkan menurut `t` (garis waktu BS), lalu ambil setiap baris ke-k sehingga ≈ 25.000 baris per BS (`k = ceil(n_bs / REPLAY_PER_BS)`, `REPLAY_PER_BS = 25000`). Simpan:
- 46 fitur, `StartTime`, `bs`, `flow`, label;
- `SrcAddr`/`DstAddr` yang **dimasking** (hash 8 karakter), agar IP mentah tidak tampil.

Prediksi setiap model live untuk baris BS uji yang relevan disimpan di `replay_preds`.

**Laju trafik (tahap 3).** Hanya data **B**, untuk tiap BS:
- `benign_records_per_hour_B_bs{n} = n_benign / durasi_jam_bs{n}`
- `benign_flows_per_hour_B_bs{n} = n_flow_benign_unik / durasi_jam_bs{n}`

`durasi_jam_bs{n}` = jumlah durasi 10 blok BS itu (lihat "Waktu relatif"). Nilai ini dasar konversi FPR → alarm/jam (§5.3). Data A tidak diberi laju: FPR-nya didominasi salinan grup A yang berlabel Benign, jadi "alarm palsu" di data A sebenarnya serangan yang dilabeli salah. Paper juga hanya menghitung alarm/jam untuk data B (`readiness.FLOWS_PER_HOUR`).

Nilai acuan data B (dihitung 1 Des 2026, dipakai sebagai `rates.FALLBACK`, sebagai tes toleransi ±1%, dan sama dengan `paper/script/readiness.py`):

| BS | Record Benign | Flow Benign unik | Durasi | Record/jam | Flow/jam |
|---|---|---|---|---|---|
| BS1 | 125.430 | 8.022 | 4,38 j | ≈ 28.637 | ≈ 1.832 |
| BS2 | 70.778 | 4.969 | 4,38 j | ≈ 16.159 | ≈ 1.134 |

Pipeline idempoten: tulis ke `nidd.db.tmp`, lalu `os.replace`. `meta.built_at` dan `meta.source_sha256` (hash `results.jsonl`) selalu diisi.

## 5. Mesin readiness (`api/app/readiness.py`)

Fungsi murni tanpa I/O: `assess(cfg, ev, rates, budget_per_hour) -> Assessment`. Router hanya mengambil bukti dari DB lalu memanggil fungsi ini. Semua ambang ada di konstanta modul `THRESHOLDS`, satu tempat untuk dikalibrasi.

**Implementasi acuan:** `paper/script/readiness.py` (dipakai paper v2 untuk Tabel 5.1, `fig_readiness`, `fig_niddgate_ui`, dan abstrak). Gate, ambang, dan aturan vonis di bawah sama dengan file itu, ditambah satu aturan prototipe (§5.4 butir 2, gate N/A) yang tidak mengubah satu pun vonis di paper. Eksekutor tidak mengimpor file paper; kesetaraan dijaga oleh tes paritas §5.6.

**Status ambang:** semua ambang adalah **heuristik yang belum dikalibrasi** dengan pengguna (paper 5.6). UI wajib menampilkan label `Heuristik` di samping nilai ambang (04 §2, `SourceTag`).

### 5.1 Konfigurasi dan bukti

`cfg = {model ∈ dt|rf|xgb, feat ∈ F1|F2|F3|Fsrc|Fdst, data ∈ A|B, train_bs ∈ 1|2, target ∈ 9c|bin}`. Skenario silang = `P3a` bila `train_bs = 1`, `P3b` bila 2. BS uji = BS lain.

Bukti (`ev`) dari `run_summary` (rata-rata semua rep):
- `cross`: baris `(data, feat, scen_silang, model, target)`. **Wajib ada.** Bila tidak ada, konfigurasi berstatus `unavailable` dan UI menonaktifkannya.
- `lab`: baris `(data, feat, 'P1', model, target)`. Opsional.
- per kelas: deteksi (`det_<kelas>`), recall (`rec_<kelas>`), dan recall per flow (`flow_rec_<kelas>`, boleh kosong) dari `cross`.

Kelas yang dinilai = 7 kelas serangan **tanpa ICMP Flood dan tanpa Benign**: HTTPFlood, SYNFlood, SYNScan, SlowrateDoS, TCPConnectScan, UDPFlood, UDPScan (sama dengan `readiness.CLASSES` di paper).

### 5.2 Gate

| Gate | Nama UI (ID / EN) | PASS | WARN | FAIL | N/A |
|---|---|---|---|---|---|
| G1 | Bocoran posisi / Position leak | `feat` tanpa `Seq`/`Offset` | | `feat` memuat `Seq` atau `Offset` (F1) | |
| G2 | Integritas label / Label integrity | `data` = B | | `data` = A | |
| G3 | Unit evaluasi / Evaluation unit | `cross.macro_f1 − cross.flow_macro_f1 ≤ 0,03` | `≤ 0,10` | `> 0,10` | `flow_macro_f1` kosong |
| G4 | Pindah lokasi / Site transfer | `lab.macro_f1 − cross.macro_f1 ≤ 0,02` | `≤ 0,08` | `> 0,08` | tidak ada `lab` |
| G5 | Jalan pintas TTL / TTL shortcut | `feat` tanpa `sTtl, dTtl, sHops, dHops` | `feat` memuat TTL/hop dan semua deteksi kelas (kecuali ICMP) ≥ 0,90 | `feat` memuat TTL/hop dan ada deteksi kelas < 0,90 | |

Untuk `target = bin`, G3 dan G5 memakai metrik biner yang sama (`macro_f1`, `flow_macro_f1`, `det_<kelas>`).

Gate G4 membandingkan skor lab dengan skor di BS lain. Teks `why` G4 wajib menyebut bahwa BS lain juga berarti sesi, hari rekam, dan perangkat penyerang yang berbeda (paper 3.2.2, keterbatasan 1). Teks `why` G5 menyebut bahwa efek TTL terukur kuat pada XGBoost.

**Contoh wajib** (dipakai sebagai tes di 06 Task 6, sama dengan `assert` di `paper/script/readiness.py`): XGB, F2, B, 9c, latih BS2 menghasilkan:
- G1 PASS, G2 PASS
- G3 WARN (0,9023 − 0,8359 = 0,0664)
- G4 FAIL (0,9964 − 0,9023 = 0,0941)
- G5 FAIL (deteksi SYN Flood 0,4114)
- vonis `not_ready`, alasan terkuat G4
- `caught_in_10` 9,2; alarm palsu per flow ≈ 0,3/jam (ditulis "< 1")

### 5.3 Konversi operasional

- `false_alarms_per_hour_flow = cross.flow_fpr × meta.benign_flows_per_hour_B_bs{uji}` bila `data = B`; **`null` bila `data = A`** (§4 "Laju trafik").
- `false_alarms_per_hour_record = cross.fpr × meta.benign_records_per_hour_B_bs{uji}` dengan aturan `null` yang sama. Hanya tampil di "Lihat perhitungan"; KPI dan aturan vonis memakai versi per flow.
- `caught_in_10[kelas] = round(det_<kelas> × 10, 1)`
- `missed[kelas] = round((1 − det_<kelas>) × n_<kelas>)`, memakai `n_<kelas>` dari `cross`. UI menyebutnya "record serangan lolos".
- ICMP Flood selalu berstatus `insufficient` ("dua flow, satu per BS; tidak bisa dinilai") dan tidak ikut aturan vonis.

### 5.4 Vonis

Dievaluasi berurutan; aturan pertama yang cocok menang.

1. **`not_ready`** jika salah satu berlaku:
   - ada gate FAIL;
   - ada kelas (kecuali ICMP) dengan deteksi < 0,50;
   - `false_alarms_per_hour_flow > 10 × budget` (dilewati bila `null`).
2. **`validate`** jika salah satu berlaku:
   - ada gate WARN;
   - ada kelas dengan deteksi < 0,90;
   - `false_alarms_per_hour_flow > budget` (dilewati bila `null`);
   - **ada gate N/A** (tambahan prototipe: tanpa skor lab, penurunan saat pindah BS tidak bisa diukur, jadi konfigurasi belum boleh disebut Siap). Aturan ini membuat XGBoost F3 biner (G4 N/A, tidak ada run P1 biner) berstatus Validasi dulu, bukan Siap. Tidak ada vonis di Tabel 5.1 paper yang berubah.
3. **`ready`** selain itu.

`budget` default 10 alarm/jam, rentang slider 1–100. Nilai 1 dan 100 adalah batas ilustratif, bukan standar industri.

`reasons` diurutkan:
1. gate FAIL (G1 → G5);
2. kelas dengan deteksi terendah;
3. alarm/jam;
4. gate WARN;
5. gate N/A.

Alasan pertama menjadi "alasan terkuat" di headline.

`Assessment.headline` dibuat dalam dua bahasa dari templat di `api/app/i18n.py`, bukan dari LLM:
- ID: `"{Vonis}. Dilatih di BS{a}, diuji di BS{b}: {x} dari 10 serangan tertangkap, sekitar {n} alarm palsu per jam. Alasan terkuat: {alasan}."`
- EN: `"{Verdict}. Trained at BS{a}, tested at BS{b}: catches {x} in 10 attacks, about {n} false alarms per hour. Main reason: {reason}."`
- Bila alarm/jam `null` (data A), bagian alarm diganti: ID `"alarm palsu tidak dihitung karena label data asli bertentangan"`, EN `"false alarms not computed because the original labels conflict"`.

`x` = rata-rata `det` 7 kelas serangan (tanpa ICMP) × 10, satu desimal. `n` dibulatkan ke bilangan bulat; nilai di bawah 1 ditulis "< 1".

### 5.5 Ringkasan semua konfigurasi

Dengan anggaran 10, 34 konfigurasi hero yang tersedia (05 §4.2) menghasilkan **0 `ready`, 11 `validate`, 23 `not_ready`**. Tanpa aturan gate N/A hasilnya 2 `ready` (XGBoost F3 biner, dua arah). Angka ini masuk tes Task 8.

### 5.6 Tes paritas dengan paper (NFR-09)

Daftar acuan = Tabel 5.1 paper v2 (`paper/script/readiness.py`, `SHOWN`), target 9c, anggaran 10. Urutan gate G1–G5: `P` pass, `W` warn, `F` fail, `–` N/A. Alarm/jam per flow, `null` untuk data A.

| Model | Fitur | Data | Arah | G1–G5 | Kelas terendah (det) | Alarm/jam | Vonis |
|---|---|---|---|---|---|---|---|
| xgb | F1 | A | BS1→BS2 | F F P – F | UDPFlood 0,6401 | null | not_ready |
| xgb | F1 | A | BS2→BS1 | F F W – F | SYNFlood 0,4009 | null | not_ready |
| xgb | F2 | A | BS1→BS2 | P F W F F | UDPFlood 0,0000 | null | not_ready |
| xgb | F2 | A | BS2→BS1 | P F W F F | SYNFlood 0,4114 | null | not_ready |
| dt | F2 | B | BS1→BS2 | P P P W W | UDPScan 0,9999 | 24,7 | validate |
| dt | F2 | B | BS2→BS1 | P P P W W | SlowrateDoS 0,9943 | 4,3 | validate |
| rf | F2 | B | BS1→BS2 | P P P – W | HTTPFlood 0,9999 | 0,9 | validate |
| rf | F2 | B | BS2→BS1 | P P P – W | UDPFlood 0,9121 | 0,6 | validate |
| xgb | F2 | B | BS1→BS2 | P P W P W | HTTPFlood 1,0000 | 1,4 | validate |
| xgb | F2 | B | BS2→BS1 | P P W F F | SYNFlood 0,4114 | 0,3 | not_ready |
| xgb | F1 | B | BS1→BS2 | F P W – W | UDPScan 0,9999 | 1,4 | not_ready |
| xgb | F1 | B | BS2→BS1 | F P P – F | SYNFlood 0,4009 | 0,3 | not_ready |
| xgb | F3 | B | BS1→BS2 | P P W – P | HTTPFlood 0,9990 | 3,4 | validate |
| xgb | F3 | B | BS2→BS1 | P P W – P | SlowrateDoS 0,9943 | 8,7 | validate |
| xgb | Fsrc | B | BS1→BS2 | P P W P W | HTTPFlood 0,9994 | 18,2 | validate |
| xgb | Fsrc | B | BS2→BS1 | P P P F F | SYNFlood 0,4109 | 3,5 | not_ready |

Total: 0 `ready`, 8 `validate`, 8 `not_ready`. Tes membandingkan status gate dan vonis secara persis, deteksi terendah dengan toleransi 5e-4, dan alarm/jam dengan toleransi 0,05. Bila `kaggle_results/` diganti, Orkestrator menjalankan `python paper/script/readiness.py`, memperbarui tabel ini, lalu tesnya.

## 6. Fitur lain di API

### 6.1 Replay
`GET /replay/stream` mengembalikan potongan baris berurutan `StartTime` beserta prediksi model terpilih (05 §4.4). Server hanya memberi halaman data (`cursor`, `limit ≤ 2000`); kecepatan putar diatur klien. Tidak memakai WebSocket/SSE, klien mem-*poll* potongan berikutnya. Alasannya: HTTP biasa aman di Spaces dan Vercel, dan replay tetap deterministik.

### 6.2 Upload dan cek
1. `POST /check` (multipart).
2. Server memvalidasi ukuran dan header.
3. File disimpan ke file temp ber-UUID.
4. Job berjalan di thread pool, maksimal 2 bersamaan.
5. Klien mem-poll `GET /check/{id}` tiap 1 s.
6. Hasil disimpan di `app.db.uploads.report`.
7. File temp dihapus di blok `finally`.

Cek U1–U8 dan prediksi didefinisikan di 05 §4.6. Job yang melewati 120 s berstatus `failed` dengan pesan.

### 6.3 Asisten AI
- **Endpoint:** `POST /ai/ask {page, config?, run_key?, question?, lang}`. Tanpa `question` artinya "jelaskan halaman ini".
- **Fakta:** `facts.py` menyusun fakta per halaman dari DB sebagai JSON kecil (≤ 4 KB). Klien **tidak bisa** mengirim fakta, hanya ID halaman, konfigurasi, atau kunci run yang divalidasi.
- **Pemanggilan:** `client.py` memanggil OpenAI Chat Completions. System prompt meminta:
  - jawab dalam bahasa `lang`, maksimal 120 kata;
  - hanya dari fakta;
  - sebut "tidak ada di data" bila tidak tahu;
  - ikuti daftar klaim 01 §8.
- **Guard:** `guard.py` mengecek setiap angka di jawaban (regex angka, toleran format koma/titik) muncul di fakta. Gagal → jawaban diganti templat, `source = "template"`, alasan dicatat di `ai_log`.
- **Batas:** `OPENAI_HOURLY_CAP` (default 200 panggilan/jam global), cache in-memory per hash `(page, config, run_key, question, lang)` selama 1 jam, timeout 20 s.
- **Tanpa `OPENAI_API_KEY`:** selalu templat. UI menampilkan label sumber di setiap jawaban.

### 6.4 Peran dan aksi
Header `X-Role: manager|analyst|operator` diisi klien dari cookie `role` (default `manager`); server memvalidasi enum. Aturan:
- triase hanya `operator` dan `analyst`;
- sign-off hanya `manager`.

Ini kontrol UX demo, **bukan** kontrol keamanan. UI menyebutnya "peran demo".

## 7. Keamanan

| Ancaman | Kontrol |
|---|---|
| Kebocoran API key | Key hanya di env server API (`.env` lokal yang di-`.gitignore`, secret HF Spaces). Tidak pernah di web/`NEXT_PUBLIC_*`, log, atau respons |
| Upload besar / zip bomb / bukan CSV | Batas 50 MB dibaca bertahap, ditolak saat terlampaui sebelum parse. Hanya ekstensi `.csv`. `pd.read_csv(nrows=300_001, engine="c")` dengan `dtype=str` lalu konversi numerik terkontrol. Tolak > 300.000 baris. Tidak ada dekompresi |
| Isi file dieksekusi | Tidak ada `eval` atau formula. Nama file asli hanya disimpan sebagai teks; file disimpan dengan nama UUID |
| Penyalahgunaan endpoint | Rate limit per IP (in-memory, `ratelimit.py`): upload 5/jam, AI 30/jam, triase/sign-off 120/jam. Respons 429 dengan pesan bilingual |
| CORS | Allowlist dari env `CORS_ORIGINS` (domain Vercel + `http://localhost:3000`) |
| Injeksi SQL | Semua query memakai parameter; `nidd.db` dibuka dengan URI `mode=ro` |
| Prompt injection lewat pertanyaan | Fakta dari server, guard angka (§6.3), panjang jawaban dibatasi, LLM tidak punya tool/aksi |
| Privasi | IP di sampel replay dimasking. Log tidak menyimpan isi upload atau teks pertanyaan lengkap, hanya hash + panjang |
| CSV injection di unduhan | Laporan diunduh sebagai JSON; tidak ada ekspor CSV dari input pengguna |

## 8. Konfigurasi (env)

| Variabel | Di mana | Default | Wajib |
|---|---|---|---|
| `OPENAI_API_KEY` | API | kosong (mode templat) | Tidak |
| `OPENAI_MODEL` | API | `gpt-6-luna` (model yang dipakai caliber-final; ganti bila tidak tersedia di akun) | Tidak |
| `OPENAI_HOURLY_CAP` | API | `200` | Tidak |
| `CORS_ORIGINS` | API | `http://localhost:3000` | Ya di produksi |
| `NIDD_DB` | API | `<dashboard>/artifacts/nidd.db` | Tidak |
| `APP_DB` | API | `/data/app.db` bila folder `/data` ada, selain itu `<tmp>/nidd-app.db` | Tidak |
| `MODELS_DIR` | API | `<dashboard>/artifacts/models` | Tidak |
| `NEXT_PUBLIC_API_URL` | Web | `http://localhost:8000` | Ya di produksi |
| `API_URL` | Web (server) | sama dengan `NEXT_PUBLIC_API_URL` | Tidak |

### 8.1 Panduan meletakkan OpenAI API key (untuk pengguna)

1. Buat key di <https://platform.openai.com/api-keys> → *Create new secret key*. Salin sekali karena tidak bisa dilihat lagi.
2. Di <https://platform.openai.com/settings/organization/limits>, pasang batas pemakaian bulanan (misalnya US$5) agar demo publik tidak menghabiskan saldo.
3. **Lokal:** salin `dashboard/api/.env.example` menjadi `dashboard/api/.env`, lalu isi `OPENAI_API_KEY=sk-...`. File `.env` sudah di-`.gitignore`; jangan pernah commit.
4. **Hugging Face Spaces:** buka Space → *Settings* → *Variables and secrets* → *New secret*. Nama `OPENAI_API_KEY`, nilai key Anda. Space restart otomatis.
5. **Cek:** buka `<API>/health`. Field `ai` harus `"openai"`. Kalau `"template"`, key belum terbaca.

Orkestrator memandu langkah 3–5 saat Task 22. Agent tidak pernah meminta key ditempel di chat.

## 9. Deploy

| Komponen | Langkah |
|---|---|
| API (HF Spaces) | `python -m deploy.push_space --space <user>/nidd-gate-api` menyusun konteks (`api/`, `artifacts/`, `requirements.txt`, `Dockerfile`), lalu `huggingface_hub.upload_folder`. Butuh `HF_TOKEN` di env lokal pengguna. Space SDK = Docker, port 7860 |
| Web (Vercel) | Import repo GitHub di Vercel → *Root Directory* `dashboard/web` → env `NEXT_PUBLIC_API_URL` dan `API_URL` = URL Space. Deploy otomatis per push ke `main` |
| Persistensi | `app.db` di `/data` bila *Persistent storage* Spaces aktif (berbayar). Tanpa itu, di temp dan hilang saat restart. UI berlabel `Demo` |
| Sebelum presentasi | Buka `<API>/health` 5 menit sebelumnya untuk membangunkan Space, lalu jalankan jalur demo 03 §6 sekali |

## 10. Artefak di repo

Repo publik di GitHub, batas 100 MB per file.
- `artifacts/nidd.db` dan `artifacts/models/*` di-commit **hanya jika** setiap file < 50 MB dan total `artifacts/` < 150 MB. Tes `pipeline/tests/test_artifact_sizes.py` menegakkan aturan ini.
- Bila terlampaui:
  - kurangi `REPLAY_PER_BS`, atau
  - batasi `max_depth` Decision Tree live ke nilai terbesar di `tuned_params` yang tidak `null`.
  - Jangan memakai Git LFS, karena menambah langkah deploy.
- Data mentah Etsin (`data/`) tidak pernah di-commit. Lisensi data CC BY 4.0; atribusi tampil di footer dan halaman Data Trust.

## 11. Pengujian

| Lapisan | Alat | Yang dibuktikan |
|---|---|---|
| Pipeline | pytest + fixture CSV 200 baris sintetis (`pipeline/tests/fixtures/mini_fields_preserved.csv`) | Turunan `bs`/`flow`/`grupA`, import 243 run, angka kunci = `headline.json`, ukuran artefak |
| Readiness | pytest, fungsi murni | Tabel gate §5.2, vonis §5.4, contoh wajib, alarm `null` untuk data A |
| Paritas paper | pytest + `nidd.db` | 16 baris §5.6 dan ringkasan 34 konfigurasi §5.5 |
| API | pytest + `fastapi.testclient` | Kontrak 05 §4, validasi upload, rate limit, guard AI (OpenAI di-*mock*) |
| Web | Playwright smoke | 6 halaman render, ganti konfigurasi mengubah vonis, toggle bahasa, upload sampel sampai laporan, 375 px tanpa scroll horizontal |
