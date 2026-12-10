import json
from pathlib import Path

from fastapi import APIRouter, Depends

from .. import appdb, db, readiness, settings
from ..schemas import Health, Meta

router = APIRouter()


def _rows(table: str) -> list[dict]:
    return [dict(r) for r in db.ro().execute(f"select * from {table}")]  # nama tabel konstanta, bukan input


@router.get("/health", response_model=Health)
def health(s: settings.Settings = Depends(settings.get)):
    m = db.meta()
    return Health(
        status="ok", built_at=m["built_at"], schema_version=m["schema_version"],
        ai="openai" if s.openai_api_key else "template",
        models_loaded=len(list(Path(s.models_dir).glob("*.joblib"))) if Path(s.models_dir).is_dir() else 0,
        app_db="persistent" if appdb.persistent() else "ephemeral")


@router.get("/meta", response_model=Meta)
def meta():
    m = db.meta()
    rates = {}
    if all(f"benign_flows_per_hour_B_bs{b}" in m for b in (1, 2)):
        rates["B"] = {f"bs{b}": {"records_per_hour": float(m[f"benign_records_per_hour_B_bs{b}"]),
                                 "flows_per_hour": float(m[f"benign_flows_per_hour_B_bs{b}"])} for b in (1, 2)}
    fsets = _rows("feature_sets")
    for f in fsets:
        f["features"] = json.loads(f["features"])
    return Meta(
        built_at=m["built_at"], source_sha256=m["source_sha256"],
        capture_hours={f"bs{b}": float(m[f"capture_hours_bs{b}"]) for b in (1, 2) if f"capture_hours_bs{b}" in m},
        rates=rates, rates_source=m.get("rates_source"),
        thresholds=readiness.THRESHOLDS, thresholds_calibrated=False,
        classes=_rows("classes"), feature_sets=fsets, data_versions=_rows("data_versions"),
        counts={"runs": int(m["n_runs"]), "configs": int(m["n_configs"]),
                "zoo_runs": int(m.get("n_runs_zoo", 0)), "zoo_configs": int(m.get("n_configs_zoo", 0))},
        dataset={"doi": m["dataset_doi"], "license": m["dataset_license"]})
