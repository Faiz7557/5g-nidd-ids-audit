"""Verify 5G-NIDD: (1) segment == base station, (2) origin of 281,529 Benign copies.
Usage: python -I verify.py <extract_dir>   (extract_dir holds BS1_each_attack_csv/, BS2_each_attack_csv/, Combined.csv)
"""
import sys, glob, os, hashlib
import pandas as pd

root = sys.argv[1]

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

# --- 0. Combined.csv hash vs the Kaggle copy recorded in the .md
comb_path = glob.glob(os.path.join(root, '**', 'Combined.csv'), recursive=True)
if comb_path:
    print('Combined.csv sha256:', sha(comb_path[0]))
    print('Kaggle (md)        : fa36f80859585f474504ca69eb951a079b35145537976c86b00aae3aab46ee59')

# --- 1. per-attack row counts per BS vs block sizes found in Combined.csv (md section 6.7)
SEG = {1: dict(SYNScan=11450, TCPConnect=11645, UDPScan=10043, ICMPFlood=18279, UDPFlood=467717,
               SYNFlood=44636, Goldeneye=93803, Slowloris=31015, Torshammer=38120, BenignOnly=1608),
       2: dict(SYNScan=11526, TCPConnect=11653, UDPScan=10305, ICMPFlood=14452, UDPFlood=286197,
               SYNFlood=14108, Goldeneye=93650, Slowloris=12656, Torshammer=31669, BenignOnly=1358)}
dfs = {}
for bs in (1, 2):
    files = sorted(glob.glob(os.path.join(root, f'BS{bs}_each_attack_csv', '*.csv')))
    print(f'\nBS{bs}: {len(files)} files')
    for f in files:
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        name = os.path.basename(f)[:-5]  # strip "<bs>.csv"
        dfs[(bs, name)] = d
        key = name if name in SEG[bs] else 'BenignOnly'
        print(f'  {os.path.basename(f):18s} rows={len(d):7d}  seg1_block={SEG[1].get(key)}  seg2_block={SEG[2].get(key)}'
              f'  benign={int((d["Label"] == "Benign").sum())}')

# --- 2. Benign rows in UDPFlood1 vs attack rows in UDPFlood2
a = dfs[(1, 'UDPFlood')]; b = dfs[(2, 'UDPFlood')]
A = a[a['Label'] == 'Benign'].reset_index(drop=True)
B = b[b['Label'] != 'Benign'].reset_index(drop=True)
print(f'\nBS1 UDPFlood Benign rows={len(A)}  BS2 UDPFlood attack rows={len(B)}  attack types BS2={sorted(set(b["Attack Type"]))}')

ID = ['StartTime', 'LastTime', 'SrcMac', 'DstMac', 'SrcAddr', 'DstAddr', 'Proto', 'Sport', 'Dport', 'sIpId', 'dIpId']
FLOW = ['Dur', 'TotPkts', 'SrcBytes', 'DstBytes', 'sTtl', 'dTtl', 'State', 'Cause']
n = min(len(A), len(B))
for c in ID + FLOW + ['Seq', 'Offset']:
    if c in A and c in B:
        eq = (A[c].iloc[:n].values == B[c].iloc[:n].values).mean()
        print(f'  same-order equality {c:10s}: {eq:.4%}')

# order-free: how many A rows have an exact twin in B on identity fields
key = [c for c in ['StartTime', 'SrcAddr', 'DstAddr', 'Sport', 'Dport', 'Proto', 'sIpId', 'Dur', 'SrcBytes'] if c in A]
ka = A[key].astype(str).agg('|'.join, axis=1); kb = B[key].astype(str).agg('|'.join, axis=1)
print(f'\n  A rows whose identity key {key} exists in B: {ka.isin(set(kb)).mean():.4%}')

# who sends group A? compare against attackers in each BS UDPFlood file
for lbl, d in (('BS1 UDPFlood attack', a[a['Label'] != 'Benign']), ('BS1 UDPFlood benign', A),
               ('BS2 UDPFlood attack', B), ('BS2 UDPFlood benign', b[b['Label'] == 'Benign'])):
    print(f'\n[{lbl}] n={len(d)}')
    for c in ('SrcMac', 'DstMac', 'DstAddr', 'Proto', 'Dport', 'sTtl'):
        print(f'   {c:8s}', d[c].value_counts().head(4).to_dict())
    st = d['StartTime'].str.slice(0, 2)
    print('   minute  ', st.value_counts().sort_index().to_dict())
