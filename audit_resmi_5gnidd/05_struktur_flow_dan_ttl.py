"""Audit lanjutan pada BTS1_BTS2_fields_preserved.csv (baris sejajar 1:1 dengan Combined.csv).
Isi: IP penyerang per sesi, asal grup A, trafik Benign ke server target, sidik jari server tujuan,
kebocoran flow 5-tuple pada pembagian acak, jumlah flow unik per kelas, flow Benign dominan,
dan ke mana SYN Flood segmen 1 diprediksi saat model dilatih di segmen 2.

Pakai: python -P 05_struktur_flow_dan_ttl.py <BTS1_BTS2_fields_preserved.csv> <grupA_idx.npy>
"""
import sys
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

TARGET = '10.41.150.68'
df = pd.read_csv(sys.argv[1], low_memory=False)
df['seg'] = (df['Unnamed: 0'].diff() < 0).cumsum() + 1
grupA = np.load(sys.argv[2])

print('== 1. IP sumber serangan per segmen dan jenis serangan')
att = df[df.Label != 'Benign']
print(att.groupby(['seg', 'Attack Type', 'Attack Tool']).SrcAddr.agg(lambda s: s.value_counts().to_dict()).to_string())
print('grup A SrcAddr:', df.loc[grupA, 'SrcAddr'].value_counts().to_dict(),
      ' DstAddr:', df.loc[grupA, 'DstAddr'].value_counts().to_dict())
ben = df[df.Label == 'Benign']
print('Benign ke server target (semua protokol):', int((ben.DstAddr == TARGET).sum()),
      ' dari server target:', int((ben.SrcAddr == TARGET).sum()))
tcp = df[df.Proto == 'tcp']
print('dTtl TCP, ke target vs bukan:', tcp.groupby(tcp.DstAddr == TARGET).dTtl
      .agg(lambda s: s.value_counts(dropna=False).head(4).to_dict()).to_dict())

B = df.drop(index=grupA).reset_index(drop=True)
y = B['Attack Type']
flow = B[['SrcAddr', 'DstAddr', 'Sport', 'Dport', 'Proto']].astype(str).agg('|'.join, axis=1)

print('\n== 2. Struktur record Argus (data B)')
print('Cause:', B.Cause.value_counts().to_dict())
tr, te = train_test_split(B.index, test_size=0.3, stratify=y, random_state=42)
inb = flow[te].isin(set(flow[tr]))
print(f'baris tes acak yang flow 5-tuple-nya juga ada di data latih: {inb.mean():.2%}')
print('  per kelas (%):', (inb.groupby(y[te]).mean() * 100).round(1).to_dict())
t = B.assign(flow=flow).groupby(['Attack Type', 'seg']).agg(
    baris=('flow', 'size'), flow_unik=('flow', 'nunique'),
    porsi_flow_terbesar=('flow', lambda s: round(s.value_counts().iloc[0] / len(s), 3))).unstack('seg')
print(t.to_string())
for s in (1, 2):
    vc = flow[(B.seg == s) & (y == 'Benign')].value_counts().head(2)
    print(f'segmen {s} flow Benign terbesar:', vc.to_dict())
print('flow ICMP Flood:', flow[y == 'ICMPFlood'].value_counts().to_dict())

print('\n== 3. SYN Flood segmen 1, model 9 kelas dilatih di segmen 2 (data B)')
F46 = ['Dur', 'RunTime', 'Mean', 'Sum', 'Min', 'Max', 'Proto', 'sTos', 'dTos', 'sDSb', 'dDSb', 'sTtl', 'dTtl', 'sHops',
       'dHops', 'Cause', 'TotPkts', 'SrcPkts', 'DstPkts', 'TotBytes', 'SrcBytes', 'DstBytes', 'sMeanPktSz', 'dMeanPktSz',
       'Load', 'SrcLoad', 'DstLoad', 'Loss', 'SrcLoss', 'DstLoss', 'pLoss', 'SrcGap', 'DstGap', 'Rate', 'SrcRate',
       'DstRate', 'State', 'SrcWin', 'DstWin', 'sVid', 'dVid', 'SrcTCPBase', 'DstTCPBase', 'TcpRtt', 'SynAck', 'AckDat']
F42 = [c for c in F46 if c not in ('sTtl', 'dTtl', 'sHops', 'dHops')]
X = B[F46].copy()
for c in ['Proto', 'State', 'Cause', 'sDSb', 'dDSb']:
    X[c] = X[c].astype('category').cat.codes.replace(-1, np.nan)
cls = sorted(y.unique()); yi = y.map({c: i for i, c in enumerate(cls)}).values
a = B.index[B.seg == 2]; b = B.index[B.seg == 1]; sb = b[y[b] == 'SYNFlood']
for name, F in [('46 fitur', F46), ('42 fitur tanpa TTL/hop', F42)]:
    for seed in (1, 2, 3):
        m = XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.2, tree_method='hist', n_jobs=-1,
                          random_state=seed).fit(X.loc[a, F], yi[a])
        p = pd.Series(np.array(cls)[m.predict(X.loc[sb, F])], index=sb)
        print(f'[{name}, seed {seed}] recall SYN Flood={(p == "SYNFlood").mean():.3f} prediksi={p.value_counts().to_dict()}')
    print(pd.crosstab([B.loc[sb, 'State'], B.loc[sb, 'sTtl']], p).to_string())
print('IP sumber SYN Flood segmen 1 per sTtl:',
      B.loc[sb].groupby('sTtl').SrcAddr.agg(lambda s: s.value_counts().to_dict()).to_dict())
