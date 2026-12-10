"""Konfigurasi dari os.environ (02 8). `.env` dibaca dengan parser kecil; python-dotenv tidak dipakai."""
import os
import tempfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DASH = Path(__file__).resolve().parents[2]


def _load_env(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


def _app_db() -> str:
    return "/data/app.db" if Path("/data").is_dir() else str(Path(tempfile.gettempdir()) / "nidd-app.db")


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = field(default="", repr=False)  # tidak pernah dicetak
    openai_model: str = "gpt-6-luna"
    openai_hourly_cap: int = 200
    cors_origins: tuple = ("http://localhost:3000",)
    nidd_db: str = str(DASH / "artifacts" / "nidd.db")
    app_db: str = ""
    models_dir: str = str(DASH / "artifacts" / "models")
    upload_dir: str = str(Path(tempfile.gettempdir()) / "nidd-uploads")
    max_upload_mb: int = 50
    max_rows: int = 300_000
    rate_upload: int = 5
    rate_ai: int = 30
    rate_write: int = 120


@lru_cache
def get() -> Settings:
    _load_env(DASH / "api" / ".env")
    e = os.environ.get
    return Settings(
        openai_api_key=e("OPENAI_API_KEY", ""),
        openai_model=e("OPENAI_MODEL") or "gpt-6-luna",
        openai_hourly_cap=int(e("OPENAI_HOURLY_CAP") or 200),
        cors_origins=tuple(o.strip() for o in (e("CORS_ORIGINS") or "http://localhost:3000").split(",") if o.strip()),
        nidd_db=e("NIDD_DB") or Settings.nidd_db,
        app_db=e("APP_DB") or _app_db(),
        models_dir=e("MODELS_DIR") or Settings.models_dir,
        upload_dir=e("UPLOAD_DIR") or Settings.upload_dir,
    )
