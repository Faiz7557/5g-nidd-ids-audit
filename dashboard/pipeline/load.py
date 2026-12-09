"""Pemuat CSV resmi 5G-NIDD. F46/CAT/FEATS disalin dari notebook/pipeline_eksperimen_inti.py."""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

IDX = "Unnamed: 0"
LAB = ["Label", "Attack Type", "Attack Tool"]
F46 = ['Dur', 'RunTime', 'Mean', 'Sum', 'Min', 'Max', 'Proto', 'sTos', 'dTos', 'sDSb', 'dDSb', 'sTtl', 'dTtl',
       'sHops', 'dHops', 'Cause', 'TotPkts', 'SrcPkts', 'DstPkts', 'TotBytes', 'SrcBytes', 'DstBytes', 'sMeanPktSz',
       'dMeanPktSz', 'Load', 'SrcLoad', 'DstLoad', 'Loss', 'SrcLoss', 'DstLoss', 'pLoss', 'SrcGap', 'DstGap', 'Rate',
       'SrcRate', 'DstRate', 'State', 'SrcWin', 'DstWin', 'sVid', 'dVid', 'SrcTCPBase', 'DstTCPBase', 'TcpRtt',
       'SynAck', 'AckDat']
META = ["SrcAddr", "DstAddr", "Sport", "Dport"]
CAT = ["Proto", "State", "Cause", "sDSb", "dDSb"]
TARGET_IP = "10.41.150.68"
CLASSES = ["Benign", "HTTPFlood", "ICMPFlood", "SYNFlood", "SYNScan", "SlowrateDoS",
           "TCPConnectScan", "UDPFlood", "UDPScan"]  # 05 §2.4
FEATS = {
    'F0': ['Seq', 'Offset'], 'Seq': ['Seq'], 'Offset': ['Offset'],
    'F1': F46 + ['Seq', 'Offset'], 'F2': F46,
    'F3': [c for c in F46 if c not in ('sTtl', 'dTtl', 'sHops', 'dHops')],
    'Fsrc': ['Proto', 'sTos', 'sDSb', 'sTtl', 'sHops', 'SrcPkts', 'SrcBytes', 'sMeanPktSz', 'SrcLoad', 'SrcLoss',
             'SrcGap', 'SrcRate', 'SrcWin', 'SrcTCPBase'],
    'Fdst': ['dTos', 'dDSb', 'dTtl', 'dHops', 'DstPkts', 'DstBytes', 'dMeanPktSz', 'DstLoad', 'DstLoss', 'DstGap',
             'DstRate', 'DstWin', 'DstTCPBase', 'SynAck'],
}


def _secs(st: pd.Series) -> np.ndarray:
    p = st.str.split(":", n=1, expand=True)
    return (p[0].astype(float) * 60 + p[1].astype(float)).to_numpy()


def _unwrap(s: np.ndarray) -> np.ndarray:
    """Satu blok: tambah 3600 tiap kali s+offset < maks_berjalan - 1800 (02 §4)."""
    out = np.empty_like(s)
    off = 0.0
    mx = -np.inf
    for i, v in enumerate(s):
        if v + off < mx - 1800:
            off += 3600.0
        out[i] = v + off
        if out[i] > mx:
            mx = out[i]
    return out


def read_official(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, usecols=[IDX, "Seq", "Offset", "StartTime"] + F46 + LAB + META,
                     dtype={c: str for c in CAT + META + ["StartTime"]}, low_memory=False)
    new_bs = df[IDX].diff() < 0
    df["bs"] = (new_bs.cumsum() + 1).astype(np.int8)
    df["blk"] = ((df["Offset"].diff() < 0) | new_bs).cumsum().add(1).astype(np.int16)
    s = _secs(df["StartTime"])
    t = np.empty(len(df))
    for idx in df.groupby("blk", sort=False).indices.values():
        u = _unwrap(s[idx])
        t[idx] = u - u.min()
    df["t"] = t
    key = (df.bs.astype(str) + "|" + df.SrcAddr.fillna("") + "|" + df.DstAddr.fillna("") + "|"
           + df.Sport.fillna("") + "|" + df.Dport.fillna("") + "|" + df.Proto.fillna(""))
    df["flow"] = key.map(lambda k: hashlib.sha1(k.encode()).hexdigest()[:16])
    df["grupA"] = (df.bs == 1) & (df.Label == "Benign") & (df.DstAddr == TARGET_IP)
    df["cls"] = df["Attack Type"]
    return df


def version_b(df: pd.DataFrame) -> pd.DataFrame:
    return df[~df.grupA].drop(columns="grupA")
