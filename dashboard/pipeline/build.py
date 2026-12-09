"""python -m pipeline.build [--skip-models] [--out PATH]"""
import argparse
import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from . import audit_seed, load, paths, rates
from .results_import import create_schema, import_results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-models", action="store_true")  # tahap model ditambah Task 4
    ap.add_argument("--out", type=Path, default=paths.ARTIFACTS / "nidd.db")
    a = ap.parse_args(argv)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_name(a.out.name + ".tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    create_schema(con)
    import_results(con, paths.KAGGLE)
    audit_seed.seed(con)
    meta = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_sha256": hashlib.sha256((paths.KAGGLE / "results.jsonl").read_bytes()).hexdigest(),
        "schema_version": "1",
        "n_runs": str(con.execute("select count(*) from runs").fetchone()[0]),
        "n_configs": str(con.execute("select count(*) from run_summary").fetchone()[0]),
        "dataset_doi": "10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361",
        "dataset_license": "CC BY 4.0",
    }
    con.executemany("INSERT INTO meta VALUES (?,?)", meta.items())
    if paths.has_raw():
        rates.write(con, rates.compute(load.read_official(paths.RAW_CSV)), "computed")
    else:
        rates.write(con, rates.FALLBACK, "fallback")
    con.commit()
    con.close()
    os.replace(tmp, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
