# 05 · Backend Schema Document: NIDD Gate

> **Agent-driven.** Dokumen ini adalah **kontrak**.
>
> | Peran | Model · effort | Hak atas dokumen ini | Bagian yang dibaca |
> |---|---|---|---|
> | Orkestrator | Claude Opus 5.5 · High | Pemilik tunggal. Perubahan dicatat di README §4 dan diumumkan ke task yang terdampak | Seluruh dokumen; §6 saat review angka |
> | Eksekutor pipeline (`nidd-executor`) | Claude Sonnet 5.5 · Medium | Menulis tabel persis seperti §2–§3 | §1–§2, §5–§6 |
> | Eksekutor API (`nidd-executor`) | Claude Sonnet 5.5 · Medium | Membuat model pydantic persis seperti §4 | §3–§4 |
> | Eksekutor web (`nidd-executor`) | Claude Sonnet 5.5 · Medium | Membuat tipe dari `/openapi.json` (`openapi-typescript`), bukan tipe tangan | §4 |
> | Ringan (`nidd-light`) | Claude Haiku 5.5 · High | Mengisi teks bilingual §2.5 dan menulis fixture sesuai bentuk di sini; tidak mengubah angka | §2.4–§2.5 |
>
> **Versi 2 (1 Des 2026):** laju trafik hanya data B; tabel `protocol_steps`; `Assessment` dengan `flow_rec` per kelas dan alarm `null` untuk data A; `/illusion` enam kartu; nilai per *seed* di detail run; angka contoh diganti nilai nyata.
> Semua waktu absolut: ISO-8601 UTC string (`2026-12-01T09:30:00Z`). Waktu dalam replay: detik relatif `t` (REAL) sejak awal garis waktu BS (02 §4).

---

## 1. Ringkasan penyimpanan

| Penyimpanan | Mode | Isi | Dibuat oleh | Lokasi |
|---|---|---|---|---|
| `nidd.db` | **read-only** di API (`file:...?mode=ro`) | Hasil penelitian, audit, model registry, replay | `python -m pipeline.build` | `dashboard/artifacts/nidd.db` (di-commit) |
| `app.db` | read-write | Triase, sign-off, upload, log AI | API saat start (`CREATE TABLE IF NOT EXISTS`) | `APP_DB` (02 §8), tidak di-commit |
| `models/*.joblib` | read-only | 8 model live | pipeline tahap 4 | `dashboard/artifacts/models/` |
| `samples/*.csv` | read-only | 2 CSV sampel untuk Cek data | pipeline tahap 6 | `dashboard/artifacts/samples/` |

Semua tabel memakai `STRICT` (SQLite ≥ 3.37) agar tipe salah gagal saat build, bukan saat demo.

## 2. `nidd.db`

### 2.1 `meta`

```sql
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
```

| key | Contoh value | Sumber |
|---|---|---|
| `built_at` | `2026-12-02T10:00:00Z` | pipeline |
| `source_sha256` | hash `results.jsonl` | pipeline |
| `schema_version` | `1` | konstanta |
| `n_runs` | `243` | hitung |
| `n_configs` | `79` | hitung |
| `n_runs_zoo`, `n_configs_zoo` | `1450`, `484` (contoh; dihitung saat build) | hitung, `source='zoo'` |
| `zoo_sha256` | hash gabungan file `results/model_zoo/*/results_*.jsonl` yang diimpor | pipeline |
| `capture_hours_bs1`, `capture_hours_bs2` | `4.38` | `rates` |
| `benign_records_per_hour_B_bs{1,2}` | `28637.0` (BS1), `16159.0` (BS2) | `rates` |
| `benign_flows_per_hour_B_bs{1,2}` | `1832.0` (BS1), `1134.0` (BS2) | `rates` |
| `rates_source` | `computed` \| `fallback` | `rates` |
| `dataset_doi` | `10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361` | konstanta |
| `dataset_license` | `CC BY 4.0` | konstanta |

### 2.2 Hasil eksperimen

**Model zoo (2026-12-10).** `pipeline/zoo_import.py` menambah run dari `results/model_zoo/*/results_*.jsonl` dengan `source='zoo'`. Aturan: buang `lgbm` dan `tabm`; buang run yang `config_key`-nya sudah ada di paper (paper menang; `xgb`/`majority` zoo identik dengan paper). Mesin readiness, `/readiness*`, `/illusion`, tes paritas, dan `meta.n_runs` hanya membaca `source='paper'`. Zoo hanya tampil di Bukti (`/evidence/*`).

```sql
-- Satu baris per run di results.jsonl (243 baris).
CREATE TABLE runs (
  key TEXT PRIMARY KEY,               -- 'data|feat|scen|rep|model|target', mis. 'B|F2|P3b|0|xgb|9c'
  config_key TEXT NOT NULL,           -- 'data|feat|scen|model|target' (tanpa rep), mis. 'B|F2|P3b|xgb|9c'
  data TEXT NOT NULL CHECK (data IN ('A','B','C','S1','S2')),
  feat TEXT NOT NULL CHECK (feat IN ('F0','Seq','Offset','F1','F2','F3','Fsrc','Fdst')),
  scen TEXT NOT NULL CHECK (scen IN ('P1','P2pola','P2flow','P3a','P3b')),
  rep INTEGER NOT NULL,
  model TEXT NOT NULL CHECK (model <> ''),  -- paper v2: dt, rf, xgb, majority. Terbuka untuk model zoo (lgbm, cat, svm, ...); daftar model yang tampil diatur API, bukan skema
  target TEXT NOT NULL CHECK (target IN ('9c','bin')),
  exps TEXT NOT NULL,                 -- JSON array, mis. '["E4","E5","E10"]'
  params TEXT NOT NULL,               -- JSON object
  n_train INTEGER, n_test INTEGER, fit_s REAL, pred_us_per_row REAL, model_bytes INTEGER,
  acc REAL, mcc REAL, macro_f1 REAL, macro_f1_noicmp REAL, fpr REAL, det_rate REAL,
  flow_n INTEGER, flow_macro_f1 REAL, flow_fpr REAL, flow_det_rate REAL,
  p4_frac REAL, p4_macro_f1 REAL, p4_fpr REAL,
  raw TEXT NOT NULL,                  -- baris JSON asli, untuk ketertelusuran
  source TEXT NOT NULL DEFAULT 'paper' CHECK (source IN ('paper','zoo'))  -- paper = 243 run paper v2; zoo = results/model_zoo (2026-12-10)
) STRICT;
CREATE INDEX ix_runs_config ON runs(config_key);

-- Metrik per kelas per run. cls memakai nama kelas di §2.4.
CREATE TABLE run_class (
  run_key TEXT NOT NULL REFERENCES runs(key),
  cls TEXT NOT NULL,
  n INTEGER, rec REAL, prec REAL, det REAL, flow_rec REAL,
  PRIMARY KEY (run_key, cls)
) STRICT, WITHOUT ROWID;

-- Agregat per konfigurasi (79 baris). mean/std populasi (ddof=0) atas rep yang ada; std = 0 bila 1 run.
CREATE TABLE run_summary (
  config_key TEXT PRIMARY KEY,
  data TEXT NOT NULL, feat TEXT NOT NULL, scen TEXT NOT NULL, model TEXT NOT NULL, target TEXT NOT NULL,
  runs INTEGER NOT NULL, exps TEXT NOT NULL, rep0_key TEXT NOT NULL,
  macro_f1 REAL, macro_f1_std REAL, macro_f1_noicmp REAL, acc REAL, acc_std REAL,
  fpr REAL, fpr_std REAL, det_rate REAL,
  flow_macro_f1 REAL, flow_macro_f1_std REAL, flow_fpr REAL, flow_det_rate REAL,
  p4_frac REAL, p4_macro_f1 REAL, fit_s REAL, pred_us_per_row REAL,
  source TEXT NOT NULL DEFAULT 'paper' CHECK (source IN ('paper','zoo'))
) STRICT;

CREATE TABLE run_summary_class (
  config_key TEXT NOT NULL REFERENCES run_summary(config_key),
  cls TEXT NOT NULL,
  n INTEGER,                                      -- dari rep 0
  rec REAL, prec REAL, det REAL, flow_rec REAL,   -- rata-rata atas rep
  PRIMARY KEY (config_key, cls)
) STRICT, WITHOUT ROWID;

CREATE TABLE confusions (
  run_key TEXT PRIMARY KEY,   -- kunci di confusions.jsonl (29 baris)
  labels TEXT NOT NULL,       -- JSON array nama kelas berurutan indeks 0..8 (urutan §2.4)
  cm TEXT NOT NULL            -- JSON array 2D; baris = kelas sebenarnya, kolom = prediksi
) STRICT;

CREATE TABLE synflood_breakdown (
  run_key TEXT NOT NULL, state TEXT NOT NULL, sttl REAL, pred TEXT NOT NULL, n INTEGER NOT NULL
) STRICT;

CREATE TABLE tuned_params (config TEXT PRIMARY KEY, params TEXT NOT NULL) STRICT;  -- 'model|data|scen|target|feat'

CREATE TABLE headline (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;           -- isi headline.json apa adanya

CREATE TABLE data_versions (
  name TEXT PRIMARY KEY CHECK (name IN ('A','B','C','S1','S2')),
  rows INTEGER NOT NULL,      -- audit.json: n_A 1.215.890, n_B 934.361, n_C 374.947, n_S1 1.215.890, n_S2 652.832
  label_id TEXT NOT NULL, label_en TEXT NOT NULL,
  note_id TEXT NOT NULL, note_en TEXT NOT NULL,
  ceiling_9c REAL             -- audit.json ceiling_A_9c 0,7685 / ceiling_B_9c 1,0000; NULL selain itu
) STRICT;
```

Aturan import:
- `rec_<K>`, `prec_<K>`, `det_<K>`, `n_<K>`, `flow_rec_<K>` di JSON → satu baris `run_class` per kelas K.
- Nilai `NaN` → `NULL`. Kunci yang tidak dikenal tetap tersimpan di `raw`.

### 2.3 Fitur

```sql
CREATE TABLE feature_sets (
  name TEXT PRIMARY KEY,            -- F0, Seq, Offset, F1, F2, F3, Fsrc, Fdst
  features TEXT NOT NULL,           -- JSON array, disalin dari FEATS notebook
  label_id TEXT NOT NULL, label_en TEXT NOT NULL,
  has_position INTEGER NOT NULL,    -- 1 bila memuat Seq atau Offset
  has_ttl INTEGER NOT NULL,         -- 1 bila memuat sTtl, dTtl, sHops, atau dHops
  in_hero INTEGER NOT NULL          -- 1 untuk F1, F2, F3, Fsrc, Fdst
) STRICT;
```

### 2.4 Kelas

Urutan indeks = urutan alfabet, sama dengan notebook (`sorted(df['Attack Type'].unique())`) dan `confusions.labels`:

| id | name | label_id | label_en | family | Catatan |
|---|---|---|---|---|---|
| 0 | Benign | Normal | Benign | benign | |
| 1 | HTTPFlood | HTTP Flood | HTTP Flood | dos | |
| 2 | ICMPFlood | ICMP Flood | ICMP Flood | dos | **Dua flow, satu per BS; `insufficient = 1`** |
| 3 | SYNFlood | SYN Flood | SYN Flood | dos | Rentan jalan pintas TTL pada XGBoost |
| 4 | SYNScan | SYN Scan | SYN Scan | scan | |
| 5 | SlowrateDoS | Slow-rate DoS | Slow-rate DoS | dos | Slowloris + Torshammer |
| 6 | TCPConnectScan | TCP Connect Scan | TCP Connect Scan | scan | |
| 7 | UDPFlood | UDP Flood | UDP Flood | dos | |
| 8 | UDPScan | UDP Scan | UDP Scan | scan | |

```sql
CREATE TABLE classes (
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, label_id TEXT NOT NULL, label_en TEXT NOT NULL,
  family TEXT NOT NULL CHECK (family IN ('benign','dos','scan')),
  insufficient INTEGER NOT NULL DEFAULT 0,
  note_id TEXT, note_en TEXT
) STRICT;
```

### 2.5 Audit

```sql
CREATE TABLE audit_findings (
  id TEXT PRIMARY KEY,               -- F1..F8
  ord INTEGER NOT NULL,
  title_id TEXT NOT NULL, title_en TEXT NOT NULL,
  found_id TEXT NOT NULL, found_en TEXT NOT NULL,       -- Ditemukan
  breaks_id TEXT NOT NULL, breaks_en TEXT NOT NULL,     -- Yang rusak kalau diabaikan
  did_id TEXT NOT NULL, did_en TEXT NOT NULL,           -- Yang kami lakukan
  metric_label_id TEXT NOT NULL, metric_label_en TEXT NOT NULL,
  metric_value REAL NOT NULL,        -- angka mentah; diformat di web
  metric_unit TEXT NOT NULL CHECK (metric_unit IN ('rows','pct','flows','score')),
  gate TEXT,                         -- G1..G5 bila terkait
  run_key TEXT,                      -- run bukti bila ada
  source_path TEXT NOT NULL          -- path repo relatif, mis. 'audit_resmi_5gnidd/log/05_struktur_flow_dan_ttl.txt'
) STRICT;
```

Isi wajib. Teks lengkap bilingual ditulis di `pipeline/audit_seed.py`; angka di bawah ini yang harus dipakai:

| id | Judul (ID) | Angka kunci (metric) | Gate | Sumber |
|---|---|---|---|---|
| F1 | Penanda posisi membocorkan label | Akurasi DT dengan `Seq`+`Offset` saja, data A, acak: 98,12% (`A\|F0\|P1\|dt\|9c`) | G1 | `paper/script/kaggle_results/summary_E1.csv` |
| F2 | 281.529 record Benign di BS1 adalah salinan serangan BS2 | 281.529 record (StartTime, IP, port sumber, IP-ID sama 100% berurutan); batas akurasi data A 76,85%. *Did*: salinan dibuang (data B), bukan label diperbaiki. *Found* menyebut tafsiran alternatif: pelabelan per titik perekaman bisa jadi keputusan desain | G2 | `audit_resmi_5gnidd/log/02_cek_segmen_dan_salinan.txt` |
| F3 | Label ditentukan dari IP, bukan dari isi trafik | Label serangan = flow dari IP penyerang BS itu ke `10.41.150.68` (metric: 281.529 record grup A yang semuanya ke server target) | G2 | `audit_resmi_5gnidd/log/05_struktur_flow_dan_ttl.txt` §1 |
| F4 | Server target tidak pernah menerima trafik normal | Hanya fitur sisi tujuan, BS2→BS1: FPR 0,7548 (`B\|Fdst\|P3b\|xgb\|9c`). *Breaks* menyebut bahwa model sisi sumber pun membawa sidik jari penyerang (H6 "Sebagian") | G4 | `audit_resmi_5gnidd/log/04_pilot_sumber_vs_tujuan.txt`, `summary_E10.csv` |
| F5 | Satu flow dipecah menjadi banyak baris | 88,26% baris tes acak berbagi flow dengan data latih; 513.198 record `Status`. *Did*: metrik per flow dilaporkan; flow 5-tuple masih lebih halus daripada sesi, jadi sesi baru terpisah pada uji antar-BS | G3 | `audit_resmi_5gnidd/log/05_struktur_flow_dan_ttl.txt` §2 |
| F6 | Sampel efektif jauh lebih kecil dari jumlah baris | ICMP Flood hanya dua flow (satu per BS); ±57% Benign per BS dari satu aliran UDP | G3 | `audit_resmi_5gnidd/log/05_struktur_flow_dan_ttl.txt` §2 |
| F7 | Banyak pola fitur yang identik | Data B 934.361 baris; setelah duplikat pola dibuang (C) tinggal 374.947 | G3 | `paper/script/kaggle_results/audit.json` |
| F8 | TTL menjadi jalan pintas SYN Flood pada XGBoost | Deteksi SYN Flood XGBoost biner BS2→BS1: 40,09% dengan TTL, 99,96% tanpa TTL/hop. *Breaks*: alarm palsu per flow naik (FPR 0,025% → 0,511%). *Found*: DT/RF dengan TTL tetap mendeteksi SYN Flood; TTL membantu memisahkan UDP Scan | G5 | `summary_E5.csv`, `audit_resmi_5gnidd/log/05_struktur_flow_dan_ttl.txt` §3 |

```sql
CREATE TABLE pitfalls (
  id TEXT PRIMARY KEY,               -- P1..P6
  name_en TEXT NOT NULL, name_id TEXT NOT NULL,
  ref TEXT NOT NULL,                 -- 'Arp et al., USENIX Security 2022'
  gate TEXT,                         -- G1..G5
  status TEXT NOT NULL CHECK (status IN ('addressed','partial','limitation')),
  note_id TEXT NOT NULL, note_en TEXT NOT NULL
) STRICT;

CREATE TABLE datasheet (
  section TEXT PRIMARY KEY,          -- motivation, composition, collection, preprocessing, uses, distribution, limitations
  ord INTEGER NOT NULL,
  body_id TEXT NOT NULL, body_en TEXT NOT NULL
) STRICT;
```

Isi `pitfalls`:

| id | Pitfall | Gate | Status | Catatan |
|---|---|---|---|---|
| P1 | Sampling bias | | limitation | 2 BS, 1 testbed; satu sesi per kelas per BS; ICMP dua flow |
| P2 | Label inaccuracy | G2 | addressed | Data B membuang salinan grup A |
| P3 | Data snooping | G1 | partial | Seq/Offset dibuang; uji antar-BS. *Tuning* dipilih sekali pada *seed* 0/*fold* 0 lalu dipakai ulang |
| P4 | Spurious correlations | G5 | partial | E5 (TTL, eksploratif, khas XGBoost), E10 (sumber vs tujuan, H6 "Sebagian") |
| P5 | Inappropriate performance measures | | addressed | Alarm palsu per flow per jam, deteksi per jenis, metrik per flow |
| P6 | Lab-only evaluation | G4 | partial | Uji antar-BS dua arah; belum jaringan operasional; NIDD Gate belum diuji pengguna |

```sql
-- Protokol evaluasi enam langkah (paper fig_checklist). Diisi audit_seed.
CREATE TABLE protocol_steps (
  n INTEGER PRIMARY KEY,             -- 1..6
  title_id TEXT NOT NULL, title_en TEXT NOT NULL,
  body_id TEXT NOT NULL, body_en TEXT NOT NULL,
  enforced_by TEXT NOT NULL          -- JSON array, mis. '["G1","U2"]'; '[]' = di luar prototipe
) STRICT;
```

| n | Langkah | `enforced_by` |
|---|---|---|
| 1 | Verifikasi berkas (cocokkan SHA-256 dengan repositori resmi) | `[]` (dilakukan pipeline offline; tampilkan `meta.source_sha256`) |
| 2 | Audit label (paket sama di lebih dari satu titik perekaman) | `["G2","U4"]` |
| 3 | Buang penanda (Seq, Offset, Rank, IdleTime, IP, port) | `["G1","U2"]` |
| 4 | Bagi per sesi (flow 5-tuple saja belum cukup) | `["G3","U6"]` |
| 5 | Uji lintas BS, dua arah | `["G4"]` |
| 6 | Laporkan per kelas (recall tiap serangan, FPR, alarm palsu per jam) | `["G5","U7"]` + KPI Kesiapan |

Seksi `datasheet.limitations` memuat lima butir keterbatasan paper 5.7 dan dipakai `/trust#limits`.

### 2.6 Model live dan replay

```sql
CREATE TABLE model_registry (
  id TEXT PRIMARY KEY,               -- '{model}-{feat}-bs{train_bs}', mis. 'xgb-F3-bs2'
  model TEXT NOT NULL CHECK (model IN ('dt','xgb')),
  feat TEXT NOT NULL CHECK (feat IN ('F2','F3')),
  data TEXT NOT NULL CHECK (data = 'B'),
  train_bs INTEGER NOT NULL CHECK (train_bs IN (1,2)),
  target TEXT NOT NULL CHECK (target = '9c'),
  path TEXT NOT NULL,                -- relatif ke artifacts/, mis. 'models/xgb-F3-bs2.joblib'
  bytes INTEGER NOT NULL, sha256 TEXT NOT NULL,
  sklearn_version TEXT NOT NULL, xgboost_version TEXT NOT NULL,
  params TEXT NOT NULL,              -- JSON
  n_train INTEGER NOT NULL,
  trained_at TEXT NOT NULL,
  cross_metrics TEXT NOT NULL,       -- JSON: macro_f1, flow_macro_f1, fpr, flow_fpr, det per kelas pada SELURUH data B BS lain
  kaggle_config_key TEXT             -- run_summary setara, mis. 'B|F3|P3b|xgb|9c'; NULL bila tidak ada
) STRICT;

CREATE TABLE replay_rows (
  id INTEGER PRIMARY KEY,            -- urut menurut (bs, t)
  bs INTEGER NOT NULL CHECK (bs IN (1,2)),
  t REAL NOT NULL,                   -- detik sejak awal garis waktu BS
  blk INTEGER NOT NULL,
  flow TEXT NOT NULL,                -- hash flow 16 hex
  cls TEXT NOT NULL REFERENCES classes(name),
  src TEXT NOT NULL, dst TEXT NOT NULL,   -- IP termasking, 8 hex
  proto TEXT, state TEXT, sttl REAL, dttl REAL, dur REAL, tot_pkts INTEGER, tot_bytes INTEGER
) STRICT;
CREATE INDEX ix_replay_bs_t ON replay_rows(bs, t);

CREATE TABLE replay_preds (
  model_id TEXT NOT NULL REFERENCES model_registry(id),
  row_id INTEGER NOT NULL REFERENCES replay_rows(id),
  pred TEXT NOT NULL,                -- nama kelas
  score REAL NOT NULL,               -- probabilitas kelas terprediksi
  PRIMARY KEY (model_id, row_id)
) STRICT, WITHOUT ROWID;
-- Hanya baris BS uji: model train_bs=1 → baris bs=2, dan sebaliknya.
```

## 3. `app.db`

Dibuat API saat start. Semua penulisan memakai parameter SQL.

```sql
CREATE TABLE IF NOT EXISTS triage (
  id INTEGER PRIMARY KEY,
  model_id TEXT NOT NULL, row_id INTEGER NOT NULL,
  verdict TEXT NOT NULL CHECK (verdict IN ('true_alarm','false_alarm','unsure')),
  role TEXT NOT NULL CHECK (role IN ('operator','analyst')),
  note TEXT CHECK (note IS NULL OR length(note) <= 500),
  created_at TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX IF NOT EXISTS ux_triage ON triage(model_id, row_id, role);  -- triase ulang = upsert

CREATE TABLE IF NOT EXISTS signoffs (
  id INTEGER PRIMARY KEY,
  config_key TEXT NOT NULL,          -- config_key silang, mis. 'B|F2|P3b|xgb|9c'
  budget REAL NOT NULL,
  verdict_at_signoff TEXT NOT NULL CHECK (verdict_at_signoff IN ('ready','validate','not_ready')),
  decision TEXT NOT NULL CHECK (decision IN ('approve_pilot','validate_locally','reject')),
  role TEXT NOT NULL CHECK (role = 'manager'),
  note TEXT CHECK (note IS NULL OR length(note) <= 500),
  created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS uploads (
  id TEXT PRIMARY KEY,               -- uuid4
  filename TEXT NOT NULL,            -- nama asli, dipotong 120 karakter, hanya untuk tampilan
  size_bytes INTEGER NOT NULL, rows INTEGER, sha256 TEXT,
  model_id TEXT NOT NULL,
  is_sample INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL CHECK (status IN ('queued','running','done','failed')),
  step TEXT NOT NULL CHECK (step IN ('received','schema','checks','predict','done')),
  error TEXT,
  report TEXT,                       -- JSON CheckReport (§4.6) saat done
  ip_hash TEXT NOT NULL,             -- sha256(ip + salt harian), bukan IP mentah
  created_at TEXT NOT NULL, finished_at TEXT
) STRICT;

CREATE TABLE IF NOT EXISTS ai_log (
  id INTEGER PRIMARY KEY,
  page TEXT NOT NULL, source TEXT NOT NULL CHECK (source IN ('openai','template')),
  reason TEXT,                       -- 'no_key' | 'cap' | 'timeout' | 'guard' | 'error' | NULL
  q_hash TEXT, q_len INTEGER, latency_ms INTEGER, tokens_in INTEGER, tokens_out INTEGER,
  created_at TEXT NOT NULL
) STRICT;
```

## 4. Kontrak API (FastAPI)

Aturan umum:
- JSON, `snake_case`.
- Bahasa lewat query `lang=id|en` (default `id`) untuk teks yang dibangun server. Teks dari DB dikirim dalam dua bahasa (`{id, en}`).
- Error: HTTP status + `{"error": {"code": "string", "message": {"id": "...", "en": "..."}}}`.
- Header `X-Role: manager|analyst|operator` untuk endpoint tulis.
- Semua model respons didefinisikan di `api/app/schemas.py` dan muncul di `/openapi.json`.

### 4.1 Sistem

| Method & path | Respons |
|---|---|
| `GET /health` | `{status:"ok", built_at, schema_version, ai:"openai"\|"template", models_loaded:int, app_db:"persistent"\|"ephemeral"}` |
| `GET /meta` | `{built_at, source_sha256, capture_hours:{bs1,bs2}, rates:{B:{bs1:{records_per_hour,flows_per_hour},bs2:{...}}}, rates_source, thresholds:object, thresholds_calibrated:false, classes:[Class], feature_sets:[FeatureSet], data_versions:[DataVersion], counts:{runs, configs, zoo_runs, zoo_configs}, dataset:{doi, license}}`. `runs`/`configs` = paper saja. `thresholds` = `readiness.THRESHOLDS` apa adanya |

### 4.2 Readiness

`Cfg = {model:"dt"|"rf"|"xgb", feat:"F1"|"F2"|"F3"|"Fsrc"|"Fdst", data:"A"|"B", train_bs:1|2, target:"9c"|"bin"}`

| Method & path | Respons |
|---|---|
| `GET /readiness/all?budget=10&lang=id` | `{budget, default:Cfg, items:[{cfg:Cfg, cross_key:string, available:bool, assessment:Assessment\|null}]}` untuk semua 120 kombinasi hero (3 × 5 × 2 × 2 × 2). Kombinasi tanpa bukti `available=false`. Dicek 1 Des 2026: **34** kombinasi tersedia (A: F1/F2 × 3 model × 2 arah; B: F1/F2 × 3 model × 2 arah, F3/Fsrc/Fdst hanya XGB, target `bin` hanya XGB F2/F3). Dengan `budget=10`: 0 `ready`, 11 `validate`, 23 `not_ready` (02 §5.5). Respons juga memuat `counts:{ready, validate, not_ready}` untuk I-D |
| `GET /readiness?model=&feat=&data=&train_bs=&target=&budget=&lang=` | `Assessment`; 404 `config_unavailable` bila tidak ada bukti |
| `GET /readiness/report?…(sama)` | `Assessment` + `meta` ringkas sebagai unduhan JSON (`Content-Disposition: attachment`) |

```jsonc
// Assessment (contoh XGB, F2, B, latih BS2, 9c, budget 10)
{
  "cfg": {"model":"xgb","feat":"F2","data":"B","train_bs":2,"target":"9c"},
  "cross_key": "B|F2|P3b|xgb|9c",
  "lab_key": "B|F2|P1|xgb|9c",
  "test_bs": 1,
  "verdict": "not_ready",                       // ready | validate | not_ready
  "headline": {"id": "Tidak siap. Dilatih di BS2, ...", "en": "Not ready. Trained at BS2, ..."},
  "kpis": {
    "caught_in_10": 9.2,
    "false_alarms_per_hour_flow": 0.30,          // null bila data A
    "false_alarms_per_hour_record": 5.78,        // null bila data A; hanya di "Lihat perhitungan"
    "lab_macro_f1": 0.9964, "cross_macro_f1": 0.9023,
    "gates_passed": 2, "gates_total": 5          // gates_total = gate yang bukan na
  },
  "gates": [
    {"id":"G1","status":"pass","value":null,"threshold":null,
     "why":{"id":"Tidak memakai Seq atau Offset.","en":"Does not use Seq or Offset."},
     "evidence":{"finding":"F1","run_key":null}},
    {"id":"G4","status":"fail","value":0.0941,"threshold":{"pass":0.02,"warn":0.08},
     "why":{"id":"Skor turun 0,0941 di BS lain (sesi, hari, dan penyerang juga berbeda).",
            "en":"Score drops 0.0941 at the other site (session, day, and attacker also differ)."},
     "evidence":{"finding":null,"run_key":"B|F2|P3b|0|xgb|9c"}}
  ],
  "classes": [
    {"cls":"SYNFlood","det":0.4114,"rec":0.1344,"flow_rec":0.0337,"n":4792,"missed":2821,"caught_in_10":4.1,"status":"fail"},
    {"cls":"ICMPFlood","det":1.0,"rec":1.0,"flow_rec":null,"n":613,"missed":0,"caught_in_10":10.0,"status":"insufficient"}
  ],
  "reasons": [
    {"kind":"gate","ref":"G4","text":{"id":"...","en":"..."}},
    {"kind":"gate","ref":"G5","text":{"id":"...","en":"..."}},
    {"kind":"class","ref":"SYNFlood","text":{"id":"...","en":"..."}}
  ],
  "alternatives": ["B|F2|P3b|dt|9c","B|F3|P3b|xgb|9c","B|F2|P3b|rf|9c"],
  "raw": {"cross": {"macro_f1":0.9023,"flow_macro_f1":0.8359,"fpr":0.000202,"flow_fpr":0.000166},
          "lab": {"macro_f1":0.9964},
          "rates": {"records_per_hour":28637,"flows_per_hour":1832}}   // null bila data A
}
```

Angka gate, macro-F1, `det`/`rec`/`flow_rec` SYN Flood, `caught_in_10`, dan alarm/jam di contoh adalah nilai nyata `run_summary` (sama dengan `fig_niddgate_ui` paper). Nilai ICMP (`n`, `det`) ilustratif; tes memakai hasil hitung dari DB.

### 4.3 Ilusi dan bukti

| Method & path | Respons |
|---|---|
| `GET /illusion` | `{steps:[{n:0..5, id:"reported"\|"leak"\|"labels"\|"clean"\|"site"\|"ttl", title:{id,en}, before:{label:{id,en}, value, run_key\|null}\|null, after:{label:{id,en}, value, run_key\|null}, extra:[{label:{id,en}, value, unit, run_key\|null}], unit:"acc"\|"f1"\|"pct", note:{id,en}\|null, source:"run"\|"reference", chart:{kind:"bar"\|"dot"\|"slope"\|"pair", series:[{name, points:[{x, y, run_key}]}]}\|null, finding:"F1".."F8"\|null}]}` |
| `GET /evidence/configs?exp=&data=&feat=&scen=&model=&target=&source=` | `[RunSummary]` dengan field `source`, urut `data, feat, scen, model, target`. `source` kosong = `paper` (maks. 79); `zoo` atau `all` untuk model zoo |
| `GET /evidence/runs/{key}` | `{run:Run, classes:[RunClass], confusion:{labels, cm}\|null, synflood:[...]\|null, tuned_params:object\|null, summary:RunSummary, seeds:[{rep, run_key, macro_f1, flow_macro_f1}]}`. `seeds` = semua run dengan `config_key` sama. `{key}` di-URL-encode (`\|` → `%7C`) |

Isi `/illusion` (urutan tetap, sama dengan kartu `fig_abstract` paper):

| n | id | before → after (+ extra) | Kunci | Catatan wajib (`note`) |
|---|---|---|---|---|
| 0 | reported | after = 0,9948 akurasi multikelas, `source:"reference"` | konstanta di `api/app/routers/evidence.py` dengan komentar `# source: Samarakoon dkk. 2022a` | "Angka paper asli, pembagian acak, fitur termasuk Seq/Offset." |
| 1 | leak | after = akurasi DT `Seq`+`Offset` saja 98,12% | `A\|F0\|P1\|dt\|9c` (acc) | "Dua kolom pembukuan, tanpa fitur trafik." |
| 2 | labels | before = batas 76,85%, after = XGB 76,53% | `data_versions.A.ceiling_9c`, `A\|F2\|P1\|xgb\|9c` (acc) | "Salinan berlabel Benign membuat paket sama berlabel berlawanan." |
| 3 | clean | after = macro-F1 0,9964; extra: tanpa ICMP P1 0,9961 dan P2-flow 0,9934; P2-flow dengan ICMP 0,9715 | `B\|F2\|P1\|xgb\|9c`, `B\|F2\|P2pola\|xgb\|9c`, `B\|F2\|P2flow\|xgb\|9c` (`macro_f1`, `macro_f1_noicmp`) | "Per flow hampir sama. Flow lebih halus daripada sesi; 0,9715 berasal dari satu fold berisi kedua flow ICMP." |
| 4 | site | before = 0,9964, after = 0,9023; extra: per flow 0,8359, recall SYN Flood per flow 3,37%; slope DT/RF/XGB P1 → P3b dengan titik per *seed* | `B\|F2\|P1\|{dt,xgb}\|9c` (RF P1 tidak ada: titik kiri RF kosong + catatan), `B\|F2\|P3b\|{dt,rf,xgb}\|9c` | "XGBoost terendah di ketiga seed; urutan DT dan RF bergantung seed. BS lain juga berarti sesi, hari, dan penyerang berbeda." |
| 5 | ttl | before = 40,09%, after = 99,96% (`det` SYNFlood); extra: alarm palsu/jam per flow di BS1 ≈ 0,46 → 9,36 | `B\|F2\|P3b\|xgb\|bin`, `B\|F3\|P3b\|xgb\|bin` (`det_SYNFlood`, `flow_fpr` × `benign_flows_per_hour_B_bs1`) | "Khas XGBoost. Membuang TTL menukar SYN Flood yang lolos dengan beberapa alarm palsu per jam." |

### 4.4 Audit dan model

| Method & path | Respons |
|---|---|
| `GET /audit/findings` | `[Finding]` (8, urut `ord`) |
| `GET /audit/pitfalls` | `[Pitfall]` |
| `GET /audit/protocol` | `[{n, title:{id,en}, body:{id,en}, enforced_by:[string]}]` (6, urut `n`) |
| `GET /audit/datasheet` | `[{section, body:{id,en}}]` |
| `GET /models` | `[ModelEntry]` (8) |
| `GET /models/{id}` | `{model:ModelEntry, kaggle:RunSummary\|null, kaggle_classes:[...], weaknesses:[{id,en}], intended_use:{id,en}, not_intended:{id,en}}` |

### 4.5 Replay dan aksi

| Method & path | Respons |
|---|---|
| `GET /replay/stream?model_id=xgb-F3-bs2&cursor=0&limit=500` | `{model_id, test_bs, total, duration_s, next_cursor:int\|null, rows:[{id, t, cls, pred, score, alarm:bool, correct:bool, src, dst, proto, state, sttl}]}`. `alarm = pred != "Benign"`. `limit` 1–2000. `cursor` = offset baris |
| `GET /replay/summary?model_id=` | `{per_class:[{cls, n, caught, missed}], alarms, false_alarms, duration_s}` atas seluruh sampel |
| `POST /triage` body `{model_id, row_id, verdict, note?}` | `201 {id}`; 403 `role_forbidden` bila peran bukan operator/analyst; 404 bila baris tidak ada |
| `GET /triage/summary?model_id=` | `{true_alarm, false_alarm, unsure, last:[{row_id, verdict, role, created_at}]}` |
| `POST /signoff` body `{config_key, budget, decision, note?}` | `201 {id}`; server mengisi `verdict_at_signoff` dari mesin readiness; 403 bila bukan manager |
| `GET /signoff?config_key=` | `[{decision, verdict_at_signoff, budget, note, role, created_at}]` (10 terbaru) |

### 4.6 Cek data (upload)

| Method & path | Respons |
|---|---|
| `POST /check` multipart `file`, form `model_id` | `202 {id}`; 413 `too_large`; 415 `not_csv`; 422 `bad_model`; 429 `rate_limited` |
| `POST /check/sample/{bs}?model_id=` | `202 {id}`; memakai `artifacts/samples/sample_bs{bs}.csv`, `is_sample=1` |
| `GET /check/{id}` | `{id, status, step, error, filename, rows, model_id, report:CheckReport\|null}` |
| `GET /samples/{bs}.csv` | unduhan file sampel |

**Format input.** Header harus memuat 46 kolom `F46` (02 §4). Boleh juga memuat:
- `Seq`, `Offset`, kolom indeks tanpa nama;
- `Label`, `Attack Type`, `Attack Tool`;
- `SrcAddr`, `DstAddr`, `Sport`, `Dport`, `StartTime`, `LastTime`.

Kolom lain diabaikan. Pemisah koma, UTF-8 (BOM diterima).

**Cek (urutan tetap):**

| ID | Nama (ID) | Logika | Status |
|---|---|---|---|
| U1 | Struktur kolom | 46 fitur ada; kolom numerik bisa dikonversi pada ≥ 99% baris | FAIL → job berhenti, status `failed` |
| U2 | Kolom penanda posisi | `Seq`/`Offset`/kolom indeks ada di file | WARN (model kami tidak memakainya; jangan pakai sebagai fitur) / PASS |
| U3 | Label | `Attack Type` ada dan nilainya ⊆ 9 kelas | PASS / WARN (label tak dikenal: jumlah + 3 contoh) / NA (tanpa label → metrik dilewati) |
| U4 | Pola bertentangan | Porsi baris dengan 46 fitur identik tetapi label berbeda | PASS 0 / WARN ≤ 1% / FAIL > 1%; NA tanpa label |
| U5 | Duplikat pola | Porsi baris yang pola 46 fiturnya muncul > 1 kali | PASS < 20% / WARN < 60% / FAIL ≥ 60% |
| U6 | Baris vs flow | Bila 5-tuple ada: rata-rata baris per flow | PASS ≤ 1,5 / WARN > 1,5 (sarankan evaluasi per flow); NA tanpa 5-tuple |
| U7 | Jalan pintas TTL | Bila berlabel: tiap kelas serangan, porsi nilai `sTtl` terbanyak. WARN bila ≥ 99% dan nilai itu tidak pernah muncul di Benign file | PASS / WARN (sebut kelas + nilai TTL); NA tanpa label |
| U8 | Tujuan tanpa trafik normal | Bila berlabel dan `DstAddr` ada: tujuan yang menerima ≥ 1.000 baris serangan dan 0 baris Benign | PASS / WARN (jumlah tujuan, IP termasking); NA |

Vonis upload (bila berlabel) memakai aturan 02 §5.4 dengan pemetaan gate:
- G1 dari U2: PASS, karena model live tidak memakai `Seq`/`Offset`.
- G2 dari U4.
- G3 dari U6 bersama selisih macro-F1 baris vs flow bila 5-tuple ada.
- G4 = `na`.
- G5 dari fitur model: F3 = PASS; F2 dinilai dengan aturan G5 memakai deteksi per kelas di file.

```jsonc
// CheckReport
{
  "file": {"rows": 5000, "has_labels": true, "has_tuple": true, "has_time": true},
  "model_id": "xgb-F3-bs2",
  "checks": [{"id":"U4","status":"warn","value":0.004,"why":{"id":"...","en":"..."}}],
  "predictions": {"by_class": [{"cls":"Benign","n":3120}], "alarms": 1880},
  "metrics": {                       // null bila tanpa label
    "macro_f1": 0.0, "fpr": 0.0, "flow_macro_f1": null,
    "classes": [{"cls":"SYNFlood","n":0,"det":0.0,"rec":0.0,"status":"pass"}]
  },
  "gates": [{"id":"G1","status":"pass"}],
  "verdict": "validate",             // null bila tanpa label
  "headline": {"id":"...","en":"..."},
  "elapsed_ms": 4200
}
```

### 4.7 Asisten AI

`POST /ai/ask` body:

```jsonc
{
  "page": "readiness",   // readiness | illusion | trust | replay | evidence | check | model
  "cfg": null,           // Cfg, untuk readiness
  "run_key": null,       // untuk evidence
  "check_id": null,      // untuk check
  "model_id": null,      // untuk replay / model
  "question": null,      // ≤ 500 karakter; null = "jelaskan halaman ini"
  "lang": "id"
}
```

Respons `{answer:string, source:"openai"|"template", reason:string|null, facts:[string]}`. `facts` = daftar kunci fakta yang dipakai (mis. `"gate.G4"`, `"class.SYNFlood.det"`), ditampilkan sebagai "berdasarkan".

Fakta per halaman (dibangun `ai/facts.py`, maks. 4 KB JSON):

| page | Fakta |
|---|---|
| readiness | `Assessment` ringkas (vonis, gate + nilai, 3 kelas terendah, alarm/jam, alternatif) |
| illusion | 6 kartu `/illusion` (before/after/extra/note) + `counts` vonis dari `/readiness/all` |
| trust | 8 temuan (judul + angka kunci), protokol 6 langkah, status pitfall, 5 keterbatasan |
| replay | `/replay/summary` model + ringkasan triase |
| evidence | `RunSummary` + 3 kelas terendah run yang dibuka |
| check | `CheckReport` tanpa nama file |
| model | `ModelEntry.cross_metrics` + kelemahan |

## 5. Artefak model

- Nama file: `artifacts/models/{model}-{feat}-bs{train_bs}.joblib`. Isi: `sklearn.pipeline.Pipeline([("pre", ColumnTransformer), ("clf", estimator)])`.
- Input: DataFrame dengan kolom sesuai `feature_sets[feat]`; kolom `CAT` bertipe string.
- Output: `predict_proba` → indeks kelas urutan §2.4.
- API membandingkan `sklearn_version` dan `xgboost_version` di registry dengan versi terpasang saat start. Bila beda: log peringatan, dan endpoint prediksi (upload) mengembalikan 503 `model_version_mismatch`. Replay tetap jalan karena prediksinya sudah tersimpan.

## 6. Sumber kebenaran angka (dipakai saat review)

| Angka di UI | Harus sama dengan |
|---|---|
| Semua metrik run | `paper/script/kaggle_results/results.jsonl` |
| Headline E1–E10 | `paper/script/kaggle_results/headline.json` |
| Ukuran versi data, batas akurasi | `paper/script/kaggle_results/audit.json` |
| Angka temuan audit | `audit_resmi_5gnidd/log/*.txt`, `Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md` |
| Laju Benign/jam | pipeline tahap 3; acuan 02 §4 (= `paper/script/readiness.FLOWS_PER_HOUR`) |
| Gate, vonis, alarm/jam per konfigurasi | `paper/script/readiness.py` dan Tabel 5.1 paper; daftar acuan 02 §5.6 |
| Layar Kesiapan default | `paper/script/figures/fig_niddgate_ui.png` |
| Angka di kartu Ilusi | `paper/script/figures/fig_abstract.png` dan abstrak paper |
