"""Pilot: destination-host shortcut. XGBoost 9-class on data B (Combined minus group A).
Feature sets: F2 (46), DST-only, SRC-only. Splits: random 70/30, seg1->seg2, seg2->seg1.
Usage: python -P pilot_srcdst.py <Combined.csv> <groupA_idx.npy>
"""
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

df = pd.read_csv(sys.argv[1], low_memory=False)
idx = df.columns[0]
df['seg'] = (df[idx].diff() < 0).cumsum() + 1
df = df.drop(index=np.load(sys.argv[2])).reset_index(drop=True)
LAB = ['Label', 'Attack Type', 'Attack Tool']
F46 = [c for c in df.columns if c not in [idx, 'Seq', 'Offset', 'seg'] + LAB]
DST = ['dTos', 'dDSb', 'dTtl', 'dHops', 'DstPkts', 'DstBytes', 'dMeanPktSz', 'DstLoad', 'DstLoss', 'DstGap',
       'DstRate', 'DstWin', 'DstTCPBase', 'SynAck']
SRC = ['Proto', 'sTos', 'sDSb', 'sTtl', 'sHops', 'SrcPkts', 'SrcBytes', 'sMeanPktSz', 'SrcLoad', 'SrcLoss',
       'SrcGap', 'SrcRate', 'SrcWin', 'SrcTCPBase']
for c in ['Proto', 'State', 'Cause', 'sDSb', 'dDSb']:
    df[c] = df[c].astype('category').cat.codes.replace(-1, np.nan)
classes = sorted(df['Attack Type'].unique())
y = df['Attack Type'].map({c: i for i, c in enumerate(classes)}).values
BEN = classes.index('Benign')

def run(feats, tr, te):
    m = XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.2, tree_method='hist', n_jobs=-1, random_state=42)
    m.fit(df.loc[tr, feats], y[tr])
    p = m.predict(df.loc[te, feats]); t = y[te]
    rec = {classes[k]: (p[t == k] == k).mean() for k in range(len(classes)) if (t == k).any()}
    macro = np.mean([2 * ((p == k) & (t == k)).sum() / max(((p == k).sum() + (t == k).sum()), 1)
                     for k in range(len(classes)) if (t == k).any()])
    fpr = (p[t == BEN] != BEN).mean(); det = (p[t != BEN] != BEN).mean()
    return (p == t).mean(), macro, fpr, det, rec

tr, te = train_test_split(df.index, test_size=0.3, stratify=y, random_state=42)
splits = {'acak': (tr, te),
          '1->2': (df.index[df.seg == 1], df.index[df.seg == 2]),
          '2->1': (df.index[df.seg == 2], df.index[df.seg == 1])}
for fname, feats in [('F2-46', F46), ('DST-only', DST), ('SRC-only', SRC)]:
    for sname, (a, b) in splits.items():
        acc, mf, fpr, det, rec = run(feats, a, b)
        worst = sorted(rec.items(), key=lambda kv: kv[1])[:3]
        print(f'{fname:9s} {sname:5s} acc={acc:.4f} macroF1={mf:.4f} FPR={fpr:.4%} det={det:.4%} worst={[(k, round(v, 3)) for k, v in worst]}')
