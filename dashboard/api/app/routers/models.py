"""Registri model live (05 4.4). Kosong bila pipeline dibangun dengan --skip-models."""
import json

from fastapi import APIRouter, HTTPException

from .. import db
from ..schemas import ModelDetail, ModelEntry

router = APIRouter(prefix="/models")

_INTENDED = {"id": "Demonstrasi replay dan cek data pada data B; model dilatih ulang dengan seed 0.",
             "en": "Demonstrating replay and data checks on data B; the model is retrained with seed 0."}
_NOT = {"id": "Bukan untuk dipasang di jaringan operator tanpa validasi lokal.",
        "en": "Not for deployment on an operator network without local validation."}
_WEAK = [{"id": "Hanya dua base station, sehingga BS lain juga berarti sesi, hari, dan penyerang berbeda.",
          "en": "Only two base stations, so the other BS also means a different session, day, and attacker."},
         {"id": "ICMP Flood hanya dua flow, tidak bisa dinilai.", "en": "ICMP Flood is only two flows and cannot be judged."},
         {"id": "Efek TTL ini khas XGBoost. Tanpa TTL, lebih banyak SYN Flood tertangkap, tetapi alarm palsu bertambah.",
          "en": "The TTL effect is specific to XGBoost. Without TTL, more SYN Floods are caught, but false alarms rise."},
         {"id": "TTL dan port bisa diatur penyerang, sehingga model yang bersandar pada keduanya bisa dikelabui (evasion).",
          "en": "TTL and ports can be set by an attacker, so a model that leans on them can be evaded (evasion)."},
         {"id": "Trafik Benign didominasi satu aliran.", "en": "Benign traffic is dominated by one stream."},
         {"id": "Skor per flow baru ada setelah flow selesai.", "en": "The per-flow score only exists after a flow has ended."}]


def _entry(r) -> dict:
    d = {k: r[k] for k in r.keys() if k != "path"}
    d["params"], d["cross_metrics"] = json.loads(d["params"]), json.loads(d["cross_metrics"])
    return d


@router.get("", response_model=list[ModelEntry])
def models():
    return [_entry(r) for r in db.ro().execute("select * from model_registry order by id")]


@router.get("/{id}", response_model=ModelDetail)
def model_detail(id: str):
    r = db.ro().execute("select * from model_registry where id=?", (id,)).fetchone()
    if r is None:
        raise HTTPException(404, detail={"code": "model_not_found", "message": {"id": "Model tidak ditemukan.", "en": "Model not found."}})
    k, con = r["kaggle_config_key"], db.ro()
    summary = k and con.execute("select * from run_summary where config_key=?", (k,)).fetchone()
    classes = k and con.execute("select * from run_summary_class where config_key=? order by cls", (k,)).fetchall()
    return ModelDetail(model=_entry(r), kaggle=summary and {**dict(summary), "exps": json.loads(summary["exps"])},
                       kaggle_classes=[dict(c) for c in classes or []], weaknesses=_WEAK,
                       intended_use=_INTENDED, not_intended=_NOT)
