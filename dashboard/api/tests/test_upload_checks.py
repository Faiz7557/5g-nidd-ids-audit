import pytest
from conftest import frame

from api.app.upload import checks, validate
from api.app.upload.validate import CheckFailed
from pipeline.load import F46


def test_u1_missing_column():
    assert checks.u1_schema(frame(drop="sTtl")).status == "fail"


def test_u4_conflicting_patterns():
    df = frame(n=200)
    df.loc[1, F46] = df.loc[0, F46].values
    df.loc[0, "Attack Type"], df.loc[1, "Attack Type"] = "Benign", "UDPFlood"
    r = checks.u4_conflicts(df)
    assert r.status == "warn" and r.value == pytest.approx(2 / 200)


def test_u6_rows_per_flow():
    assert checks.u6_rows_per_flow(frame(n=100, flows=10)).status == "warn"
    assert checks.u6_rows_per_flow(frame(n=100, flows=None)).status == "na"


def test_u7_ttl_shortcut():
    df = frame(n=300, cls=["Benign"] * 150 + ["SYNFlood"] * 150)
    df.loc[df["Attack Type"] == "SYNFlood", "sTtl"] = "64"
    df.loc[df["Attack Type"] == "Benign", "sTtl"] = "63"
    r = checks.u7_ttl_shortcut(df)
    assert r.status == "warn" and "SYNFlood" in r.why["en"]


def test_semicolon_csv_fails_u1(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text(";".join(F46) + "\n" + ";".join(["1"] * 46), encoding="utf-8")
    with pytest.raises(CheckFailed) as e:
        validate.read_frame(p, 10)
    assert "separator" in e.value.message["en"].lower()


def test_bom_crlf_ok(tmp_path):
    p = tmp_path / "x.csv"
    frame(n=5).to_csv(p, index=False, lineterminator="\r\n", encoding="utf-8-sig")
    assert len(validate.read_frame(p, 10)) == 5
