import sqlite3

import pytest

from api.app import db


def test_health(client):
    r = client.get("/health").json()
    assert r["status"] == "ok" and r["ai"] in ("openai", "template") and r["schema_version"] == "1"


def test_health_ai_follows_key(client, settings_override):
    settings_override(openai_api_key="")
    assert client.get("/health").json()["ai"] == "template"
    settings_override(openai_api_key="x")
    assert client.get("/health").json()["ai"] == "openai"


def test_meta(client):
    m = client.get("/meta").json()
    assert (m["counts"]["runs"], m["counts"]["configs"]) == (243, 79)
    assert m["counts"]["zoo_runs"] > 1000 and m["counts"]["zoo_configs"] > 0
    assert len(m["classes"]) == 9 and m["dataset"]["license"] == "CC BY 4.0"
    assert m["rates"]["B"]["bs1"]["flows_per_hour"] > 0 and "A" not in m["rates"]
    assert m["thresholds_calibrated"] is False


def test_db_is_readonly():
    with pytest.raises(sqlite3.OperationalError):
        db.ro().execute("create table x(a)")


def test_cors(client):
    r = client.options("/health", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_error_shape(client):
    e = client.get("/nope").json()["error"]
    assert set(e["message"]) == {"id", "en"}
