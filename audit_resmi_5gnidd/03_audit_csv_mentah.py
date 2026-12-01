"""Deep audit of official per-attack CSVs (BS1/BS2_each_attack_csv).
Usage: python -P audit_raw.py <extract_dir>
"""
import sys, glob, os
import pandas as pd

root = sys.argv[1]
TARGET = '10.41.150.68'
d = {}
for bs in (1, 2):
    for f in sorted(glob.glob(os.path.join(root, f'BS{bs}_each_attack_csv', '*.csv'))):
        d[(bs, os.path.basename(f)[:-5])] = pd.read_csv(f, dtype=str, keep_default_na=False)
cols = list(d[(1, 'UDPFlood')].columns)

# 1. group A vs B, row by row in original order
a = d[(1, 'UDPFlood')]; b = d[(2, 'UDPFlood')]
A = a[(a.Label == 'Benign') & (a.DstAddr == TARGET)].reset_index(drop=True)
B = b[b.Label != 'Benign'].reset_index(drop=True)
print('== 1. group A (BS1 UDPFlood, Benign, dst=target) n=', len(A), ' group B n=', len(B))
same = {c: (A[c].values == B[c].values).mean() for c in cols if c not in ('Label', 'Attack Type', 'Attack Tool')}
diff = {c: f'{v:.4%}' for c, v in same.items() if v < 1}
print('   columns NOT 100% equal in order:', diff)
print('   unique SrcAddr in A:', A.SrcAddr.nunique(), ' unique Sport:', A.Sport.nunique())
print('   A minutes:', A.StartTime.str[:2].value_counts().sort_index().to_dict())

# 2. per file: attack vs benign profile, possible label noise (benign -> target with attack proto)
print('\n== 2. per-file label profile')
for (bs, name), x in d.items():
    att = x[x.Label != 'Benign']; ben = x[x.Label == 'Benign']
    if len(att) == 0:
        print(f'BS{bs} {name:11s} benign-only n={len(ben)} dst_top={ben.DstAddr.value_counts().head(3).to_dict()}')
        continue
    protos = set(att.Proto)
    sus = ben[(ben.DstAddr == TARGET) & ben.Proto.isin(protos)]
    sus_rev = ben[(ben.SrcAddr == TARGET) & ben.Proto.isin(protos)]
    print(f'BS{bs} {name:11s} att={len(att):6d} att_dst={att.DstAddr.value_counts().head(2).to_dict()} '
          f'att_src_unique={att.SrcAddr.nunique()} att_proto={att.Proto.value_counts().to_dict()}')
    print(f'      att_minutes={att.StartTime.str[:2].value_counts().sort_index().to_dict()}')
    print(f'      benign={len(ben)} benign->target same proto={len(sus)} benign from target={len(sus_rev)} '
          f'benign_dst_top={ben.DstAddr.value_counts().head(3).to_dict()}')
    if len(sus):
        print(f'      suspicious benign minutes={sus.StartTime.str[:2].value_counts().sort_index().to_dict()}')

# 3. SYN Flood: who is the source of TTL 64/255 attack flows?
print('\n== 3. SYN Flood attack flows by State/sTtl')
for bs in (1, 2):
    x = d[(bs, 'SYNFlood')]; att = x[x.Label != 'Benign']
    g = att.groupby(['State', 'sTtl']).agg(n=('SrcAddr', 'size'), src_top=('SrcAddr', lambda s: s.value_counts().head(2).to_dict()),
                                          dst_top=('DstAddr', lambda s: s.value_counts().head(2).to_dict()),
                                          dir=('Dir', lambda s: s.value_counts().head(2).to_dict()))
    print(f'BS{bs}\n{g.to_string()}')
    ben = x[x.Label == 'Benign']
    print(f'  BS{bs} SYNFlood benign by sTtl:', ben.sTtl.value_counts().head(5).to_dict(),
          ' benign src_top:', ben.SrcAddr.value_counts().head(3).to_dict())

# 4. raw columns dropped from Combined that carry information
comb = ['Seq', 'Dur', 'RunTime', 'Mean', 'Sum', 'Min', 'Max', 'Proto', 'sTos', 'dTos', 'sDSb', 'dDSb', 'sTtl', 'dTtl', 'sHops',
        'dHops', 'Cause', 'TotPkts', 'SrcPkts', 'DstPkts', 'TotBytes', 'SrcBytes', 'DstBytes', 'Offset', 'sMeanPktSz', 'dMeanPktSz',
        'Load', 'SrcLoad', 'DstLoad', 'Loss', 'SrcLoss', 'DstLoss', 'pLoss', 'SrcGap', 'DstGap', 'Rate', 'SrcRate', 'DstRate',
        'State', 'SrcWin', 'DstWin', 'sVid', 'dVid', 'SrcTCPBase', 'DstTCPBase', 'TcpRtt', 'SynAck', 'AckDat', 'Label',
        'Attack Type', 'Attack Tool']
allraw = pd.concat(d.values(), ignore_index=True)
print('\n== 4. raw rows', len(allraw), 'raw cols', len(cols))
for c in cols:
    if c in comb:
        continue
    nz = (allraw[c] != '').mean(); nu = allraw[c].nunique()
    if nz > 0 and nu > 1:
        print(f'   dropped-but-informative {c:12s} non-empty={nz:.1%} unique={nu} top={allraw[c].value_counts().head(3).to_dict()}')
print('   StartTime sample:', allraw.StartTime.head(3).tolist(), ' 5-tuple dup rate:',
      f"{allraw.duplicated(['StartTime','SrcAddr','DstAddr','Sport','Dport','Proto']).mean():.2%}")
