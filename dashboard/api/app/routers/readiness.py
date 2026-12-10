"""Endpoint kesiapan (05 4.2). Mesin vonis ada di api/app/readiness.py; router ini hanya memuat bukti dari nidd.db."""
import itertools
from dataclasses import asdict
from functools import lru_cache
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from .. import db, readiness as eng, settings
from ..schemas import Assessment, ReadinessAll, ReadinessItem
from ..schemas import Cfg as CfgOut

router = APIRouter()

MODELS, FEATS, DATAS, BSS, TARGETS = ("dt", "rf", "xgb"), ("F1", "F2", "F3", "Fsrc", "Fdst"), ("A", "B"), (1, 2), ("9c", "bin")
DEFAULT = eng.Cfg("xgb", "F2", "B", 2, "9c")
_RANK = {"ready": 0, "validate": 1, "not_ready": 2}


def _bad(code: str, id_: str, en: str, status: int = 422) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": {"id": id_, "en": en}})


def unavailable() -> HTTPException:
    return _bad("config_unavailable", "Konfigurasi ini tidak dieksperimenkan.", "This configuration was not run.", 404)


def parse_key(cross_key: str) -> eng.Cfg:
    """'B|F2|P3b|xgb|9c' -> Cfg; 422 bila bentuknya salah."""
    try:
        data, feat, scen, model, target = cross_key.split("|")
        cfg = eng.Cfg(model, feat, data, {"P3a": 1, "P3b": 2}[scen], target)
        assert cfg.model in MODELS and cfg.feat in FEATS and cfg.data in DATAS and cfg.target in TARGETS
    except (ValueError, KeyError, AssertionError):
        raise _bad("invalid_key", "Kunci konfigurasi tidak valid.", "Invalid configuration key.") from None
    return cfg


def cfg_q(model: Literal["dt", "rf", "xgb"], feat: Literal["F1", "F2", "F3", "Fsrc", "Fdst"], data: Literal["A", "B"],
          train_bs: Annotated[int, Query(ge=1, le=2)], target: Literal["9c", "bin"]) -> eng.Cfg:
    return eng.Cfg(model, feat, data, train_bs, target)


def _metrics(key: str) -> eng.Metrics | None:
    con = db.ro()
    s = con.execute("select macro_f1, flow_macro_f1, fpr, flow_fpr from run_summary where config_key=? and source='paper'", (key,)).fetchone()  # zoo tidak ikut vonis (05 2.2)
    if s is None:
        return None
    det, rec, flow_rec, n = {}, {}, {}, {}
    for r in con.execute("select cls, n, rec, det, flow_rec from run_summary_class where config_key=?", (key,)):
        n[r["cls"]], rec[r["cls"]], flow_rec[r["cls"]] = r["n"], r["rec"], r["flow_rec"]
        if r["det"] is not None:
            det[r["cls"]] = r["det"]
    return eng.Metrics(s["macro_f1"], s["flow_macro_f1"], s["fpr"], s["flow_fpr"], det, rec, flow_rec, n)


def evidence_for(cfg: eng.Cfg) -> eng.Evidence | None:
    cross = _metrics(cfg.cross_key)
    if cross is None:
        return None
    f = db.ro().execute("select has_position, has_ttl from feature_sets where name=?", (cfg.feat,)).fetchone()
    return eng.Evidence(cross, _metrics(cfg.lab_key), bool(f["has_position"]), bool(f["has_ttl"]))


def rates_for(cfg: eng.Cfg) -> eng.Rates | None:
    if cfg.data != "B":
        return None
    m, b = db.meta(), cfg.test_bs
    return eng.Rates(float(m[f"benign_records_per_hour_B_bs{b}"]), float(m[f"benign_flows_per_hour_B_bs{b}"]))


@lru_cache(maxsize=4096)
def _core(db_path: str, cfg: eng.Cfg, budget: float):
    ev = evidence_for(cfg)
    if ev is None:
        return None
    rates = rates_for(cfg)
    return eng.assess(cfg, ev, rates, budget), ev, rates


def _alternatives(cfg: eng.Cfg, budget: float) -> list[str]:
    path, found = settings.get().nidd_db, []
    for m, f in itertools.product(MODELS, FEATS):
        o = eng.Cfg(m, f, cfg.data, cfg.train_bs, cfg.target)
        core = None if o == cfg else _core(path, o, budget)
        if core:
            a = core[0]
            found.append((_RANK[a.verdict], -min(c.det for c in a.classes if c.status != "insufficient"), o.cross_key))
    return [k for *_, k in sorted(found)[:3]]  # sort stabil: seri mengikuti urutan iterasi


def assess_cfg(cfg: eng.Cfg, budget: float, lang: str = "id") -> Assessment | None:
    """`lang` tidak mengubah isi: teks dikirim dua bahasa ({id, en}); parameter dipertahankan demi kontrak 05 4."""
    core = _core(settings.get().nidd_db, cfg, float(budget))
    if core is None:
        return None
    a, ev, rates = core
    d = asdict(a)
    first = {r["gate"]: r["id"] for r in reversed(list(db.ro().execute("select id, gate from audit_findings order by ord"))) if r["gate"]}
    rep0 = db.ro().execute("select rep0_key from run_summary where config_key=?", (cfg.cross_key,)).fetchone()["rep0_key"]
    for g in d["gates"]:
        g["evidence"] = {"finding": first.get(g["id"]), "run_key": rep0 if g["id"] in ("G3", "G4", "G5") else None}
    c, lab = ev.cross, ev.lab
    return Assessment(
        cfg=asdict(cfg), cross_key=cfg.cross_key, lab_key=cfg.lab_key, test_bs=cfg.test_bs, verdict=d["verdict"],
        headline=d["headline"], kpis=d["kpis"], gates=d["gates"], classes=d["classes"], reasons=d["reasons"],
        alternatives=_alternatives(cfg, float(budget)),
        raw={"cross": {"macro_f1": c.macro_f1, "flow_macro_f1": c.flow_macro_f1, "fpr": c.fpr, "flow_fpr": c.flow_fpr},
             "lab": None if lab is None else {"macro_f1": lab.macro_f1},
             "rates": None if rates is None else asdict(rates)})


Budget = Query(10.0, ge=1, le=100)
Lang = Query("id", pattern="^(id|en)$")


@router.get("/readiness/all", response_model=ReadinessAll)
def readiness_all(budget: float = Budget, lang: str = Lang):
    items, counts = [], {"ready": 0, "validate": 0, "not_ready": 0}
    for m, f, d, b, t in itertools.product(MODELS, FEATS, DATAS, BSS, TARGETS):
        cfg = eng.Cfg(m, f, d, b, t)
        a = assess_cfg(cfg, budget, lang)
        if a:
            counts[a.verdict] += 1
        items.append(ReadinessItem(cfg=asdict(cfg), cross_key=cfg.cross_key, available=a is not None, assessment=a))
    return ReadinessAll(budget=budget, default=CfgOut(**asdict(DEFAULT)), items=items, counts=counts)


@router.get("/readiness", response_model=Assessment)
def readiness(cfg: eng.Cfg = Depends(cfg_q), budget: float = Budget, lang: str = Lang):
    a = assess_cfg(cfg, budget, lang)
    if a is None:
        raise unavailable()
    return a


@router.get("/readiness/report")
def report(cfg: eng.Cfg = Depends(cfg_q), budget: float = Budget, lang: str = Lang):
    a = assess_cfg(cfg, budget, lang)
    if a is None:
        raise unavailable()
    m = db.meta()
    body = a.model_dump() | {"meta": {"built_at": m["built_at"], "source_sha256": m["source_sha256"], "budget": budget,
                                      "thresholds": eng.THRESHOLDS, "thresholds_calibrated": False}}
    return JSONResponse(body, headers={
        "Content-Disposition": f'attachment; filename="nidd-gate-{cfg.cross_key.replace("|", "_")}.json"'})
