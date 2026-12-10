from conftest import frame, upload, wait_done


def test_sample_job_completes(client):
    r = wait_done(client, client.post("/check/sample/1?model_id=xgb-F3-bs2").json()["id"])
    assert r["status"] == "done"
    assert [c["id"] for c in r["report"]["checks"]] == [f"U{k}" for k in range(1, 9)]
    assert r["report"]["verdict"] in ("ready", "validate", "not_ready")


def test_unlabeled_has_no_verdict(client):
    data = frame(n=50).drop(columns=["Label", "Attack Type", "Attack Tool"]).to_csv(index=False).encode()
    r = wait_done(client, upload(client, data))
    assert r["report"]["metrics"] is None and r["report"]["verdict"] is None


def test_limits(client, settings_override):
    settings_override(max_upload_mb=1)
    m = {"model_id": "xgb-F3-bs2"}
    assert client.post("/check", files={"file": ("a.csv", b"x" * (2 * 2**20))}, data=m).status_code == 413
    assert client.post("/check", files={"file": ("a.txt", b"x")}, data=m).status_code == 415
    assert client.post("/check", files={"file": ("a.csv", b"x")}, data={"model_id": "nope"}).status_code == 422


def test_concurrency_and_cleanup(client, tmp_upload_dir):
    ok = frame(n=200).to_csv(index=False).encode()
    broken = b"not,a,valid,header\n1,2,3,4\n"
    ids = [upload(client, ok) for _ in range(3)] + [upload(client, broken)]
    states = [wait_done(client, i)["status"] for i in ids]
    assert states[:3] == ["done"] * 3 and states[3] == "failed"
    assert list(tmp_upload_dir.iterdir()) == []


def test_upload_rate_limit(client, settings_override):
    settings_override(rate_upload=2)
    for _ in range(2): client.post("/check/sample/1?model_id=xgb-F3-bs2")
    assert client.post("/check/sample/1?model_id=xgb-F3-bs2").status_code == 429


def test_oversize_rejected_before_handler(client, settings_override):
    settings_override(max_upload_mb=1)
    r = client.post("/check", files={"file": ("a.csv", b"x" * (2 * 2**20))}, data={"model_id": "nope"})
    assert r.status_code == 413  # handler would answer 422 for the bad model_id
