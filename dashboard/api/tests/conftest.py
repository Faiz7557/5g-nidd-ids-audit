import pytest
from dataclasses import replace
from fastapi.testclient import TestClient

from api.app import main, settings
from api.app.ai import client as ai_client
from api.app.schemas import AskRequest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DB", str(tmp_path / "app.db"))
    settings.get.cache_clear()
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
