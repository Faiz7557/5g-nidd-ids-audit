from typing import Literal

from pydantic import BaseModel, Field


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


# --- Task 8: readiness, ilusi, bukti, audit, model (05 4.2 s/d 4.4) ---
class Cfg(BaseModel):
    model: str
    feat: str
    data: str
    train_bs: int
    target: str


class Gate(BaseModel):
    id: str
    status: str
    value: float | None
    threshold: dict | float | None
    why: Bi
    evidence: dict


class ClassRow(BaseModel):
    cls: str
    det: float
    rec: float | None
    flow_rec: float | None
    n: int | None
    missed: int | None
    caught_in_10: float
    status: str


class Reason(BaseModel):
    kind: str
    ref: str
    text: Bi


class Assessment(BaseModel):
    cfg: Cfg
    cross_key: str
    lab_key: str
    test_bs: int
    verdict: str
    headline: Bi
    kpis: dict
    gates: list[Gate]
    classes: list[ClassRow]
    reasons: list[Reason]
    alternatives: list[str]
    raw: dict


class ReadinessItem(BaseModel):
    cfg: Cfg
    cross_key: str
    available: bool
    assessment: Assessment | None


class ReadinessAll(BaseModel):
    budget: float
    default: Cfg
    items: list[ReadinessItem]
    counts: dict


class IllusionStep(BaseModel):
    n: int
    id: str
    title: Bi
    before: dict | None
    after: dict
    extra: list[dict]
    unit: str
    note: Bi | None
    source: str
    chart: dict | None
    finding: str | None


class Illusion(BaseModel):
    steps: list[IllusionStep]


class RunDetail(BaseModel):
    run: dict
    classes: list[dict]
    confusion: dict | None
    synflood: list[dict] | None
    tuned_params: dict | None
    summary: dict
    seeds: list[dict]


class Finding(BaseModel):
    id: str
    ord: int
    title: Bi
    found: Bi
    breaks: Bi
    did: Bi
    metric: dict
    gate: str | None
    run_key: str | None
    source_path: str


class Pitfall(BaseModel):
    id: str
    name: Bi
    ref: str
    gate: str | None
    status: str
    note: Bi


class ProtocolStep(BaseModel):
    n: int
    title: Bi
    body: Bi
    enforced_by: list[str]


class DatasheetSection(BaseModel):
    section: str
    body: Bi


class ModelEntry(BaseModel):
    id: str
    model: str
    feat: str
    data: str
    train_bs: int
    target: str
    bytes: int
    sha256: str
    sklearn_version: str
    xgboost_version: str
    params: dict
    n_train: int
    trained_at: str
    cross_metrics: dict
    kaggle_config_key: str | None


class ModelDetail(BaseModel):
    model: ModelEntry
    kaggle: dict | None
    kaggle_classes: list[dict]
    weaknesses: list[Bi]
    intended_use: Bi
    not_intended: Bi


# --- Task 11: asisten AI (05 4.7) ---
class AskCfg(BaseModel):
    model: Literal["dt", "rf", "xgb"]
    feat: Literal["F1", "F2", "F3", "Fsrc", "Fdst"]
    data: Literal["A", "B"]
    train_bs: Literal[1, 2]
    target: Literal["9c", "bin"]


class AskRequest(BaseModel):
    page: Literal["readiness", "illusion", "trust", "replay", "evidence", "check", "model"]
    cfg: AskCfg | None = None
    run_key: str | None = Field(None, max_length=80)
    check_id: str | None = Field(None, max_length=80)
    model_id: str | None = Field(None, max_length=80)
    question: str | None = Field(None, max_length=500)
    lang: Literal["id", "en"] = "id"


class AskResponse(BaseModel):
    answer: str
    source: Literal["openai", "template"]
    reason: str | None
    facts: list[str]


# --- Task 9: replay, triase, sign-off (05 4.5) ---
class ReplayRow(BaseModel):
    id: int
    t: float
    cls: str
    pred: str
    score: float
    alarm: bool
    correct: bool
    src: str
    dst: str
    proto: str | None
    state: str | None
    sttl: float | None


class ReplayStream(BaseModel):
    model_id: str
    test_bs: int
    total: int
    duration_s: float
    next_cursor: int | None
    rows: list[ReplayRow]


class ReplayClass(BaseModel):
    cls: str
    n: int
    caught: int
    missed: int


class ReplaySummary(BaseModel):
    per_class: list[ReplayClass]
    alarms: int
    false_alarms: int
    duration_s: float


class TriageIn(BaseModel):
    model_id: str = Field(max_length=80)
    row_id: int
    verdict: Literal["true_alarm", "false_alarm", "unsure"]
    note: str | None = Field(None, max_length=500)


class TriageLast(BaseModel):
    row_id: int
    verdict: str
    role: str
    created_at: str


class TriageSummary(BaseModel):
    true_alarm: int
    false_alarm: int
    unsure: int
    last: list[TriageLast]


class SignoffIn(BaseModel):
    config_key: str = Field(max_length=40)
    budget: float = Field(ge=1, le=100)
    decision: Literal["approve_pilot", "validate_locally", "reject"]
    note: str | None = Field(None, max_length=500)


class SignoffOut(BaseModel):
    decision: str
    verdict_at_signoff: str
    budget: float
    note: str | None
    role: str
    created_at: str


class Created(BaseModel):
    id: int


class CheckCreated(BaseModel):
    id: str


class CheckStatus(BaseModel):
    id: str
    status: str
    step: str
    error: dict | None
    filename: str
    rows: int | None
    model_id: str
    report: dict | None
