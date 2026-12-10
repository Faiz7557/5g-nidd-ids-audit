"""Prediksi dengan model live milik repo (joblib dimuat hanya dari models_dir, tidak pernah dari upload) dan metrik."""
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import f1_score

from .. import db, readiness as eng, settings
from pipeline.load import CAT, CLASSES, FEATS


@lru_cache(maxsize=4)
def _load(models_dir: str, model_id: str):
    return joblib.load(Path(models_dir) / f"{model_id}.joblib")


def predict(df: pd.DataFrame, model_id: str) -> pd.Series:
    """Nama kelas per baris. `model_id` sudah divalidasi terhadap registri oleh pemanggil."""
    cols = FEATS[db.ro().execute("select feat from model_registry where id=?", (model_id,)).fetchone()["feat"]]
    x = df[cols].copy()
    for c in cols:
        if c not in CAT:
            x[c] = pd.to_numeric(x[c], errors="coerce")
    pipe = _load(settings.get().models_dir, model_id)
    return pd.Series(np.array(CLASSES)[pipe.predict(x).astype(int)], index=df.index)


def _mf1(yt, yp) -> float:
    return float(f1_score(yt, yp, labels=np.unique(yt), average="macro", zero_division=0))


def _mode(s: pd.Series, flows: pd.Series) -> pd.Series:
    return s.groupby(flows).agg(lambda v: v.value_counts().index[0])


def metrics(y: pd.Series, pred: pd.Series, flows: pd.Series | None) -> eng.Metrics:
    """Port dari pipeline.live_models.metrics, berbasis nama kelas; y dan pred hanya baris berlabel dikenal."""
    att_t, att_p = y != "Benign", pred != "Benign"
    det, rec, n = {}, {}, {}
    for c in CLASSES:
        m = y == c
        n[c] = int(m.sum())
        rec[c] = float((pred[m] == c).mean()) if m.any() else None
        if c != "Benign" and m.any():
            det[c] = float(att_p[m].mean())
    fpr = float(att_p[~att_t].mean()) if (~att_t).any() else None
    ff1 = ffpr = None
    frec: dict = {}
    if flows is not None:
        ft, fp = _mode(y, flows), _mode(pred, flows).reindex(_mode(y, flows).index)
        ff1 = _mf1(ft, fp)
        ffpr = float((fp != "Benign")[ft == "Benign"].mean()) if (ft == "Benign").any() else None
        frec = {c: (float((fp[ft == c] == c).mean()) if (ft == c).any() else None) for c in CLASSES}
    return eng.Metrics(_mf1(y, pred), ff1, fpr, ffpr, det, rec, frec, n)
