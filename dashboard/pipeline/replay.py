"""Tahap 5: sampel replay per BS + prediksi model live (02 §4)."""
import hashlib
import math
import sqlite3
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from .load import CLASSES, FEATS

REPLAY_PER_BS = 25000
SALT = "nidd-gate-v1"


def mask_ip(ip: str) -> str:
    return hashlib.sha256((SALT + str(ip)).encode()).hexdigest()[:8]


def _num(v):
    return None if pd.isna(v) else float(v)


def build(con: sqlite3.Connection, df_b, models_dir: Path, df_all=None) -> None:
    """df_all (opsional): data penuh untuk durasi blok, sama dengan rates.compute."""
    base = df_b if df_all is None else df_all
    parts = []
    for bs in (1, 2):
        dur = base[base.bs == bs].groupby("blk")["t"].max().sort_index()
        start = dur.cumsum().shift(fill_value=0.0)  # blok disambung berurutan
        d = df_b[df_b.bs == bs].copy()
        d["tl"] = d["t"] + d["blk"].map(start).to_numpy()
        d = d.sort_values("tl", kind="stable")
        parts.append(d.iloc[::math.ceil(len(d) / REPLAY_PER_BS)])
    s = pd.concat(parts).reset_index(drop=True)
    s["rid"] = np.arange(1, len(s) + 1)
    con.executemany(
        "INSERT INTO replay_rows VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(int(r.rid), int(r.bs), float(r.tl), int(r.blk), r.flow, r.cls, mask_ip(r.SrcAddr), mask_ip(r.DstAddr),
          r.Proto if isinstance(r.Proto, str) else None, r.State if isinstance(r.State, str) else None,
          _num(r.sTtl), _num(r.dTtl), _num(r.Dur), int(r.TotPkts), int(r.TotBytes)) for r in s.itertuples()])
    for mid, feat, tbs in con.execute("select id, feat, train_bs from model_registry").fetchall():
        pipe = joblib.load(models_dir / f"{mid}.joblib")
        t = s[s.bs == 3 - tbs]
        p = pipe.predict_proba(t[FEATS[feat]])
        i = p.argmax(1)
        con.executemany("INSERT INTO replay_preds VALUES (?,?,?,?)",
                        [(mid, int(rid), CLASSES[a], float(sc))
                         for rid, a, sc in zip(t.rid, i, p[np.arange(len(i)), i])])
