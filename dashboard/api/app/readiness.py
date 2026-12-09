"""Mesin vonis NIDD Gate: fungsi murni tanpa I/O (docs/prototype/02_TRD.md 5).

Ambang dan urutan aturan sama dengan paper/script/readiness.py (dibaca, tidak diimpor). Satu-satunya tambahan:
gate N/A menahan vonis di `validate` (02 5.4 butir 2). Semua ambang heuristik, belum dikalibrasi.
"""
from dataclasses import dataclass

from . import i18n

JUDGED = ("HTTPFlood", "SYNFlood", "SYNScan", "SlowrateDoS", "TCPConnectScan", "UDPFlood", "UDPScan")  # tanpa ICMP
THRESHOLDS = {
    "G3": {"pass": 0.03, "warn": 0.10},     # readiness._band(cm - flow, 0.03, 0.10)
    "G4": {"pass": 0.02, "warn": 0.08},     # readiness._band(lab - cm, 0.02, 0.08)
    "G5_det": 0.90,                          # min det >= 0.90 -> warn, selain itu fail
    "not_ready_det": 0.50,                   # det[worst] < 0.50
    "validate_det": 0.90,                    # det[worst] < 0.90
    "not_ready_alarm_x": 10,                 # alarm > 10 * budget
}
LEAKY_NOTE = "Seq/Offset"


@dataclass(frozen=True)
class Cfg:
    model: str
    feat: str
    data: str
    train_bs: int
    target: str

    @property
    def cross_scen(self) -> str:
        return "P3a" if self.train_bs == 1 else "P3b"

    @property
    def test_bs(self) -> int:
        return 2 if self.train_bs == 1 else 1

    @property
    def cross_key(self) -> str:
        return f"{self.data}|{self.feat}|{self.cross_scen}|{self.model}|{self.target}"

    @property
    def lab_key(self) -> str:
        return f"{self.data}|{self.feat}|P1|{self.model}|{self.target}"


@dataclass(frozen=True)
class Metrics:
    macro_f1: float
    flow_macro_f1: float | None
    fpr: float | None
    flow_fpr: float | None
    det: dict
    rec: dict
    flow_rec: dict
    n: dict


@dataclass(frozen=True)
class Evidence:
    cross: Metrics
    lab: Metrics | None
    feat_has_position: bool
    feat_has_ttl: bool


@dataclass(frozen=True)
class Rates:
    records_per_hour: float
    flows_per_hour: float


@dataclass(frozen=True)
class GateResult:
    id: str
    status: str
    value: float | None
    threshold: dict | float | None
    why: dict


@dataclass(frozen=True)
class ClassResult:
    cls: str
    det: float
    rec: float | None
    flow_rec: float | None
    n: int | None
    missed: int | None
    caught_in_10: float
    status: str


@dataclass(frozen=True)
class Assessment:
    verdict: str
    headline: dict
    gates: list
    classes: list
    kpis: dict
    reasons: list


def _band(x, t):
    if x is None:
        return "na"
    return "pass" if x <= t["pass"] else "warn" if x <= t["warn"] else "fail"


def _bi(id_: str, en: str) -> dict:
    return {"id": id_, "en": en}


def _gates(cfg: Cfg, ev: Evidence, det: dict) -> list:
    c, lab = ev.cross, ev.lab
    g3 = None if c.flow_macro_f1 is None else c.macro_f1 - c.flow_macro_f1
    g4 = None if lab is None else lab.macro_f1 - c.macro_f1
    s3, s4 = _band(g3, THRESHOLDS["G3"]), _band(g4, THRESHOLDS["G4"])
    worst = min(det.values()) if det else None
    s5 = ("pass" if not ev.feat_has_ttl
          else "warn" if worst is not None and worst >= THRESHOLDS["G5_det"] else "fail")
    f = lambda x: i18n.num(x, 4, "id"), lambda x: i18n.num(x, 4, "en")
    why3 = {"pass": ("Hitungan per record dan per flow hampir sama.", "Per-record and per-flow scores are close."),
            "warn": ("Skor per record lebih tinggi dari skor per flow.", "Per-record score is higher than per-flow."),
            "fail": ("Skor per record jauh lebih tinggi dari skor per flow.",
                     "Per-record score is far higher than per-flow."),
            "na": ("Skor per flow tidak tersedia.", "No per-flow score available.")}[s3]
    if g4 is None:
        why4 = _bi("Tidak ada skor lab, penurunan di BS lain tidak bisa diukur.",
                   "No lab score, so the drop at the other site cannot be measured.")
    else:
        why4 = _bi(f"Skor turun {f[0](g4)} di BS lain (sesi, hari rekam, dan perangkat penyerang juga berbeda).",
                   f"Score drops {f[1](g4)} at the other site (session, day, and attacker device also differ).")
    why5 = {"pass": ("Tidak memakai TTL atau hop.", "Does not use TTL or hops."),
            "warn": ("Memakai TTL, tetapi semua kelas masih terdeteksi 0,90 atau lebih.",
                     "Uses TTL, but every class is still detected at 0.90 or more."),
            "fail": ("Memakai TTL dan ada kelas di bawah 0,90; efek TTL terukur kuat pada XGBoost.",
                     "Uses TTL and a class falls below 0.90; the TTL effect is measured strongly on XGBoost.")}[s5]
    return [
        GateResult("G1", "fail" if ev.feat_has_position else "pass", None, None,
                   _bi("Memakai Seq atau Offset.", "Uses Seq or Offset.") if ev.feat_has_position
                   else _bi("Tidak memakai Seq atau Offset.", "Does not use Seq or Offset.")),
        GateResult("G2", "fail" if cfg.data == "A" else "pass", None, None,
                   _bi("Label data asli bertentangan (salinan serangan berlabel Benign).",
                       "Original labels conflict (attack copies labelled Benign).") if cfg.data == "A"
                   else _bi("Salinan dibuang, label konsisten.", "Copies removed, labels consistent.")),
        GateResult("G3", s3, g3, THRESHOLDS["G3"], _bi(*why3)),
        GateResult("G4", s4, g4, THRESHOLDS["G4"], why4),
        GateResult("G5", s5, worst if ev.feat_has_ttl else None, THRESHOLDS["G5_det"], _bi(*why5)),
    ]


def assess(cfg: Cfg, ev: Evidence, rates: Rates | None, budget: float = 10.0) -> Assessment:
    c = ev.cross
    det = {k: v for k, v in c.det.items() if k in JUDGED and v is not None}
    gates = _gates(cfg, ev, det)
    st = {g.id: g.status for g in gates}

    # 02 5.3: alarm/jam hanya untuk data B; null untuk data A
    use = cfg.data == "B" and rates is not None
    alarms = c.flow_fpr * rates.flows_per_hour if use and c.flow_fpr is not None else None
    alarms_rec = c.fpr * rates.records_per_hour if use and c.fpr is not None else None

    worst = min(det, key=det.get)
    wd, a0 = det[worst], alarms or 0
    T = THRESHOLDS
    if "fail" in st.values() or wd < T["not_ready_det"] or a0 > T["not_ready_alarm_x"] * budget:
        verdict = "not_ready"
    elif ("warn" in st.values() or "na" in st.values() or wd < T["validate_det"] or a0 > budget):
        verdict = "validate"
    else:
        verdict = "ready"

    caught = sum(det.values()) / len(det) * 10
    cn = i18n.CLASS_LABEL[worst]
    worst_text = _bi(f"{cn} hanya terdeteksi {wd * 100:.0f}%.", f"{cn} is detected only {wd * 100:.0f}%.")
    gate_r = lambda g: {"kind": "gate", "ref": g.id, "text": g.why}
    reasons = [gate_r(g) for g in gates if g.status == "fail"]
    if wd < T["validate_det"]:
        reasons.append({"kind": "class", "ref": worst, "text": worst_text})
    if a0 > budget:
        n = round(a0)
        reasons.append({"kind": "alarm", "ref": "alarms", "text": _bi(
            f"sekitar {n} alarm palsu per jam melebihi anggaran {i18n.num(budget, 0, 'id')}.",
            f"about {n} false alarms per hour exceed the budget of {i18n.num(budget, 0, 'en')}.")})
    reasons += [gate_r(g) for g in gates if g.status == "warn"]
    reasons += [gate_r(g) for g in gates if g.status == "na"]
    reason = reasons[0]["text"] if reasons else _bi("semua gate lolos", "all gates pass")

    classes = []
    for k in sorted(det, key=det.get) + [k for k in c.det if k not in JUDGED and k != "Benign"]:
        d, n = c.det[k], c.n.get(k)
        status = ("insufficient" if k not in JUDGED
                  else "pass" if d >= T["validate_det"] else "warn" if d >= T["not_ready_det"] else "fail")
        classes.append(ClassResult(k, d, c.rec.get(k), c.flow_rec.get(k), n,
                                   None if n is None else round((1 - d) * n), round(d * 10, 1), status))

    kpis = {
        "caught_in_10": round(caught, 1),
        "false_alarms_per_hour_flow": alarms,
        "false_alarms_per_hour_record": alarms_rec,
        "lab_macro_f1": None if ev.lab is None else ev.lab.macro_f1,
        "cross_macro_f1": c.macro_f1,
        "gates_passed": sum(g.status == "pass" for g in gates),
        "gates_total": sum(g.status != "na" for g in gates),
    }
    return Assessment(verdict, i18n.headline(verdict, cfg.train_bs, cfg.test_bs, caught, alarms, reason),
                      gates, classes, kpis, reasons)
