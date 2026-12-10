"""Impor model zoo (results/model_zoo/*/results_*.jsonl) sebagai source='zoo' (05 §2.2)."""
import hashlib
import json
import sqlite3
from pathlib import Path

from .results_import import _config_key, insert_runs

_DROP = {"lgbm", "tabm"}


def zoo_files(zoo_dir: Path) -> list[Path]:
    return sorted(zoo_dir.glob("*/results_*.jsonl"))


def zoo_sha256(zoo_dir: Path) -> str:
    h = hashlib.sha256()
    for f in zoo_files(zoo_dir):
        h.update(f.read_bytes())
    return h.hexdigest()


def import_zoo(con: sqlite3.Connection, zoo_dir: Path) -> int:
    """Return jumlah run zoo. Key ganda: file terakhir menang; config milik paper dibuang."""
    paper = {r[0] for r in con.execute("select config_key from runs")}
    by_key = {}
    for f in zoo_files(zoo_dir):
        for line in f.read_text(encoding="utf8").splitlines():
            if line.strip():
                # NaN literal diterima json.loads; _clean mengubahnya jadi NULL
                r = json.loads(line)
                by_key[r["key"]] = r
    rows = [r for r in by_key.values() if r["model"] not in _DROP and _config_key(r) not in paper]
    insert_runs(con, rows, "zoo")
    con.commit()
    return len(rows)
