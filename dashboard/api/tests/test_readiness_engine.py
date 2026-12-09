from dataclasses import replace

import pytest

from api.app.readiness import JUDGED, Cfg, Evidence, Metrics, Rates, assess

ALL = (*JUDGED, "ICMPFlood")


@pytest.fixture
def ev_ref():
    det = {c: 0.99 for c in JUDGED} | {"SYNFlood": 0.4114, "ICMPFlood": 1.0}
    cross = Metrics(0.9023, 0.8359, 0.0002, 0.0002, det, dict(det), {c: None for c in ALL}, {c: 1000 for c in ALL})
    cross.rec["SYNFlood"], cross.flow_rec["SYNFlood"], cross.n["SYNFlood"] = 0.1344, 0.0337, 4792
    lab = Metrics(0.9964, None, 0.0, 0.0, {}, {}, {}, {})
    return Evidence(cross, lab, feat_has_position=False, feat_has_ttl=True)


@pytest.fixture
def ev_clean():
    det = {c: 0.99 for c in JUDGED} | {"ICMPFlood": 0.0}
    cross = Metrics(0.95, 0.95, 0.0, 0.0, det, dict(det), {c: None for c in ALL}, {c: 1000 for c in ALL})
    lab = Metrics(0.95, 0.95, 0.0, 0.0, {}, {}, {}, {})
    return Evidence(cross, lab, feat_has_position=False, feat_has_ttl=False)


def test_reference_case(ev_ref):
    a = assess(Cfg("xgb", "F2", "B", 2, "9c"), ev_ref, Rates(28637, 1832), 10)
    g = {x.id: x for x in a.gates}
    assert [g[k].status for k in ("G1", "G2", "G3", "G4", "G5")] == ["pass", "pass", "warn", "fail", "fail"]
    assert abs(g["G3"].value - 0.0664) < 1e-4 and abs(g["G4"].value - 0.0941) < 1e-4
    assert a.verdict == "not_ready" and a.reasons[0]["ref"] == "G4"
    assert a.headline["id"].startswith("Tidak siap.") and "BS2" in a.headline["id"] and "BS1" in a.headline["id"]
    assert a.headline["en"].startswith("Not ready.") and "< 1" in a.headline["id"]


def test_data_a_has_no_alarm_rate(ev_ref):
    a = assess(Cfg("xgb", "F2", "A", 2, "9c"), ev_ref, None, 10)
    assert a.kpis["false_alarms_per_hour_flow"] is None and a.verdict == "not_ready"
    assert "tidak dihitung" in a.headline["id"]


def test_na_gate_blocks_ready(ev_clean):  # aturan gate N/A (02 5.4 butir 2)
    a = assess(Cfg("xgb", "F3", "B", 2, "bin"), replace(ev_clean, lab=None), Rates(1, 1))
    assert a.verdict == "validate" and a.reasons[-1]["ref"] == "G4"


def test_position_and_labels_fail(ev_ref):
    gates = lambda c, e: {x.id: x.status for x in assess(c, e, Rates(1, 1)).gates}
    assert gates(Cfg("xgb", "F1", "B", 2, "9c"), replace(ev_ref, feat_has_position=True))["G1"] == "fail"
    assert gates(Cfg("xgb", "F2", "A", 2, "9c"), ev_ref)["G2"] == "fail"


def test_no_ttl_passes_g5(ev_ref):
    a = assess(Cfg("xgb", "F3", "B", 2, "9c"), replace(ev_ref, feat_has_ttl=False), Rates(1, 1))
    assert {x.id: x.status for x in a.gates}["G5"] == "pass"


def test_icmp_never_decides(ev_clean):
    a = assess(Cfg("xgb", "F3", "B", 2, "9c"), ev_clean, Rates(1, 1))
    assert a.verdict == "ready"
    assert next(c for c in a.classes if c.cls == "ICMPFlood").status == "insufficient"


def test_alarm_budget(ev_clean):
    hot = replace(ev_clean, cross=replace(ev_clean.cross, flow_fpr=0.01))  # x 1500 flow/jam = 15 alarm/jam
    assert assess(Cfg("xgb", "F3", "B", 2, "9c"), hot, Rates(1, 1500), 10).verdict == "validate"
    assert assess(Cfg("xgb", "F3", "B", 2, "9c"), hot, Rates(1, 1500), 1).verdict == "not_ready"


def test_missing_lab_is_na(ev_clean):
    a = assess(Cfg("rf", "F2", "B", 2, "9c"), replace(ev_clean, lab=None), Rates(1, 1))
    assert {x.id: x.status for x in a.gates}["G4"] == "na" and a.kpis["gates_total"] == 4


def test_class_thresholds(ev_clean):
    low = replace(ev_clean, cross=replace(ev_clean.cross, det={**ev_clean.cross.det, "SYNFlood": 0.7}))
    assert assess(Cfg("xgb", "F3", "B", 2, "9c"), low, Rates(1, 1)).verdict == "validate"
