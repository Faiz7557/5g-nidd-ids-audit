import json

from pipeline import load, paths


def test_findings(db):
    rows = db.execute("select id, metric_value, source_path from audit_findings order by ord").fetchall()
    assert [r[0] for r in rows] == [f"F{i}" for i in range(1, 9)]
    vals = {r[0]: r[1] for r in rows}
    assert vals["F2"] == 281529 and vals["F5"] == 88.26 and vals["F7"] == 374947
    for _, _, src in rows:
        assert (paths.REPO / src.split(" ")[0]).exists(), src


def test_findings_framing(db):            # pembingkaian paper v2 (01 §8)
    text = " ".join(r[0] for r in db.execute("select found_id||breaks_id||did_id from audit_findings"))
    assert "diperbaiki" not in text and "uji per sesi" not in text
    f8 = db.execute("select breaks_id from audit_findings where id='F8'").fetchone()[0]
    assert "alarm" in f8.lower()


def test_protocol(db):
    rows = db.execute("select n, enforced_by from protocol_steps order by n").fetchall()
    assert [r[0] for r in rows] == [1, 2, 3, 4, 5, 6]
    assert "G4" in json.loads(rows[4][1]) and json.loads(rows[0][1]) == []


def test_limitations(db):
    body = db.execute("select body_id from datasheet where section='limitations'").fetchone()[0]
    assert "sesi" in body and "PCAP" in body


def test_classes_and_icmp(db):
    assert [r[0] for r in db.execute("select name from classes order by id")] == load.CLASSES
    assert db.execute("select insufficient from classes where name='ICMPFlood'").fetchone()[0] == 1


def test_feature_flags(db):
    flags = dict(db.execute("select name, has_ttl from feature_sets").fetchall())
    assert flags["F3"] == 0 and flags["F2"] == 1 and flags["Fsrc"] == 1


def test_numbers_match_sources(db):         # angka kunci = sumber (05 §6)
    v = {r[0]: r[1] for r in db.execute("select id, metric_value from audit_findings")}
    assert v["F1"] == 98.12 and v["F4"] == 75.48 and v["F8"] == 40.09
    dv = {r[0]: (r[1], r[2]) for r in db.execute("select name, rows, ceiling_9c from data_versions")}
    assert [dv[k][0] for k in ("A", "B", "C", "S1", "S2")] == [1215890, 934361, 374947, 1215890, 652832]
    assert round(dv["A"][1], 4) == 0.7685 and round(dv["B"][1], 4) == 1.0 and dv["C"][1] is None


def test_no_em_dash(db):
    for t in ("audit_findings", "pitfalls", "protocol_steps", "datasheet", "data_versions", "classes", "feature_sets"):
        for row in db.execute(f"select * from {t}"):
            assert not any(isinstance(c, str) and "\u2014" in c for c in row), (t, row)
