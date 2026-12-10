def q(db, sql, *a): return db.execute(sql, a).fetchone()[0]

def test_counts(db):
    assert q(db, "select count(*) from runs where source='paper'") == 243
    assert q(db, "select count(*) from run_summary where source='paper'") == 79
    assert q(db, "select count(*) from confusions") == 29

def test_headline_numbers(db):
    f1 = lambda k: round(q(db, "select macro_f1 from run_summary where config_key=?", k), 4)
    assert f1("B|F2|P1|xgb|9c") == 0.9964
    assert f1("B|F2|P3b|xgb|9c") == 0.9023
    assert f1("B|F2|P3b|dt|9c") == 0.9683
    assert f1("B|F2|P3b|rf|9c") == 0.9586
    assert round(q(db, "select acc from run_summary where config_key='A|F0|P1|dt|9c'"), 4) == 0.9812
    det = lambda k: round(q(db, "select det from run_summary_class where config_key=? and cls='SYNFlood'", k), 4)
    assert det("B|F2|P3b|xgb|bin") == 0.4009
    assert det("B|F3|P3b|xgb|bin") == 0.9996
    # angka paper v2
    assert round(q(db, "select flow_macro_f1 from run_summary where config_key='B|F2|P3b|xgb|9c'"), 4) == 0.8359
    assert round(q(db, "select flow_rec from run_summary_class where config_key='B|F2|P3b|xgb|9c' and cls='SYNFlood'"), 4) == 0.0337
    assert round(q(db, "select macro_f1_noicmp from run_summary where config_key='B|F2|P2flow|xgb|9c'"), 4) == 0.9934
    flow_fpr = lambda k: q(db, "select flow_fpr from run_summary where config_key=?", k)
    assert flow_fpr("B|F3|P3b|xgb|bin") > 10 * flow_fpr("B|F2|P3b|xgb|bin")   # TTL dua sisi

def test_xgb_lowest_every_seed(db):
    per_rep = lambda m: [r[0] for r in db.execute(
        "select macro_f1 from runs where config_key=? order by rep", (f"B|F2|P3b|{m}|9c",))]
    assert all(x < min(d, r) for x, d, r in zip(per_rep("xgb"), per_rep("dt"), per_rep("rf")))

def test_nan_becomes_null(db):
    assert q(db, "select count(*) from runs where target='bin' and macro_f1_noicmp is null") > 0
    assert q(db, "select count(*) from run_class where rec != rec") == 0

def test_meta(db):
    assert q(db, "select value from meta where key='n_runs'") == "243"
