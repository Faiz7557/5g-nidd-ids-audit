"""Replay NOC (05 4.5): baris uji + prediksi model live dari nidd.db."""
from fastapi import APIRouter, HTTPException, Query

from .. import db
from ..schemas import ReplayClass, ReplaySummary, ReplayStream

router = APIRouter(prefix="/replay")


def model_bs(model_id: str) -> int:
    """BS uji untuk model; 404 bila model tidak ada."""
    r = db.ro().execute("select train_bs from model_registry where id=?", (model_id,)).fetchone()
    if r is None:
        raise HTTPException(404, detail={"code": "model_not_found", "message": {"id": "Model tidak ditemukan.", "en": "Model not found."}})
    return 3 - r["train_bs"]


def _span(bs: int) -> tuple[int, float]:
    n, lo, hi = db.ro().execute("select count(*), min(t), max(t) from replay_rows where bs=?", (bs,)).fetchone()
    return n, (hi - lo) if n else 0.0


@router.get("/stream", response_model=ReplayStream)
def stream(model_id: str, cursor: int = Query(0, ge=0), limit: int = Query(500, ge=1, le=2000)):
    bs = model_bs(model_id)
    total, dur = _span(bs)
    rows = [dict(r) | {"alarm": r["pred"] != "Benign", "correct": r["pred"] == r["cls"]} for r in db.ro().execute(
        "select r.id, r.t, r.cls, p.pred, p.score, r.src, r.dst, r.proto, r.state, r.sttl "
        "from replay_rows r join replay_preds p on p.row_id = r.id and p.model_id = ? "
        "where r.bs = ? order by r.t, r.id limit ? offset ?", (model_id, bs, limit, cursor))]
    nxt = cursor + len(rows)
    return ReplayStream(model_id=model_id, test_bs=bs, total=total, duration_s=dur,
                        next_cursor=nxt if nxt < total else None, rows=rows)


def summary_for(model_id: str) -> ReplaySummary:
    bs = model_bs(model_id)
    con = db.ro()
    q = ("select r.cls, count(*) n, sum(p.pred != 'Benign') alarms, sum(p.pred = r.cls) correct "
         "from replay_rows r join replay_preds p on p.row_id = r.id and p.model_id = ? where r.bs = ? group by r.cls order by r.cls")
    per, alarms, false_alarms = [], 0, 0
    for r in con.execute(q, (model_id, bs)):
        alarms += r["alarms"]
        if r["cls"] == "Benign":
            false_alarms = r["alarms"]
        else:  # serangan "tertangkap" = diberi alarm apa pun (bukan harus kelas tepat)
            per.append(ReplayClass(cls=r["cls"], n=r["n"], caught=r["alarms"], missed=r["n"] - r["alarms"]))
    return ReplaySummary(per_class=per, alarms=alarms, false_alarms=false_alarms, duration_s=_span(bs)[1])


@router.get("/summary", response_model=ReplaySummary)
def summary(model_id: str):
    return summary_for(model_id)
