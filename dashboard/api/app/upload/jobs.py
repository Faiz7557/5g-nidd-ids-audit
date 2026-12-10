"""Job cek data (02 6.2): thread pool 2 pekerja, file temp selalu dihapus sebelum status akhir ditulis."""
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from .. import appdb, db, i18n, readiness as eng, settings
from . import checks, predict, validate

log = logging.getLogger("nidd.upload")
TIMEOUT_S = 120
_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="check")
_RANK = {"ready": 0, "validate": 1, "not_ready": 2}
_BY_RANK = {v: k for k, v in _RANK.items()}


def _upd(upload_id: str, **cols) -> None:
    c = appdb.conn()
    try:
        c.execute(f"update uploads set {', '.join(k + '=?' for k in cols)} where id=?", (*cols.values(), upload_id))
        c.commit()
    finally:
        c.close()


def _bi(id_: str, en: str) -> dict:
    return {"id": id_, "en": en}


def _gates(a: eng.Assessment, results: dict) -> list[dict]:
    """Pemetaan gate upload (05 4.6): G2 dari U4, G3 diperberat U6, G4 na, G1 dan G5 dari mesin."""
    out = []
    for g in a.gates:
        d = {"id": g.id, "status": g.status, "value": g.value, "why": g.why}
        if g.id == "G2" and results["U4"].status != "na":
            d |= {"status": results["U4"].status, "value": results["U4"].value, "why": results["U4"].why}
        if g.id == "G3" and g.status == "pass" and results["U6"].status == "warn":
            d |= {"status": "warn", "value": results["U6"].value, "why": results["U6"].why}
        out.append(d)
    return out


def _verdict(a: eng.Assessment, gates: list[dict], mid: str) -> tuple[str, dict]:
    st = {g["status"] for g in gates}
    rank = max(_RANK[a.verdict], 2 if "fail" in st else 1 if st & {"warn", "na"} else 0)
    v = _BY_RANK[rank]
    pick = ([g for g in gates if g["status"] == "fail"] + [r for r in a.reasons if r["kind"] == "class"]
            + [g for g in gates if g["status"] == "warn"] + [g for g in gates if g["status"] == "na"])
    reason = (pick[0].get("why") or pick[0]["text"]) if pick else _bi("semua gate lolos", "all gates pass")
    x = a.kpis["caught_in_10"]
    h = {lang: f"{i18n.verdict_label(v, lang)}. " + (
        f"Model {mid} pada file ini: {i18n.num(x, 1, lang)} dari 10 serangan tertangkap. Alasan terkuat: {reason[lang].rstrip('.')}."
        if lang == "id" else
        f"Model {mid} on this file: catches {i18n.num(x, 1, lang)} in 10 attacks. Main reason: {reason[lang].rstrip('.')}.")
        for lang in ("id", "en")}
    return v, h


def build_report(df: pd.DataFrame, model_id: str, results: list[checks.CheckResult], pred: pd.Series, t0: float) -> dict:
    reg = db.ro().execute("select model, feat, train_bs from model_registry where id=?", (model_id,)).fetchone()
    lab = checks._known(df)
    has_tuple = checks._has_tuple(df)
    byc = pred.value_counts()
    rep = {
        "file": {"rows": len(df), "has_labels": lab is not None, "has_tuple": has_tuple,
                 "has_time": "StartTime" in df and "LastTime" in df},
        "model_id": model_id,
        "checks": [{"id": r.id, "status": r.status, "value": r.value, "why": r.why} for r in results],
        "predictions": {"by_class": [{"cls": c, "n": int(byc[c])} for c in byc.index.sort_values()],
                        "alarms": int((pred != "Benign").sum())},
        "metrics": None, "gates": [], "verdict": None,
        "headline": _bi(f"{len(df)} baris dicek; {int((pred != 'Benign').sum())} memicu alarm. Tanpa label, tidak ada vonis.",
                        f"{len(df)} rows checked; {int((pred != 'Benign').sum())} raised an alarm. Without labels there is no verdict."),
    }
    if lab is not None and lab.notna().any():
        m_ok = lab.notna()
        flows = checks._flow_ids(df)[m_ok] if has_tuple else None
        m = predict.metrics(lab[m_ok], pred[m_ok], flows)
        rep["metrics"] = {"macro_f1": m.macro_f1, "fpr": m.fpr, "flow_macro_f1": m.flow_macro_f1, "classes": []}
        if any(k in eng.JUDGED for k in m.det):
            cfg = eng.Cfg(reg["model"], reg["feat"], "B", reg["train_bs"], "9c")
            a = eng.assess(cfg, eng.Evidence(m, None, False, reg["feat"] == "F2"), None)
            rep["gates"] = _gates(a, {r.id: r for r in results})
            rep["verdict"], rep["headline"] = _verdict(a, rep["gates"], model_id)
            rep["metrics"]["classes"] = [{"cls": c.cls, "n": c.n, "det": c.det, "rec": c.rec, "status": c.status}
                                         for c in a.classes]
        else:
            rep["headline"] = _bi("Tidak ada kelas serangan yang bisa dinilai di file ini, jadi tidak ada vonis.",
                                  "No attack class in this file can be judged, so there is no verdict.")
    rep["elapsed_ms"] = int((time.monotonic() - t0) * 1000)
    return rep


def _work(upload_id: str, path: Path, model_id: str, t0: float) -> dict:
    def tick(step: str) -> None:
        if time.monotonic() - t0 > TIMEOUT_S:
            raise validate.CheckFailed("timeout", _bi("Pemrosesan melewati batas 120 detik.", "Processing took longer than 120 seconds."))
        _upd(upload_id, step=step)

    tick("schema")
    df = validate.read_frame(path, settings.get().max_rows)
    _upd(upload_id, rows=len(df))
    tick("checks")
    results = checks.run_all(df)
    if results[0].status == "fail":
        raise validate.CheckFailed("U1", results[0].why)
    tick("predict")
    pred = predict.predict(df, model_id)
    return build_report(df, model_id, results, pred, t0)


def _run(upload_id: str, path: Path, model_id: str, is_sample: bool) -> None:
    t0 = time.monotonic()
    cols: dict
    try:
        _upd(upload_id, status="running")
        rep = _work(upload_id, path, model_id, t0)
        cols = {"status": "done", "step": "done", "report": json.dumps(rep, allow_nan=False)}
    except validate.CheckFailed as e:
        cols = {"status": "failed", "error": json.dumps({"check_id": e.check_id, **e.message})}
    except Exception:  # pesan asli tidak dikirim ke klien (bisa memuat path server)
        log.exception("upload job %s failed", upload_id)
        cols = {"status": "failed", "error": json.dumps({"check_id": None, **_bi("Pemrosesan gagal.", "Processing failed.")})}
    finally:
        if not is_sample:
            path.unlink(missing_ok=True)
    _upd(upload_id, finished_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **cols)


def submit(upload_id: str, path: Path, model_id: str, is_sample: bool) -> None:
    _pool.submit(_run, upload_id, path, model_id, is_sample)
