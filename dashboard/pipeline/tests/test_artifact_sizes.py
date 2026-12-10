from pipeline import paths


def test_artifact_sizes():
    files = [p for p in paths.ARTIFACTS.rglob("*") if p.is_file()]
    assert all(p.stat().st_size < 50 * 2**20 for p in files)
    assert sum(p.stat().st_size for p in files) < 150 * 2**20
