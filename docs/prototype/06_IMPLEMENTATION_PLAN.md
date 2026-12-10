# NIDD Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Model operasi (wajib, lihat [README §2](README.md)):** setiap task memberi tahu peran pelaksananya.
>
> | Tag | Peran | Model · effort | Cara menjalankan |
> |---|---|---|---|
> | **[Opus]** | Orkestrator | Claude Opus 5.5 (`claude-opus-5-5`) · **High** | Sesi utama Claude Code. Memecah, mengirim, me-review, mengintegrasikan, dan memegang dokumen spec |
> | **[Sonnet]** | Eksekutor | Claude Sonnet 5.5 (`claude-sonnet-5-5`) · **Medium** | Subagent `nidd-executor`, satu task per dispatch, templat README §2.3 |
> | **[Haiku]** | Ringan | Claude Haiku 5.5 (`claude-haiku-5-5`) · **High** | Subagent `nidd-light`, satu task per dispatch; tidak menyentuh logika atau angka |
>
> Orkestrator me-review setiap task sebelum task berikutnya di jalur yang sama dimulai. Ringkasan penugasan per task ada di §4.
>
> **Versi 2 (1 Des 2026):** task disesuaikan dengan paper v2 (lihat README §5). Task yang berubah: 2, 3, 4, 6, 8, 14, 15, 16, 17, 18, 23, 26.

**Goal:** Membangun NIDD Gate, dashboard web + API yang menilai kesiapan IDS 5G-NIDD dipasang di base station lain, dari hasil 243 run penelitian.

**Architecture:** Pipeline Python offline menulis `nidd.db` (SQLite read-only) + 8 model live. FastAPI membaca DB, menjalankan mesin readiness (fungsi murni), replay, cek upload, dan asisten OpenAI. Next.js 16 menampilkan 7 halaman bilingual dan memanggil API langsung (CORS).

**Tech Stack:** Python 3.12, pandas, scikit-learn, xgboost, FastAPI, pytest · Next.js 16, React 19, TypeScript, Tailwind 4, Apache ECharts 6, lucide-react, Vitest, Playwright · SQLite · Vercel + Hugging Face Spaces.

**Spec:** [01_PRD.md](01_PRD.md), [02_TRD.md](02_TRD.md), [03_APP_FLOW.md](03_APP_FLOW.md), [04_DESIGN_BRIEF.md](04_DESIGN_BRIEF.md), [05_BACKEND_SCHEMA.md](05_BACKEND_SCHEMA.md). Plan ini berargumen dari spec; eksekutor membaca bagian spec yang dirujuk task-nya.

## Global Constraints

- Semua path relatif ke root repo (`UAS/`). Perintah Python dijalankan dari `dashboard/`; perintah npm dari `dashboard/web/`.
- Angka penelitian hanya dari `nidd.db` lewat API. Tidak ada angka hasil yang diketik di komponen web (README §2.1 aturan 7).
- Versi library Python dipin persis di `dashboard/requirements.txt`; pipeline dan API memakai file yang sama (02 §2).
- Next.js 16: baca `dashboard/web/node_modules/next/dist/docs/` sebelum menulis routing/caching (02 §2).
- Status selalu warna + ikon + kata; token hanya dari 04 §3; komponen hanya dari 04 §5.
- Semua string UI lewat `t(en, id)`; default bahasa `id`; format angka lewat `fmt()` (04 §3.3).
- Tanpa em dash di copy. Tanpa klaim terlarang (01 §8).
- Kunci OpenAI hanya di env API. Tidak pernah di web, log, repo, atau chat.
- Ukuran artefak: tiap file < 50 MB, total `dashboard/artifacts/` < 150 MB (02 §10).
- Data mentah `data/` tidak pernah di-commit. Tes yang butuh data mentah diberi `@pytest.mark.data` dan di-skip otomatis bila `data/5gnidd_resmi/extract/BTS1_BTS2_fields_preserved.csv` tidak ada.
- Pesan commit atas nama pemilik repo saja: **tanpa** baris `Co-Authored-By` Claude dan tanpa "Generated with Claude" (hook lokal pengguna menolak commit seperti itu).
- **Paritas paper (NFR-09):** vonis 16 konfigurasi harus sama dengan 02 §5.6. Tes paritas tidak boleh dilonggarkan untuk membuat build hijau; selisih = BLOCKED, laporkan ke Orkestrator.
- Copy mengikuti pembingkaian paper v2: "per flow" bukan "per sesi", "salinan dibuang" bukan "label diperbaiki", TTL selalu disebut dua sisinya, tidak ada peringkat tetap DT/RF (01 §8, 04 §6).

## Review Focus

1. **API tidur saat halaman pertama dibuka** (cold start HF Spaces): pengguna mengharapkan banner "membangunkan server" lalu halaman terisi sendiri, bukan layar error. Tes: Task 12.
2. **Query string tidak valid** (`/?model=svm&budget=-5`): halaman tetap terbuka dengan default, bukan 500. Tes: Task 12 (unit) dan Task 14 (e2e).
3. **CSV dari Excel Windows** (BOM, CRLF, pemisah `;`): BOM dan CRLF diterima; pemisah `;` gagal di U1 dengan pesan yang menyebut pemisah. Tes: Task 10.
4. **Ganti bahasa di tengah alur**: konfigurasi di URL tetap, angka berganti format (`0,9023` ↔ `0.9023`). Tes: Task 14.
5. **Beberapa upload bersamaan dan upload gagal di tengah**: job ketiga `queued` lalu selesai; file temp tetap terhapus saat job gagal. Tes: Task 10.
6. **Penilai mencocokkan layar dengan paper**: layar Kesiapan default sama dengan `fig_niddgate_ui`, dan tabel vonis sama dengan Tabel 5.1. Tes: Task 8 (`test_parity.py`) dan Task 14 (e2e angka default).
7. **Konfigurasi data A**: alarm/jam tampil "tidak dihitung" dengan alasan, slider anggaran nonaktif, vonis tetap keluar. Tes: Task 6 dan Task 14.

---

## 1. Peta file

```
dashboard/
├─ requirements.txt  pyproject.toml  .gitignore
├─ pipeline/  __init__.py paths.py load.py results_import.py audit_seed.py rates.py live_models.py replay.py samples.py build.py
│  └─ tests/  conftest.py fixtures/make_mini.py fixtures/mini_fields_preserved.csv
│             test_load.py test_results_import.py test_audit_seed.py test_rates.py test_live.py test_artifact_sizes.py
├─ api/
│  ├─ app/  __init__.py main.py settings.py db.py appdb.py schemas.py readiness.py i18n.py ratelimit.py
│  │        routers/{__init__,meta,readiness,evidence,audit,models,replay,actions,check,ai}.py
│  │        upload/{__init__,validate,checks,predict,jobs}.py
│  │        ai/{__init__,facts,client,guard,templates}.py
│  ├─ tests/  conftest.py test_readiness_engine.py test_meta.py test_readiness_api.py test_evidence_api.py
│  │          test_parity.py test_replay_actions.py test_upload_checks.py test_upload_api.py test_ai.py
│  ├─ Dockerfile  .env.example
├─ artifacts/  nidd.db  models/*.joblib  samples/sample_bs{1,2}.csv
├─ deploy/  __init__.py push_space.py space_README.md
└─ web/
   ├─ app/  layout.tsx globals.css manifest.ts page.tsx readiness-view.tsx illusion/ trust/ replay/ evidence/ evidence/[key]/
   │        check/ check/[id]/ models/[id]/ _dev/components/
   ├─ components/  shell.tsx status-chip.tsx verdict-banner.tsx stat-tile.tsx gate-row.tsx attack-bar.tsx segmented.tsx
   │               confusion-grid.tsx alarm-item.tsx finding-card.tsx ladder-step.tsx show-math.tsx source-tag.tsx
   │               ask-panel.tsx search.tsx tour.tsx tour-steps.ts wake-banner.tsx skeleton.tsx charts/*.tsx
   ├─ lib/  brand.ts i18n.ts i18n-server.ts format.ts api.ts api-types.ts cfg.ts
   ├─ public/  sw.js icons/
   ├─ e2e/  readiness.spec.ts pages.spec.ts replay.spec.ts check.spec.ts i18n.spec.ts mobile.spec.ts wake.spec.ts
   ├─ tests/  format.test.ts cfg.test.ts
   └─ playwright.config.ts vitest.config.ts
.github/workflows/ci.yml
```

## 2. Milestone

| Milestone | Task | Hasil |
|---|---|---|
| **M1 · UAS (P0)** | 1–4, 6–8, 12–16, 22 (halaman M1), 25 | Kesiapan, Ilusi 99%, Data Trust, bilingual, live di Vercel + Spaces |
| **M2 · Portfolio (P1/P2)** | 5, 9–11, 17–21, 22 (sisa), 23, 24 | Replay + triase, sign-off, Cek data, Bukti, model card, AI, tur, PWA, CI |
| **M3 · Freeze** | 26 | Review menyeluruh, checklist 04 §10, jalur demo 03 §6 |

Sign-off (R-H) di Task 14 butuh endpoint Task 9. Di M1, Task 14 merender R-H hanya bila `POST /signoff` tersedia (cek `/openapi.json`), selain itu section disembunyikan.

## 3. Jalur paralel

| Jalur | Task (berurutan di dalam jalur) | Boleh mulai setelah |
|---|---|---|
| D · Data | 1 → 2 → 3 → 4 → 5 → 2b | awal |
| E · Engine | 6 | awal (fungsi murni, tanpa DB) |
| A · API | 7 → 8 → 9 → 10 → 11 | 7 setelah 2; 8 setelah 3 + 4 + 6; 9 dan 10 setelah 5 |
| W · Web | 12 → 13 → 14 → 15 → 16 → 17 → 18 → 19 → 20 → 21 | 12 dan 13 awal; 14 setelah 8 |
| Q · Kualitas | 22 (bertahap), 23, 24 | setelah halaman terkait |
| R · Rilis | 25 → 26 | 25 setelah M1; 26 terakhir |

Paling banyak tiga subagent berjalan bersamaan (mis. D, E, W di awal). Set file antar-jalur tidak beririsan. Dokumen `docs/prototype/*` hanya diubah Orkestrator.

## 4. Ringkasan penugasan

| Peran | Model · effort | Task | Review Opus khusus |
|---|---|---|---|
| Eksekutor | Sonnet 5.5 · Medium | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 25 | Ketat: 6 (ambang = 02 §5), 8 (paritas = 02 §5.6), 10 (keamanan upload), 11 (guard AI) |
| Ringan | Haiku 5.5 · High | 23 (copy + i18n), 24 (CI) | Grep klaim terlarang dan istilah 04 §6 |
| Orkestrator | Opus 5.5 · High | Dispatch dan review semua task, 26 (freeze), sinkronisasi dokumen bila paper berubah | Gladi jalur demo, cocokkan dengan paper |

Aturan alih tugas:
- Eksekutor BLOCKED dua kali pada task yang sama → Orkestrator memecah ulang task atau mengerjakannya sendiri.
- Task Ringan yang ternyata menyentuh logika, ambang, SQL, atau angka → dialihkan ke Eksekutor.
- Paper dibangun ulang dengan hasil Kaggle baru → Orkestrator menjalankan `python paper/script/readiness.py`, memperbarui 02 §5.6 dan angka di 01 §7, lalu mengirim ulang Task 2 dan 8 (tes saja) ke Eksekutor.

---

### Task 1: Kerangka Python + pemuat data resmi [Sonnet] · NFR-07

**Files:**
- Create: `dashboard/requirements.txt`, `dashboard/pyproject.toml`, `dashboard/.gitignore`, `dashboard/pipeline/__init__.py`, `dashboard/pipeline/paths.py`, `dashboard/pipeline/load.py`
- Create: `dashboard/pipeline/tests/conftest.py`, `dashboard/pipeline/tests/fixtures/make_mini.py`, `dashboard/pipeline/tests/fixtures/mini_fields_preserved.csv`, `dashboard/pipeline/tests/test_load.py`

**Interfaces:**
- Produces: `paths.REPO`, `paths.DASH`, `paths.ARTIFACTS`, `paths.KAGGLE` (= `REPO/paper/script/kaggle_results`), `paths.RAW_CSV` (semua `Path`), `paths.has_raw() -> bool`
- Produces: `load.F46: list[str]`, `load.CAT: list[str]`, `load.FEATS: dict[str, list[str]]`, `load.TARGET_IP = "10.41.150.68"`, `load.CLASSES: list[str]` (urutan 05 §2.4)
- Produces: `load.read_official(path: Path) -> pd.DataFrame`. Menambah kolom `bs:int8`, `blk:int16`, `t:float64`, `flow:str` (16 hex), `grupA:bool`, `cls:str` (= `Attack Type`)
- Produces: `load.version_b(df) -> pd.DataFrame` (tanpa grupA)
- Produces: fixture pytest `mini` (= `load.read_official(FIXTURE)`)

- [ ] **Step 1: Tulis `requirements.txt` dan `pyproject.toml`.**
  - `requirements.txt`: pin persis versi terpasang yang lulus `pip install` di Python 3.12 dan 3.13. Paket: pandas, numpy, scikit-learn, xgboost, fastapi, uvicorn[standard], pydantic, python-multipart, openai, httpx, joblib, huggingface_hub, pytest.
  - `pyproject.toml`: `[tool.pytest.ini_options] pythonpath = ["."]`, `markers = ["data: butuh data mentah Etsin"]`.
  - `conftest.py`: auto-skip tes bertanda `data` bila `not paths.has_raw()`.
- [ ] **Step 2: Tulis `fixtures/make_mini.py`.** Skrip ini menghasilkan CSV 200 baris dengan header persis `BTS1_BTS2_fields_preserved.csv` (kolom pertama tanpa nama). Isi CSV:
  - 2 BS: indeks reset di baris 100;
  - 2 blok per BS: `Offset` reset;
  - di satu blok, dua baris berurutan dengan `StartTime` `59:50.0` lalu `00:10.0`;
  - 10 baris Benign BS1 ke `10.41.150.68`;
  - semua 9 kelas muncul.
  
  Jalankan sekali, lalu commit CSV-nya.
- [ ] **Step 3: Tulis tes gagal** `test_load.py`:

```python
def test_bs_and_blocks(mini):
    assert sorted(mini.bs.unique()) == [1, 2]
    assert mini.groupby("bs").blk.nunique().tolist() == [2, 2]

def test_grupA_is_bs1_benign_to_target(mini):
    g = mini[mini.grupA]
    assert len(g) == 10 and (g.bs == 1).all() and (g.cls == "Benign").all()

def test_time_unwraps_hour(mini):
    a, b = mini.loc[mini.StartTime.isin(["59:50.0", "00:10.0"]), "t"].tolist()[:2]
    assert abs((b - a) - 20.0) < 1e-6

def test_feats_match_notebook():
    assert len(load.F46) == 46
    assert len(load.FEATS["F3"]) == 42 and "sTtl" not in load.FEATS["F3"]
    assert load.FEATS["F1"][-2:] == ["Seq", "Offset"]
    assert load.CLASSES[2] == "ICMPFlood" and len(load.CLASSES) == 9

def test_version_b_drops_grupA(mini):
    assert len(load.version_b(mini)) == len(mini) - 10
```

- [ ] **Step 4: Jalankan** `python -m pytest pipeline/tests/test_load.py -q`. Expected: FAIL (`ModuleNotFoundError`).
- [ ] **Step 5: Implementasikan `paths.py` dan `load.py`.**
  - Salin `F46`, `CAT`, `FEATS`, turunan `bs`/`grupA` dari `notebook/pipeline_eksperimen_inti.py` baris 140–200.
  - Rekonstruksi `t` sesuai 02 §4 "Waktu relatif".
  - `flow` = 16 karakter pertama sha1 dari `bs|SrcAddr|DstAddr|Sport|Dport|Proto`.
  - Baca CSV dengan `low_memory=False`; kolom `CAT` dan alamat sebagai string.
- [ ] **Step 6: Jalankan ulang.** Expected: 5 passed.
- [ ] **Step 7: Commit** `git add dashboard/requirements.txt dashboard/pyproject.toml dashboard/.gitignore dashboard/pipeline` → `git commit -m "feat(pipeline): loader for official 5G-NIDD CSV"`.

---

### Task 2: Import 243 run ke `nidd.db` [Sonnet] · NFR-01, FR-05

**Files:**
- Create: `dashboard/pipeline/results_import.py`, `dashboard/pipeline/build.py`, `dashboard/pipeline/tests/test_results_import.py`
- Modify: `dashboard/pipeline/tests/conftest.py` (fixture `db`)
- Create (output): `dashboard/artifacts/nidd.db`

**Interfaces:**
- Consumes: `paths.KAGGLE`, `paths.ARTIFACTS`, `load.CLASSES`
- Produces: `results_import.create_schema(con) -> None` (semua DDL 05 §2), `results_import.import_results(con, kaggle_dir: Path) -> None`
- Produces: `build.main(argv: list[str] | None = None) -> int`, opsi `--skip-models` dan `--out PATH`. Menulis ke `<out>.tmp`, lalu `os.replace`. Mengisi `meta.built_at`, `source_sha256`, `schema_version=1`, `n_runs`, `n_configs`
- Produces: fixture pytest `db` (scope session) = koneksi ke DB hasil `build.main(["--skip-models", "--out", tmp])`

- [ ] **Step 1: Tulis tes gagal**:

```python
def q(db, sql, *a): return db.execute(sql, a).fetchone()[0]

def test_counts(db):
    assert q(db, "select count(*) from runs") == 243
    assert q(db, "select count(*) from run_summary") == 79
    assert q(db, "select count(*) from confusions") == 29

def test_headline_numbers(db):
    f1 = lambda k: round(q(db, "select macro_f1 from run_summary where config_key=?", k), 4)
    assert f1("B|F2|P1|xgb|9c") == 0.9964
    assert f1("B|F2|P3b|xgb|9c") == 0.9023
    assert f1("B|F2|P3b|dt|9c") == 0.9683
    assert f1("B|F2|P3b|rf|9c") == 0.9586
    assert round(q(db, "select acc from run_summary where config_key='A|F0|P1|dt|9c'"), 4) == 0.9812
    det = lambda k: round(q(db, "select det from run_summary_class where config_key=? and cls='SYNFlood'", k), 4)
    assert det("B|F2|P3b|xgb|bin") == 0.4009
    assert det("B|F3|P3b|xgb|bin") == 0.9996
    # angka paper v2
    assert round(q(db, "select flow_macro_f1 from run_summary where config_key='B|F2|P3b|xgb|9c'"), 4) == 0.8359
    assert round(q(db, "select flow_rec from run_summary_class where config_key='B|F2|P3b|xgb|9c' and cls='SYNFlood'"), 4) == 0.0337
    assert round(q(db, "select macro_f1_noicmp from run_summary where config_key='B|F2|P2flow|xgb|9c'"), 4) == 0.9934
    flow_fpr = lambda k: q(db, "select flow_fpr from run_summary where config_key=?", k)
    assert flow_fpr("B|F3|P3b|xgb|bin") > 10 * flow_fpr("B|F2|P3b|xgb|bin")   # TTL dua sisi

def test_xgb_lowest_every_seed(db):
    per_rep = lambda m: [r[0] for r in db.execute(
        "select macro_f1 from runs where config_key=? order by rep", (f"B|F2|P3b|{m}|9c",))]
    assert all(x < min(d, r) for x, d, r in zip(per_rep("xgb"), per_rep("dt"), per_rep("rf")))

def test_nan_becomes_null(db):
    assert q(db, "select count(*) from runs where target='bin' and macro_f1_noicmp is null") > 0
    assert q(db, "select count(*) from run_class where rec != rec") == 0

def test_meta(db):
    assert q(db, "select value from meta where key='n_runs'") == "243"
```

- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan.**
  - `create_schema` = DDL 05 §2.1–§2.6 persis, termasuk `STRICT`.
  - `import_results`:
    - mengisi `runs` dan `run_class` (pecah `rec_/prec_/det_/n_/flow_rec_<K>`);
    - mengisi `run_summary`/`run_summary_class` (mean, std ddof=0; `n` dari rep 0);
    - mengisi `confusions` (label indeks → nama kelas), `synflood_breakdown`, `tuned_params`, `headline`.
  - `build.main` memanggil `create_schema` + `import_results`. Task 3–5 menambah tahap berikutnya.
- [ ] **Step 4: Jalankan** `python -m pytest pipeline/tests -q`. Expected: lulus.
- [ ] **Step 5: Bangun artefak** `python -m pipeline.build --skip-models`. Expected: `artifacts/nidd.db` ada, < 50 MB.
- [ ] **Step 6: Commit** `feat(pipeline): import Kaggle results into nidd.db` (sertakan `artifacts/nidd.db`).

---

### Task 2b: Impor model zoo ke `nidd.db` [Sonnet] · FR-05 (ditambah 2026-12-10)

**Files:**
- Create: `dashboard/pipeline/zoo_import.py`, `dashboard/pipeline/tests/test_zoo_import.py`
- Modify: `dashboard/pipeline/results_import.py` (kolom `source`), `dashboard/pipeline/build.py`, `dashboard/pipeline/paths.py` (`ZOO = REPO / "results" / "model_zoo"`), `dashboard/pipeline/tests/test_results_import.py`, `dashboard/api/app/routers/evidence.py`, `dashboard/api/app/routers/meta.py`, `dashboard/api/app/routers/readiness.py` dan router lain yang membaca `runs`/`run_summary` (filter `source='paper'`), `dashboard/api/app/schemas.py`, `dashboard/api/tests/test_meta.py`, `dashboard/api/tests/test_evidence_api.py`, `dashboard/artifacts/nidd.db`, `dashboard/api/app/routers/models.py` (`_WEAK`), `dashboard/web/app/evidence/evidence-view.tsx`, `dashboard/web/app/models/[id]/model-view.tsx`, `dashboard/web/e2e/pages.spec.ts`

**Interfaces:**
- Produces: `zoo_import.import_zoo(con, zoo_dir: Path) -> int` (jumlah run zoo). Aturan di 05 §2.2 "Model zoo".
- Produces: `runs.source`, `run_summary.source`, meta `n_runs_zoo`, `n_configs_zoo`, `zoo_sha256`; `/meta` `counts.zoo_runs`, `counts.zoo_configs`; `/evidence/configs?source=paper|zoo|all` (default `paper`), field `source` di `RunSummary`.

- [ ] **Step 1: Tulis tes gagal:**
  - `select count(*) from runs where source='paper'` = 243, `run_summary where source='paper'` = 79 (tes lama diubah ke filter ini).
  - Tidak ada run `lgbm`/`tabm`; tidak ada `config_key` zoo yang juga ada di paper.
  - Run zoo `B|F2|P3b|0|ens|9c` ada; `macro_f1` sama dengan baris di `results/model_zoo/` (toleransi 1e-9).
  - `/meta` `counts.runs` = 243, `counts.zoo_runs` > 1000; `/evidence/configs` default hanya `paper`; `?source=zoo` memuat model `resnet`; `/evidence/runs/<key zoo>` jalan.
  - `test_parity.py` dan `test_readiness_api.py` tidak berubah dan tetap hijau.
  - `RunSummary` memuat `min_det:{cls, det}` (kelas Benign tidak dihitung); e2e: kolom E-C "Deteksi terendah" menampilkan nama kelas.
  - `/models/{id}` `weaknesses` memuat butir *evasion* TTL/port dan butir "skor per flow baru ada setelah flow selesai" (03 §3.7); butir statis di `model-view.tsx` dihapus.
  - Chip filter sumber di Bukti (`Paper` default, `Model zoo`, `Semua`) mengikuti `?source=`; e2e: `?source=zoo` menampilkan baris `resnet`.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan.** Baca hanya `results_*.jsonl`; urutan file diurutkan, key ganda pakai yang terakhir. `run_class` dan `run_summary_class` ikut diisi untuk run zoo. Tanpa `confusions`/`synflood` zoo (cukup `null`).
- [ ] **Step 4: Bangun penuh** `python -m pipeline.build`, lalu `python -m pytest pipeline/tests api/tests -q`. Expected: lulus.
- [ ] **Step 5: Commit** `feat(pipeline): import model zoo runs as source=zoo`.

---

### Task 3: Seed audit, kelas, fitur, versi data [Sonnet] · FR-04

**Files:**
- Create: `dashboard/pipeline/audit_seed.py`, `dashboard/pipeline/tests/test_audit_seed.py`
- Modify: `dashboard/pipeline/build.py`

**Interfaces:**
- Consumes: `paths.REPO`, `paths.KAGGLE / "audit.json"`, `load.FEATS`, `load.CLASSES`
- Produces: `audit_seed.seed(con) -> None`, mengisi `classes`, `feature_sets`, `data_versions`, `audit_findings`, `pitfalls`, `protocol_steps`, `datasheet`

- [ ] **Step 1: Tulis tes gagal**:

```python
def test_findings(db):
    rows = db.execute("select id, metric_value, source_path from audit_findings order by ord").fetchall()
    assert [r[0] for r in rows] == [f"F{i}" for i in range(1, 9)]
    vals = {r[0]: r[1] for r in rows}
    assert vals["F2"] == 281529 and vals["F5"] == 88.26 and vals["F7"] == 374947
    for _, _, src in rows:
        assert (paths.REPO / src.split(" ")[0]).exists(), src

def test_findings_framing(db):            # pembingkaian paper v2 (01 §8)
    text = " ".join(r[0] for r in db.execute("select found_id||breaks_id||did_id from audit_findings"))
    assert "diperbaiki" not in text and "uji per sesi" not in text
    f8 = db.execute("select breaks_id from audit_findings where id='F8'").fetchone()[0]
    assert "alarm" in f8.lower()

def test_protocol(db):
    rows = db.execute("select n, enforced_by from protocol_steps order by n").fetchall()
    assert [r[0] for r in rows] == [1, 2, 3, 4, 5, 6]
    assert "G4" in json.loads(rows[4][1]) and json.loads(rows[0][1]) == []

def test_limitations(db):
    body = db.execute("select body_id from datasheet where section='limitations'").fetchone()[0]
    assert "sesi" in body and "PCAP" in body

def test_classes_and_icmp(db):
    assert [r[0] for r in db.execute("select name from classes order by id")] == load.CLASSES
    assert db.execute("select insufficient from classes where name='ICMPFlood'").fetchone()[0] == 1

def test_feature_flags(db):
    flags = dict(db.execute("select name, has_ttl from feature_sets").fetchall())
    assert flags["F3"] == 0 and flags["F2"] == 1 and flags["Fsrc"] == 1

def test_data_versions(db):
    assert dict(db.execute("select name, rows from data_versions").fetchall()) == \
        {"A": 1215890, "B": 934361, "C": 374947, "S1": 1215890, "S2": 652832}
    assert round(db.execute("select ceiling_9c from data_versions where name='A'").fetchone()[0], 4) == 0.7685

def test_bilingual_not_empty(db):
    assert db.execute("select count(*) from audit_findings where length(found_en)<20 or length(found_id)<20").fetchone()[0] == 0
    assert db.execute("select count(*) from pitfalls").fetchone()[0] == 6
```

- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan `audit_seed.py`** dengan isi tabel 05 §2.4–§2.5 (termasuk `protocol_steps`).
  - Teks *found/breaks/did* diambil dari `Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md` §1 dan §3, lalu disesuaikan dengan catatan kolom "Angka kunci" 05 §2.5 dan paper v2 bab IV (`paper/script/content.py`, bagian `# ===== IV. RESULT`).
  - Protokol 6 langkah dari `paper/script/figures.py` fungsi `fig_checklist`.
  - Kalimat ≤ 20 kata, tanpa em dash.
  - Datasheet 7 seksi dari `Elaborasi_Topik2_5G-NIDD.md` §5–§6; seksi `collection` menyebut NSA opsi 3a dan titik baca setelah GTP-U di sisi MEC (paper 2.1.1, 5.5); seksi `limitations` = lima butir paper 5.7.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(pipeline): seed audit findings, classes, feature sets`.

---

### Task 4: Laju trafik Benign per jam [Sonnet] · FR-02

**Files:**
- Create: `dashboard/pipeline/rates.py`, `dashboard/pipeline/tests/test_rates.py`
- Modify: `dashboard/pipeline/build.py`, `dashboard/pipeline/tests/conftest.py` (fixture `full`, `db_no_raw`)

**Interfaces:**
- Consumes: `load.read_official`, `load.version_b`
- Produces: `rates.compute(df) -> dict[str, float]` dengan kunci `capture_hours_bs{n}`, `benign_records_per_hour_B_bs{n}`, `benign_flows_per_hour_B_bs{n}` (hanya data B, 02 §4)
- Produces: `rates.FALLBACK: dict[str, float]` (nilai 02 §4) dan `rates.write(con, values: dict, source: str) -> None`

- [ ] **Step 1: Tulis tes gagal**:

```python
def test_fixture_hours(mini):
    r = rates.compute(mini)
    assert r["capture_hours_bs1"] > 0 and r["benign_flows_per_hour_B_bs1"] > 0
    assert not any("_A_" in k for k in r)            # data A tidak diberi laju

@pytest.mark.data
def test_real_rates(full):          # full = load.read_official(paths.RAW_CSV), scope session
    r = rates.compute(full)
    assert abs(r["capture_hours_bs1"] - 4.38) < 0.01
    assert abs(r["benign_records_per_hour_B_bs1"] / 28637 - 1) < 0.01
    assert abs(r["benign_flows_per_hour_B_bs1"] / 1832 - 1) < 0.01
    assert abs(r["benign_records_per_hour_B_bs2"] / 16159 - 1) < 0.01
    assert abs(r["benign_flows_per_hour_B_bs2"] / 1134 - 1) < 0.01

def test_fallback_written_when_no_raw(db_no_raw):
    assert db_no_raw.execute("select value from meta where key='rates_source'").fetchone()[0] == "fallback"
```

- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** sesuai 02 §4 "Laju trafik". Di `build.py`:
  - bila `paths.has_raw()`: hitung, lalu tulis dengan sumber `computed`;
  - selain itu: tulis `FALLBACK` dengan sumber `fallback`.
- [ ] **Step 4: Jalankan** `python -m pytest pipeline/tests -q`. Expected: lulus (tes `data` jalan di laptop tim).
- [ ] **Step 5: Bangun ulang** `python -m pipeline.build --skip-models` → **Commit** `feat(pipeline): benign traffic rates per hour`.

---

### Task 5: Model live, replay, sampel [Sonnet] · FR-06, FR-09, FR-10

**Files:**
- Create: `dashboard/pipeline/live_models.py`, `dashboard/pipeline/replay.py`, `dashboard/pipeline/samples.py`, `dashboard/pipeline/tests/test_live.py`, `dashboard/pipeline/tests/test_artifact_sizes.py`
- Modify: `dashboard/pipeline/build.py`, `dashboard/pipeline/tests/conftest.py` (fixture `built_full`)
- Create (output): `dashboard/artifacts/models/*.joblib`, `dashboard/artifacts/samples/sample_bs{1,2}.csv`

**Interfaces:**
- Consumes: `load.*`, tabel `tuned_params`
- Produces: `live_models.make_pipeline(model: str, feat: str, params: dict, seed: int = 0) -> Pipeline`
- Produces: `live_models.train_all(df_b, con, out_dir: Path) -> list[str]` (id model; mengisi `model_registry` termasuk `cross_metrics` pada seluruh data B BS lain)
- Produces: `replay.build(con, df_b, models_dir: Path) -> None`, konstanta `REPLAY_PER_BS = 25000`, `replay.mask_ip(ip: str) -> str` (8 hex dari sha256 dengan salt konstanta)
- Produces: `samples.write(df_b, out_dir: Path, n: int = 5000) -> list[Path]`. Format `Combined`: kolom indeks, `Seq`, 46 fitur, `Offset`, `Label`, `Attack Type`, `Attack Tool`, ditambah `SrcAddr`, `DstAddr`, `Sport`, `Dport`. Alamat dimasking dengan `mask_ip` dan diberi prefiks `ip-`

- [ ] **Step 1: Tulis tes gagal**:

```python
@pytest.mark.data
def test_registry(built_full):
    ids = [r[0] for r in built_full.execute("select id from model_registry order by id")]
    assert ids == sorted(f"{m}-{f}-bs{b}" for m in ("dt", "xgb") for f in ("F2", "F3") for b in (1, 2))

@pytest.mark.data
def test_ttl_shortcut_reproduced(built_full):
    det = lambda i: json.loads(built_full.execute(
        "select cross_metrics from model_registry where id=?", (i,)).fetchone()[0])["det"]["SYNFlood"]
    assert det("xgb-F3-bs2") > det("xgb-F2-bs2")

@pytest.mark.data
def test_replay(built_full):
    for bs in (1, 2):
        n = built_full.execute("select count(*) from replay_rows where bs=?", (bs,)).fetchone()[0]
        assert 20000 <= n <= 30000
    assert built_full.execute("select count(*) from replay_rows where src like '10.%'").fetchone()[0] == 0
    n1 = built_full.execute("select count(*) from replay_rows where bs=1").fetchone()[0]
    assert built_full.execute("select count(*) from replay_preds where model_id='xgb-F3-bs2'").fetchone()[0] == n1

def test_artifact_sizes():
    files = [p for p in paths.ARTIFACTS.rglob("*") if p.is_file()]
    assert all(p.stat().st_size < 50 * 2**20 for p in files)
    assert sum(p.stat().st_size for p in files) < 150 * 2**20

def test_mask_ip_stable():
    assert replay.mask_ip("10.41.150.68") == replay.mask_ip("10.41.150.68")
    assert len(replay.mask_ip("x")) == 8
```

- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** sesuai 02 §4 tahap 4–6.
  - `make_pipeline` memakai preprocessor `make_pre` notebook (baris 239–262).
  - XGBoost: `tree_method="hist"`.
  - `cross_metrics` memakai fungsi metrik yang sama dengan notebook (`metrics`, baris 325): `macro_f1`, `fpr`, `det` per kelas, dan versi per flow.
- [ ] **Step 4: Bangun penuh** `python -m pipeline.build`, lalu `python -m pytest pipeline/tests -q`. Expected: lulus. Bila `test_artifact_sizes` gagal, ikuti 02 §10 (turunkan `REPLAY_PER_BS` atau `max_depth` DT); jangan pakai LFS.
- [ ] **Step 5: Commit** `feat(pipeline): live models, replay sample, upload samples` (sertakan `artifacts/`).

---

### Task 6: Mesin readiness (fungsi murni) [Sonnet, review ketat Opus] · FR-01, FR-02

**Files:**
- Create: `dashboard/api/__init__.py`, `dashboard/api/app/__init__.py`, `dashboard/api/app/readiness.py`, `dashboard/api/app/i18n.py`, `dashboard/api/tests/test_readiness_engine.py`

**Interfaces:**
- Produces (dataclass `frozen=True`):
  - `Cfg(model, feat, data, train_bs, target)` dengan properti `cross_scen` (`"P3a"`/`"P3b"`), `test_bs`, `cross_key`, `lab_key`
  - `Metrics(macro_f1, flow_macro_f1, fpr, flow_fpr, det: dict[str, float], rec: dict[str, float], flow_rec: dict[str, float | None], n: dict[str, int])`
  - `Evidence(cross: Metrics, lab: Metrics | None, feat_has_position: bool, feat_has_ttl: bool)`
  - `Rates(records_per_hour: float, flows_per_hour: float)`
  - `GateResult(id, status, value, threshold, why: dict[str, str])`
  - `ClassResult(cls, det, rec, flow_rec, n, missed, caught_in_10, status)`
  - `Assessment(verdict, headline: dict[str, str], gates: list[GateResult], classes: list[ClassResult], kpis: dict, reasons: list[dict])`
- Produces: `assess(cfg: Cfg, ev: Evidence, rates: Rates | None, budget: float = 10.0) -> Assessment`. `rates=None` untuk data A → alarm/jam `None` (02 §5.3)
- Produces: `THRESHOLDS: dict`, `JUDGED: tuple[str, ...]` (7 kelas serangan tanpa ICMP, 02 §5.1)
- Produces: `i18n.verdict_label(v: str, lang: str) -> str`, `i18n.headline(...) -> dict[str, str]`, `i18n.num(x: float, digits: int, lang: str) -> str`

- [ ] **Step 1: Tulis tes gagal.**
  - Fixture `ev_ref` dibangun dari angka nyata cross `B|F2|P3b|xgb|9c`: `macro_f1=0.9023`, `flow_macro_f1=0.8359`, `fpr=0.0002`, `flow_fpr=0.0002`; det SYNFlood 0.4114, kelas serangan lain 0.99, ICMP 1.0; `feat_has_ttl=True`, `feat_has_position=False`. Lab: `macro_f1=0.9964`.
  - Fixture `ev_clean`: semua gate lolos (`flow_macro_f1` = `macro_f1`, lab = cross), semua det 0.99, ICMP det 0.0, `feat_has_ttl=False`, `flow_fpr=0`.

```python
from dataclasses import replace

def test_reference_case(ev_ref):
    a = assess(Cfg("xgb", "F2", "B", 2, "9c"), ev_ref, Rates(28637, 1832), 10)
    g = {x.id: x for x in a.gates}
    assert [g[k].status for k in ("G1", "G2", "G3", "G4", "G5")] == ["pass", "pass", "warn", "fail", "fail"]
    assert abs(g["G3"].value - 0.0664) < 1e-4 and abs(g["G4"].value - 0.0941) < 1e-4
    assert a.verdict == "not_ready" and a.reasons[0]["ref"] == "G4"
    assert a.headline["id"].startswith("Tidak siap.") and "BS2" in a.headline["id"] and "BS1" in a.headline["id"]
    assert a.headline["en"].startswith("Not ready.") and "< 1" in a.headline["id"]

def test_data_a_has_no_alarm_rate(ev_ref):
    a = assess(Cfg("xgb", "F2", "A", 2, "9c"), ev_ref, None, 10)
    assert a.kpis["false_alarms_per_hour_flow"] is None and a.verdict == "not_ready"
    assert "tidak dihitung" in a.headline["id"]

def test_na_gate_blocks_ready(ev_clean):           # aturan gate N/A (02 §5.4 butir 2)
    a = assess(Cfg("xgb", "F3", "B", 2, "bin"), replace(ev_clean, lab=None), Rates(1, 1))
    assert a.verdict == "validate" and a.reasons[-1]["ref"] == "G4"

def test_position_and_labels_fail(ev_ref):
    gates = lambda c, e: {x.id: x.status for x in assess(c, e, Rates(1, 1)).gates}
    assert gates(Cfg("xgb", "F1", "B", 2, "9c"), replace(ev_ref, feat_has_position=True))["G1"] == "fail"
    assert gates(Cfg("xgb", "F2", "A", 2, "9c"), ev_ref)["G2"] == "fail"

def test_no_ttl_passes_g5(ev_ref):
    a = assess(Cfg("xgb", "F3", "B", 2, "9c"), replace(ev_ref, feat_has_ttl=False), Rates(1, 1))
    assert {x.id: x.status for x in a.gates}["G5"] == "pass"

def test_icmp_never_decides(ev_clean):
    a = assess(Cfg("xgb", "F3", "B", 2, "9c"), ev_clean, Rates(1, 1))
    assert a.verdict == "ready"
    assert next(c for c in a.classes if c.cls == "ICMPFlood").status == "insufficient"

def test_alarm_budget(ev_clean):
    hot = replace(ev_clean, cross=replace(ev_clean.cross, flow_fpr=0.01))   # × 1500 flow/jam = 15 alarm/jam
    assert assess(Cfg("xgb", "F3", "B", 2, "9c"), hot, Rates(1, 1500), 10).verdict == "validate"
    assert assess(Cfg("xgb", "F3", "B", 2, "9c"), hot, Rates(1, 1500), 1).verdict == "not_ready"

def test_missing_lab_is_na(ev_clean):
    a = assess(Cfg("rf", "F2", "B", 2, "9c"), replace(ev_clean, lab=None), Rates(1, 1))
    assert {x.id: x.status for x in a.gates}["G4"] == "na" and a.kpis["gates_total"] == 4

def test_class_thresholds(ev_clean):
    low = replace(ev_clean, cross=replace(ev_clean.cross, det={**ev_clean.cross.det, "SYNFlood": 0.7}))
    assert assess(Cfg("xgb", "F3", "B", 2, "9c"), low, Rates(1, 1)).verdict == "validate"
```

- [ ] **Step 2: Jalankan** `python -m pytest api/tests/test_readiness_engine.py -q`. Expected: FAIL.
- [ ] **Step 3: Implementasikan** persis 02 §5.2–§5.4:
  - `gates_total` = jumlah gate yang bukan `na`.
  - `missed = round((1 − det) × n)`; `caught_in_10 = round(det × 10, 1)`.
  - `kpis.caught_in_10` = rata-rata det kelas serangan selain ICMP, × 10.
  - Templat headline di `i18n.py` (02 §5.4).
  - Teks `why` per gate: satu kalimat ≤ 20 kata per bahasa.
  - Ambang dan urutan aturan dibandingkan baris demi baris dengan `paper/script/readiness.py` (dibaca, tidak diimpor).
- [ ] **Step 4: Jalankan.** Expected: 9 passed.
- [ ] **Step 5: Review Opus**: cocokkan setiap ambang dengan 02 §5.2 dan `paper/script/readiness.py`; pastikan modul tanpa I/O; satu-satunya perbedaan yang boleh adalah aturan gate N/A.
- [ ] **Step 6: Commit** `feat(api): pure readiness engine with gates and verdict`.

---

### Task 7: Kerangka API: settings, DB, health, meta [Sonnet] · NFR-05, NFR-06

**Files:**
- Create: `dashboard/api/app/main.py`, `settings.py`, `db.py`, `appdb.py`, `schemas.py`, `ratelimit.py`, `routers/__init__.py`, `routers/meta.py`
- Create: `dashboard/api/.env.example`, `dashboard/api/tests/conftest.py`, `dashboard/api/tests/test_meta.py`

**Interfaces:**
- Produces: `settings.Settings` (dataclass dari `os.environ`; `python-dotenv` tidak dipakai, `.env` dibaca dengan parser 10 baris di `settings.py`). Field: env 02 §8 + `max_upload_mb=50`, `max_rows=300_000`, `rate_upload=5`, `rate_ai=30`, `rate_write=120`
- Produces: `settings.get() -> Settings`. Dipakai sebagai dependency FastAPI agar tes bisa override lewat `app.dependency_overrides[settings.get]`
- Produces: `db.ro() -> sqlite3.Connection` (URI `mode=ro`, `row_factory=sqlite3.Row`, satu per thread) dan `db.meta() -> dict[str, str]`
- Produces: `appdb.conn() -> sqlite3.Connection`, `appdb.init() -> None` (DDL 05 §3), `appdb.persistent() -> bool`
- Produces: `ratelimit.hit(bucket: str, key: str, limit: int, window_s: int = 3600) -> None`. Melempar `HTTPException(429)` dengan body error 05 §4
- Produces: `schemas.ErrorBody`, `schemas.Health`, `schemas.Meta`, `schemas.Bi` (`{id: str, en: str}`)
- Produces: `main.app`: CORS dari `CORS_ORIGINS`, handler error berbentuk 05 §4
- Produces: fixture tes `client` (`TestClient(main.app)`), `settings_override(**kw)`

- [ ] **Step 1: Tulis tes gagal**:

```python
def test_health(client):
    r = client.get("/health").json()
    assert r["status"] == "ok" and r["ai"] in ("openai", "template") and r["schema_version"] == "1"

def test_meta(client):
    m = client.get("/meta").json()
    assert m["counts"] == {"runs": 243, "configs": 79}
    assert len(m["classes"]) == 9 and m["dataset"]["license"] == "CC BY 4.0"
    assert m["rates"]["B"]["bs1"]["flows_per_hour"] > 0 and "A" not in m["rates"]
    assert m["thresholds_calibrated"] is False

def test_db_is_readonly():
    with pytest.raises(sqlite3.OperationalError):
        db.ro().execute("create table x(a)")

def test_cors(client):
    r = client.options("/health", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"

def test_error_shape(client):
    e = client.get("/nope").json()["error"]
    assert set(e["message"]) == {"id", "en"}
```

- [ ] **Step 2: Jalankan** `python -m pytest api/tests/test_meta.py -q`. Expected: FAIL.
- [ ] **Step 3: Implementasikan.**
  - `appdb.init()` dipanggil di lifespan.
  - `/health.ai = "openai"` hanya bila `OPENAI_API_KEY` tidak kosong.
  - `.env.example` memuat semua variabel 02 §8 dengan nilai kosong/default dan komentar satu baris.
- [ ] **Step 4: Jalankan.** Expected: lulus. Cek manual: `uvicorn api.app.main:app --port 8000`, lalu buka `/docs`.
- [ ] **Step 5: Commit** `feat(api): FastAPI skeleton with health and meta`.

---

### Task 8: Router readiness, ilusi, bukti, audit, model [Sonnet] · FR-01, FR-03, FR-04, FR-05, FR-10, FR-16

**Files:**
- Create: `dashboard/api/app/routers/readiness.py`, `evidence.py`, `audit.py`, `models.py`
- Modify: `dashboard/api/app/schemas.py`, `dashboard/api/app/main.py`
- Create: `dashboard/api/tests/test_readiness_api.py`, `dashboard/api/tests/test_evidence_api.py`, `dashboard/api/tests/test_parity.py`

**Interfaces:**
- Consumes: `readiness.assess`, `db.ro`, `db.meta`
- Produces: `routers.readiness.evidence_for(cfg: Cfg) -> Evidence | None` (dipakai Task 9 dan 11)
- Produces: `routers.readiness.rates_for(cfg: Cfg) -> Rates | None` (`None` untuk data A)
- Produces: `routers.readiness.assess_cfg(cfg: Cfg, budget: float, lang: str) -> schemas.Assessment | None`
- Produces: `routers.readiness.parse_key(cross_key: str) -> Cfg` (raise 422 bila tidak valid)
- Produces: endpoint 05 §4.2–§4.4 dengan model respons di `schemas.py`

- [ ] **Step 1: Tulis tes gagal**:

```python
def test_all(client):
    r = client.get("/readiness/all?budget=10").json()
    assert len(r["items"]) == 120 and sum(i["available"] for i in r["items"]) == 34
    assert r["default"] == {"model": "xgb", "feat": "F2", "data": "B", "train_bs": 2, "target": "9c"}
    assert r["counts"] == {"ready": 0, "validate": 11, "not_ready": 23}      # 02 §5.5

def test_reference(client):                     # = fig_niddgate_ui paper
    a = client.get("/readiness?model=xgb&feat=F2&data=B&train_bs=2&target=9c&budget=10").json()
    assert a["verdict"] == "not_ready" and a["cross_key"] == "B|F2|P3b|xgb|9c"
    assert a["kpis"]["false_alarms_per_hour_flow"] == pytest.approx(
        a["raw"]["cross"]["flow_fpr"] * a["raw"]["rates"]["flows_per_hour"])
    assert a["kpis"]["false_alarms_per_hour_flow"] < 1 and round(a["kpis"]["caught_in_10"], 1) == 9.2
    syn = next(c for c in a["classes"] if c["cls"] == "SYNFlood")
    assert round(syn["flow_rec"], 4) == 0.0337

def test_data_a_alarm_null(client):
    a = client.get("/readiness?model=xgb&feat=F2&data=A&train_bs=2&target=9c").json()
    assert a["kpis"]["false_alarms_per_hour_flow"] is None and a["raw"]["rates"] is None

def test_unavailable(client):
    r = client.get("/readiness?model=dt&feat=F3&data=B&train_bs=2&target=9c")
    assert r.status_code == 404 and r.json()["error"]["code"] == "config_unavailable"

def test_bad_params(client):
    assert client.get("/readiness?model=svm&feat=F2&data=B&train_bs=2&target=9c").status_code == 422
    assert client.get("/readiness/all?budget=-5").status_code == 422

def test_illusion(client):
    steps = client.get("/illusion").json()["steps"]
    assert [x["id"] for x in steps] == ["reported", "leak", "labels", "clean", "site", "ttl"]
    s = {x["id"]: x for x in steps}
    assert s["reported"]["source"] == "reference" and round(s["reported"]["after"]["value"], 4) == 0.9948
    assert round(s["leak"]["after"]["value"], 4) == 0.9812
    assert round(s["labels"]["before"]["value"], 4) == 0.7685 and round(s["labels"]["after"]["value"], 4) == 0.7653
    assert round(s["clean"]["after"]["value"], 4) == 0.9964 and round(s["site"]["after"]["value"], 4) == 0.9023
    assert round(s["ttl"]["before"]["value"], 4) == 0.4009 and round(s["ttl"]["after"]["value"], 4) == 0.9996
    assert all(x["note"] for x in steps)

def test_run_detail_url_encoded(client):
    key = client.get("/evidence/configs?scen=P3b&data=B&feat=F1&model=xgb").json()[0]["rep0_key"]
    r = client.get("/evidence/runs/" + urllib.parse.quote(key, safe="")).json()
    assert r["run"]["key"] == key and len(r["classes"]) == 9 and len(r["seeds"]) == r["summary"]["runs"]

def test_findings(client):
    assert [f["id"] for f in client.get("/audit/findings").json()] == [f"F{i}" for i in range(1, 9)]
    assert len(client.get("/audit/pitfalls").json()) == 6
    assert [p["n"] for p in client.get("/audit/protocol").json()] == [1, 2, 3, 4, 5, 6]
```

  `test_parity.py` (NFR-09) memuat 16 baris 02 §5.6 sebagai data, bukan impor dari `paper/`:

```python
PAPER = [  # (model, feat, data, train_bs, "G1..G5", worst_cls, worst_det, alarms_or_None, verdict)
    ("xgb", "F1", "A", 1, "ffpnf", "UDPFlood", 0.6401, None, "not_ready"),
    # ... 14 baris lain persis 02 §5.6 (p/w/f/n = pass/warn/fail/na) ...
    ("xgb", "Fsrc", "B", 2, "pppff", "SYNFlood", 0.4109, 3.5, "not_ready"),
]
CODE = {"p": "pass", "w": "warn", "f": "fail", "n": "na"}

@pytest.mark.parametrize("m,f,d,tb,gates,wc,wd,alarms,verdict", PAPER)
def test_matches_paper_table_5_1(client, m, f, d, tb, gates, wc, wd, alarms, verdict):
    a = client.get(f"/readiness?model={m}&feat={f}&data={d}&train_bs={tb}&target=9c&budget=10").json()
    assert [g["status"] for g in sorted(a["gates"], key=lambda g: g["id"])] == [CODE[c] for c in gates]
    judged = [c for c in a["classes"] if c["status"] != "insufficient" and c["cls"] != "Benign"]
    worst = min(judged, key=lambda c: c["det"])
    assert worst["cls"] == wc and abs(worst["det"] - wd) < 5e-4
    got = a["kpis"]["false_alarms_per_hour_flow"]
    assert (got is None) if alarms is None else abs(got - alarms) < 0.05
    assert a["verdict"] == verdict

def test_paper_totals():
    assert sum(r[-1] == "validate" for r in PAPER) == 8 and sum(r[-1] == "not_ready" for r in PAPER) == 8
```

- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan.**
  - `/readiness/all` mengiterasi 3 × 5 × 2 × 2 × 2 kombinasi dan memanggil `assess_cfg`; cache di memori per `(budget, lang)`; menambah `counts`.
  - `alternatives` = 3 config tersedia lain dengan data, arah, dan target yang sama, urut vonis (ready > validate > not_ready) lalu deteksi minimum.
  - `/readiness/report` menambah `Content-Disposition: attachment; filename="nidd-gate-<cross_key>.json"` (`|` → `_`).
  - `/illusion` mengikuti tabel 05 §4.3; satu-satunya angka konstanta adalah 0,9948 (kartu `reported`) dengan komentar `# source:`.
  - `/evidence/runs/{key}` menambah `seeds`; `/audit/protocol` membaca `protocol_steps`.
  - `/models` membaca `model_registry`; bila kosong (build `--skip-models`) mengembalikan `[]`.
- [ ] **Step 4: Jalankan.** Expected: lulus, termasuk 16 kasus `test_parity.py`. Bila satu kasus paritas gagal: jangan ubah ambang atau data acuan; laporkan BLOCKED dengan baris yang berbeda.
- [ ] **Step 5: Commit** `feat(api): readiness, illusion, evidence, audit, model endpoints`.

---

### Task 9: Replay, triase, sign-off [Sonnet] · FR-06, FR-07, FR-08

**Files:**
- Create: `dashboard/api/app/routers/replay.py`, `dashboard/api/app/routers/actions.py`, `dashboard/api/tests/test_replay_actions.py`
- Modify: `schemas.py`, `main.py`

**Interfaces:**
- Consumes: `appdb.conn`, `ratelimit.hit`, `routers.readiness.assess_cfg`, `routers.readiness.parse_key`
- Produces: endpoint 05 §4.5
- Produces: dependency `role(allowed: set[str])` yang membaca `X-Role` (default `manager`; nilai di luar enum → 422; tidak diizinkan → 403 `role_forbidden`)

- [ ] **Step 1: Tulis tes gagal.** Modul di-skip bila `model_registry` kosong. `SIGN = {"config_key": "B|F2|P3b|xgb|9c", "budget": 10, "decision": "validate_locally", "note": "uji"}`.

```python
def test_stream_paging(client):
    a = client.get("/replay/stream?model_id=xgb-F3-bs2&cursor=0&limit=500").json()
    assert a["test_bs"] == 1 and len(a["rows"]) == 500 and a["next_cursor"] == 500
    assert all(r["alarm"] == (r["pred"] != "Benign") for r in a["rows"])
    assert [r["t"] for r in a["rows"]] == sorted(r["t"] for r in a["rows"])
    assert client.get("/replay/stream?model_id=xgb-F3-bs2&limit=5000").status_code == 422
    assert client.get("/replay/stream?model_id=nope").status_code == 404

def test_triage_roles_and_upsert(client):
    row = client.get("/replay/stream?model_id=xgb-F3-bs2&limit=1").json()["rows"][0]["id"]
    body = {"model_id": "xgb-F3-bs2", "row_id": row, "verdict": "false_alarm"}
    assert client.post("/triage", json=body, headers={"X-Role": "manager"}).status_code == 403
    assert client.post("/triage", json=body, headers={"X-Role": "operator"}).status_code == 201
    client.post("/triage", json={**body, "verdict": "true_alarm"}, headers={"X-Role": "operator"})
    s = client.get("/triage/summary?model_id=xgb-F3-bs2").json()
    assert s["true_alarm"] == 1 and s["false_alarm"] == 0

def test_signoff_records_verdict(client):
    assert client.post("/signoff", json=SIGN, headers={"X-Role": "operator"}).status_code == 403
    assert client.post("/signoff", json=SIGN, headers={"X-Role": "manager"}).status_code == 201
    assert client.get("/signoff?config_key=B%7CF2%7CP3b%7Cxgb%7C9c").json()[0]["verdict_at_signoff"] == "not_ready"

def test_write_rate_limit(client, settings_override):
    settings_override(rate_write=3)
    for _ in range(3): client.post("/signoff", json=SIGN, headers={"X-Role": "manager"})
    assert client.post("/signoff", json=SIGN, headers={"X-Role": "manager"}).status_code == 429

def test_note_too_long(client):
    assert client.post("/signoff", json={**SIGN, "note": "x" * 501}, headers={"X-Role": "manager"}).status_code == 422
```

- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan.**
  - `config_key` sign-off di-parse lewat `parse_key`; `budget` 1–100.
  - Upsert triase: `INSERT ... ON CONFLICT(model_id,row_id,role) DO UPDATE`.
  - Rate limit memakai bucket `write` per IP.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(api): replay stream, triage, sign-off`.

---

### Task 10: Upload dan cek data [Sonnet, review keamanan Opus] · FR-09, NFR-05

**Files:**
- Create: `dashboard/api/app/upload/__init__.py`, `validate.py`, `checks.py`, `predict.py`, `jobs.py`, `dashboard/api/app/routers/check.py`
- Create: `dashboard/api/tests/test_upload_checks.py`, `dashboard/api/tests/test_upload_api.py`

**Interfaces:**
- Consumes: `pipeline.load.F46`, `CAT`, `CLASSES` (Dockerfile ikut menyalin `pipeline/__init__.py` + `pipeline/load.py`), `readiness.assess`, model joblib
- Produces: `validate.CheckFailed(Exception)` dengan atribut `check_id: str`, `message: dict[str, str]`
- Produces: `validate.save_stream(upload: UploadFile, max_bytes: int, dest_dir: Path) -> tuple[Path, int, str]` (path temp, ukuran, sha256; raise 413/415)
- Produces: `validate.read_frame(path: Path, max_rows: int) -> pd.DataFrame` (BOM/CRLF aman; raise `CheckFailed("U1", ...)`)
- Produces: `checks.CheckResult(id, status, value, why: dict)` dan `checks.run_all(df) -> list[CheckResult]`. Satu fungsi per cek: `u1_schema`, `u2_position_cols`, `u3_labels`, `u4_conflicts`, `u5_duplicates`, `u6_rows_per_flow`, `u7_ttl_shortcut`, `u8_dst_without_benign`
- Produces: `predict.predict(df, model_id: str) -> pd.Series` (nama kelas)
- Produces: `jobs.submit(upload_id: str, path: Path, model_id: str, is_sample: bool) -> None`. ThreadPoolExecutor `max_workers=2`, timeout 120 s, `finally` menghapus file bila `not is_sample`
- Produces: fixture tes `frame(n=..., drop=None, flows=..., cls=None) -> pd.DataFrame` (data sintetis valid berkolom F46 + label + 5-tuple), `upload(client, data: bytes) -> str`, `wait_done(client, id) -> dict`, `tmp_upload_dir`

- [ ] **Step 1: Tulis tes unit gagal** (`test_upload_checks.py`):

```python
def test_u1_missing_column():
    assert checks.u1_schema(frame(drop="sTtl")).status == "fail"

def test_u4_conflicting_patterns():
    df = frame(n=200)
    df.loc[1, F46] = df.loc[0, F46].values
    df.loc[0, "Attack Type"], df.loc[1, "Attack Type"] = "Benign", "UDPFlood"
    r = checks.u4_conflicts(df)
    assert r.status == "warn" and r.value == pytest.approx(2 / 200)

def test_u6_rows_per_flow():
    assert checks.u6_rows_per_flow(frame(n=100, flows=10)).status == "warn"
    assert checks.u6_rows_per_flow(frame(n=100, flows=None)).status == "na"

def test_u7_ttl_shortcut():
    df = frame(n=300, cls=["Benign"] * 150 + ["SYNFlood"] * 150)
    df.loc[df["Attack Type"] == "SYNFlood", "sTtl"] = "64"
    df.loc[df["Attack Type"] == "Benign", "sTtl"] = "63"
    r = checks.u7_ttl_shortcut(df)
    assert r.status == "warn" and "SYNFlood" in r.why["en"]

def test_semicolon_csv_fails_u1(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text(";".join(F46) + "\n" + ";".join(["1"] * 46), encoding="utf-8")
    with pytest.raises(CheckFailed) as e:
        validate.read_frame(p, 10)
    assert "separator" in e.value.message["en"].lower()

def test_bom_crlf_ok(tmp_path):
    p = tmp_path / "x.csv"
    frame(n=5).to_csv(p, index=False, lineterminator="\r\n", encoding="utf-8-sig")
    assert len(validate.read_frame(p, 10)) == 5
```

- [ ] **Step 2: Tulis tes API gagal** (`test_upload_api.py`):

```python
def test_sample_job_completes(client):
    r = wait_done(client, client.post("/check/sample/1?model_id=xgb-F3-bs2").json()["id"])
    assert r["status"] == "done"
    assert [c["id"] for c in r["report"]["checks"]] == [f"U{k}" for k in range(1, 9)]
    assert r["report"]["verdict"] in ("ready", "validate", "not_ready")

def test_unlabeled_has_no_verdict(client):
    data = frame(n=50).drop(columns=["Label", "Attack Type", "Attack Tool"]).to_csv(index=False).encode()
    r = wait_done(client, upload(client, data))
    assert r["report"]["metrics"] is None and r["report"]["verdict"] is None

def test_limits(client, settings_override):
    settings_override(max_upload_mb=1)
    m = {"model_id": "xgb-F3-bs2"}
    assert client.post("/check", files={"file": ("a.csv", b"x" * (2 * 2**20))}, data=m).status_code == 413
    assert client.post("/check", files={"file": ("a.txt", b"x")}, data=m).status_code == 415
    assert client.post("/check", files={"file": ("a.csv", b"x")}, data={"model_id": "nope"}).status_code == 422

def test_concurrency_and_cleanup(client, tmp_upload_dir):
    ok = frame(n=200).to_csv(index=False).encode()
    broken = b"not,a,valid,header\n1,2,3,4\n"
    ids = [upload(client, ok) for _ in range(3)] + [upload(client, broken)]
    states = [wait_done(client, i)["status"] for i in ids]
    assert states[:3] == ["done"] * 3 and states[3] == "failed"
    assert list(tmp_upload_dir.iterdir()) == []

def test_upload_rate_limit(client, settings_override):
    settings_override(rate_upload=2)
    for _ in range(2): client.post("/check/sample/1?model_id=xgb-F3-bs2")
    assert client.post("/check/sample/1?model_id=xgb-F3-bs2").status_code == 429
```

- [ ] **Step 3: Jalankan keduanya.** Expected: FAIL.
- [ ] **Step 4: Implementasikan** sesuai 02 §6.2, 02 §7, dan 05 §4.6.
  - Batas byte ditegakkan saat streaming.
  - Baca dengan `pd.read_csv(path, dtype=str, nrows=max_rows + 1, encoding="utf-8-sig")`.
  - Pemisah `;` dikenali bila header hanya punya 1 kolom dan memuat `;`.
  - Status job ditulis ke `uploads` per langkah.
  - Vonis memakai `readiness.assess` dengan pemetaan gate 05 §4.6.
  - `ip_hash` = sha256(ip + tanggal UTC).
- [ ] **Step 5: Jalankan.** Expected: lulus.
- [ ] **Step 6: Review keamanan Opus** terhadap 02 §7: tidak ada path dari input pengguna, file temp di direktori khusus, tidak ada `eval`.
- [ ] **Step 7: Commit** `feat(api): CSV upload with audit checks and prediction`.

---

### Task 11: Asisten AI (OpenAI) [Sonnet, review Opus] · FR-11

**Files:**
- Create: `dashboard/api/app/ai/__init__.py`, `facts.py`, `client.py`, `guard.py`, `templates.py`, `dashboard/api/app/routers/ai.py`, `dashboard/api/tests/test_ai.py`

**Interfaces:**
- Consumes: `routers.readiness.assess_cfg`, fungsi data router lain (dipanggil langsung, bukan via HTTP), `appdb.conn`, `ratelimit.hit`
- Produces: `schemas.AskRequest` (05 §4.7), `facts.build(req: AskRequest) -> dict` (≤ 4096 byte saat `json.dumps`), `templates.answer(page: str, facts: dict, lang: str) -> str`
- Produces: `guard.numbers_ok(answer: str, facts: dict) -> bool`. Normalisasi angka jawaban:
  - koma desimal → titik, pemisah ribuan dibuang;
  - untuk persen, coba juga nilai/100.
  
  Hasilnya cocok bila sama dengan salah satu angka fakta setelah dibulatkan ke presisi yang ditulis di jawaban. Bilangan bulat ≤ 10 dan angka BS (1, 2) selalu lolos.
- Produces: `client.ask(system: str, user: str) -> tuple[str | None, dict]`. Mengembalikan `None` bila tanpa key, cap tercapai, timeout, atau error; dict berisi `reason` dan jumlah token

- [ ] **Step 1: Tulis tes gagal.** OpenAI selalu di-mock dengan `monkeypatch` pada `client.ask` lewat fixture `fake_openai(text)`. `REF = {"model": "xgb", "feat": "F2", "data": "B", "train_bs": 2, "target": "9c"}`.

```python
def test_template_without_key(client, no_key):
    r = client.post("/ai/ask", json={"page": "readiness", "cfg": REF, "lang": "id"}).json()
    assert r["source"] == "template" and r["reason"] == "no_key" and "Tidak siap" in r["answer"]

def test_guard_rejects_invented_number(client, fake_openai):
    fake_openai("Skornya 0,95 di lokasi baru.")
    r = client.post("/ai/ask", json={"page": "readiness", "cfg": REF, "lang": "id"}).json()
    assert r["source"] == "template" and r["reason"] == "guard"

def test_guard_accepts_fact_number(client, fake_openai):
    fake_openai("Skor turun dari 0,9964 ke 0,9023 saat pindah lokasi.")
    assert client.post("/ai/ask", json={"page": "readiness", "cfg": REF, "lang": "id"}).json()["source"] == "openai"

def test_cap(client, fake_openai, settings_override):
    settings_override(openai_hourly_cap=1)
    fake_openai("Tidak siap.")
    client.post("/ai/ask", json={"page": "trust", "lang": "en"})
    assert client.post("/ai/ask", json={"page": "illusion", "lang": "en"}).json()["reason"] == "cap"

def test_validation(client):
    assert client.post("/ai/ask", json={"page": "readiness", "question": "x" * 501, "lang": "id"}).status_code == 422
    assert client.post("/ai/ask", json={"page": "hack", "lang": "id"}).status_code == 422

@pytest.mark.parametrize("page", ["readiness", "illusion", "trust", "replay", "evidence", "check", "model"])
def test_facts_small(page, sample_req):
    assert len(json.dumps(facts.build(sample_req(page)))) <= 4096

def test_log_has_no_question_text(client, no_key):
    client.post("/ai/ask", json={"page": "trust", "question": "rahasia saya", "lang": "id"})
    assert "rahasia" not in str(appdb.conn().execute("select * from ai_log").fetchall())
```

- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** sesuai 02 §6.3.
  - System prompt di `client.py` memuat aturan klaim 01 §8 sebagai daftar singkat.
  - Panggilan: `openai.OpenAI().chat.completions.create(model=settings.openai_model, messages=..., max_completion_tokens=400, timeout=20)`.
  - Cache 1 jam per hash permintaan.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Review Opus**: kunci tidak pernah dicetak; fakta tidak bisa disuplai klien; jawaban templat tetap benar.
- [ ] **Step 6: Commit** `feat(api): OpenAI assistant with server-side facts and number guard`.

---

### Task 12: Kerangka web: Next.js, token, i18n, shell, klien API [Sonnet] · FR-12, NFR-03, NFR-04, NFR-06

**Files:**
- Create: `dashboard/web/` via `npx create-next-app@latest web --ts --tailwind --eslint --app --no-src-dir --import-alias "@/*"` (dari `dashboard/`)
- Create: `app/layout.tsx`, `app/globals.css`, `lib/brand.ts`, `lib/i18n.ts`, `lib/i18n-server.ts`, `lib/format.ts`, `lib/api.ts`, `lib/cfg.ts`, `components/shell.tsx`, `components/wake-banner.tsx`
- Create: `vitest.config.ts`, `tests/format.test.ts`, `tests/cfg.test.ts`, `playwright.config.ts`, `e2e/wake.spec.ts`
- Create: `lib/api-types.ts` (generated; script `gen:types` = `openapi-typescript http://localhost:8000/openapi.json -o lib/api-types.ts`)

**Interfaces:**
- Produces: `brand.ts`: `BRAND = "NIDD Gate"`, `REPO_URL = "https://github.com/Faiz7557/5g-nidd-ids-audit"`
- Produces: `t(en: string, id: string): string` (client, membaca konteks bahasa), `getLang(): Promise<"id" | "en">` (server, cookie `lang`, default `id`)
- Produces: `fmt(n: number | null, o?: { digits?: number; pct?: boolean; lang?: "id" | "en" }): string` (`null` → "–")
- Produces: `api<T>(path: string, init?: RequestInit): Promise<T>`. Base `NEXT_PUBLIC_API_URL` (client) / `API_URL` (server); header `X-Role` dari cookie `role`; melempar `ApiError {status, code, message}`
- Produces: hook `useWake()` → `"ok" | "waking" | "down"`. Polling `/health` tiap 5 s, maks. 24×
- Produces: `cfg.parse(search: URLSearchParams): Cfg & { budget: number }` (nilai tidak valid → default 03 §2.1), `cfg.toQuery(c): string`, `cfg.key(c): string` (cross_key)
- Produces: `<Shell>`: nav atas gaya template 03 §2 (logo, tautan, chip vonis terakhir, toggle bahasa, pemilih peran, *pill* Tanya sebagai slot), menu tablet, bottom nav HP, footer atribusi

- [ ] **Step 1: Tulis tes unit gagal**:

```ts
test("fmt id/en", () => {
  expect(fmt(0.9023, { digits: 4, lang: "id" })).toBe("0,9023");
  expect(fmt(0.9023, { digits: 4, lang: "en" })).toBe("0.9023");
  expect(fmt(281529, { lang: "id" })).toBe("281.529");
  expect(fmt(281529, { lang: "en" })).toBe("281,529");
  expect(fmt(0.9812, { pct: true, digits: 2, lang: "id" })).toBe("98,12%");
  expect(fmt(null)).toBe("–");
});
test("cfg defaults on garbage", () => {
  expect(cfg.parse(new URLSearchParams("model=svm&budget=-5"))).toEqual(
    { model: "xgb", feat: "F2", data: "B", train_bs: 2, target: "9c", budget: 10 });
  expect(cfg.key({ model: "dt", feat: "F2", data: "B", train_bs: 1, target: "9c" })).toBe("B|F2|P3a|dt|9c");
});
```

- [ ] **Step 2: Tulis e2e gagal** `e2e/wake.spec.ts`. `page.route("**/health", ...)` dibuat gagal 2×, lalu lulus. Expected: banner "Server sedang dibangunkan" muncul, lalu hilang, dan `h1` halaman terlihat.
- [ ] **Step 3: Jalankan** `npx vitest run` dan `npx playwright test e2e/wake.spec.ts`. Expected: FAIL.
- [ ] **Step 4: Implementasikan.**
  - Baca dulu `node_modules/next/dist/docs/` (routing, cookies, fonts).
  - Token 04 §3 (netral oklch template) di `globals.css` + `@theme inline`; font Inter + IBM Plex Mono via `next/font/google`.
  - Gaya nav dan *pill* diambil dari `docs/prototype/template/glyph-fan/` (`.gf-nav`, `.gf-logo`, `.gf-links`, `.gf-pill`); salin pemberitahuan MIT ke kepala `components/shell.tsx`. Gerak masuk nav sesuai 04 §8.
  - `playwright.config.ts`: `webServer` menjalankan `python -m uvicorn api.app.main:app --port 8000` (cwd `..`) dan `npm run dev -- --port 3000`.
  - Halaman `/` sementara hanya berisi `h1`.
  - Script `test:e2e` = `playwright test`.
- [ ] **Step 5: Jalankan** `npx vitest run`, `npm run lint`, `npm run build`, `npx playwright test e2e/wake.spec.ts`. Expected: lulus.
- [ ] **Step 6: Commit** `feat(web): Next.js shell, tokens, i18n, API client`.

---

### Task 13: Komponen inti [Sonnet] · NFR-03

**Files:**
- Create: semua komponen 04 §5 di `dashboard/web/components/` kecuali `ask-panel.tsx`, `search.tsx`, `tour.tsx` (Task 20–21) dan `story/illusion-story.tsx` (Task 15), termasuk `pill.tsx` dan `word-reveal.tsx`, ditambah `lib/echarts.ts` (registrasi modular), `components/charts/echart.tsx` (wrapper), dan `components/charts/{bar,dot,slope,timeline}.tsx`
- Create: `dashboard/web/app/_dev/components/page.tsx`, `dashboard/web/e2e/pages.spec.ts`

**Interfaces:**
- Consumes: `t`, `fmt`, token CSS
- Produces: props persis 04 §5
- Produces: `type Status = "ready" | "validate" | "not_ready" | "pass" | "warn" | "fail" | "leak" | "na" | "insufficient" | "info"`
- Produces: `STATUS_META: Record<Status, { icon: LucideIcon; label: { id: string; en: string }; tone: "pass" | "warn" | "fail" | "leak" | "na" | "info" }>` di `status-chip.tsx`

- [ ] **Step 1: Tulis e2e gagal** di `pages.spec.ts`: `test("status chips have icon and word")`. Buka `/_dev/components`; setiap `[data-testid=status-chip]` punya `svg` dan teks tidak kosong; ada 10 status.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** komponen.
  - `SegmentedControl`: `role="radiogroup"` dengan navigasi panah.
  - `ConfusionGrid`: dinormalisasi per baris.
  - Setiap chart menerima `ariaLabel` dan merender tabel `sr-only`.
  - Chart memakai Apache ECharts lewat skill `echarts`: `lib/echarts.ts` hanya mendaftarkan `BarChart`, `LineChart`, `ScatterChart`, komponen grid/tooltip/legend/dataset/aria/markLine/markArea, dan `CanvasRenderer`. `echart.tsx` = `'use client'`, `init` saat mount, `ResizeObserver` → `resize()`, `dispose()` saat unmount, `setOption(..., { notMerge: true })`. Option tiap chart dibangun fungsi murni (`build*Option`) yang dites Vitest; jsdom tidak punya canvas, jadi render chart dicek di e2e (`canvas` muncul di container).
  - Halaman `/_dev/components` hanya dirender bila `process.env.NODE_ENV !== "production"` (selain itu `notFound()`).
- [ ] **Step 4: Jalankan** `npm run lint`, `npm run build`, e2e. Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): core UI components`.

---

### Task 14: Halaman Kesiapan (hero) [Sonnet] · FR-01, FR-02, FR-08, FR-16

**Files:**
- Create: `dashboard/web/app/page.tsx`, `dashboard/web/app/readiness-view.tsx` (client), `dashboard/web/e2e/readiness.spec.ts`, `dashboard/web/e2e/i18n.spec.ts`

**Interfaces:**
- Consumes: `GET /readiness/all`, `GET/POST /signoff`, `GET /readiness/report`, `cfg.*`, komponen Task 13
- Produces: atribut `data-tour` `config`, `verdict`, `gates`, `budget`, `ask` (dipakai Task 21); `data-testid` `verdict`, `kpi`, `gate-G1`…`gate-G5`, `class-<cls>`

- [ ] **Step 1: Tulis e2e gagal**:

```ts
test("default matches the paper figure", async ({ page }) => {   // fig_niddgate_ui
  await page.goto("/");
  await expect(page.getByTestId("verdict")).toContainText("Tidak siap");
  await expect(page.getByTestId("kpi")).toContainText("9,2");
  await expect(page.getByTestId("kpi")).toContainText("< 1");
  await expect(page.getByTestId("kpi")).toContainText("2 dari 5");
  await expect(page.getByTestId("gates")).toContainText("Heuristik");
});
test("removing TTL changes the verdict and raises alarms", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("radio", { name: /tanpa TTL/i }).click();
  await expect(page).toHaveURL(/feat=F3/);
  await expect(page.getByTestId("gate-G5")).toContainText("Lolos");
  await expect(page.getByTestId("verdict")).toContainText("Validasi dulu");
});
test("original data shows no alarm rate", async ({ page }) => {
  await page.goto("/?data=A");
  await expect(page.getByTestId("kpi")).toContainText("tidak dihitung");
  await expect(page.getByRole("slider")).toBeDisabled();
});
test("unavailable options are disabled with a reason", async ({ page }) => {
  await page.goto("/?model=dt");
  await expect(page.getByRole("radio", { name: /tanpa TTL/i })).toBeDisabled();
});
test("garbage query falls back to defaults", async ({ page }) => {
  await page.goto("/?model=svm&budget=-5");
  await expect(page.getByTestId("verdict")).toContainText("Tidak siap");
});
test("every KPI links to evidence", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("kpi").locator("a")).toHaveCount(4);
});
test("operator cannot sign off", async ({ page, context }) => {
  await context.addCookies([{ name: "role", value: "operator", url: "http://localhost:3000" }]);
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Setujui pilot" })).toHaveCount(0);
});
```

  `e2e/i18n.spec.ts`: buka `/?feat=F2`, toggle EN. Expected:
  - URL masih memuat `feat=F2`;
  - verdict berbunyi "Not ready";
  - KPI skor memakai titik desimal (`/0\.9\d{3}/`);
  - `html` punya `lang="en"`.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** section R-A s/d R-J sesuai 03 §3.1. Buka `paper/script/figures/fig_niddgate_ui.png` sebagai rujukan visual (urutan, warna status, isi KPI); `data-testid="gates"` pada wadah R-D.
  - Server component mengambil `/readiness/all` sekali.
  - Client view memilih item dari URL tanpa fetch ulang; perubahan budget di-debounce 250 ms lalu fetch ulang.
  - "Vonis terakhir" disimpan di localStorage untuk chip di nav.
  - R-H hanya dirender bila endpoint sign-off ada (lihat §2).
- [ ] **Step 4: Jalankan** e2e + `npm run build`. Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): deployment readiness hero page`.

---

### Task 15: Halaman Ilusi 99% [Sonnet] · FR-03

**Files:**
- Create: `dashboard/web/app/illusion/page.tsx`, `dashboard/web/app/illusion/ladder.tsx`, `dashboard/web/components/story/illusion-story.tsx`, `dashboard/web/public/story/*` (aset sendiri: SVG/webp dari figur paper; tanpa gambar template)
- Modify: `dashboard/web/e2e/pages.spec.ts`

**Interfaces:**
- Consumes: `GET /illusion`, `LadderStep`, chart Task 13

- [ ] **Step 1: Tulis e2e gagal** di `pages.spec.ts`:
  - `/illusion` menampilkan 6 kartu (`reported` sampai `ttl`);
  - kartu 0 bertag "Rujukan" dan tidak punya link `/evidence/`;
  - tombol "Lanjut" membuka kartu berikutnya dan menutup kartu sebelumnya;
  - kartu `leak` memuat teks `98,12%`; kartu `ttl` memuat kata "alarm";
  - setiap angka utama kartu 1–5 punya link ke `/evidence/`;
  - I-D menampilkan "0" untuk Siap.
  - dengan `reducedMotion: 'reduce'`, halaman langsung tampil mode kartu; `?mode=cards` juga;
  - tidak ada request ke `kedhar-components.pages.dev`.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** I-A s/d I-E (03 §3.2), dengan `/readiness/all` untuk I-D. Rujukan visual: `paper/script/figures/fig_abstract.png`. Panah kiri/kanan menggerakkan kartu (mode presentasi).
  - Port `docs/prototype/template/glyph-fan/glyph-fan-motion-template.tsx` ke `IllusionStory` sesuai tabel adegan 03 §3.2. Pertahankan pemberitahuan MIT. Ganti konten hardcode dengan props; `assetBase` = `/story/`.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): illusion ladder page`.

---

### Task 16: Halaman Data Trust [Sonnet] · FR-04

**Files:**
- Create: `dashboard/web/app/trust/page.tsx`
- Modify: `dashboard/web/e2e/pages.spec.ts`

**Interfaces:**
- Consumes: `GET /audit/findings`, `/audit/pitfalls`, `/audit/protocol`, `/audit/datasheet`, `/meta` (`data_versions`, `source_sha256`), `FindingCard`, `REPO_URL`

- [ ] **Step 1: Tulis e2e gagal**:
  - 8 kartu dengan id `F1`–`F8`;
  - `/trust#F8` menggulir ke kartu F8;
  - link log berbentuk `${REPO_URL}/blob/main/<source_path>`;
  - `#protocol` berisi 6 langkah, langkah 5 menyebut G4;
  - checklist pitfall berisi 6 baris;
  - `#limits` berisi 5 butir.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** T-A s/d T-G (03 §3.3).
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): data trust page`.

---

### Task 17: Bukti + detail run + model card [Sonnet] · FR-05, FR-10

**Files:**
- Create: `dashboard/web/app/evidence/page.tsx`, `dashboard/web/app/evidence/[key]/page.tsx`, `dashboard/web/app/models/[id]/page.tsx`
- Modify: `dashboard/web/e2e/pages.spec.ts`

**Interfaces:**
- Consumes: `GET /evidence/configs`, `/evidence/runs/{key}`, `/models`, `/models/{id}`, `ConfusionGrid`

- [ ] **Step 1: Tulis e2e gagal**:
  - filter `?scen=P3b&data=B` mengurangi baris tabel;
  - klik baris membuka `/evidence/<key>`;
  - run yang punya confusion matrix menampilkan grid 9 × 9;
  - `?row=SYNFlood` menyorot baris SYN Flood;
  - detail `B|F2|P3b|0|rf|9c` menampilkan 3 nilai per *seed*;
  - `/evidence#verdicts` menampilkan 16 baris dan tidak ada vonis "Siap";
  - `/models/xgb-F3-bs2` menampilkan section "Kelemahan yang diketahui" yang menyebut *evasion* (di-skip bila `/models` kosong);
  - di 375 px tidak ada `table` yang terlihat (tampilan kartu).
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** E-A s/d E-E (03 §3.5) dan 03 §3.7. E-E memfilter `/readiness/all` ke 16 konfigurasi 02 §5.6 (daftar kunci di `web/lib/cfg.ts`, ditandai `// source: 02_TRD §5.6`).
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): evidence explorer, run detail, model cards`.

---

### Task 18: Replay NOC + triase [Sonnet] · FR-06, FR-07

**Files:**
- Create: `dashboard/web/app/replay/page.tsx`, `dashboard/web/app/replay/player.tsx`, `dashboard/web/e2e/replay.spec.ts`

**Interfaces:**
- Consumes: `GET /replay/stream`, `/replay/summary`, `POST /triage`, `/triage/summary`, `AlarmItem`, chart `timeline`
- Produces: `useReplay(modelId: string, speed: number)`. Buffer 2 halaman di depan; jam dataset maju `speed ×` waktu nyata; berhenti di akhir sampel

- [ ] **Step 1: Tulis e2e gagal**:
  - di kecepatan 60× selama 3 detik, feed berisi ≥ 1 alarm dan penghitung jam bertambah;
  - ganti fitur ke "46 fitur" mengulang dari awal (penghitung kembali 0);
  - toggle TTL menampilkan dua angka berdampingan: SYN Flood lolos dan alarm palsu/jam (dari `/replay/summary` kedua model);
  - peran operator bisa menekan "Palsu", lalu ringkasan triase naik 1;
  - peran manager tidak melihat tombol triase.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** P-A s/d P-G (03 §3.4). Animasi menghormati `prefers-reduced-motion`.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): NOC replay with triage`.

---

### Task 19: Cek data Anda [Sonnet] · FR-09, FR-16

**Files:**
- Create: `dashboard/web/app/check/page.tsx`, `dashboard/web/app/check/[id]/page.tsx`, `dashboard/web/e2e/check.spec.ts`

**Interfaces:**
- Consumes: `POST /check`, `POST /check/sample/{bs}`, `GET /check/{id}`, `GET /samples/{bs}.csv`, `GateRow`

- [ ] **Step 1: Tulis e2e gagal**:
  - klik "Coba sampel BS1" → URL `/check/<uuid>` → dalam 60 s tampil 8 kartu U1–U8 dan vonis;
  - unggah file `.txt` → pesan "Hanya file CSV" tanpa navigasi;
  - tombol unduh JSON memicu event `download`.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan** C-A s/d C-E (03 §3.6). Polling 1 s, berhenti saat `done`/`failed`. Validasi ekstensi di klien juga dilakukan.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): CSV check flow`.

---

### Task 20: Panel AI + pencarian Ctrl K [Sonnet] · FR-11, FR-15

**Files:**
- Create: `dashboard/web/components/ask-panel.tsx`, `dashboard/web/components/search.tsx`
- Modify: `dashboard/web/components/shell.tsx`, halaman yang memasang konteks, `dashboard/web/e2e/pages.spec.ts`

**Interfaces:**
- Consumes: `POST /ai/ask`, `GET /audit/findings`, `GET /meta`, `GET /evidence/configs`
- Produces: `<AskContext value={{ page, cfg?, run_key?, check_id?, model_id? }}>` yang dipasang tiap halaman

- [ ] **Step 1: Tulis e2e gagal** (API berjalan tanpa key):
  - tombol "Tanya" membuka panel;
  - "Jelaskan halaman ini" menghasilkan jawaban berlabel `Template`;
  - `Control+K` membuka pencarian;
  - mengetik "SYN" menampilkan kelas SYN Flood dan temuan F8;
  - Enter pada F8 membuka `/trust#F8`.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan.**
  - Panel = `aside`; fokus terkunci saat terbuka di HP.
  - Riwayat sesi disimpan di state memori.
  - Pencarian memakai indeks klien kecil (halaman, 9 kelas, 8 temuan, kunci run) tanpa library tambahan.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): AI panel and command search`.

---

### Task 21: Tur + PWA [Sonnet] · FR-13, FR-14

**Files:**
- Create: `dashboard/web/components/tour.tsx`, `dashboard/web/components/tour-steps.ts`, `dashboard/web/app/manifest.ts`, `dashboard/web/public/sw.js`, `dashboard/web/public/icons/*`, `dashboard/web/e2e/mobile.spec.ts`
- Modify: `dashboard/web/app/layout.tsx`

**Interfaces:**
- Consumes: `data-tour` dari Task 14–20, teks langkah 03 §5

- [ ] **Step 1: Tulis e2e gagal** `mobile.spec.ts` (viewport 375 × 812):
  - tur muncul sekali dan tidak muncul lagi setelah reload;
  - tidak ada scroll horizontal (`scrollWidth <= clientWidth`) di `/`, `/illusion`, `/trust`, `/replay`, `/check`, `/evidence`;
  - bottom nav berisi 4 tab dengan tinggi ≥ 44 px;
  - `/manifest.webmanifest` memuat ikon 192 dan 512.
- [ ] **Step 2: Jalankan.** Expected: FAIL.
- [ ] **Step 3: Implementasikan.**
  - Komponen tur sendiri. Bila ada di mesin pengguna, adaptasi pola `caliber-final/app/components/tour.tsx` (hanya rujukan lokal; folder itu tidak ada di repo).
  - Service worker:
    - aset statis: cache-first;
    - GET API: network-first dengan fallback cache;
    - POST: tanpa cache.
- [ ] **Step 4: Jalankan.** Expected: lulus.
- [ ] **Step 5: Commit** `feat(web): guided tour and PWA`.

---

### Task 22: Suite E2E lengkap + aksesibilitas [Sonnet] · NFR-02, NFR-03, NFR-04

**Files:**
- Modify: `dashboard/web/e2e/*.spec.ts`, `dashboard/web/playwright.config.ts`

- [ ] **Step 1: Satukan** semua spec. Tambah proyek `mobile` (375 × 812) dan `desktop` (1440 × 900).
- [ ] **Step 2: Tambah** `test("every page has one h1 and lang attr")` untuk 7 route.
- [ ] **Step 3: Tambah** `test("readiness switch is fast")`: ukur waktu dari klik radio sampai teks verdict berubah. Expected < 300 ms (NFR-02).
- [ ] **Step 4: Jalankan** `npm run test:e2e`. Expected: semua lulus di dua proyek.
- [ ] **Step 5: Lighthouse** mobile di `/` (Chrome DevTools). Expected: Accessibility ≥ 90. Catat skor di laporan task.
- [ ] **Step 6: Commit** `test(web): full e2e suite and a11y checks`.

---

### Task 23: Audit copy dan i18n [Haiku] · FR-12

**Files:**
- Modify (hanya teks):
  - string `t(...)` di `dashboard/web/app/**` dan `dashboard/web/components/**`;
  - teks `why`/headline di `dashboard/api/app/i18n.py`;
  - teks bilingual di `dashboard/pipeline/audit_seed.py`. Angka tidak boleh berubah.

- [ ] **Step 1: Cari** teks UI tanpa `t(`: `grep -rnE ">[A-Za-z][^<{]{3,}<" dashboard/web/app dashboard/web/components`. Bungkus setiap temuan dengan `t(en, id)`.
- [ ] **Step 2: Cek aturan copy 04 §6:**
  - tanpa em dash: `grep -rn "—" dashboard/web/app dashboard/web/components dashboard/api/app dashboard/pipeline` harus kosong;
  - kalimat ≤ 20 kata;
  - istilah model hanya di `ShowMath` dan Bukti;
  - tidak ada klaim terlarang 01 §8. Grep minimal (semua harus kosong, kecuali di komentar yang menjelaskan larangan):
    `grep -rniE "uji per sesi|skor per sesi|macro-F1 per sesi|per-session test|diperbaiki|label(s)? fixed|lokasi geografis|selalu gagal|99,33|0,9686|DT > RF|DT lebih baik" dashboard/web/app dashboard/web/components dashboard/api/app dashboard/pipeline`. ("Bagi per sesi" di langkah protokol 4 sah, karena memang menyuruh memisahkan sesi.)
  - setiap kalimat yang menyebut membuang TTL juga menyebut alarm (04 §6 butir 11).
- [ ] **Step 3: Jalankan** `python -m pipeline.build --skip-models` (bila `audit_seed.py` berubah), `python -m pytest pipeline/tests api/tests -q`, lalu `npm run lint && npx vitest run && npm run test:e2e`. Expected: lulus; tes angka tetap hijau.
- [ ] **Step 4: Commit** `chore(copy): bilingual copy audit`.

---

### Task 24: CI GitHub Actions [Haiku]

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Tulis workflow** dengan dua job pada `push` dan `pull_request`:
  - `python`: setup-python 3.12, `pip install -r dashboard/requirements.txt`, lalu `cd dashboard && python -m pytest pipeline/tests api/tests -q`. Tes `data` ter-skip otomatis.
  - `web`: setup-node 22, lalu `npm ci`, `npm run lint`, `npx vitest run`, `npm run build` di `dashboard/web` dengan `NEXT_PUBLIC_API_URL=http://localhost:8000`.
- [ ] **Step 2: Push**, lalu cek tab Actions. Expected: dua job hijau.
- [ ] **Step 3: Commit** `ci: python and web checks`.

---

### Task 25: Deploy + panduan API key [Sonnet; langkah akun oleh pengguna] · NFR-06, NFR-08

**Files:**
- Create: `dashboard/api/Dockerfile`, `dashboard/deploy/__init__.py`, `dashboard/deploy/push_space.py`, `dashboard/deploy/space_README.md`
- Modify: `README.md` root (bagian "Menjalankan" dan "Deploy")

**Interfaces:**
- Produces: image Docker:
  - base `python:3.12-slim`, user non-root;
  - `pip install -r requirements.txt`;
  - salin `api/`, `pipeline/__init__.py`, `pipeline/load.py`, `artifacts/`;
  - `CMD uvicorn api.app.main:app --host 0.0.0.0 --port 7860`.
- Produces: `python -m deploy.push_space --space <owner>/<name>`. Menyusun folder sementara + `README.md` Space (front matter `sdk: docker`, `app_port: 7860`), lalu `HfApi().upload_folder`. Token dibaca dari env `HF_TOKEN`.

- [ ] **Step 1: Bangun lokal** dari `dashboard/`: `docker build -f api/Dockerfile -t nidd-api .`, lalu `docker run -p 7860:7860 nidd-api`. Expected: `curl localhost:7860/health` → `"status":"ok"`.
- [ ] **Step 2: Pengguna** membuat Space Hugging Face dan token write, lalu menjalankan sendiri `$env:HF_TOKEN="..."; python -m deploy.push_space --space <owner>/nidd-gate-api`. Agent tidak memegang token.
- [ ] **Step 3: Pengguna** memasang secret di Space: `OPENAI_API_KEY` (02 §8.1 langkah 4) dan `CORS_ORIGINS`. Orkestrator memandu langkah demi langkah.
- [ ] **Step 4: Pengguna** mengimpor repo di Vercel. Root Directory `dashboard/web`; env `NEXT_PUBLIC_API_URL` + `API_URL` = URL Space. Orkestrator memandu.
- [ ] **Step 5: Verifikasi.**
  - `<API>/health` → `"ai":"openai"`.
  - Buka URL Vercel, lalu jalankan jalur demo 03 §6 di laptop dan HP.
- [ ] **Step 6: Commit** `chore(deploy): Docker image and Space push script`.

---

### Task 26: Review menyeluruh dan freeze [Opus]

- [ ] **Step 1: Cakupan spec.** Centang setiap FR/NFR di 01 §5–§6 terhadap task dan tes yang membuktikannya. Yang belum tercakup → task baru.
- [ ] **Step 2: Angka.** Bandingkan setiap angka di jalur demo dengan 05 §6 (buka `results.jsonl` dan `headline.json`).
- [ ] **Step 2b: Paritas paper.** Jalankan `python paper/script/readiness.py` dan bandingkan keluarannya dengan `/evidence#verdicts`. Letakkan screenshot Kesiapan default di samping `paper/script/figures/fig_niddgate_ui.png`; angka dan status harus sama.
- [ ] **Step 3: Checklist 04 §10** di desktop dan 375 px.
- [ ] **Step 4: Keamanan.** Periksa 02 §7 baris per baris. `git grep -n "sk-"` harus kosong, dan `.env` tidak terlacak.
- [ ] **Step 5: Jalankan semua perintah verifikasi** README §2.2. Expected: semua lulus.
- [ ] **Step 6: Gladi jalur demo** 03 §6 dengan stopwatch (≤ 3 menit).
- [ ] **Step 7: Tag rilis** `git tag v1.1` lalu `git push --tags`.
