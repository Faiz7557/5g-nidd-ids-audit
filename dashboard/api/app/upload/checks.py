"""Cek data U1-U8 (05 4.6). Input: DataFrame bertipe teks dari validate.read_frame."""
import re
from dataclasses import dataclass

import pandas as pd

from pipeline.load import CAT, CLASSES, F46

NUM = [c for c in F46 if c not in CAT]
TUPLE = ["SrcAddr", "DstAddr", "Sport", "Dport"]
MIN_CLASS_ROWS = 30  # ponytail: kelas kecil selalu tampak 100% satu TTL; ambang 30 baris, belum dikalibrasi
MIN_ATTACK_ROWS_U8 = 1000


@dataclass(frozen=True)
class CheckResult:
    id: str
    status: str
    value: float | None
    why: dict


def _r(id_, status, value, id_txt, en_txt) -> CheckResult:
    return CheckResult(id_, status, None if value is None else float(value), {"id": id_txt, "en": en_txt})


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def _labels(df: pd.DataFrame) -> pd.Series | None:
    """Label bersih (teks) atau None bila kolom tidak ada atau kosong."""
    if "Attack Type" not in df:
        return None
    s = df["Attack Type"].str.strip()
    return s if s.notna().any() else None


def _known(df: pd.DataFrame) -> pd.Series | None:
    s = _labels(df)
    return None if s is None else s.where(s.isin(CLASSES))


def _hash(df: pd.DataFrame) -> pd.Series:
    return pd.util.hash_pandas_object(df[F46].fillna(""), index=False)


def u1_schema(df: pd.DataFrame) -> CheckResult:
    missing = [c for c in F46 if c not in df]
    if missing:
        return _r("U1", "fail", len(missing), f"{len(missing)} kolom fitur tidak ada, mis. {', '.join(missing[:3])}.",
                  f"{len(missing)} feature columns are missing, e.g. {', '.join(missing[:3])}.")
    worst, col = 1.0, ""
    for c in NUM:
        s = df[c].dropna()
        ok = float(pd.to_numeric(s, errors="coerce").notna().mean()) if len(s) else 1.0
        if ok < worst:
            worst, col = ok, c
    if worst < 0.99:
        return _r("U1", "fail", worst, f"Kolom {col} hanya {_pct(worst)} bisa dibaca sebagai angka (minimal 99%).",
                  f"Column {col} is only {_pct(worst)} numeric (needs 99% or more).")
    return _r("U1", "pass", worst, "46 kolom fitur ada dan numeriknya terbaca.",
              "All 46 feature columns are present and numeric columns parse.")


def u2_position_cols(df: pd.DataFrame) -> CheckResult:
    found = [c for c in df.columns if c in ("Seq", "Offset") or c.startswith("Unnamed:") or c == ""]
    if found:
        return _r("U2", "warn", len(found),
                  f"File memuat kolom penanda posisi ({', '.join(found)}). Model kami tidak memakainya; jangan pakai sebagai fitur.",
                  f"The file has position-marker columns ({', '.join(found)}). Our models do not use them; do not use them as features.")
    return _r("U2", "pass", 0, "Tidak ada kolom penanda posisi.", "No position-marker columns.")


def u3_labels(df: pd.DataFrame) -> CheckResult:
    s = _labels(df)
    if s is None:
        return _r("U3", "na", None, "Tanpa label; metrik dilewati.", "No labels; metrics are skipped.")
    bad = s[s.notna() & ~s.isin(CLASSES)]
    if len(bad):
        ex = ", ".join(repr(x[:30]) for x in bad.unique()[:3])
        return _r("U3", "warn", len(bad), f"{len(bad)} baris berlabel tak dikenal (contoh: {ex}); baris itu tidak dinilai.",
                  f"{len(bad)} rows have unknown labels (examples: {ex}); they are not scored.")
    return _r("U3", "pass", 0, "Semua label termasuk 9 kelas.", "All labels belong to the 9 classes.")


def u4_conflicts(df: pd.DataFrame) -> CheckResult:
    lab = _known(df)
    if lab is None:
        return _r("U4", "na", None, "Tanpa label; pola bertentangan tidak bisa diperiksa.", "No labels; conflicts cannot be checked.")
    t = pd.DataFrame({"h": _hash(df), "y": lab}).dropna()
    share = float((t.groupby("h")["y"].transform("nunique") > 1).sum() / max(len(t), 1))
    if share == 0:
        return _r("U4", "pass", 0, "Tidak ada pola fitur yang sama dengan label berbeda.", "No identical feature patterns carry different labels.")
    st = "warn" if share <= 0.01 else "fail"
    return _r("U4", st, share, f"{_pct(share)} baris punya 46 fitur identik dengan label berbeda.",
              f"{_pct(share)} of rows share all 46 features with a different label.")


def u5_duplicates(df: pd.DataFrame) -> CheckResult:
    share = float(_hash(df).duplicated(keep=False).mean())
    st = "pass" if share < 0.2 else "warn" if share < 0.6 else "fail"
    return _r("U5", st, share, f"{_pct(share)} baris punya pola 46 fitur yang muncul lebih dari sekali.",
              f"{_pct(share)} of rows have a 46-feature pattern that appears more than once.")


def _has_tuple(df: pd.DataFrame) -> bool:
    return all(c in df for c in TUPLE)


def _flow_ids(df: pd.DataFrame) -> pd.Series:
    return pd.util.hash_pandas_object(df[TUPLE + ["Proto"]].fillna(""), index=False)


def u6_rows_per_flow(df: pd.DataFrame) -> CheckResult:
    if not _has_tuple(df):
        return _r("U6", "na", None, "Tanpa 5-tuple; baris per flow tidak bisa dihitung.", "No 5-tuple; rows per flow cannot be computed.")
    x = len(df) / _flow_ids(df).nunique()
    if x <= 1.5:
        return _r("U6", "pass", x, f"Rata-rata {x:.2f} baris per flow.", f"Average of {x:.2f} rows per flow.")
    return _r("U6", "warn", x, f"Rata-rata {x:.2f} baris per flow; nilai per baris bisa terlalu optimistis, evaluasi per flow.",
              f"Average of {x:.2f} rows per flow; per-row scores can look too good, evaluate per flow.")


def u7_ttl_shortcut(df: pd.DataFrame) -> CheckResult:
    lab = _known(df)
    if lab is None:
        return _r("U7", "na", None, "Tanpa label; jalan pintas TTL tidak bisa diperiksa.", "No labels; the TTL shortcut cannot be checked.")
    ttl = pd.to_numeric(df["sTtl"], errors="coerce")
    ben = set(ttl[lab == "Benign"].dropna())
    if not ben:
        return _r("U7", "na", None, "Tidak ada baris Benign pembanding.", "No Benign rows to compare against.")
    hits, top = [], 0.0
    for cls in CLASSES:
        s = ttl[lab == cls].dropna() if cls != "Benign" else []
        if len(s) < MIN_CLASS_ROWS:
            continue
        vc = s.value_counts(normalize=True)
        v, share = vc.index[0], float(vc.iloc[0])
        top = max(top, share)
        if share >= 0.99 and v not in ben:
            hits.append((cls, f"{v:g}", share))
    if not hits:
        return _r("U7", "pass", top, "Tidak ada kelas serangan dengan satu nilai sTtl yang tak pernah muncul di Benign.",
                  "No attack class has a single sTtl value that never appears in Benign.")
    d = "; ".join(f"{c}: sTtl={v} ({_pct(s)})" for c, v, s in hits[:3])
    return _r("U7", "warn", max(h[2] for h in hits),
              f"Kelas {d} hampir selalu memakai satu nilai TTL yang tak ada di Benign. Model bisa menjadikannya jalan pintas; "
              "membuang TTL menghapus jalan pintas itu tetapi menambah alarm palsu.",
              f"Class {d} almost always uses one TTL value absent from Benign. A model can shortcut on it; "
              "dropping TTL removes the shortcut but adds false alarms.")


def _mask(ip: str) -> str:
    m = re.fullmatch(r"(\d{1,3})\.(\d{1,3})\.\d{1,3}\.\d{1,3}", ip)
    return f"{m[1]}.{m[2]}.*.*" if m else ip[:4] + "..."


def u8_dst_without_benign(df: pd.DataFrame) -> CheckResult:
    lab = _known(df)
    if lab is None or "DstAddr" not in df:
        return _r("U8", "na", None, "Perlu label dan DstAddr.", "Needs labels and DstAddr.")
    t = pd.DataFrame({"d": df["DstAddr"], "att": lab.notna() & (lab != "Benign"), "ben": lab == "Benign"}).dropna(subset=["d"])
    g = t.groupby("d")[["att", "ben"]].sum()
    hit = g[(g["att"] >= MIN_ATTACK_ROWS_U8) & (g["ben"] == 0)]
    if hit.empty:
        return _r("U8", "pass", 0, "Tidak ada tujuan yang hanya menerima serangan.", "No destination receives only attack rows.")
    ex = ", ".join(_mask(str(i)) for i in hit.index[:3])
    return _r("U8", "warn", len(hit),
              f"Ada {len(hit)} tujuan yang menerima {MIN_ATTACK_ROWS_U8} baris serangan atau lebih dan nol Benign (contoh: {ex}). Alamat tujuan bisa jadi petunjuk label.",
              f"{len(hit)} destination(s) receive {MIN_ATTACK_ROWS_U8} or more attack rows and no Benign (examples: {ex}). The destination can give the label away.")


def run_all(df: pd.DataFrame) -> list[CheckResult]:
    return [f(df) for f in (u1_schema, u2_position_cols, u3_labels, u4_conflicts, u5_duplicates,
                            u6_rows_per_flow, u7_ttl_shortcut, u8_dst_without_benign)]
