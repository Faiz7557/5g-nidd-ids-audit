import urllib.parse


def test_illusion(client):
    steps = client.get("/illusion").json()["steps"]
    assert [x["id"] for x in steps] == ["reported", "leak", "labels", "clean", "site", "ttl"]
    s = {x["id"]: x for x in steps}
    assert s["reported"]["source"] == "reference" and round(s["reported"]["after"]["value"], 4) == 0.9948
    assert round(s["leak"]["after"]["value"], 4) == 0.9812
    assert round(s["labels"]["before"]["value"], 4) == 0.7685 and round(s["labels"]["after"]["value"], 4) == 0.7653
    assert round(s["clean"]["after"]["value"], 4) == 0.9964 and round(s["site"]["after"]["value"], 4) == 0.9023
    assert round(s["ttl"]["before"]["value"], 4) == 0.4009 and round(s["ttl"]["after"]["value"], 4) == 0.9996
    assert all(x["note"] for x in steps)
    assert [round(e["value"], 2) for e in s["ttl"]["extra"]] == [0.46, 9.36]   # 05 §4.3
    assert [round(e["value"], 4) for e in s["clean"]["extra"]] == [0.9961, 0.9934, 0.9715]
    assert not any(c in str(steps) for c in "\u2014\u2013")


def test_run_detail_url_encoded(client):
    key = client.get("/evidence/configs?scen=P3b&data=B&feat=F1&model=xgb").json()[0]["rep0_key"]
    r = client.get("/evidence/runs/" + urllib.parse.quote(key, safe="")).json()
    assert r["run"]["key"] == key and len(r["classes"]) == 9 and len(r["seeds"]) == r["summary"]["runs"]


def test_configs_and_missing_run(client):
    assert len(client.get("/evidence/configs").json()) == 79
    assert client.get("/evidence/configs?exp=E5").json()
    assert client.get("/evidence/runs/nope").status_code == 404


def test_findings(client):
    assert [f["id"] for f in client.get("/audit/findings").json()] == [f"F{i}" for i in range(1, 9)]
    assert len(client.get("/audit/pitfalls").json()) == 6
    assert [p["n"] for p in client.get("/audit/protocol").json()] == [1, 2, 3, 4, 5, 6]
    assert len(client.get("/audit/datasheet").json()) == 7


def test_models_registry(client):
    ids = sorted(m["id"] for m in client.get("/models").json())
    assert ids == sorted(f"{m}-{f}-bs{b}" for m in ("dt", "xgb") for f in ("F2", "F3") for b in (1, 2))  # Task 5
    assert client.get("/models/xgb-F3-bs2").status_code == 200
    assert client.get("/models/svm-F2-bs1").status_code == 404


def test_zoo_source(client):
    paper = client.get("/evidence/configs").json()
    assert len(paper) == 79 and {r["source"] for r in paper} == {"paper"}
    zoo = client.get("/evidence/configs?source=zoo").json()
    assert any(r["model"] == "resnet" for r in zoo) and {r["source"] for r in zoo} == {"zoo"}
    assert len(client.get("/evidence/configs?source=all").json()) == len(paper) + len(zoo)
    assert client.get("/evidence/configs?source=x").status_code == 422
    assert client.get(f"/evidence/runs/{zoo[0]['rep0_key']}").status_code == 200
    assert all(r["min_det"] is None or r["min_det"]["cls"] != "Benign" for r in paper + zoo)
    assert any(r["min_det"] for r in paper)


def test_weaknesses_carry_evasion(client):
    mid = client.get("/models").json()[0]["id"]
    w = " ".join(x["en"] for x in client.get(f"/models/{mid}").json()["weaknesses"])
    assert "evaded" in w and "after a flow has ended" in w
