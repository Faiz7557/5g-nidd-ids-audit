import json

import pytest

from pipeline import replay


@pytest.mark.data
def test_registry(built_full):
    ids = [r[0] for r in built_full.execute("select id from model_registry order by id")]
    assert ids == sorted(f"{m}-{f}-bs{b}" for m in ("dt", "xgb") for f in ("F2", "F3") for b in (1, 2))


@pytest.mark.data
def test_ttl_shortcut_reproduced(built_full):
    det = lambda i: json.loads(built_full.execute(
        "select cross_metrics from model_registry where id=?", (i,)).fetchone()[0])["det"]["SYNFlood"]
    assert det("xgb-F3-bs2") > det("xgb-F2-bs2")


@pytest.mark.data
def test_replay(built_full):
    for bs in (1, 2):
        n = built_full.execute("select count(*) from replay_rows where bs=?", (bs,)).fetchone()[0]
        assert 20000 <= n <= 30000
    assert built_full.execute("select count(*) from replay_rows where src like '10.%'").fetchone()[0] == 0
    n1 = built_full.execute("select count(*) from replay_rows where bs=1").fetchone()[0]
    assert built_full.execute("select count(*) from replay_preds where model_id='xgb-F3-bs2'").fetchone()[0] == n1


@pytest.mark.data
def test_samples(built_full):
    from pathlib import Path

    import pandas as pd

    root = Path(built_full.execute("pragma database_list").fetchone()[2]).parent
    d = pd.read_csv(root / "samples" / "sample_bs1.csv")
    assert len(d) == 5000 and d.columns[0].startswith("Unnamed")
    assert {"Seq", "Offset", "Label", "Attack Type", "Attack Tool", "SrcAddr", "Dport"} <= set(d.columns)
    assert d.SrcAddr.str.startswith("ip-").all() and len(d.columns) == 2 + 46 + 1 + 3 + 4


def test_mask_ip_stable():
    assert replay.mask_ip("10.41.150.68") == replay.mask_ip("10.41.150.68")
    assert len(replay.mask_ip("x")) == 8
