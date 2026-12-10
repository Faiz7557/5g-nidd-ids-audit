"""Bangun nidd.db dari paper/script/kaggle_results (05 §2)."""
import json
import math
import sqlite3
import statistics
from pathlib import Path

from .load import CLASSES

DDL = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;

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
  source TEXT NOT NULL DEFAULT 'paper' CHECK (source IN ('paper','zoo'))  -- paper = 243 run paper v2; zoo = results/model_zoo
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

CREATE TABLE feature_sets (
  name TEXT PRIMARY KEY,            -- F0, Seq, Offset, F1, F2, F3, Fsrc, Fdst
  features TEXT NOT NULL,           -- JSON array, disalin dari FEATS notebook
  label_id TEXT NOT NULL, label_en TEXT NOT NULL,
  has_position INTEGER NOT NULL,    -- 1 bila memuat Seq atau Offset
  has_ttl INTEGER NOT NULL,         -- 1 bila memuat sTtl, dTtl, sHops, atau dHops
  in_hero INTEGER NOT NULL          -- 1 untuk F1, F2, F3, Fsrc, Fdst
) STRICT;

CREATE TABLE classes (
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, label_id TEXT NOT NULL, label_en TEXT NOT NULL,
  family TEXT NOT NULL CHECK (family IN ('benign','dos','scan')),
  insufficient INTEGER NOT NULL DEFAULT 0,
  note_id TEXT, note_en TEXT
) STRICT;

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

-- Protokol evaluasi enam langkah (paper fig_checklist). Diisi audit_seed.
CREATE TABLE protocol_steps (
  n INTEGER PRIMARY KEY,             -- 1..6
  title_id TEXT NOT NULL, title_en TEXT NOT NULL,
  body_id TEXT NOT NULL, body_en TEXT NOT NULL,
  enforced_by TEXT NOT NULL          -- JSON array, mis. '["G1","U2"]'; '[]' = di luar prototipe
) STRICT;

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
"""

_META_NUM = ("acc", "mcc", "macro_f1", "macro_f1_noicmp", "fpr", "det_rate", "flow_macro_f1",
             "flow_fpr", "flow_det_rate", "p4_frac", "p4_macro_f1", "p4_fpr")
_RUN_COLS = ("n_train", "n_test", "fit_s", "pred_us_per_row", "model_bytes", "flow_n") + _META_NUM
_PER_CLASS = ("rec", "prec", "det", "n", "flow_rec")


def create_schema(con: sqlite3.Connection) -> None:
    con.executescript(DDL)


def _clean(v):
    return None if isinstance(v, float) and math.isnan(v) else v


def _jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf8").splitlines() if l.strip()]


def _config_key(r) -> str:
    return "|".join((r["data"], r["feat"], r["scen"], r["model"], r["target"]))


def _mean(xs):
    xs = [x for x in map(_clean, xs) if x is not None]
    return statistics.fmean(xs) if xs else None


def _std(xs):
    xs = [x for x in map(_clean, xs) if x is not None]
    return statistics.pstdev(xs) if xs else None


def insert_runs(con: sqlite3.Connection, rows: list, source: str = "paper") -> None:
    """runs, run_class, run_summary, run_summary_class untuk `rows` (dipakai paper dan zoo)."""
    groups: dict[str, list] = {}
    for r in sorted(rows, key=lambda r: r["rep"]):
        ck = _config_key(r)
        vals = {c: _clean(r.get(c if c != "macro_f1_noicmp" else "macro_f1_noICMP")) for c in _RUN_COLS}
        cls = {c: {m: _clean(r.get(f"{m}_{c}")) for m in _PER_CLASS} for c in CLASSES}
        con.execute(
            f"INSERT INTO runs (key, config_key, data, feat, scen, rep, model, target, exps, params, raw, "
            f"{', '.join(_RUN_COLS)}, source) VALUES ({', '.join('?' * (12 + len(_RUN_COLS)))})",
            (r["key"], ck, r["data"], r["feat"], r["scen"], r["rep"], r["model"], r["target"],
             json.dumps(r["exps"]), r["params"] if isinstance(r["params"], str) else json.dumps(r["params"]),
             json.dumps(r),
             *vals.values(), source))
        for c, d in cls.items():
            if any(v is not None for v in d.values()):
                con.execute("INSERT INTO run_class VALUES (?,?,?,?,?,?,?)",
                            (r["key"], c, d["n"], d["rec"], d["prec"], d["det"], d["flow_rec"]))
        groups.setdefault(ck, []).append((r, vals, cls))

    for ck, g in groups.items():
        r0, _, cls0 = g[0]
        col = lambda k: [v[k] for _, v, _ in g]
        m = lambda k: _mean(col(k))
        con.execute(
            "INSERT INTO run_summary VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ck, r0["data"], r0["feat"], r0["scen"], r0["model"], r0["target"], len(g), json.dumps(r0["exps"]), r0["key"],
             m("macro_f1"), _std(col("macro_f1")), m("macro_f1_noicmp"), m("acc"), _std(col("acc")),
             m("fpr"), _std(col("fpr")), m("det_rate"),
             m("flow_macro_f1"), _std(col("flow_macro_f1")), m("flow_fpr"), m("flow_det_rate"),
             m("p4_frac"), m("p4_macro_f1"), m("fit_s"), m("pred_us_per_row"), source))
        for c in CLASSES:
            if all(v is None for v in cls0[c].values()) and all(x[2][c]["rec"] is None for x in g):
                continue
            a = lambda k: _mean([x[2][c][k] for x in g])
            con.execute("INSERT INTO run_summary_class VALUES (?,?,?,?,?,?,?)",
                        (ck, c, cls0[c]["n"], a("rec"), a("prec"), a("det"), a("flow_rec")))


def import_results(con: sqlite3.Connection, kaggle_dir: Path) -> None:
    insert_runs(con, _jsonl(kaggle_dir / "results.jsonl"))
    for r in _jsonl(kaggle_dir / "confusions.jsonl"):
        con.execute("INSERT INTO confusions VALUES (?,?,?)",
                    (r["key"], json.dumps([CLASSES[i] for i in r["labels"]]), json.dumps(r["cm"])))
    for r in _jsonl(kaggle_dir / "synflood_breakdown.jsonl"):
        for x in r["rows"]:
            con.execute("INSERT INTO synflood_breakdown VALUES (?,?,?,?,?)",
                        (r["key"], x["State"], x["sTtl"], x["pred"], x["n"]))
    for k, v in json.loads((kaggle_dir / "tuned_params.json").read_text(encoding="utf8")).items():
        con.execute("INSERT INTO tuned_params VALUES (?,?)", (k, json.dumps(v)))
    for k, v in json.loads((kaggle_dir / "headline.json").read_text(encoding="utf8")).items():
        con.execute("INSERT INTO headline VALUES (?,?)", (k, v if isinstance(v, str) else json.dumps(v)))
    con.commit()
