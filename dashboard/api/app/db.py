"""nidd.db read-only (05 1): URI mode=ro, satu koneksi per thread."""
import sqlite3
import threading
from pathlib import Path

from . import settings

_local = threading.local()


def ro() -> sqlite3.Connection:
    path = settings.get().nidd_db
    if getattr(_local, "path", None) != path:
        c = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
        c.row_factory = sqlite3.Row
        _local.conn, _local.path = c, path
    return _local.conn


def meta() -> dict[str, str]:
    return {r["key"]: r["value"] for r in ro().execute("select key, value from meta")}
