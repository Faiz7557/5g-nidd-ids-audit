from pathlib import Path

import pytest

from pipeline import load, paths

FIXTURE = Path(__file__).parent / "fixtures" / "mini_fields_preserved.csv"


def pytest_collection_modifyitems(config, items):
    if paths.has_raw():
        return
    skip = pytest.mark.skip(reason="data mentah tidak ada")
    for it in items:
        if "data" in it.keywords:
            it.add_marker(skip)


@pytest.fixture(scope="session")
def mini():
    return load.read_official(FIXTURE)
