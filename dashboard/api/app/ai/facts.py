"""Fakta per halaman (05 4.7), dibangun hanya di server dari nidd.db / app.db. Klien tidak pernah menyuplai angka.

Bentuk: dict bersarang berkunci id (mis. facts["gate"]["G4"], facts["class"]["SYNFlood"]["det"]) agar `keys()` bisa
menamai fakta yang dipakai. Total <= 4096 byte saat json.dumps."""
import json
from dataclasses import asdict

from .. import db, readiness as eng
from ..routers import actions, audit, evidence, models, readiness as rd, replay
from ..schemas import AskRequest

LIMIT = 4096
BUDGET = 10.0


def _r(x, d: int = 4):
    return round(x, d) if isinstance(x, float) else x


def _run_facts(key: str | None) -> dict:
    row = key and db.ro().execute("select * from runs where key=?", (key,)).fetchone()
    if not row:
        return {"error": "run_not_found"}
    cls = db.ro().execute("select cls, n, rec, det, flow_rec from run_class where run_key=? order by det limit 3", (key,)).fetchall()
    return {"run": {"key": key, **{k: _r(row[k]) for k in ("macro_f1", "flow_macro_f1", "fpr", "flow_fpr", "acc", "n_test")}},
            "class": {c["cls"]: {k: _r(c[k]) for k in ("n", "rec", "det", "flow_rec")} for c in cls}}


def _readiness(req: AskRequest) -> dict:
    cfg = eng.Cfg(**req.cfg.model_dump()) if req.cfg else rd.DEFAULT
    a = rd.assess_cfg(cfg, BUDGET)
    if a is None:
        return {"error": "config_unavailable", "cfg": cfg.cross_key}
    d, L = a.model_dump(), req.lang
    low = sorted((c for c in d["classes"] if c["status"] != "insufficient"), key=lambda c: c["det"])[:3]
    return {"cfg": d["cross_key"], "verdict": d["verdict"], "headline": d["headline"][L],
            "kpi": {k: _r(v) for k, v in d["kpis"].items()},
            "gate": {g["id"]: {"status": g["status"], "value": _r(g["value"]), "why": g["why"][L]} for g in d["gates"]},
            "class": {c["cls"]: {k: _r(c[k]) for k in ("det", "rec", "flow_rec", "n", "status")} for c in low},
            "alternatives": d["alternatives"]}


def _illusion(req: AskRequest) -> dict:
    L = req.lang
    steps = {}
    for s in evidence.illusion().steps:
        def v(x):
            return None if x is None else {"label": x["label"][L], "value": _r(x["value"])}
        steps[s.id] = {"before": v(s.before), "after": v(s.after), "extra": [v(x) for x in s.extra],
                       "note": s.note and s.note.model_dump()[L]}
    return {"step": steps, "verdict_counts": rd.readiness_all(BUDGET, "id").counts}


def _trust(req: AskRequest) -> dict:
    L = req.lang
    lim = db.ro().execute("select body_id, body_en from datasheet where section='limitations'").fetchone()
    return {"finding": {f["id"]: {"title": f["title"][L], "metric": f"{f['metric']['label'][L]}: {_r(f['metric']['value'])}"}
                        for f in audit.findings()},
            "protocol": {str(p["n"]): p["title"][L] for p in audit.protocol()},
            "pitfall": {p["id"]: p["status"] for p in audit.pitfalls()},
            "limitations": lim and lim[f"body_{L}"][:500]}


def _model(req: AskRequest) -> dict:
    r = req.model_id and db.ro().execute("select * from model_registry where id=?", (req.model_id,)).fetchone()
    if not r:
        return {"error": "model_not_found"}
    return {"model": {"id": r["id"], "n_train": r["n_train"]}, "cross_metrics": {k: _r(v) for k, v in json.loads(r["cross_metrics"]).items()
                                                                              if isinstance(v, (int, float))},
            "weakness": [w[req.lang] for w in models._WEAK]}


def _replay(req: AskRequest) -> dict:
    out = _model(req)
    if "error" in out:
        return out
    s = replay.summary_for(req.model_id)
    t = actions.triage_summary_for(req.model_id)
    hours = s.duration_s / 3600
    out["replay"] = {"alarms": s.alarms, "false_alarms": s.false_alarms, "duration_s": _r(s.duration_s, 1),
                     "false_alarms_per_hour": _r(s.false_alarms / hours, 1) if hours else None}
    out["attack_caught"] = {c.cls: {"n": c.n, "caught": c.caught, "missed": c.missed} for c in s.per_class if c.missed}
    out["triage"] = {"true_alarm": t.true_alarm, "false_alarm": t.false_alarm, "unsure": t.unsure}
    return out


def _check(req: AskRequest) -> dict:
    from .. import appdb
    c = appdb.conn()
    try:
        r = req.check_id and c.execute("select status, rows, report from uploads where id=?", (req.check_id,)).fetchone()
    finally:
        c.close()
    if not r:
        return {"error": "check_not_found"}
    rep = json.loads(r["report"]) if r["report"] else {}
    rep.pop("filename", None)
    flat = {k: _r(v) for k, v in rep.items() if isinstance(v, (str, int, float, bool)) or v is None}
    m = rep.get("metrics") or {}
    extra = {"checks": {c["id"]: c["status"] for c in rep.get("checks", [])},
             "metrics": {k: _r(m.get(k)) for k in ("macro_f1", "fpr", "flow_macro_f1")}} if m else {}
    return {"check": {"status": r["status"], "rows": r["rows"], **flat, **extra}}


_PAGES = {"readiness": _readiness, "illusion": _illusion, "trust": _trust, "replay": _replay,
          "evidence": lambda req: _run_facts(req.run_key), "check": _check, "model": _model}


def build(req: AskRequest) -> dict:
    out = _PAGES[req.page](req)
    while len(json.dumps(out)) > LIMIT and isinstance(out.get("limitations"), str):  # pangkas teks terpanjang dulu
        out["limitations"] = out["limitations"][: len(out["limitations"]) // 2]
    return out


def keys(facts: dict, depth: int = 2, cap: int = 20) -> list[str]:
    """Nama fakta untuk 'berdasarkan' (mis. 'gate.G4')."""
    out: list[str] = []

    def walk(d, p, n):
        for k, v in d.items():
            path = f"{p}.{k}" if p else str(k)
            if isinstance(v, dict) and n < depth:
                walk(v, path, n + 1)
            else:
                out.append(path)
    walk(facts, "", 1)
    return out[:cap]
