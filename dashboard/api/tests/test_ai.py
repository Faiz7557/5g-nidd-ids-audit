import json

import pytest

from api.app import appdb, ratelimit
from api.app.ai import facts, guard, templates
from api.app.routers import ai as ai_router

REF = {"model": "xgb", "feat": "F2", "data": "B", "train_bs": 2, "target": "9c"}


@pytest.fixture(autouse=True)
def _reset():
    ratelimit._hits.clear()
    ai_router._cache.clear()


def ask(client, page="readiness", **kw):
    return client.post("/ai/ask", json={"page": page, "lang": "id", **kw})


def test_template_without_key(client, no_key):
    r = ask(client, cfg=REF).json()
    assert r["source"] == "template" and r["reason"] == "no_key" and "Tidak siap" in r["answer"] and r["facts"]


def test_guard_rejects_invented_number(client, fake_openai):
    fake_openai("Skornya 0,95 di lokasi baru.")
    r = ask(client, cfg=REF).json()
    assert r["source"] == "template" and r["reason"] == "guard"


def test_guard_accepts_fact_number(client, fake_openai):
    fake_openai("Skor turun dari 0,9964 ke 0,9023 saat pindah lokasi.")
    assert ask(client, cfg=REF).json()["source"] == "openai"


def test_cap(client, fake_openai, settings_override):
    settings_override(openai_hourly_cap=1)
    fake_openai("Tidak siap.")
    client.post("/ai/ask", json={"page": "trust", "lang": "en"})
    assert client.post("/ai/ask", json={"page": "illusion", "lang": "en"}).json()["reason"] == "cap"


def test_validation(client):
    assert ask(client, question="x" * 501).status_code == 422
    assert ask(client, "hack").status_code == 422
    assert ask(client, cfg={**REF, "model": "svm"}).status_code == 422


def test_unknown_ids_do_not_error(client, no_key):
    for kw in ({"page": "evidence", "run_key": "nope"}, {"page": "check", "check_id": "x"}, {"page": "model", "model_id": "x"}):
        assert ask(client, **kw).json()["source"] == "template"


@pytest.mark.parametrize("page", ["readiness", "illusion", "trust", "replay", "evidence", "check", "model"])
def test_facts_small(page, sample_req):
    f = facts.build(sample_req(page))
    assert len(json.dumps(f)) <= 4096
    assert templates.answer(page, f, "id") and templates.answer(page, f, "en")


def test_guard_formats():
    f = {"a": 0.9023, "n": 281529, "p": 0.9812}
    assert guard.numbers_ok("0,9023 dan 0.9023", f) and guard.numbers_ok("281.529 record", f)
    assert guard.numbers_ok("98,12% tertangkap", f) and guard.numbers_ok("BS1 dan BS2, 3 kelas", f)
    assert not guard.numbers_ok("0,91", f) and not guard.numbers_ok("12", f)


def test_log_has_no_question_text(client, no_key):
    ask(client, "trust", question="rahasia saya")
    c = appdb.conn()
    try:
        rows = str([tuple(r) for r in c.execute("select * from ai_log")])
    finally:
        c.close()
    assert "rahasia" not in rows and "trust" in rows
