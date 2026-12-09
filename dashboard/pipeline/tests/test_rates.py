import pytest

from pipeline import rates


def test_fixture_hours(mini):
    r = rates.compute(mini)
    assert r["capture_hours_bs1"] > 0 and r["benign_flows_per_hour_B_bs1"] > 0
    assert not any("_A_" in k for k in r)  # data A tidak diberi laju


@pytest.mark.data
def test_real_rates(full):
    # Persis sama dengan acuan paper (readiness.FLOWS_PER_HOUR); selisih sekecil apa pun mengubah alarm/jam di layar.
    assert rates.compute(full) == rates.FALLBACK


def test_fallback_written_when_no_raw(db_no_raw):
    assert db_no_raw.execute("select value from meta where key='rates_source'").fetchone()[0] == "fallback"
