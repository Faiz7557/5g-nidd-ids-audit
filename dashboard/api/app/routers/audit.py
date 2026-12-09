"""Audit data (05 4.4): temuan, pitfall, protokol, datasheet. Isi ditulis pipeline/audit_seed.py."""
import json

from fastapi import APIRouter

from .. import db
from ..schemas import DatasheetSection, Finding, Pitfall, ProtocolStep

router = APIRouter(prefix="/audit")


def _bi(r, k: str) -> dict:
    return {"id": r[f"{k}_id"], "en": r[f"{k}_en"]}


@router.get("/findings", response_model=list[Finding])
def findings():
    return [dict(id=r["id"], ord=r["ord"], title=_bi(r, "title"), found=_bi(r, "found"), breaks=_bi(r, "breaks"),
                 did=_bi(r, "did"), metric={"label": _bi(r, "metric_label"), "value": r["metric_value"], "unit": r["metric_unit"]},
                 gate=r["gate"], run_key=r["run_key"], source_path=r["source_path"])
            for r in db.ro().execute("select * from audit_findings order by ord")]


@router.get("/pitfalls", response_model=list[Pitfall])
def pitfalls():
    return [dict(id=r["id"], name={"id": r["name_id"], "en": r["name_en"]}, ref=r["ref"], gate=r["gate"],
                 status=r["status"], note=_bi(r, "note")) for r in db.ro().execute("select * from pitfalls order by id")]


@router.get("/protocol", response_model=list[ProtocolStep])
def protocol():
    return [dict(n=r["n"], title=_bi(r, "title"), body=_bi(r, "body"), enforced_by=json.loads(r["enforced_by"]))
            for r in db.ro().execute("select * from protocol_steps order by n")]


@router.get("/datasheet", response_model=list[DatasheetSection])
def datasheet():
    return [dict(section=r["section"], body=_bi(r, "body")) for r in db.ro().execute("select * from datasheet order by ord")]
