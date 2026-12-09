import pytest

from pipeline import rates


def test_fixture_hours(mini):
    r = rates.compute(mini)
    assert r["capture_hours_bs1"] > 0 and r["benign_flows_per_hour_B_bs1"] > 0
    assert not any("_A_" in k for k in r)  # data A tidak diberi laju


@pytest.mark.data
def test_real_rates(full):
    r = rates.compute(full)
    assert abs(r["capture_hours_bs1"] - 4.38) < 0.01
    assert abs(r["benign_records_per_hour_B_bs1"] / 28637 - 1) < 0.01
    assert abs(r["benign_flows_per_hour_B_bs1"] / 1832 - 1) < 0.01
    assert abs(r["benign_records_per_hour_B_bs2"] / 16159 - 1) < 0.01
    assert abs(r["benign_flows_per_hour_B_bs2"] / 1134 - 1) < 0.01


def test_fallback_written_when_no_raw(db_no_raw):
    assert db_no_raw.execute("select value from meta where key='rates_source'").fetchone()[0] == "fallback"
