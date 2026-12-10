"""Bukti eksperimen dan tangga Ilusi (05 4.3). Semua angka dari nidd.db, kecuali kartu `reported`."""
import json

from fastapi import APIRouter, HTTPException, Query

from .. import db
from ..schemas import Illusion, RunDetail

router = APIRouter()

REPORTED_ACC = 0.9948  # source: Samarakoon dkk. 2022a (angka paper asli, pembagian acak, fitur termasuk Seq/Offset)


def _row(sql: str, *a) -> dict | None:
    r = db.ro().execute(sql, a).fetchone()
    return None if r is None else dict(r)


def _rows(sql: str, *a) -> list[dict]:
    return [dict(r) for r in db.ro().execute(sql, a)]


def _summary(r: dict | None) -> dict | None:
    if r:
        r["exps"] = json.loads(r["exps"])
        # kelas dengan deteksi terendah, Benign tidak dihitung
        m = _row("select cls, det from run_summary_class where config_key=? and cls<>'Benign' and det is not null "
                 "order by det, cls limit 1", r["config_key"])
        r["min_det"] = m
    return r


@router.get("/evidence/configs")
def configs(exp: str | None = None, data: str | None = None, feat: str | None = None, scen: str | None = None,
            model: str | None = None, target: str | None = None, source: str = "paper"):
    if source not in ("paper", "zoo", "all"):
        raise HTTPException(422, detail={"code": "bad_source", "message": {
            "id": "source harus paper, zoo, atau all.", "en": "source must be paper, zoo, or all."}})
    where, args = [], []
    if source != "all":
        where.append("source=?")
        args.append(source)
    for col, v in (("data", data), ("feat", feat), ("scen", scen), ("model", model), ("target", target)):
        if v is not None:
            where.append(f"{col}=?")
            args.append(v)
    rows = [_summary(r) for r in _rows(
        f"select * from run_summary {'where ' + ' and '.join(where) if where else ''} order by data, feat, scen, model, target", *args)]
    return [r for r in rows if exp is None or exp in r["exps"]]


@router.get("/evidence/runs/{key}", response_model=RunDetail)
def run_detail(key: str):
    run = _row("select * from runs where key=?", key)
    if run is None:
        raise HTTPException(404, detail={"code": "run_not_found", "message": {
            "id": "Run tidak ditemukan.", "en": "Run not found."}})
    run.pop("raw")
    run["exps"], run["params"] = json.loads(run["exps"]), json.loads(run["params"])
    cm = _row("select labels, cm from confusions where run_key=?", key)
    syn = _rows("select state, sttl, pred, n from synflood_breakdown where run_key=?", key)
    d, f, s, m, t = run["data"], run["feat"], run["scen"], run["model"], run["target"]
    tp = _row("select params from tuned_params where config=?", f"{m}|{d}|{s}|{t}|{f}")
    return RunDetail(
        run=run, classes=_rows("select cls, n, rec, prec, det, flow_rec from run_class where run_key=? order by cls", key),
        confusion=None if cm is None else {"labels": json.loads(cm["labels"]), "cm": json.loads(cm["cm"])},
        synflood=syn or None, tuned_params=None if tp is None else json.loads(tp["params"]),
        summary=_summary(_row("select * from run_summary where config_key=?", run["config_key"])),
        seeds=_rows("select rep, key as run_key, macro_f1, flow_macro_f1 from runs where config_key=? order by rep",
                    run["config_key"]))


# --- Ilusi ---
def _s(key: str) -> dict:
    return _row("select * from run_summary where config_key=?", key)


def _det(key: str, cls: str) -> float:
    return _row("select det from run_summary_class where config_key=? and cls=?", key, cls)["det"]


def _rep0(key: str) -> str:
    return _s(key)["rep0_key"]


def _bi(id_: str, en: str) -> dict:
    return {"id": id_, "en": en}


def _pt(x, key: str, col: str) -> dict:
    return {"x": x, "y": _s(key)[col], "run_key": _rep0(key)}


def _val(label: dict, value: float, key: str | None) -> dict:
    return {"label": label, "value": value, "run_key": key and _rep0(key)}


@router.get("/illusion", response_model=Illusion)
def illusion():
    m = db.meta()
    flows_bs1 = float(m["benign_flows_per_hour_B_bs1"])
    ceiling = _row("select ceiling_9c from data_versions where name='A'")["ceiling_9c"]
    p1, p3 = "B|F2|P1|xgb|9c", "B|F2|P3b|xgb|9c"
    ttl_with, ttl_without = "B|F2|P3b|xgb|bin", "B|F3|P3b|xgb|bin"
    ttl_alarm = lambda k: _s(k)["flow_fpr"] * flows_bs1

    def seeds(model: str) -> list[dict]:  # titik per seed; RF tidak punya P1, titik kirinya kosong
        return [{"x": x, **p} for x, scen in (("lab", "P1"), ("other_bs", "P3b")) for p in _rows(
            "select key as run_key, macro_f1 as y from runs where config_key=? order by rep", f"B|F2|{scen}|{model}|9c")]

    slope = [{"name": mod, "points": seeds(mod)} for mod in ("dt", "rf", "xgb")]
    steps = [
        dict(id="reported", title=_bi("Dilaporkan", "Reported"), before=None,
             after=_val(_bi("Akurasi multikelas paper asli", "Original paper multiclass accuracy"), REPORTED_ACC, None),
             extra=[], unit="acc", source="reference", chart=None, finding=None,
             note=_bi("Angka paper asli, pembagian acak, fitur termasuk Seq/Offset.",
                      "Original paper figure, random split, features include Seq/Offset.")),
        dict(id="leak", title=_bi("Bocoran posisi", "Position leak"), before=None,
             after=_val(_bi("Akurasi DT dengan Seq dan Offset saja", "DT accuracy with Seq and Offset only"),
                        _s("A|F0|P1|dt|9c")["acc"], "A|F0|P1|dt|9c"),
             extra=[], unit="acc", source="run", finding="F1",
             chart={"kind": "bar", "series": [{"name": "acc", "points": [
                 _pt(f, k, "acc") for f, k in (("Seq", "A|Seq|P1|dt|9c"), ("Offset", "A|Offset|P1|dt|9c"),
                                               ("Seq+Offset", "A|F0|P1|dt|9c"))]}]},
             note=_bi("Dua kolom pembukuan, tanpa fitur trafik.", "Two bookkeeping columns, no traffic features.")),
        dict(id="labels", title=_bi("Label salah", "Wrong labels"),
             before={"label": _bi("Batas akurasi data asli", "Accuracy ceiling of the original data"),
                     "value": ceiling, "run_key": None},
             after=_val(_bi("Akurasi XGBoost data asli", "XGBoost accuracy on original data"),
                        _s("A|F2|P1|xgb|9c")["acc"], "A|F2|P1|xgb|9c"),
             extra=[], unit="acc", source="run", finding="F2",
             chart={"kind": "bar", "series": [{"name": "acc", "points": [_pt("XGBoost", "A|F2|P1|xgb|9c", "acc")],
                                               "ceiling": ceiling}]},
             note=_bi("Salinan berlabel Benign membuat paket sama berlabel berlawanan.",
                      "Copies labelled Benign make the same packet carry opposite labels.")),
        dict(id="clean", title=_bi("Label bersih", "Clean labels"), before=None,
             after=_val(_bi("Macro-F1 P1 (acak)", "Macro-F1 P1 (random)"), _s(p1)["macro_f1"], p1),
             extra=[{**_val(_bi("Tanpa ICMP, P1", "Without ICMP, P1"), _s(p1)["macro_f1_noicmp"], p1), "unit": "f1"},
                    {**_val(_bi("Tanpa ICMP, P2 per flow", "Without ICMP, P2 per flow"),
                            _s("B|F2|P2flow|xgb|9c")["macro_f1_noicmp"], "B|F2|P2flow|xgb|9c"), "unit": "f1"},
                    {**_val(_bi("P2 per flow dengan ICMP", "P2 per flow with ICMP"),
                            _s("B|F2|P2flow|xgb|9c")["macro_f1"], "B|F2|P2flow|xgb|9c"), "unit": "f1"}],
             unit="f1", source="run", finding=None,
             chart={"kind": "dot", "series": [
                 {"name": "macro_f1", "points": [_pt(x, k, "macro_f1") for x, k in (
                     ("P1", p1), ("P2pola", "B|F2|P2pola|xgb|9c"), ("P2flow", "B|F2|P2flow|xgb|9c"))]},
                 {"name": "macro_f1_noicmp", "points": [_pt(x, k, "macro_f1_noicmp") for x, k in (
                     ("P1", p1), ("P2pola", "B|F2|P2pola|xgb|9c"), ("P2flow", "B|F2|P2flow|xgb|9c"))]}]},
             note=_bi("Per flow hampir sama. Flow lebih halus daripada sesi; 0,9715 berasal dari satu fold berisi kedua flow ICMP.",
                      "Per flow is almost the same. A flow is finer than a session; 0.9715 comes from one fold holding both ICMP flows.")),
        dict(id="site", title=_bi("Pindah BS", "Other base station"),
             before=_val(_bi("Macro-F1 di lab", "Macro-F1 in the lab"), _s(p1)["macro_f1"], p1),
             after=_val(_bi("Macro-F1 di BS lain", "Macro-F1 at the other BS"), _s(p3)["macro_f1"], p3),
             extra=[{**_val(_bi("Macro-F1 per flow di BS lain", "Per-flow macro-F1 at the other BS"),
                            _s(p3)["flow_macro_f1"], p3), "unit": "f1"},
                    {**_val(_bi("Recall SYN Flood per flow", "SYN Flood per-flow recall"),
                            _row("select flow_rec from run_summary_class where config_key=? and cls='SYNFlood'", p3)["flow_rec"], p3),
                     "unit": "pct"}],
             unit="f1", source="run", finding="F4", chart={"kind": "slope", "series": slope},
             note=_bi("XGBoost terendah di ketiga seed; urutan DT dan RF bergantung seed. BS lain juga berarti sesi, hari, dan penyerang berbeda.",
                      "XGBoost is lowest on all three seeds; the DT and RF order depends on the seed. The other BS also means a different session, day, and attacker.")),
        dict(id="ttl", title=_bi("Jalan pintas TTL", "TTL shortcut"),
             before=_val(_bi("Deteksi SYN Flood dengan TTL", "SYN Flood detection with TTL"),
                         _det(ttl_with, "SYNFlood"), ttl_with),
             after=_val(_bi("Deteksi SYN Flood tanpa TTL/hop", "SYN Flood detection without TTL/hops"),
                        _det(ttl_without, "SYNFlood"), ttl_without),
             extra=[{**_val(_bi("Alarm palsu per jam per flow di BS1, dengan TTL", "False alarms per hour per flow at BS1, with TTL"),
                            ttl_alarm(ttl_with), ttl_with), "unit": "per_hour"},
                    {**_val(_bi("Alarm palsu per jam per flow di BS1, tanpa TTL/hop", "False alarms per hour per flow at BS1, without TTL/hops"),
                            ttl_alarm(ttl_without), ttl_without), "unit": "per_hour"}],
             unit="pct", source="run", finding="F8",
             chart={"kind": "pair", "series": [
                 {"name": "synflood_det", "points": [{"x": x, "y": _det(k, "SYNFlood"), "run_key": _rep0(k)} for x, k in (("with_ttl", ttl_with), ("without_ttl", ttl_without))]}]},
             note=_bi("Khas XGBoost. Membuang TTL menukar SYN Flood yang lolos dengan beberapa alarm palsu per jam.",
                      "Specific to XGBoost. Dropping TTL trades missed SYN Flood for a few extra false alarms per hour.")),
    ]
    return Illusion(steps=[{"n": i, **s} for i, s in enumerate(steps)])
