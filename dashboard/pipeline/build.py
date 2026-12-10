"""python -m pipeline.build [--skip-models] [--out PATH]"""
import argparse
import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from . import audit_seed, zoo_import, live_models, load, paths, rates, replay, samples
from .results_import import create_schema, import_results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-models", action="store_true")  # lewati tahap 4-6
    ap.add_argument("--out", type=Path, default=paths.ARTIFACTS / "nidd.db")
    a = ap.parse_args(argv)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_name(a.out.name + ".tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    create_schema(con)
    import_results(con, paths.KAGGLE)
    audit_seed.seed(con)
    zoo_import.import_zoo(con, paths.ZOO)
    meta = {
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_sha256": hashlib.sha256((paths.KAGGLE / "results.jsonl").read_bytes()).hexdigest(),
        "schema_version": "1",
        "n_runs": str(con.execute("select count(*) from runs where source='paper'").fetchone()[0]),
        "n_configs": str(con.execute("select count(*) from run_summary where source='paper'").fetchone()[0]),
        "n_runs_zoo": str(con.execute("select count(*) from runs where source='zoo'").fetchone()[0]),
        "n_configs_zoo": str(con.execute("select count(*) from run_summary where source='zoo'").fetchone()[0]),
        "zoo_sha256": zoo_import.zoo_sha256(paths.ZOO),
        "dataset_doi": "10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361",
        "dataset_license": "CC BY 4.0",
    }
    con.executemany("INSERT INTO meta VALUES (?,?)", meta.items())
    if paths.has_raw():
        df = load.read_official(paths.RAW_CSV)
        rates.write(con, rates.compute(df), "computed")
        if not a.skip_models:
            df_b = load.version_b(df)
            mdir = a.out.parent / "models"
            live_models.train_all(df_b, con, mdir)
            replay.build(con, df_b, mdir, df_all=df)
            samples.write(df_b, a.out.parent / "samples")
    else:
        rates.write(con, rates.FALLBACK, "fallback")
    if a.skip_models and a.out.exists():  # pertahankan model live dan replay dari build penuh sebelumnya
        con.commit()
        con.execute("ATTACH DATABASE ? AS old", (str(a.out),))
        for t in ("model_registry", "replay_rows", "replay_preds"):
            con.execute(f"INSERT INTO {t} SELECT * FROM old.{t}")
        con.commit()
        con.execute("DETACH DATABASE old")
    con.commit()
    con.close()
    os.replace(tmp, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
