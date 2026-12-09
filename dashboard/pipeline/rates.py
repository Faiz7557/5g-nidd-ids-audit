"""Laju trafik Benign per jam, hanya data B (02 §4)."""
import sqlite3

from . import load

# Nilai acuan 02 §4 (sama dengan paper/script/readiness.py), dipakai bila data mentah tidak ada.
FALLBACK = {
    "capture_hours_bs1": 4.38, "capture_hours_bs2": 4.38,
    "benign_records_per_hour_B_bs1": 28637.0, "benign_records_per_hour_B_bs2": 16159.0,
    "benign_flows_per_hour_B_bs1": 1832.0, "benign_flows_per_hour_B_bs2": 1134.0,
}


def compute(df) -> dict[str, float]:
    b = load.version_b(df)
    out = {}
    for n in (1, 2):
        # durasi BS = jumlah durasi blok; t sudah dikurangi min blok, jadi durasi = max t
        # Aturan acuan 02 §4 dan paper/script/readiness.py: durasi dibulatkan ke 0,01 jam, laju ke bilangan bulat
        # (round half-even Python). Tanpa ini alarm/jam di layar berbeda dengan Tabel 5.1 (24,8 vs 24,7).
        hours = round(df[df.bs == n].groupby("blk")["t"].max().sum() / 3600, 2)
        ben = b[(b.bs == n) & (b.Label == "Benign")]
        out[f"capture_hours_bs{n}"] = float(hours)
        out[f"benign_records_per_hour_B_bs{n}"] = float(round(len(ben) / hours))
        out[f"benign_flows_per_hour_B_bs{n}"] = float(round(ben.flow.nunique() / hours))
    return out


def write(con: sqlite3.Connection, values: dict, source: str) -> None:
    con.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)",
                    [(k, str(v)) for k, v in {**values, "rates_source": source}.items()])
