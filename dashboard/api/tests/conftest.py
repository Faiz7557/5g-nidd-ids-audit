import pytest
from dataclasses import replace
from fastapi.testclient import TestClient

from api.app import main, settings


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
    def _set(**kw):
        main.app.dependency_overrides[settings.get] = lambda: replace(settings.get(), **kw)
    yield _set
    main.app.dependency_overrides.clear()
