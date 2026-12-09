"""NFR-09: 16 baris Tabel 5.1 paper (02 5.6), disalin sebagai data, bukan diimpor dari paper/."""
import pytest

PAPER = [  # (model, feat, data, train_bs, "G1..G5", worst_cls, worst_det, alarms_or_None, verdict)
    ("xgb", "F1", "A", 1, "ffpnf", "UDPFlood", 0.6401, None, "not_ready"),
    ("xgb", "F1", "A", 2, "ffwnf", "SYNFlood", 0.4009, None, "not_ready"),
    ("xgb", "F2", "A", 1, "pfwff", "UDPFlood", 0.0000, None, "not_ready"),
    ("xgb", "F2", "A", 2, "pfwff", "SYNFlood", 0.4114, None, "not_ready"),
    ("dt", "F2", "B", 1, "pppww", "UDPScan", 0.9999, 24.7, "validate"),
    ("dt", "F2", "B", 2, "pppww", "SlowrateDoS", 0.9943, 4.3, "validate"),
    ("rf", "F2", "B", 1, "pppnw", "HTTPFlood", 0.9999, 0.9, "validate"),
    ("rf", "F2", "B", 2, "pppnw", "UDPFlood", 0.9121, 0.6, "validate"),
    ("xgb", "F2", "B", 1, "ppwpw", "HTTPFlood", 1.0000, 1.4, "validate"),
    ("xgb", "F2", "B", 2, "ppwff", "SYNFlood", 0.4114, 0.3, "not_ready"),
    ("xgb", "F1", "B", 1, "fpwnw", "UDPScan", 0.9999, 1.4, "not_ready"),
    ("xgb", "F1", "B", 2, "fppnf", "SYNFlood", 0.4009, 0.3, "not_ready"),
    ("xgb", "F3", "B", 1, "ppwnp", "HTTPFlood", 0.9990, 3.4, "validate"),
    ("xgb", "F3", "B", 2, "ppwnp", "SlowrateDoS", 0.9943, 8.7, "validate"),
    ("xgb", "Fsrc", "B", 1, "ppwpw", "HTTPFlood", 0.9994, 18.2, "validate"),
    ("xgb", "Fsrc", "B", 2, "pppff", "SYNFlood", 0.4109, 3.5, "not_ready"),
]
CODE = {"p": "pass", "w": "warn", "f": "fail", "n": "na"}


@pytest.mark.parametrize("m,f,d,tb,gates,wc,wd,alarms,verdict", PAPER)
def test_matches_paper_table_5_1(client, m, f, d, tb, gates, wc, wd, alarms, verdict):
    a = client.get(f"/readiness?model={m}&feat={f}&data={d}&train_bs={tb}&target=9c&budget=10").json()
    assert [g["status"] for g in sorted(a["gates"], key=lambda g: g["id"])] == [CODE[c] for c in gates]
    judged = [c for c in a["classes"] if c["status"] != "insufficient" and c["cls"] != "Benign"]
    worst = min(judged, key=lambda c: c["det"])
    assert worst["cls"] == wc and abs(worst["det"] - wd) < 5e-4
    got = a["kpis"]["false_alarms_per_hour_flow"]
    assert (got is None) if alarms is None else abs(got - alarms) < 0.05
    assert a["verdict"] == verdict


def test_paper_totals():
    assert sum(r[-1] == "validate" for r in PAPER) == 8 and sum(r[-1] == "not_ready" for r in PAPER) == 8
