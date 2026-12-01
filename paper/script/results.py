"""Pembaca hasil eksperimen Kaggle (notebook/pipeline_eksperimen_inti.ipynb).

Taruh file keluaran Kaggle (/kaggle/working) ke folder script/kaggle_results/:
  results.jsonl (wajib), confusions.jsonl, synflood_breakdown.jsonl, audit.json, tuned_params.json
Selama file belum ada, semua nilai bernilai None dan paper menampilkan placeholder kuning.
Untuk uji coba, folder lain bisa dipakai lewat env PAPER_RESULTS_DIR.
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("PAPER_RESULTS_DIR", os.path.join(HERE, "kaggle_results"))
RES = os.path.join(DIR, "results.jsonl")
CONF = os.path.join(DIR, "confusions.jsonl")

# Urutan kelas di notebook = sorted(unique Attack Type)
CLASSES = ["Benign", "HTTPFlood", "ICMPFlood", "SYNFlood", "SYNScan", "SlowrateDoS", "TCPConnectScan",
           "UDPFlood", "UDPScan"]
PRETTY = {"Benign": "Benign", "HTTPFlood": "HTTP Flood", "ICMPFlood": "ICMP Flood", "SYNFlood": "SYN Flood",
          "SYNScan": "SYN Scan", "SlowrateDoS": "Slowrate DoS", "TCPConnectScan": "TCP Connect Scan",
          "UDPFlood": "UDP Flood", "UDPScan": "UDP Scan"}

R = pd.read_json(RES, lines=True) if os.path.exists(RES) else None
AVAILABLE = R is not None and len(R) > 0
TRIAL = AVAILABLE and "PAPER_RESULTS_DIR" in os.environ


def get(data, feat, scen, model, target, metric):
    """Rata-rata, simpangan baku, dan jumlah run untuk satu konfigurasi. None jika belum ada."""
    if not AVAILABLE or metric not in R:
        return None
    m = R[(R.data == data) & (R.feat == feat) & (R.scen == scen) & (R.model == model) & (R.target == target)]
    s = m[metric].dropna()
    if s.empty:
        return None
    return float(s.mean()), float(s.std()) if len(s) > 1 else 0.0, int(len(s))


def mean(*a):
    r = get(*a)
    return None if r is None else r[0]


def confusion(key):
    """Matriks konfusi untuk key 'data|feat|scen|rep|model|target', atau None."""
    if not os.path.exists(CONF):
        return None
    for line in open(CONF, encoding="utf8"):
        c = json.loads(line)
        if c["key"] == key:
            return np.array(c["cm"], dtype=float)
    return None


def synflood(key):
    """Rincian prediksi SYN Flood BS1 per (State, sTtl) untuk key run, atau None."""
    path = os.path.join(DIR, "synflood_breakdown.jsonl")
    if not os.path.exists(path):
        return None
    for line in open(path, encoding="utf8"):
        c = json.loads(line)
        if c["key"] == key:
            return c["rows"]
    return None


# ---------- format angka gaya Indonesia (koma desimal, titik ribuan) ----------
def _id(s):
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def num(x, d=0):
    return _id(f"{x:,.{d}f}")


def pct(x, d=2):
    """x dalam proporsi (0-1) -> '99,71%'."""
    return None if x is None else _id(f"{x * 100:,.{d}f}") + "%"


def f4(x):
    return None if x is None else _id(f"{x:.4f}")


def pm(r, kind="f4"):
    """(mean, std, n) -> '0,9961 ± 0,0012'."""
    if r is None:
        return None
    m, s, n = r
    if kind == "pct":
        return f"{pct(m)} ± {pct(s)}"
    return f"{f4(m)} ± {f4(s)}"


if __name__ == "__main__":
    assert num(1215890) == "1.215.890" and pct(0.997123) == "99,71%" and f4(0.99614) == "0,9961"
    print("tersedia:", AVAILABLE, "baris:", 0 if R is None else len(R), "dir:", DIR)
