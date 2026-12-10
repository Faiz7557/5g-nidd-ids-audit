import json

import pytest

from api.app import db, ratelimit
from api.app.ai import facts
from api.app.schemas import AskRequest

if db.ro().execute("select count(*) from model_registry").fetchone()[0] == 0:
    pytest.skip("model_registry kosong", allow_module_level=True)

SIGN = {"config_key": "B|F2|P3b|xgb|9c", "budget": 10, "decision": "validate_locally", "note": "uji"}


@pytest.fixture(autouse=True)
def _reset():
    ratelimit._hits.clear()


def test_stream_paging(client):
    a = client.get("/replay/stream?model_id=xgb-F3-bs2&cursor=0&limit=500").json()
    assert a["test_bs"] == 1 and len(a["rows"]) == 500 and a["next_cursor"] == 500
    assert all(r["alarm"] == (r["pred"] != "Benign") for r in a["rows"])
    assert [r["t"] for r in a["rows"]] == sorted(r["t"] for r in a["rows"])
    assert client.get("/replay/stream?model_id=xgb-F3-bs2&limit=5000").status_code == 422
    assert client.get("/replay/stream?model_id=nope").status_code == 404


def test_triage_roles_and_upsert(client):
    row = client.get("/replay/stream?model_id=xgb-F3-bs2&limit=1").json()["rows"][0]["id"]
    body = {"model_id": "xgb-F3-bs2", "row_id": row, "verdict": "false_alarm"}
    assert client.post("/triage", json=body, headers={"X-Role": "manager"}).status_code == 403
    assert client.post("/triage", json=body, headers={"X-Role": "operator"}).status_code == 201
    client.post("/triage", json={**body, "verdict": "true_alarm"}, headers={"X-Role": "operator"})
    s = client.get("/triage/summary?model_id=xgb-F3-bs2").json()
    assert s["true_alarm"] == 1 and s["false_alarm"] == 0


def test_triage_errors(client):
    body = {"model_id": "xgb-F3-bs2", "row_id": 10**9, "verdict": "unsure"}
    assert client.post("/triage", json=body, headers={"X-Role": "analyst"}).status_code == 404
    assert client.post("/triage", json=body, headers={"X-Role": "boss"}).status_code == 422


def test_signoff_records_verdict(client):
    assert client.post("/signoff", json=SIGN, headers={"X-Role": "operator"}).status_code == 403
    assert client.post("/signoff", json=SIGN, headers={"X-Role": "manager"}).status_code == 201
    assert client.get("/signoff?config_key=B%7CF2%7CP3b%7Cxgb%7C9c").json()[0]["verdict_at_signoff"] == "not_ready"


def test_write_rate_limit(client, settings_override):
    settings_override(rate_write=3)
    for _ in range(3): client.post("/signoff", json=SIGN, headers={"X-Role": "manager"})
    assert client.post("/signoff", json=SIGN, headers={"X-Role": "manager"}).status_code == 429


def test_note_too_long(client):
    assert client.post("/signoff", json={**SIGN, "note": "x" * 501}, headers={"X-Role": "manager"}).status_code == 422


def test_summary_ttl_tradeoff(client):
    s = {m: client.get(f"/replay/summary?model_id={m}").json() for m in ("xgb-F2-bs2", "xgb-F3-bs2")}
    syn = {m: next(c for c in v["per_class"] if c["cls"] == "SYNFlood") for m, v in s.items()}
    assert syn["xgb-F2-bs2"]["missed"] > syn["xgb-F3-bs2"]["missed"]
    assert s["xgb-F2-bs2"]["duration_s"] > 0 and s["xgb-F2-bs2"]["alarms"] >= s["xgb-F2-bs2"]["false_alarms"]
    assert client.get("/replay/summary?model_id=nope").status_code == 404


def test_replay_facts_small():
    f = facts.build(AskRequest(page="replay", model_id="xgb-F3-bs2", lang="id"))
    assert f["replay"]["alarms"] and len(json.dumps(f)) <= 4096
