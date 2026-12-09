from pydantic import BaseModel


class Bi(BaseModel):
    id: str
    en: str


class ErrorDetail(BaseModel):
    code: str
    message: Bi


class ErrorBody(BaseModel):
    error: ErrorDetail


class Health(BaseModel):
    status: str
    built_at: str
    schema_version: str
    ai: str
    models_loaded: int
    app_db: str


class Meta(BaseModel):
    built_at: str
    source_sha256: str
    capture_hours: dict
    rates: dict
    rates_source: str | None = None
    thresholds: dict
    thresholds_calibrated: bool = False
    classes: list[dict]
    feature_sets: list[dict]
    data_versions: list[dict]
    counts: dict
    dataset: dict
