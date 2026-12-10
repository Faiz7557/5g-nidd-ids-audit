import time
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.app import main, ratelimit, settings
from api.app.ai import client as ai_client
from api.app.schemas import AskRequest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DB", str(tmp_path / "app.db"))
    settings.get.cache_clear()
    ratelimit._hits.clear()  # bucket rate limit global proses; tiap tes mulai dari nol
    with TestClient(main.app) as c:
        yield c
    main.app.dependency_overrides.clear()
    settings.get.cache_clear()


@pytest.fixture
def settings_override():
    kw = {}

    def _set(**k):
        kw.update(k)  # akumulatif: beberapa fixture boleh menimpa bidang berbeda
        main.app.dependency_overrides[settings.get] = lambda: replace(settings.get(), **kw)
    yield _set
    main.app.dependency_overrides.clear()


@pytest.fixture
def no_key(settings_override):
    settings_override(openai_api_key="")


@pytest.fixture
def fake_openai(monkeypatch, settings_override):
    """OpenAI tidak pernah dipanggil sungguhan: `client.ask` diganti dan key palsu dipasang."""
    def _fake(text):
        settings_override(openai_api_key="test-key")
        monkeypatch.setattr(ai_client, "ask", lambda system, user: (text, {"reason": None, "tokens_in": 1, "tokens_out": 1}))
    return _fake


@pytest.fixture
def sample_req():
    ref = {"model": "xgb", "feat": "F2", "data": "B", "train_bs": 2, "target": "9c"}
    extra = {"readiness": {"cfg": ref}, "evidence": {"run_key": "B|F2|P3b|0|xgb|9c"}}
    return lambda page: AskRequest(page=page, lang="id", **extra.get(page, {}))


def frame(n=100, drop=None, flows=..., cls=None) -> pd.DataFrame:
    """Data sintetis valid: 46 fitur (teks), label, dan 5-tuple. flows=None: tanpa 5-tuple; default: satu baris per flow."""
    from pipeline.load import CAT, CLASSES, F46
    rng = np.random.default_rng(0)
    d = {c: rng.random(n).round(6).astype(str) for c in F46}
    d.update(Proto=["tcp"] * n, State=["REQ"] * n, Cause=["Start"] * n, sDSb=["cs0"] * n, dDSb=["cs0"] * n)
    assert all(c in d for c in CAT)
    cls = cls or [CLASSES[i % len(CLASSES)] for i in range(n)]
    d.update({"Label": ["Benign" if c == "Benign" else "Malicious" for c in cls], "Attack Type": cls, "Attack Tool": ["x"] * n})
    if flows is not None:
        f = np.arange(n) % (n if flows is ... else flows)
        d.update(SrcAddr=[f"ip-{k}" for k in f], DstAddr=["ip-dst"] * n, Sport=[str(1000 + k) for k in f], Dport=["80"] * n)
    df = pd.DataFrame(d)
    return df.drop(columns=drop) if drop else df


def upload(client, data: bytes, model_id="xgb-F3-bs2") -> str:
    r = client.post("/check", files={"file": ("t.csv", data)}, data={"model_id": model_id})
    assert r.status_code == 202, r.text
    return r.json()["id"]


def wait_done(client, id, timeout=120) -> dict:
    end = time.time() + timeout
    while time.time() < end:
        r = client.get(f"/check/{id}").json()
        if r["status"] in ("done", "failed"):
            return r
        time.sleep(0.1)
    raise AssertionError("job tidak selesai")


@pytest.fixture
def tmp_upload_dir(tmp_path, monkeypatch):
    d = tmp_path / "uploads"
    monkeypatch.setenv("UPLOAD_DIR", str(d))
    settings.get.cache_clear()
    yield d
    settings.get.cache_clear()
