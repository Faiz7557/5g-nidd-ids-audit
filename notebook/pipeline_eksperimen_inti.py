# %% [markdown]
# # Pipeline Eksperimen Inti: Keandalan IDS 5G pada 5G-NIDD
#
# Notebook ini menjalankan eksperimen **inti** dari `Elaborasi_Topik2_5G-NIDD.md` (Bagian 8.11):
#
# | Kode | Eksperimen | Data | Pembagian |
# |---|---|---|---|
# | E1 | Kebocoran `Seq`/`Offset` | A | P1 |
# | E4 | Uji antar-BS dua arah + pola baru (P4) | A, B | P3a, P3b |
# | E5 | Pengaruh TTL dan hop, 9 kelas dan biner | B | P3a, P3b |
# | E10 | Fitur sisi sumber vs sisi tujuan | B | P1, P3a, P3b |
# | E3 | Unit evaluasi: acak vs per pola vs per flow | A, B, C | P1, P2-pola, P2-flow |
# | E8 | Sensitivitas label | S1, S2 | P1, P2-flow, P3a, P3b |
#
# **Data:** `BTS1_BTS2_fields_preserved.csv` resmi dari Etsin (CC BY 4.0,
# DOI 10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361). Barisnya sama 1:1 dengan `Combined.csv`, ditambah IP dan port.
# IP, port, dan waktu **hanya** dipakai untuk audit dan pengelompokan flow, **tidak pernah** sebagai fitur.
#
# **Cara pakai di Kaggle:** aktifkan *Internet* (notebook mengunduh data dari Etsin jika data belum dilampirkan)
# dan pilih *Accelerator* GPU agar XGBoost lebih cepat. Hasil disimpan bertahap di `/kaggle/working/`.
#
# **Penyederhanaan yang disengaja (dicatat agar bisa dipertanggungjawabkan):**
# - *Tuning* memakai sampel data latih (maks. 150.000 baris) dengan validasi per flow, terpisah untuk setiap
#   model, data, skenario, target, dan kelompok fitur. Setelan terbaiknya dipakai ulang untuk semua *seed*/*fold*.
# - Untuk P2, *tuning* dilakukan sekali pada data latih *fold* pertama.
# - Random Forest memakai 100 pohon (grid 300 pohon di rancangan dibuang karena waktu).
# - XGBoost memakai *random search* 8 dari 36 kombinasi.

# %%
import os, sys, io, json, time, glob, hashlib, pickle, zipfile, shutil, platform, warnings, subprocess, urllib.request
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.dummy import DummyClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, StratifiedGroupKFold, ParameterGrid
from sklearn.metrics import f1_score, matthews_corrcoef, average_precision_score, confusion_matrix
import xgboost as xgb

warnings.filterwarnings('ignore')
# Kaggle menetapkan KAGGLE_KERNEL_RUN_TYPE; jangan cek path '/kaggle/working' karena di Windows bisa jadi C:\kaggle\working
ON_KAGGLE = 'KAGGLE_KERNEL_RUN_TYPE' in os.environ
MODE = os.environ.get('PIPELINE_MODE', 'FULL')  # 'SMOKE' = uji cepat dengan sampel kecil
OUT = '/kaggle/working' if ON_KAGGLE else os.environ.get('PIPELINE_OUT', 'out')
FIG = os.path.join(OUT, 'figures')
os.makedirs(FIG, exist_ok=True)

CFG = {
    'FULL':  dict(seeds=[0, 1, 2], n_folds=5, tune_rows=150_000, n_tune_xgb=8, sample_frac=None, budget_h=10.5),
    'SMOKE': dict(seeds=[0], n_folds=2, tune_rows=6_000, n_tune_xgb=2, sample_frac=0.03, budget_h=1.0),
}[MODE]
RUN_EXPS = os.environ.get('PIPELINE_EXPS', 'E1,E4,E5,E10,E3,E8').split(',')
T0 = time.time()


def gpu_available():
    try:
        return subprocess.run(['nvidia-smi'], capture_output=True).returncode == 0
    except Exception:
        return False


DEVICE = 'cuda' if gpu_available() else 'cpu'
print(f'MODE={MODE} DEVICE={DEVICE} OUT={OUT} EXPS={RUN_EXPS}')
print(f'Python {platform.python_version()} | pandas {pd.__version__} | numpy {np.__version__} | '
      f'scikit-learn {sklearn.__version__} | xgboost {xgb.__version__} | CPU {os.cpu_count()} | {platform.platform()}')

# %% [markdown]
# ## 1. Data: cari file lokal atau unduh dari Etsin, lalu cek SHA-256

# %%
DATASET_ID = '9d13ef28-2ca7-44b0-9950-225359afac65'
PKG = DATASET_ID + '_w0m37vqp.zip'
PKG_SHA = '005a52fec21076107db379d693c134ed9346c019604ee24c8aa992aa491a4be8'
CSV_NAME = 'BTS1_BTS2_fields_preserved.csv'
CSV_SHA = '37287d5188006135d9575687439e47148c5b7adb1a139bd7cd37acc11cec1b9d'
TMP = '/tmp/5gnidd' if ON_KAGGLE else os.path.join(OUT, 'data')
os.makedirs(TMP, exist_ok=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def locate_csv():
    roots = (['/kaggle/input'] if ON_KAGGLE else []) + [os.environ.get('PIPELINE_DATA', '.'), TMP]
    for r in roots:
        for pat in (CSV_NAME, 'BTS1_BTS2_fields_preserved*.zip'):
            hits = sorted(glob.glob(os.path.join(r, '**', pat), recursive=True))
            if hits:
                return hits[0]
    return None


def download_from_etsin():
    body = json.dumps({'cr_id': DATASET_ID, 'package': PKG}).encode()
    req = urllib.request.Request('https://etsin.fairdata.fi/api/download/authorize', data=body,
                                 headers={'Content-Type': 'application/json'})
    url = json.load(urllib.request.urlopen(req, timeout=60))['url']
    pkg_path = os.path.join(TMP, 'pkg_fields_preserved.zip')
    t = time.time()
    with urllib.request.urlopen(url, timeout=1800) as r, open(pkg_path, 'wb') as f:
        shutil.copyfileobj(r, f, 1 << 20)
    print(f'unduh paket {os.path.getsize(pkg_path) / 1e6:.1f} MB dalam {time.time() - t:.0f} s')
    assert sha256(pkg_path) == PKG_SHA, 'SHA-256 paket Etsin tidak cocok'
    return pkg_path


def extract_csv(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(TMP)
    inner = os.path.join(TMP, 'BTS1_BTS2_fields_preserved.zip')
    if os.path.exists(inner) and os.path.abspath(inner) != os.path.abspath(zip_path):
        with zipfile.ZipFile(inner) as z:
            z.extractall(TMP)
    return os.path.join(TMP, CSV_NAME)


path = locate_csv()
if path is None:
    print('Data tidak ditemukan sebagai input; mengunduh dari Etsin ...')
    path = download_from_etsin()
if path.endswith('.zip'):
    path = extract_csv(path)
print('CSV:', path)
assert sha256(path) == CSV_SHA, 'SHA-256 CSV tidak cocok dengan file resmi'
print('SHA-256 cocok:', CSV_SHA)

# %% [markdown]
# ## 2. Muat kolom, buat penanda BS, flow, pola, grup A/B, dan versi data

# %%
IDX = 'Unnamed: 0'
LAB = ['Label', 'Attack Type', 'Attack Tool']
F46 = ['Dur', 'RunTime', 'Mean', 'Sum', 'Min', 'Max', 'Proto', 'sTos', 'dTos', 'sDSb', 'dDSb', 'sTtl', 'dTtl',
       'sHops', 'dHops', 'Cause', 'TotPkts', 'SrcPkts', 'DstPkts', 'TotBytes', 'SrcBytes', 'DstBytes', 'sMeanPktSz',
       'dMeanPktSz', 'Load', 'SrcLoad', 'DstLoad', 'Loss', 'SrcLoss', 'DstLoss', 'pLoss', 'SrcGap', 'DstGap', 'Rate',
       'SrcRate', 'DstRate', 'State', 'SrcWin', 'DstWin', 'sVid', 'dVid', 'SrcTCPBase', 'DstTCPBase', 'TcpRtt',
       'SynAck', 'AckDat']
META = ['SrcAddr', 'DstAddr', 'Sport', 'Dport']
CAT = ['Proto', 'State', 'Cause', 'sDSb', 'dDSb']
TARGET_IP = '10.41.150.68'

t = time.time()
df = pd.read_csv(path, usecols=[IDX, 'Seq', 'Offset'] + F46 + LAB + META, low_memory=False)
for c in CAT + META:
    df[c] = df[c].astype('object')
print(f'dimuat {df.shape} dalam {time.time() - t:.0f} s')

df['bs'] = ((df[IDX].diff() < 0).cumsum() + 1).astype(np.int8)
df['blk'] = ((df['Offset'].diff() < 0).cumsum() + 1).astype(np.int8)
df['pat'] = pd.util.hash_pandas_object(df[F46], index=False).values
df['flow'] = pd.util.hash_pandas_object(df[['bs', 'SrcAddr', 'DstAddr', 'Sport', 'Dport', 'Proto']], index=False).values
df['grupA'] = (df.bs == 1) & (df.Label == 'Benign') & (df.DstAddr == TARGET_IP)
df['grupB'] = (df.bs == 2) & (df['Attack Type'] == 'UDPFlood')
print('grup A:', int(df.grupA.sum()), ' grup B:', int(df.grupB.sum()))

if CFG['sample_frac']:
    df = (df.groupby(['bs', 'Attack Type'], group_keys=False)
            .apply(lambda g: g.sample(frac=CFG['sample_frac'], random_state=0))
            .sort_index().reset_index(drop=True))
    print('SMOKE: sampel', df.shape)

CLASSES = sorted(df['Attack Type'].unique())
C = {c: i for i, c in enumerate(CLASSES)}
BEN, ICMP = C['Benign'], C['ICMPFlood']
y9_base = df['Attack Type'].map(C).values.astype(np.int16)
y9_s1 = y9_base.copy()
y9_s1[df.grupA.values] = C['UDPFlood']
Y9 = {'A': y9_base, 'B': y9_base, 'C': y9_base, 'S1': y9_s1, 'S2': y9_base}

ix = df.index.values
B_idx = ix[~df.grupA.values]
dupC = df.loc[B_idx].duplicated(['pat', 'Attack Type']).values
VERS = {'A': ix, 'B': B_idx, 'C': B_idx[~dupC], 'S1': ix, 'S2': ix[~(df.grupA | df.grupB).values]}
print({k: len(v) for k, v in VERS.items()})

FEATS = {
    'F0': ['Seq', 'Offset'], 'Seq': ['Seq'], 'Offset': ['Offset'],
    'F1': F46 + ['Seq', 'Offset'], 'F2': F46,
    'F3': [c for c in F46 if c not in ('sTtl', 'dTtl', 'sHops', 'dHops')],
    'Fsrc': ['Proto', 'sTos', 'sDSb', 'sTtl', 'sHops', 'SrcPkts', 'SrcBytes', 'sMeanPktSz', 'SrcLoad', 'SrcLoss',
             'SrcGap', 'SrcRate', 'SrcWin', 'SrcTCPBase'],
    'Fdst': ['dTos', 'dDSb', 'dTtl', 'dHops', 'DstPkts', 'DstBytes', 'dMeanPktSz', 'DstLoad', 'DstLoss', 'DstGap',
             'DstRate', 'DstWin', 'DstTCPBase', 'SynAck'],
}

# %% [markdown]
# ## 3. Audit singkat: angka kunci harus sama dengan audit data resmi

# %%
def ceiling(idx, y):
    g = pd.DataFrame({'p': df.pat.values[idx], 'y': y[idx]}).groupby(['p', 'y']).size()
    return g.groupby(level=0).max().sum() / len(idx)


AUDIT = {
    'rows': len(df), 'grupA': int(df.grupA.sum()), 'grupB': int(df.grupB.sum()),
    'blocks': int(df.blk.nunique()), **{f'n_{k}': len(v) for k, v in VERS.items()},
    'ceiling_A_9c': ceiling(VERS['A'], y9_base), 'ceiling_B_9c': ceiling(VERS['B'], y9_base),
    'ceiling_A_bin': ceiling(VERS['A'], (y9_base != BEN).astype(int)),
    'ceiling_B_bin': ceiling(VERS['B'], (y9_base != BEN).astype(int)),
}
print(json.dumps(AUDIT, indent=1))
if MODE == 'FULL':
    assert AUDIT['rows'] == 1_215_890 and AUDIT['grupA'] == 281_529 and AUDIT['grupB'] == 281_529
    assert AUDIT['blocks'] == 20 and AUDIT['n_B'] == 934_361 and AUDIT['n_C'] == 374_947 and AUDIT['n_S2'] == 652_832
    assert abs(AUDIT['ceiling_A_bin'] - 0.768458) < 1e-5 and AUDIT['ceiling_B_bin'] == 1.0
json.dump(AUDIT, open(os.path.join(OUT, 'audit.json'), 'w'), indent=1)

# %% [markdown]
# ## 4. Preprocessing, model, tuning, dan evaluasi
#
# Semua parameter preprocessing dipelajari dari data latih saja. Kategori memakai one-hot (kategori baru diabaikan),
# nilai numerik kosong diisi -1 dan diberi penanda kosong.

# %%
GRIDS = {
    'dt': list(ParameterGrid({'max_depth': [10, 20, None], 'min_samples_leaf': [1, 5, 20]})),
    'rf': list(ParameterGrid({'n_estimators': [100], 'max_depth': [20, None], 'min_samples_leaf': [1, 5]})),
    'xgb': list(ParameterGrid({'n_estimators': [100, 300], 'max_depth': [4, 6, 8],
                               'learning_rate': [0.05, 0.1, 0.2], 'subsample': [0.8, 1.0]})),
}
if MODE == 'SMOKE':
    GRIDS = {k: v[:2] for k, v in GRIDS.items()}
TUNED_PATH = os.path.join(OUT, 'tuned_params.json')
TUNED = json.load(open(TUNED_PATH)) if os.path.exists(TUNED_PATH) else {}


def make_pre(feats):
    cats = [c for c in feats if c in CAT]
    nums = [c for c in feats if c not in CAT]
    parts = []
    if nums:
        parts.append(('num', SimpleImputer(strategy='constant', fill_value=-1, add_indicator=True,
                                           keep_empty_features=True), nums))
    if cats:
        parts.append(('cat', Pipeline([('imp', SimpleImputer(strategy='constant', fill_value='NA')),
                                       ('oh', OneHotEncoder(handle_unknown='ignore', sparse_output=False,
                                                            dtype=np.float32))]), cats))
    return ColumnTransformer(parts, sparse_threshold=0)


def make_model(name, params, seed, n_classes):
    if name == 'majority':
        return DummyClassifier(strategy='most_frequent')
    if name == 'dt':
        return DecisionTreeClassifier(random_state=seed, **params)
    if name == 'rf':
        return RandomForestClassifier(random_state=seed, n_jobs=-1, **params)
    return xgb.XGBClassifier(tree_method='hist', device=DEVICE, random_state=seed, n_jobs=-1,
                             eval_metric='logloss' if n_classes == 2 else 'mlogloss', **params)


def fit_predict(name, params, seed, feats, tr, te, y):
    classes = np.unique(y[tr])
    pre = make_pre(feats)
    t = time.time()
    Xtr = pre.fit_transform(df.loc[tr, feats]).astype(np.float32)
    model = make_model(name, params, seed, len(classes))
    model.fit(Xtr, np.searchsorted(classes, y[tr]))
    fit_s = time.time() - t
    t = time.time()
    Xte = pre.transform(df.loc[te, feats]).astype(np.float32)
    pred = classes[np.asarray(model.predict(Xte)).astype(int).ravel()]
    pred_s = time.time() - t
    proba = None
    if len(classes) == 2 and set(classes) == {0, 1}:
        proba = model.predict_proba(Xte)[:, 1]
    size = len(pickle.dumps((pre, model)))
    return pred, proba, fit_s, pred_s, size


def macro_f1(yt, yp):
    labels = np.unique(yt)
    return f1_score(yt, yp, labels=labels, average='macro', zero_division=0)


def tune(name, data, scen, target, tr, y, feat):
    key = f'{name}|{data}|{scen}|{target}|{feat}'
    if name == 'majority':
        return {}
    if key in TUNED:
        return TUNED[key]
    grid = GRIDS[name]
    if name == 'xgb' and len(grid) > CFG['n_tune_xgb']:
        pick = np.random.default_rng(0).choice(len(grid), CFG['n_tune_xgb'], replace=False)
        grid = [grid[i] for i in sorted(pick)]
    sub = tr
    if len(tr) > CFG['tune_rows']:
        try:
            sub, _ = train_test_split(tr, train_size=CFG['tune_rows'], stratify=y[tr], random_state=0)
        except ValueError:
            sub = np.random.default_rng(0).choice(tr, CFG['tune_rows'], replace=False)
    a, b = next(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(sub, y[sub], df.flow.values[sub]))
    best, best_s = None, -1
    t = time.time()
    for p in grid:
        pred = fit_predict(name, p, 0, FEATS[feat], sub[a], sub[b], y)[0]
        s = macro_f1(y[sub[b]], pred)
        if s > best_s:
            best, best_s = p, s
    best = {k: (None if v is None else (int(v) if isinstance(v, (int, np.integer)) else float(v)))
            for k, v in best.items()}
    TUNED[key] = best
    json.dump(TUNED, open(TUNED_PATH, 'w'), indent=1)
    print(f'  tuning {key}: {best} (val macro-F1 {best_s:.4f}, {len(grid)} kombinasi, {time.time() - t:.0f} s)')
    return best


def group_mode(f, v):
    s = pd.DataFrame({'f': f, 'v': v}).groupby(['f', 'v']).size().reset_index(name='n')
    return s.sort_values(['f', 'n']).drop_duplicates('f', keep='last').set_index('f')['v']


def metrics(y9t, pred, target, proba=None, flows=None, prefix=''):
    r = {}
    if target == '9c':
        yt = y9t
        att_t, att_p = yt != BEN, pred != BEN
        r['macro_f1'] = macro_f1(yt, pred)
        lab = [c for c in np.unique(yt) if c != ICMP]
        r['macro_f1_noICMP'] = f1_score(yt, pred, labels=lab, average='macro', zero_division=0) if lab else np.nan
        for k, c in enumerate(CLASSES):
            m, mp = yt == k, pred == k
            r[f'rec_{c}'] = (pred[m] == k).mean() if m.any() else np.nan
            r[f'prec_{c}'] = (yt[mp] == k).mean() if mp.any() else np.nan
    else:
        yt = (y9t != BEN).astype(int)
        att_t, att_p = yt == 1, pred == 1
        r['macro_f1'] = f1_score(yt, pred, average='macro', zero_division=0)
        if proba is not None and yt.min() != yt.max():
            r['pr_auc'] = average_precision_score(yt, proba)
    r['acc'] = (pred == yt).mean()
    r['mcc'] = matthews_corrcoef(yt, pred) if len(np.unique(yt)) > 1 else np.nan
    r['fpr'] = att_p[~att_t].mean() if (~att_t).any() else np.nan
    r['det_rate'] = att_p[att_t].mean() if att_t.any() else np.nan
    r['n'] = len(yt)
    for k, c in enumerate(CLASSES):
        m = y9t == k
        r[f'n_{c}'] = int(m.sum())
        if c != 'Benign':
            r[f'det_{c}'] = att_p[m].mean() if m.any() else np.nan
    if flows is not None:
        ft = group_mode(flows, yt)
        fp = group_mode(flows, pred).reindex(ft.index).values
        ft = ft.values
        fa_t = ft != (BEN if target == '9c' else 0)
        fa_p = fp != (BEN if target == '9c' else 0)
        r['flow_n'] = len(ft)
        r['flow_macro_f1'] = macro_f1(ft, fp) if target == '9c' else f1_score(ft, fp, average='macro', zero_division=0)
        r['flow_fpr'] = fa_p[~fa_t].mean() if (~fa_t).any() else np.nan
        r['flow_det_rate'] = fa_p[fa_t].mean() if fa_t.any() else np.nan
        if target == '9c':
            for k, c in enumerate(CLASSES):
                m = ft == k
                r[f'flow_rec_{c}'] = (fp[m] == k).mean() if m.any() else np.nan
    return {prefix + k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in r.items()}

# %% [markdown]
# ## 5. Rencana eksperimen
#
# Run yang identik antar-eksperimen (misalnya XGBoost data B, F2, P3a) hanya dijalankan sekali dan diberi
# beberapa label eksperimen. Hasil ditulis per run ke `results.jsonl`, sehingga notebook bisa dilanjutkan.

# %%
SEEDS, FOLDS = CFG['seeds'], list(range(CFG['n_folds']))
PLAN = {}


def add(exp, data, feat, scen, model, target, reps):
    for rep in reps:
        key = f'{data}|{feat}|{scen}|{rep}|{model}|{target}'
        PLAN.setdefault(key, dict(key=key, data=data, feat=feat, scen=scen, rep=rep, model=model,
                                  target=target, exps=[]))
        if exp not in PLAN[key]['exps']:
            PLAN[key]['exps'].append(exp)


for exp in RUN_EXPS:
    if exp == 'E1':
        for f in ['F0', 'Seq', 'Offset']:
            for tg in ['9c', 'bin']:
                add('E1', 'A', f, 'P1', 'dt', tg, SEEDS)
    if exp == 'E4':
        for d in ['A', 'B']:
            for f in ['F1', 'F2']:
                for s in ['P3a', 'P3b']:
                    add('E4', d, f, s, 'majority', '9c', [0])
                    for m in ['dt', 'rf', 'xgb']:
                        add('E4', d, f, s, m, '9c', SEEDS)
    if exp == 'E5':
        for f in ['F2', 'F3']:
            for s in ['P3a', 'P3b']:
                for tg in ['9c', 'bin']:
                    add('E5', 'B', f, s, 'xgb', tg, SEEDS)
    if exp == 'E10':
        for f in ['F2', 'Fsrc', 'Fdst']:
            for s in ['P1', 'P3a', 'P3b']:
                add('E10', 'B', f, s, 'xgb', '9c', SEEDS)
    if exp == 'E3':
        for d in ['A', 'B', 'C']:
            add('E3', d, 'F2', 'P1', 'majority', '9c', [0])
            for m in ['dt', 'xgb']:
                add('E3', d, 'F2', 'P1', m, '9c', SEEDS)
                add('E3', d, 'F2', 'P2pola', m, '9c', FOLDS)
                add('E3', d, 'F2', 'P2flow', m, '9c', FOLDS)
    if exp == 'E8':
        for d in ['S1', 'S2']:
            add('E8', d, 'F2', 'P1', 'xgb', '9c', SEEDS)
            add('E8', d, 'F2', 'P2flow', 'xgb', '9c', FOLDS)
            for s in ['P3a', 'P3b']:
                add('E8', d, 'F2', s, 'xgb', '9c', SEEDS)
print(f'{len(PLAN)} run unik;', pd.Series([p["model"] for p in PLAN.values()]).value_counts().to_dict())

# %% [markdown]
# ## 6. Jalankan
#
# Pembagian: **P1** acak terstratifikasi (latih 85%, tes 15%; validasi tuning diambil dari data latih),
# **P2-pola**/**P2-flow** `StratifiedGroupKFold` 5 fold dengan grup pola 46 fitur / flow 5-tuple,
# **P3a** latih BS1 uji BS2, **P3b** latih BS2 uji BS1. **P4** = baris tes P3 yang pola 46 fiturnya tidak ada
# di data latih (dilaporkan dengan awalan `p4_`).

# %%
RES_PATH = os.path.join(OUT, 'results.jsonl')
CONF_PATH = os.path.join(OUT, 'confusions.jsonl')
SYN_PATH = os.path.join(OUT, 'synflood_breakdown.jsonl')
DONE = set()
if os.path.exists(RES_PATH):
    DONE = {json.loads(l)['key'] for l in open(RES_PATH)}
SPLITS = {}


def split(data, scen, rep, y):
    idx = VERS[data]
    if scen == 'P1':
        return train_test_split(idx, test_size=0.15, stratify=y[idx], random_state=rep)
    if scen in ('P2pola', 'P2flow'):
        if (data, scen) not in SPLITS:
            groups = (df.pat if scen == 'P2pola' else df.flow).values[idx]
            t = time.time()
            SPLITS[(data, scen)] = list(StratifiedGroupKFold(CFG['n_folds'], shuffle=True, random_state=0)
                                        .split(idx, y[idx], groups))
            print(f'  split {data} {scen}: {time.time() - t:.0f} s')
        a, b = SPLITS[(data, scen)][rep]
        return idx[a], idx[b]
    bs = df.bs.values[idx]
    tr_bs = 1 if scen == 'P3a' else 2
    return idx[bs == tr_bs], idx[bs != tr_bs]


def append(path, rec):
    with open(path, 'a') as f:
        f.write(json.dumps(rec, default=lambda o: None if o is None else (o.item() if hasattr(o, 'item') else str(o))) + '\n')


skipped = []
for i, spec in enumerate(PLAN.values()):
    if spec['key'] in DONE:
        continue
    if time.time() - T0 > CFG['budget_h'] * 3600:
        skipped.append(spec['key'])
        continue
    d, f, s, rep, m, tg = spec['data'], spec['feat'], spec['scen'], spec['rep'], spec['model'], spec['target']
    y9 = Y9[d]
    y = y9 if tg == '9c' else (y9 != BEN).astype(np.int16)
    tr, te = split(d, s, rep, y9)
    params = tune(m, d, s, tg, tr, y, f)
    seed = rep if s in ('P1', 'P3a', 'P3b') else 0
    pred, proba, fit_s, pred_s, size = fit_predict(m, params, seed, FEATS[f], tr, te, y)
    rec = dict(spec, params=json.dumps(params), n_train=len(tr), n_test=len(te), fit_s=fit_s,
               pred_us_per_row=pred_s / len(te) * 1e6, model_bytes=size)
    rec.update(metrics(y9[te], pred, tg, proba, df.flow.values[te]))
    if s in ('P3a', 'P3b'):
        new = ~np.isin(df.pat.values[te], df.pat.values[tr])
        rec['p4_frac'] = float(new.mean())
        if new.any():
            rec.update(metrics(y9[te][new], pred[new], tg, None if proba is None else proba[new], prefix='p4_'))
    append(RES_PATH, rec)
    if m == 'xgb' and rep == 0 and s in ('P3a', 'P3b', 'P1'):
        yt = y9[te] if tg == '9c' else (y9[te] != BEN).astype(int)
        labels = list(range(len(CLASSES))) if tg == '9c' else [0, 1]
        append(CONF_PATH, dict(key=spec['key'], labels=labels, cm=confusion_matrix(yt, pred, labels=labels).tolist()))
    if m == 'xgb' and rep == 0 and d == 'B' and s == 'P3b':
        syn = y9[te] == C['SYNFlood']
        sub = df.loc[te[syn], ['State', 'sTtl']].assign(pred=[CLASSES[p] if tg == '9c' else ['Benign', 'Attack'][p]
                                                               for p in pred[syn]])
        tab = sub.groupby(['State', 'sTtl', 'pred']).size().reset_index(name='n')
        append(SYN_PATH, dict(key=spec['key'], rows=tab.to_dict('records')))
    print(f"[{i + 1}/{len(PLAN)}] {spec['key']} {spec['exps']} macroF1={rec['macro_f1']:.4f} fpr={rec['fpr']:.4%} "
          f"det={rec['det_rate']:.4%} fit={fit_s:.0f}s t={((time.time() - T0) / 60):.0f}m")
print(f'selesai dalam {(time.time() - T0) / 3600:.2f} jam; dilewati karena batas waktu: {len(skipped)}')
json.dump(skipped, open(os.path.join(OUT, 'skipped.json'), 'w'), indent=1)

# %% [markdown]
# ## 7. Ringkasan: rata-rata ± simpangan baku per konfigurasi

# %%
R = pd.read_json(RES_PATH, lines=True)
R['exp'] = R['exps'].apply(lambda e: ','.join(e))
COLS = ['macro_f1', 'macro_f1_noICMP', 'acc', 'fpr', 'det_rate', 'flow_macro_f1', 'flow_fpr', 'flow_det_rate',
        'rec_SYNFlood', 'rec_UDPScan', 'det_SYNFlood', 'p4_frac', 'p4_macro_f1', 'p4_fpr', 'fit_s', 'pred_us_per_row']
GRP = ['data', 'feat', 'scen', 'model', 'target']


def summary(exp):
    sub = R[R['exps'].apply(lambda e: exp in e)]
    if sub.empty:
        return None
    cols = [c for c in COLS if c in sub]
    g = sub.groupby(GRP)[cols]
    out = g.mean().round(4).astype(str) + ' ± ' + g.std().fillna(0).round(4).astype(str)
    out.insert(0, 'runs', g.size())
    return out


for exp in RUN_EXPS:
    s = summary(exp)
    if s is not None:
        print(f'\n===== {exp} =====')
        print(s.to_string())
        s.to_csv(os.path.join(OUT, f'summary_{exp}.csv'))

per_class = R.groupby(GRP)[[c for c in R if c.startswith('rec_')]].mean().round(4)
per_class.to_csv(os.path.join(OUT, 'summary_recall_per_class.csv'))

# %% [markdown]
# ## 8. Grafik

# %%
import matplotlib
import matplotlib.pyplot as plt


def bar(sub, x, hue, val, title, fname, ylabel):
    if sub.empty or val not in sub:
        return
    piv = sub.groupby([x, hue])[val].agg(['mean', 'std']).reset_index()
    xs, hs = list(dict.fromkeys(piv[x])), list(dict.fromkeys(piv[hue]))
    w = 0.8 / len(hs)
    fig, ax = plt.subplots(figsize=(max(6, len(xs) * 1.4), 4))
    for j, h in enumerate(hs):
        p = piv[piv[hue] == h].set_index(x).reindex(xs)
        ax.bar(np.arange(len(xs)) + j * w, p['mean'], w, yerr=p['std'].fillna(0), label=str(h), capsize=2)
    ax.set_xticks(np.arange(len(xs)) + w * (len(hs) - 1) / 2)
    ax.set_xticklabels(xs, rotation=20, ha='right')
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname), dpi=130)
    plt.show()
    plt.close(fig)


has = lambda e: R['exps'].apply(lambda x: e in x)
e3 = R[has('E3') & (R.model != 'majority')].assign(cfg=lambda d: d.data + ' ' + d.scen)
bar(e3, 'cfg', 'model', 'macro_f1', 'E3: macro-F1 per unit evaluasi', 'e3_macro_f1.png', 'macro-F1')
bar(e3, 'cfg', 'model', 'flow_macro_f1', 'E3: macro-F1 per flow', 'e3_flow_macro_f1.png', 'macro-F1 (flow)')
e4 = R[has('E4')].assign(cfg=lambda d: d.data + ' ' + d.feat + ' ' + d.scen)
bar(e4, 'cfg', 'model', 'macro_f1', 'E4: macro-F1 antar-BS', 'e4_macro_f1.png', 'macro-F1')
bar(e4, 'cfg', 'model', 'fpr', 'E4: FPR antar-BS', 'e4_fpr.png', 'FPR')
e5 = R[has('E5')].assign(cfg=lambda d: d.target + ' ' + d.scen)
bar(e5, 'cfg', 'feat', 'det_SYNFlood', 'E5: SYN Flood terdeteksi (F2 vs tanpa TTL/hop)', 'e5_det_syn.png', 'detection rate')
bar(e5[e5.target == '9c'], 'scen', 'feat', 'rec_UDPScan', 'E5: recall UDP Scan', 'e5_rec_udpscan.png', 'recall')
e10 = R[has('E10')]
bar(e10, 'scen', 'feat', 'macro_f1', 'E10: sisi sumber vs tujuan (macro-F1)', 'e10_macro_f1.png', 'macro-F1')
bar(e10, 'scen', 'feat', 'fpr', 'E10: sisi sumber vs tujuan (FPR)', 'e10_fpr.png', 'FPR')
e8 = R[(has('E8') | (has('E3') & (R.data == 'B') & (R.model == 'xgb')) |
        (has('E4') & (R.data == 'B') & (R.feat == 'F2') & (R.model == 'xgb')))]
bar(e8, 'scen', 'data', 'macro_f1', 'E8: sensitivitas label (B vs S1 vs S2)', 'e8_macro_f1.png', 'macro-F1')

if os.path.exists(CONF_PATH):
    for l in open(CONF_PATH):
        c = json.loads(l)
        if not c['key'].startswith('B|F2|P3') or not c['key'].endswith('|xgb|9c'):
            continue
        cm = np.array(c['cm'], dtype=float)
        cmn = cm / np.maximum(cm.sum(1, keepdims=True), 1)
        fig, ax = plt.subplots(figsize=(7, 6))
        ax.imshow(cmn, cmap='Blues', vmin=0, vmax=1)
        ax.set_xticks(range(len(CLASSES)))
        ax.set_xticklabels(CLASSES, rotation=60, ha='right', fontsize=8)
        ax.set_yticks(range(len(CLASSES)))
        ax.set_yticklabels(CLASSES, fontsize=8)
        for a_ in range(len(CLASSES)):
            for b_ in range(len(CLASSES)):
                if cm[a_, b_]:
                    ax.text(b_, a_, int(cm[a_, b_]), ha='center', va='center', fontsize=6,
                            color='white' if cmn[a_, b_] > 0.5 else 'black')
        ax.set_xlabel('prediksi')
        ax.set_ylabel('label')
        ax.set_title('Confusion matrix ' + c['key'])
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, 'cm_' + c['key'].replace('|', '_') + '.png'), dpi=130)
        plt.show()
        plt.close(fig)

if os.path.exists(SYN_PATH):
    for l in open(SYN_PATH):
        s_ = json.loads(l)
        print('\nSYN Flood BS1 per State/sTtl/prediksi -', s_['key'])
        print(pd.DataFrame(s_['rows']).pivot_table(index=['State', 'sTtl'], columns='pred', values='n',
                                                   fill_value=0).to_string())

# %% [markdown]
# ## 9. Ringkasan utama

# %%
def pick(q, col):
    s = R.query(q)[col] if col in R else pd.Series(dtype=float)
    return f'{s.mean():.4f} ± {s.std():.4f} (n={len(s)})' if len(s) else 'belum dijalankan'


HEAD = {
    'E1 DT Seq+Offset, A, acak, 9 kelas: macro-F1': pick("feat=='F0' and data=='A' and target=='9c'", 'macro_f1'),
    'E3 XGB B acak: macro-F1': pick("data=='B' and scen=='P1' and model=='xgb' and feat=='F2' and target=='9c'", 'macro_f1'),
    'E3 XGB B per pola: macro-F1': pick("data=='B' and scen=='P2pola' and model=='xgb'", 'macro_f1'),
    'E3 XGB B per flow: macro-F1': pick("data=='B' and scen=='P2flow' and model=='xgb'", 'macro_f1'),
    'E4 XGB A F2 BS2->BS1: FPR': pick("data=='A' and feat=='F2' and scen=='P3b' and model=='xgb'", 'fpr'),
    'E4 XGB B F2 BS2->BS1: macro-F1': pick("data=='B' and feat=='F2' and scen=='P3b' and model=='xgb' and target=='9c'", 'macro_f1'),
    'E5 XGB biner B F2 BS2->BS1: SYN Flood terdeteksi': pick("data=='B' and feat=='F2' and scen=='P3b' and target=='bin'", 'det_SYNFlood'),
    'E5 XGB biner B F3 BS2->BS1: SYN Flood terdeteksi': pick("data=='B' and feat=='F3' and scen=='P3b' and target=='bin'", 'det_SYNFlood'),
    'E10 XGB B Fsrc BS2->BS1: macro-F1': pick("data=='B' and feat=='Fsrc' and scen=='P3b'", 'macro_f1'),
    'E10 XGB B Fdst BS2->BS1: FPR': pick("data=='B' and feat=='Fdst' and scen=='P3b'", 'fpr'),
}
for k, v in HEAD.items():
    print(f'{k:55s} {v}')
json.dump(HEAD, open(os.path.join(OUT, 'headline.json'), 'w'), indent=1)
print('\nfile hasil:', sorted(os.listdir(OUT)))
