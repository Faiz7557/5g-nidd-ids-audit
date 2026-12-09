from pipeline import load


def test_bs_and_blocks(mini):
    assert sorted(mini.bs.unique()) == [1, 2]
    assert mini.groupby("bs").blk.nunique().tolist() == [2, 2]


def test_grupA_is_bs1_benign_to_target(mini):
    g = mini[mini.grupA]
    assert len(g) == 10 and (g.bs == 1).all() and (g.cls == "Benign").all()


def test_time_unwraps_hour(mini):
    a, b = mini.loc[mini.StartTime.isin(["59:50.0", "00:10.0"]), "t"].tolist()[:2]
    assert abs((b - a) - 20.0) < 1e-6


def test_feats_match_notebook():
    assert len(load.F46) == 46
    assert len(load.FEATS["F3"]) == 42 and "sTtl" not in load.FEATS["F3"]
    assert load.FEATS["F1"][-2:] == ["Seq", "Offset"]
    assert load.CLASSES[2] == "ICMPFlood" and len(load.CLASSES) == 9


def test_version_b_drops_grupA(mini):
    assert len(load.version_b(mini)) == len(mini) - 10
