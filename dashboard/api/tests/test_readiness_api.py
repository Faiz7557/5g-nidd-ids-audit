import pytest


def test_all(client):
    r = client.get("/readiness/all?budget=10").json()
    assert len(r["items"]) == 120 and sum(i["available"] for i in r["items"]) == 34
    assert r["default"] == {"model": "xgb", "feat": "F2", "data": "B", "train_bs": 2, "target": "9c"}
    assert r["counts"] == {"ready": 0, "validate": 11, "not_ready": 23}      # 02 5.5


def test_reference(client):                     # = fig_niddgate_ui paper
    a = client.get("/readiness?model=xgb&feat=F2&data=B&train_bs=2&target=9c&budget=10").json()
    assert a["verdict"] == "not_ready" and a["cross_key"] == "B|F2|P3b|xgb|9c"
    assert a["kpis"]["false_alarms_per_hour_flow"] == pytest.approx(
        a["raw"]["cross"]["flow_fpr"] * a["raw"]["rates"]["flows_per_hour"])
    assert a["kpis"]["false_alarms_per_hour_flow"] < 1 and round(a["kpis"]["caught_in_10"], 1) == 9.2
    syn = next(c for c in a["classes"] if c["cls"] == "SYNFlood")
    assert round(syn["flow_rec"], 4) == 0.0337
    assert len(a["alternatives"]) == 3 and a["cross_key"] not in a["alternatives"]
    assert {g["id"]: g["evidence"]["finding"] for g in a["gates"]} == {"G1": "F1", "G2": "F2", "G3": "F5", "G4": "F4", "G5": "F8"}


def test_data_a_alarm_null(client):
    a = client.get("/readiness?model=xgb&feat=F2&data=A&train_bs=2&target=9c").json()
    assert a["kpis"]["false_alarms_per_hour_flow"] is None and a["raw"]["rates"] is None


def test_unavailable(client):
    r = client.get("/readiness?model=dt&feat=F3&data=B&train_bs=2&target=9c")
    assert r.status_code == 404 and r.json()["error"]["code"] == "config_unavailable"


def test_bad_params(client):
    assert client.get("/readiness?model=svm&feat=F2&data=B&train_bs=2&target=9c").status_code == 422
    assert client.get("/readiness/all?budget=-5").status_code == 422


def test_report_download(client):
    r = client.get("/readiness/report?model=xgb&feat=F2&data=B&train_bs=2&target=9c")
    assert r.headers["content-disposition"] == 'attachment; filename="nidd-gate-B_F2_P3b_xgb_9c.json"'
    assert r.json()["meta"]["source_sha256"] and r.json()["verdict"] == "not_ready"


def test_zoo_never_reaches_readiness():
    from api.app.routers.readiness import _metrics
    from api.app import db
    zoo = db.ro().execute("select config_key from run_summary where source='zoo' limit 1").fetchone()[0]
    assert _metrics(zoo) is None
