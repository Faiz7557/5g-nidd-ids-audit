"""Triase dan sign-off (05 4.5) + dependency peran."""
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request

from .. import appdb, db, ratelimit, settings
from ..schemas import Created, SignoffIn, SignoffOut, TriageIn, TriageSummary
from . import readiness as rd
from .replay import model_bs

router = APIRouter()

Role = Literal["operator", "analyst", "manager"]


def role(allowed: set[str]):
    def dep(x_role: Role = Header("manager")) -> str:  # nilai di luar enum -> 422 otomatis
        if x_role not in allowed:
            raise HTTPException(403, detail={"code": "role_forbidden", "message": {
                "id": "Peran ini tidak boleh melakukan aksi ini.", "en": "This role cannot do this action."}})
        return x_role
    return dep


def _write_limit(request: Request, s: settings.Settings) -> None:
    ratelimit.hit("write", request.client.host if request.client else "-", s.rate_write)


def _run(sql: str, args: tuple):
    c = appdb.conn()
    try:
        cur = c.execute(sql, args)
        c.commit()
        return cur
    finally:
        c.close()


@router.post("/triage", status_code=201, response_model=Created)
def triage(body: TriageIn, request: Request, who: str = Depends(role({"operator", "analyst"})),
           s: settings.Settings = Depends(settings.get)):
    _write_limit(request, s)
    bs = model_bs(body.model_id)
    if db.ro().execute("select 1 from replay_rows where id=? and bs=?", (body.row_id, bs)).fetchone() is None:
        raise HTTPException(404, detail={"code": "row_not_found", "message": {"id": "Baris tidak ditemukan.", "en": "Row not found."}})
    c = appdb.conn()
    try:
        c.execute("insert into triage(model_id,row_id,verdict,role,note,created_at) values (?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%SZ','now')) "
                  "on conflict(model_id,row_id,role) do update set verdict=excluded.verdict, note=excluded.note, created_at=excluded.created_at",
                  (body.model_id, body.row_id, body.verdict, who, body.note))
        c.commit()
        i = c.execute("select id from triage where model_id=? and row_id=? and role=?", (body.model_id, body.row_id, who)).fetchone()[0]
    finally:
        c.close()
    return Created(id=i)


def triage_summary_for(model_id: str) -> TriageSummary:
    c = appdb.conn()
    try:
        n = dict(c.execute("select verdict, count(*) from triage where model_id=? group by verdict", (model_id,)).fetchall())
        last = [dict(r) for r in c.execute("select row_id, verdict, role, created_at from triage where model_id=? "
                                           "order by created_at desc, id desc limit 10", (model_id,))]
    finally:
        c.close()
    return TriageSummary(true_alarm=n.get("true_alarm", 0), false_alarm=n.get("false_alarm", 0), unsure=n.get("unsure", 0), last=last)


@router.get("/triage/summary", response_model=TriageSummary)
def triage_summary(model_id: str):
    return triage_summary_for(model_id)


@router.post("/signoff", status_code=201, response_model=Created)
def signoff(body: SignoffIn, request: Request, who: str = Depends(role({"manager"})),
            s: settings.Settings = Depends(settings.get)):
    _write_limit(request, s)
    cfg = rd.parse_key(body.config_key)
    a = rd.assess_cfg(cfg, body.budget)
    if a is None:
        raise rd.unavailable()
    cur = _run("insert into signoffs(config_key,budget,verdict_at_signoff,decision,role,note,created_at) "
               "values (?,?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%SZ','now'))",
               (body.config_key, body.budget, a.verdict, body.decision, who, body.note))
    return Created(id=cur.lastrowid)


@router.get("/signoff", response_model=list[SignoffOut])
def signoffs(config_key: str):
    c = appdb.conn()
    try:
        return [dict(r) for r in c.execute("select decision, verdict_at_signoff, budget, note, role, created_at from signoffs "
                                           "where config_key=? order by id desc limit 10", (config_key,))]
    finally:
        c.close()
