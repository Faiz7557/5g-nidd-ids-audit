"""Independent re-audit of official Combined.csv against the claims in Elaborasi_Topik2_5G-NIDD.md.
Usage: python -P audit_combined.py <Combined.csv>
"""
import sys
import numpy as np
import pandas as pd

df = pd.read_csv(sys.argv[1], low_memory=False)
idx = df.columns[0]
LAB = ['Label', 'Attack Type', 'Attack Tool']
F46 = [c for c in df.columns if c not in [idx, 'Seq', 'Offset'] + LAB]
print('shape', df.shape, 'n_feat46', len(F46))
print(df['Attack Type'].value_counts().to_dict())
print(df['Label'].value_counts().to_dict())

# segments and blocks
seg = (df[idx].diff() < 0).cumsum() + 1
blk = (df['Offset'].diff() < 0).cumsum() + 1
df['seg'] = seg.values; df['blk'] = blk.values
print('segments', seg.nunique(), 'index resets', int((df[idx].diff() < 0).sum()),
      'offset drops', int((df['Offset'].diff() < 0).sum()), 'blocks', blk.nunique())
t = df.groupby('blk').agg(seg=('seg', 'first'), rows=('seg', 'size'),
                          benign=('Label', lambda s: int((s == 'Benign').sum())),
                          types=('Attack Type', lambda s: ','.join(sorted(set(s) - {'Benign'}))),
                          tools=('Attack Tool', lambda s: ','.join(sorted(set(s) - {'Benign'}))))
print(t.to_string())

# group A / B: in-order match of block 5 benign vs block 15 UDPFlood on 46 features
# ponytail: greedy in-order match on 44 features (Cause/State excluded: md reports 1 pair differs only there)
F44 = [c for c in F46 if c not in ('Cause', 'State')]
X = df[F44].astype(str)
b5 =df.index[(df.blk == 5) & (df['Label'] == 'Benign')]
b15 = df.index[(df.blk == 15) & (df['Attack Type'] == 'UDPFlood')]
print('block5 benign', len(b5), 'block15 udpflood', len(b15))
kb5 = X.loc[b5].agg('|'.join, axis=1).values
kb15 = X.loc[b15].agg('|'.join, axis=1).values
j = 0; matchA = []
for i, k in enumerate(kb5):
    if j < len(kb15) and k == kb15[j]:
        matchA.append(b5[i]); j += 1
print('greedy in-order exact matches (44 feat):', len(matchA), 'of', len(kb15))
full = (df.loc[matchA, F46].astype(str).values == df.loc[b15[:len(matchA)], F46].astype(str).values).all(axis=1)
print('  of those, identical on all 46 feat:', int(full.sum()))
print('  group A first/last row index:', matchA[0], matchA[-1], ' block5 benign after A excluded:', len(b5) - len(matchA))
np.save('groupA_idx.npy', np.array(matchA))

def ceiling(d, y):
    k = d[F46].astype(str).agg('|'.join, axis=1)
    g = pd.crosstab(k, d[y])
    conf = (g.gt(0).sum(axis=1) > 1)
    return g.max(axis=1).sum() / len(d), int(g[conf].sum(axis=1).sum())

for name, d in [('A asli', df), ('B tanpa grupA', df.drop(index=matchA))]:
    for y in ['Label', 'Attack Type']:
        c, r = ceiling(d, y)
        print(f'ceiling {name:15s} {y:12s} acc_max={c:.4%} conflicting_rows={r}')

for name, d in [('A', df), ('B', df.drop(index=matchA))]:
    k = d[F46].astype(str).agg('|'.join, axis=1) + '#' + d['Attack Type']
    print(f'redundant {name}: {int(k.duplicated().sum())} of {len(d)}; dedup rows={int((~k.duplicated()).sum())}')

s = df[df['Attack Type'] == 'SYNFlood']
print(s.groupby(['seg', 'State', 'sTtl']).size().to_string())
print('seg2 benign sTtl 64/255:', df[(df.seg == 2) & df.sTtl.isin([64, 255])]['Label'].value_counts().to_dict())
