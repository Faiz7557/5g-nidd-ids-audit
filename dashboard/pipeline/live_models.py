"""Tahap 4: 8 model live (dt/xgb x F2/F3 x latih BS1/BS2), data B, 9 kelas, seed 0 (02 §4)."""
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

from .load import CAT, CLASSES, FEATS

BEN = CLASSES.index("Benign")
DEFAULT = {"dt": {}, "xgb": {"n_estimators": 100, "max_depth": 6, "learning_rate": 0.1}}


def make_pre(feats):
    """Disalin dari notebook/pipeline_eksperimen_inti.py make_pre."""
    cats = [c for c in feats if c in CAT]
    nums = [c for c in feats if c not in CAT]
    parts = []
    if nums:
        parts.append(("num", SimpleImputer(strategy="constant", fill_value=-1, add_indicator=True,
                                           keep_empty_features=True), nums))
    if cats:
        parts.append(("cat", Pipeline([("imp", SimpleImputer(strategy="constant", fill_value="NA")),
                                       ("oh", OneHotEncoder(handle_unknown="ignore", sparse_output=False,
                                                            dtype=np.float32))]), cats))
    return ColumnTransformer(parts, sparse_threshold=0)


def make_pipeline(model: str, feat: str, params: dict, seed: int = 0) -> Pipeline:
    if model == "dt":
        clf = DecisionTreeClassifier(random_state=seed, **params)
    else:
        clf = xgboost.XGBClassifier(tree_method="hist", random_state=seed, n_jobs=-1,
                                    eval_metric="mlogloss", **params)
    return Pipeline([("pre", make_pre(FEATS[feat])), ("clf", clf)])


def _group_mode(f, v):
    s = pd.DataFrame({"f": f, "v": v}).groupby(["f", "v"]).size().reset_index(name="n")
    return s.sort_values(["f", "n"]).drop_duplicates("f", keep="last").set_index("f")["v"]


def _mf1(yt, yp):
    return float(f1_score(yt, yp, labels=np.unique(yt), average="macro", zero_division=0))


def metrics(yt: np.ndarray, pred: np.ndarray, flows) -> dict:
    """Port dari notebook `metrics` (target 9c): macro_f1, fpr, det/rec per kelas, dan versi per flow."""
    att_t, att_p = yt != BEN, pred != BEN
    r = {"macro_f1": _mf1(yt, pred), "fpr": float(att_p[~att_t].mean()), "n_rows": int(len(yt)),
         "det": {}, "rec": {}, "n": {}, "flow_rec": {}}
    for k, c in enumerate(CLASSES):
        m = yt == k
        r["n"][c] = int(m.sum())
        r["rec"][c] = float((pred[m] == k).mean()) if m.any() else None
        if c != "Benign":
            r["det"][c] = float(att_p[m].mean()) if m.any() else None
    ft = _group_mode(flows, yt)
    fp = _group_mode(flows, pred).reindex(ft.index).values
    ft = ft.values
    fa_t, fa_p = ft != BEN, fp != BEN
    r["flow_n"] = int(len(ft))
    r["flow_macro_f1"] = _mf1(ft, fp)
    r["flow_fpr"] = float(fa_p[~fa_t].mean())
    for k, c in enumerate(CLASSES):
        m = ft == k
        r["flow_rec"][c] = float((fp[m] == k).mean()) if m.any() else None
    return r


def _params(con, model, feat, train_bs):
    order = ("P3a", "P3b") if train_bs == 1 else ("P3b", "P3a")
    for scen in order:
        key = f"{model}|B|{scen}|9c|{feat}"
        row = con.execute("select params from tuned_params where config=?", (key,)).fetchone()
        if row:
            return json.loads(row[0]), scen
    return DEFAULT[model], None


def train_all(df_b, con: sqlite3.Connection, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    y = df_b["cls"].map(CLASSES.index).to_numpy()
    ids = []
    for model in ("dt", "xgb"):
        for feat in ("F2", "F3"):
            for bs in (1, 2):
                mid = f"{model}-{feat}-bs{bs}"
                tr, te = (df_b.bs == bs).to_numpy(), (df_b.bs == 3 - bs).to_numpy()
                assert len(np.unique(y[tr])) == len(CLASSES), "kelas hilang di BS latih"
                params, scen = _params(con, model, feat, bs)
                pipe = make_pipeline(model, feat, params).fit(df_b.loc[tr, FEATS[feat]], y[tr])
                pred = pipe.predict(df_b.loc[te, FEATS[feat]]).astype(int)
                cm = metrics(y[te], pred, df_b.loc[te, "flow"].to_numpy())
                path = out_dir / f"{mid}.joblib"
                joblib.dump(pipe, path, compress=3)
                ck = f"B|{feat}|{scen}|{model}|9c" if scen else None
                if ck and not con.execute("select 1 from run_summary where config_key=?", (ck,)).fetchone():
                    ck = None
                con.execute(
                    "INSERT INTO model_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (mid, model, feat, "B", bs, "9c", f"models/{mid}.joblib", path.stat().st_size,
                     hashlib.sha256(path.read_bytes()).hexdigest(), sklearn.__version__, xgboost.__version__,
                     json.dumps(params), int(tr.sum()),
                     datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), json.dumps(cm), ck))
                ids.append(mid)
    return sorted(ids)
