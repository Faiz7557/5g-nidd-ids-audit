from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DASH = REPO / "dashboard"
ARTIFACTS = DASH / "artifacts"
KAGGLE = REPO / "paper" / "script" / "kaggle_results"
ZOO = REPO / "results" / "model_zoo"
RAW_CSV = REPO / "data" / "5gnidd_resmi" / "extract" / "BTS1_BTS2_fields_preserved.csv"


def has_raw() -> bool:
    return RAW_CSV.exists()
