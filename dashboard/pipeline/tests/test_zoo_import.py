import json

from pipeline import paths


def q(db, sql, *a): return db.execute(sql, a).fetchone()[0]


def test_zoo_counts_and_isolation(db):
    assert q(db, "select count(*) from runs where source='paper'") == 243
    assert q(db, "select count(*) from run_summary where source='paper'") == 79
    assert q(db, "select count(*) from runs where source='zoo'") > 1000
    assert q(db, "select count(*) from runs where model in ('lgbm','tabm')") == 0
    assert q(db, "select count(*) from run_summary z join run_summary p using(config_key) "
                 "where z.source='zoo' and p.source='paper'") == 0
    assert q(db, "select count(*) from runs where source='zoo' and config_key in "
                 "(select config_key from runs where source='paper')") == 0
    assert int(q(db, "select value from meta where key='n_runs_zoo'")) == q(db, "select count(*) from runs where source='zoo'")
    assert int(q(db, "select value from meta where key='n_runs'")) == 243
    assert q(db, "select count(*) from run_summary_class c join run_summary s using(config_key) where s.source='zoo'") > 0


def test_zoo_run_matches_file(db):
    want = None
    for f in sorted(paths.ZOO.glob("*/results_*.jsonl")):
        for line in f.read_text(encoding="utf8").splitlines():
            if line.strip() and json.loads(line)["key"] == "B|F2|P3b|0|ens|9c":
                want = json.loads(line)
    assert abs(q(db, "select macro_f1 from runs where key='B|F2|P3b|0|ens|9c' and source='zoo'") - want["macro_f1"]) < 1e-9
