# %% [markdown]
# # Pipeline Model Zoo: 14 model × semua eksperimen inti pada 5G-NIDD
#
# Lanjutan dari `pipeline_eksperimen_inti.py` (notebook lama dibekukan karena menjadi sumber angka paper v2).
# Notebook ini menjalankan **semua eksperimen inti (E1, E3, E4, E5, E8, E10) untuk semua keluarga model**, lalu
# studi *tuning* (E12) pada dua model terbaik, explainability, dan analisis kesalahan.
#
# | Keluarga | Model (kode) |
# |---|---|
# | Baseline | `majority`, `random` (tebakan acak sesuai proporsi kelas) |
# | Linear | `lr` (Regresi Logistik), `svm` (LinearSVC) |
# | Berbasis jarak | `knn` |
# | Pohon tunggal | `dt` |
# | Bagging | `rf` |
# | Boosting | `xgb`, `lgbm`, `cat` (CatBoost) |
# | Neural | `mlp`, `cnn1d`, `cnn2d` |
# | Ensemble | `ens` (soft voting LR + RF + XGB) |
#
# **Tiga tahap (`STAGE`)**. Panduan lengkap: `notebook/PANDUAN_MODEL_ZOO.md`.
#
# | STAGE | Isi | Bisa paralel? |
# |---|---|---|
# | `RUN` | Melatih dan mengevaluasi model satu *shard* (`gbdt`, `nn`, `classic`), menyimpan model, prediksi, explainability | Ya, tiap shard di sesi/akun berbeda; bisa diestafet |
# | `TUNE` | E12: Grid vs Random vs Optuna-TPE (anggaran sama) pada 2 model terbaik | Setelah semua shard `RUN` selesai |
# | `ANALYZE` | Gabung semua shard, ringkasan, uji statistik, grafik, explainability, analisis kesalahan | Paling akhir |
#
# **Penyederhanaan yang disengaja:**
# - *Tuning* per konfigurasi memakai sampel latih (maks. 150.000 baris) dengan validasi per flow; setelan terbaik
#   dipakai ulang untuk semua *seed*/*fold* (sama dengan notebook lama). XGB/LGBM/CatBoost: *random search* 8 kombinasi.
# - `knn` dilatih pada subsampel terstratifikasi 200.000 baris, `svm` 300.000 baris (biaya waktu/memori). Dicatat di
#   kolom `train_cap`. Model `knn` disimpan sebagai preprocessing + indeks baris latih (KNN = data latihnya sendiri).
# - `cnn1d`/`cnn2d` memperlakukan vektor fitur sebagai sinyal 1D / citra 2D. Urutan fitur tabular tidak punya makna
#   spasial; model ini disertakan sebagai pembanding keluarga neural, bukan karena diharapkan unggul.
# - `ens` memakai setelan tetap (tanpa *tuning*) agar shard tetap independen.
# - Pelatihan neural di GPU tidak sepenuhnya deterministik (cuDNN); simpangan antar-*seed* dilaporkan.

# %%
import os, sys, io, json, time, glob, math, hashlib, pickle, zipfile, shutil, platform, warnings, subprocess
import urllib.request
import numpy as np
import pandas as pd
import joblib
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, FunctionTransformer
from sklearn.impute import SimpleImputer
from sklearn.dummy import DummyClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.decomposition import PCA
from sklearn.inspection import permutation_importance
from sklearn.calibration import calibration_curve
from sklearn.model_selection import train_test_split, StratifiedGroupKFold, ParameterGrid
from sklearn.metrics import f1_score, matthews_corrcoef, average_precision_score, confusion_matrix
from scipy.stats import ks_2samp, friedmanchisquare
import xgboost as xgb
import lightgbm as lgb
import catboost as cb
import torch
import matplotlib
import matplotlib.pyplot as plt

warnings.filterwarnings('ignore')
ON_KAGGLE = 'KAGGLE_KERNEL_RUN_TYPE' in os.environ

# ===== UBAH DI SINI SAAT MENJALANKAN DI KAGGLE (atau pakai variabel lingkungan) =====
STAGE = os.environ.get('PIPELINE_STAGE') or 'RUN'      # RUN | TUNE | ANALYZE
SHARD = os.environ.get('PIPELINE_SHARD') or 'gbdt'     # gbdt | nn | classic | gpu | all   (hanya untuk STAGE=RUN)
PART = os.environ.get('PIPELINE_PART') or ''           # mis. '1/3': bagian ke-1 dari 3 bagian rata shard ini; '' = utuh
MODE = os.environ.get('PIPELINE_MODE') or 'FULL'       # FULL | SMOKE (uji cepat 3% data)
# ===================================================================================

OUT = '/kaggle/working' if ON_KAGGLE else os.environ.get('PIPELINE_OUT', 'out_zoo')
FIG = os.path.join(OUT, 'figures')
MODEL_DIR, PRED_DIR = os.path.join(OUT, 'models'), os.path.join(OUT, 'preds')
for p in (FIG, MODEL_DIR, PRED_DIR):
    os.makedirs(p, exist_ok=True)

CFG = {
    'FULL': dict(seeds=[0, 1, 2], n_folds=5, tune_rows=150_000, sample_frac=None, budget_h=10.5, nn_epochs=15,
                 cap={'knn': 200_000, 'svm': 300_000, 'tabpfn': 10_000}, perm_rows=5_000, shap_rows=1_000, e12_trials=None),
    'SMOKE': dict(seeds=[0], n_folds=2, tune_rows=6_000, sample_frac=0.03, budget_h=1.0, nn_epochs=2,
                  cap={'knn': 5_000, 'svm': 10_000, 'tabpfn': 1_000}, perm_rows=300, shap_rows=100, e12_trials=3),
}[MODE]
RUN_EXPS = os.environ.get('PIPELINE_EXPS', 'E1,E4,E5,E10,E3,E8').split(',')
SCENS = [s for s in os.environ.get('PIPELINE_SCENS', '').split(',') if s]   # mis. 'P3b' untuk uji cepat; '' = semua
if os.environ.get('PIPELINE_BUDGET_H'):
    CFG['budget_h'] = float(os.environ['PIPELINE_BUDGET_H'])   # jam; sisa run dilanjutkan sesi estafet berikutnya

FAMILY = {'majority': 'Baseline', 'random': 'Baseline', 'lr': 'Linear', 'svm': 'Linear', 'knn': 'Jarak',
          'dt': 'Pohon tunggal', 'rf': 'Bagging', 'xgb': 'Boosting', 'lgbm': 'Boosting', 'cat': 'Boosting',
          'mlp': 'Neural', 'cnn1d': 'Neural', 'cnn2d': 'Neural', 'ens': 'Ensemble',
          'resnet': 'Neural', 'ftt': 'Neural-atensi', 'tabnet': 'Neural-atensi', 'tabpfn': 'Fondasi',
          'tabm': 'Neural', 'realmlp': 'Neural', 'dcnv2': 'Neural'}
BASE = ['majority', 'random']
LEARN = ['lr', 'svm', 'knn', 'dt', 'rf', 'xgb', 'lgbm', 'cat', 'mlp', 'cnn1d', 'cnn2d', 'ens',
         'resnet', 'ftt', 'tabnet', 'tabpfn', 'tabm', 'realmlp', 'dcnv2']
# Shard `tab` (deep tabular + model fondasi) ditambahkan belakangan; shard lain tidak berubah isinya, dan pembagian
# PIPELINE_PART dihitung per model, jadi kunci run shard lama tetap sama.
SHARDS = {'gbdt': ['xgb', 'lgbm', 'cat', 'ens'], 'nn': ['mlp', 'cnn1d', 'cnn2d'],
          'classic': ['majority', 'random', 'lr', 'svm', 'knn', 'dt', 'rf'], 'tab': ['resnet', 'ftt', 'tabnet', 'tabpfn']}
SHARDS['gpu'] = SHARDS['gbdt'] + SHARDS['nn']
SHARDS['all'] = BASE + LEARN
CUSTOM = [m for m in os.environ.get('PIPELINE_MODELS', '').split(',') if m]
MODELS = CUSTOM or SHARDS[SHARD]
PART_K, PART_N = map(int, PART.split('/')) if PART else (1, 1)
assert 1 <= PART_K <= PART_N, f'PIPELINE_PART harus k/n dengan 1 <= k <= n, bukan {PART!r}'
TAG = {'RUN': (('custom-' + '-'.join(CUSTOM)) if CUSTOM else SHARD) + (f'-p{PART_K}of{PART_N}' if PART_N > 1 else ''),
       'TUNE': 'tune', 'ANALYZE': 'analyze'}[STAGE]
SCALED = {'lr', 'svm', 'knn', 'mlp', 'cnn1d', 'cnn2d', 'ens', 'resnet', 'ftt', 'tabnet', 'tabm', 'realmlp', 'dcnv2'}   # tabpfn: praproses sendiri
REFIT = {'knn', 'tabpfn'}   # "model" = data latihnya sendiri: disimpan sebagai indeks baris latih, bukan objek model
# Tanpa tuning: `ens` setelan tetap; `tabpfn` tanpa hyperparameter terlatih; `resnet`/`tabnet` setelan bawaan
# (ResNet 256-128, lr 1e-3; TabNet n_d 16, lr 2e-2) dengan early stopping, agar run ringkas.
NO_TUNE = {'ens', 'tabpfn', 'resnet', 'tabnet', 'tabm', 'realmlp', 'dcnv2'}
# Revisi kode yang mengubah angka, dicatat di kolom `rev` setiap run. Rev 2: `lgbm` memakai min_child_weight=1, karena
# bawaannya (1e-3) membuat nilai daun meledak pada multikelas timpang. TUNE/ANALYZE membuang run `lgbm` rev < 2
# (run lama tanpa kolom `rev` = rev 1).
REV = 2
COLORS = dict(zip(sorted(set(FAMILY.values())), plt.get_cmap('tab10').colors))
T0 = time.time()


def gpu_available():
    try:
        return subprocess.run(['nvidia-smi'], capture_output=True).returncode == 0
    except Exception:
        return False


DEVICE = 'cuda' if gpu_available() and torch.cuda.is_available() else 'cpu'
print(f'STAGE={STAGE} TAG={TAG} MODE={MODE} DEVICE={DEVICE} OUT={OUT}')
print(f'MODELS={MODELS if STAGE == "RUN" else "-"} EXPS={RUN_EXPS}')
print(f'Python {platform.python_version()} | pandas {pd.__version__} | numpy {np.__version__} | sklearn {sklearn.__version__} '
      f'| xgboost {xgb.__version__} | lightgbm {lgb.__version__} | catboost {cb.__version__} | torch {torch.__version__} '
      f'| CPU {os.cpu_count()}')
if STAGE == 'RUN' and DEVICE == 'cpu' and set(MODELS) & {'xgb', 'cat', 'mlp', 'cnn1d', 'cnn2d', 'ens', 'resnet', 'ftt', 'tabnet', 'tabpfn'}:
    print('PERINGATAN: shard ini berisi model GPU tetapi GPU tidak aktif. Pilih Accelerator GPU di Kaggle.')


def savefig(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name), dpi=130, bbox_inches='tight')
    plt.show()
    plt.close(fig)

# %% [markdown]
# ## 0. Estafet: pulihkan hasil sesi sebelumnya
#
# Semua input Kaggle (`/kaggle/input`) atau folder di `PIPELINE_PREV` (lokal, dipisah koma) dicari. Untuk `RUN` dan
# `TUNE`, berkas milik tag yang sama (`results_<tag>.jsonl`, `tuned_<tag>.json`, `models/`, `preds/`, ...) disalin ke
# folder kerja, sehingga run yang sudah selesai dilewati dan output versi terbaru selalu kumulatif.

# %%
PREV_ROOTS = (['/kaggle/input'] if ON_KAGGLE else []) + [p for p in os.environ.get('PIPELINE_PREV', '').split(',') if p]


def prev_files(pattern):
    hits = {f for r in PREV_ROOTS for f in glob.glob(os.path.join(r, '**', pattern), recursive=True)}
    return sorted(f for f in hits if os.path.abspath(os.path.dirname(f)) != os.path.abspath(OUT))


def merge_jsonl(dst, srcs, key='key'):
    seen, lines = set(), []
    for s in srcs + ([dst] if os.path.exists(dst) else []):
        for l in open(s):
            if not l.strip():
                continue
            k = json.loads(l).get(key, l)
            if k not in seen:
                seen.add(k)
                lines.append(l if l.endswith('\n') else l + '\n')
    with open(dst, 'w') as f:
        f.writelines(lines)
    return len(lines)


def restore(tag):
    n_files = 0
    stems = ('results', 'confusions', 'synflood', 'explain', 'trials')
    for stem in stems:
        name = f'{stem}_{tag}.jsonl'
        srcs = prev_files(name)
        if srcs:
            n = merge_jsonl(os.path.join(OUT, name), srcs, key='trial_id' if stem == 'trials' else 'key')
            print(f'  dipulihkan {name}: {n} baris dari {len(srcs)} file')
    tuned = os.path.join(OUT, f'tuned_{tag}.json')
    acc = json.load(open(tuned)) if os.path.exists(tuned) else {}
    for s in prev_files(f'tuned_{tag}.json'):
        acc = {**json.load(open(s)), **acc}
    if acc:
        json.dump(acc, open(tuned, 'w'), indent=1)
    for s in prev_files('optuna_importance_*.json'):
        if tag == 'tune' and not os.path.exists(os.path.join(OUT, os.path.basename(s))):
            shutil.copy2(s, OUT)
    for d in sorted({os.path.dirname(f) for f in prev_files(f'results_{tag}.jsonl')}):
        for sub in ('models', 'preds'):
            src = os.path.join(d, sub)
            if os.path.isdir(src):
                for f in os.listdir(src):
                    dst = os.path.join(OUT, sub, f)
                    if not os.path.exists(dst):
                        shutil.copy2(os.path.join(src, f), dst)
                        n_files += 1
    print(f'  file model/prediksi disalin: {n_files}')


if STAGE in ('RUN', 'TUNE'):
    restore(TAG)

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
NUM46 = [c for c in F46 if c not in CAT]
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
# ### 2.1 Visualisasi data: distribusi kelas, ukuran versi data, nilai kosong

# %%
fig, ax = plt.subplots(1, 3, figsize=(17, 4.5))
ct_ = pd.crosstab(df['Attack Type'], df.bs)
ct_.plot.bar(ax=ax[0], logy=True, color=['#4C72B0', '#DD8452'])
ax[0].set_title('Jumlah record per kelas dan BS (skala log)')
ax[0].set_xlabel('')
ax[0].legend(['BS1', 'BS2'])
pd.Series({k: len(v) for k, v in VERS.items()}).plot.bar(ax=ax[1], color='#55A868')
ax[1].set_title('Ukuran versi data (A, B, C, S1, S2)')
for p_ in ax[1].patches:
    ax[1].annotate(f'{int(p_.get_height()):,}', (p_.get_x() + p_.get_width() / 2, p_.get_height()), ha='center',
                   va='bottom', fontsize=8)
miss = df[F46].isna().mean().sort_values(ascending=False).head(15)
miss.plot.barh(ax=ax[2], color='#C44E52')
ax[2].invert_yaxis()
ax[2].set_title('Fraksi nilai kosong (15 fitur teratas)')
savefig(fig, 'data_01_kelas_versi_kosong.png')

# %% [markdown]
# ### 2.2 Pergeseran distribusi BS1 vs BS2 (data B)
#
# Statistik Kolmogorov–Smirnov per fitur numerik: semakin besar, semakin berbeda distribusi fitur itu di dua BS.
# Ini dasar untuk membaca kenapa model jatuh saat pindah BS (dibandingkan dengan importance di bagian ANALYZE).

# %%
rng0 = np.random.default_rng(0)
bsB = df.bs.values[VERS['B']]
s1 = rng0.choice(VERS['B'][bsB == 1], min(50_000, (bsB == 1).sum()), replace=False)
s2 = rng0.choice(VERS['B'][bsB == 2], min(50_000, (bsB == 2).sum()), replace=False)
KS = pd.Series({c: ks_2samp(df.loc[s1, c].astype(float).fillna(-1), df.loc[s2, c].astype(float).fillna(-1)).statistic
                for c in NUM46}).sort_values(ascending=False)
KS.to_csv(os.path.join(OUT, 'shift_ks.csv'), header=['ks'])
fig, ax = plt.subplots(1, 2, figsize=(16, 5))
KS.head(20).plot.barh(ax=ax[0], color='#8172B3')
ax[0].invert_yaxis()
ax[0].set_title('Pergeseran BS1 vs BS2: statistik KS (20 teratas)')
ttl = pd.crosstab([df.loc[VERS['B'], 'Attack Type'], df.loc[VERS['B'], 'bs']], df.loc[VERS['B'], 'sTtl'],
                  normalize='index')
ttl = ttl[ttl.sum().sort_values(ascending=False).index[:10]]
im = ax[1].imshow(ttl.values, cmap='viridis', aspect='auto', vmin=0, vmax=1)
ax[1].set_xticks(range(ttl.shape[1]))
ax[1].set_xticklabels([str(c) for c in ttl.columns], rotation=45)
ax[1].set_yticks(range(ttl.shape[0]))
ax[1].set_yticklabels([f'{a} BS{b}' for a, b in ttl.index], fontsize=7)
ax[1].set_title('Distribusi sTtl per kelas × BS (jalan pintas TTL)')
fig.colorbar(im, ax=ax[1])
savefig(fig, 'data_02_shift_ks_ttl.png')

# %% [markdown]
# ### 2.3 Struktur data: PCA 2D dan korelasi fitur (sampel 20.000 baris data B)

# %%
smp = rng0.choice(VERS['B'], min(20_000, len(VERS['B'])), replace=False)
Xs = df.loc[smp, NUM46].astype(float).fillna(-1).values
Xs = np.sign(Xs) * np.log1p(np.abs(Xs))
Z = PCA(2, random_state=0).fit_transform(StandardScaler().fit_transform(Xs))
fig, ax = plt.subplots(1, 3, figsize=(19, 5.5))
for b, col in ((1, '#4C72B0'), (2, '#DD8452')):
    m_ = df.bs.values[smp] == b
    ax[0].scatter(Z[m_, 0], Z[m_, 1], s=2, alpha=0.4, c=col, label=f'BS{b}')
ax[0].legend(markerscale=5)
ax[0].set_title('PCA 2D diwarnai BS')
cmap = plt.get_cmap('tab10')
for k_, c_ in enumerate(CLASSES):
    m_ = df['Attack Type'].values[smp] == c_
    ax[1].scatter(Z[m_, 0], Z[m_, 1], s=2, alpha=0.5, color=cmap(k_), label=c_)
ax[1].legend(markerscale=5, fontsize=7)
ax[1].set_title('PCA 2D diwarnai kelas')
corr = pd.DataFrame(Xs, columns=NUM46).corr('spearman').fillna(0)
ax[2].imshow(corr.values, cmap='RdBu_r', vmin=-1, vmax=1)
ax[2].set_xticks(range(len(NUM46)))
ax[2].set_xticklabels(NUM46, rotation=90, fontsize=5)
ax[2].set_yticks(range(len(NUM46)))
ax[2].set_yticklabels(NUM46, fontsize=5)
ax[2].set_title('Korelasi Spearman antar-fitur numerik')
savefig(fig, 'data_03_pca_korelasi.png')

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

fig, ax = plt.subplots(figsize=(6, 3.5))
cv = {k: AUDIT[k] for k in ('ceiling_A_9c', 'ceiling_B_9c', 'ceiling_A_bin', 'ceiling_B_bin')}
ax.bar(list(cv), list(cv.values()), color=['#C44E52', '#55A868', '#C44E52', '#55A868'])
ax.set_ylim(min(cv.values()) - 0.05, 1.01)
for i_, v_ in enumerate(cv.values()):
    ax.text(i_, v_, f'{v_:.4f}', ha='center', va='bottom', fontsize=8)
ax.set_title('Batas akurasi (label konflik per pola 46 fitur)')
savefig(fig, 'data_04_ceiling.png')

# %% [markdown]
# ## 4. Preprocessing dan model
#
# Preprocessing dipelajari dari data latih saja. Kategori: one-hot (kategori baru diabaikan). Numerik kosong: -1 +
# penanda kosong. Model yang peka skala (`lr`, `svm`, `knn`, neural, `ens`) mendapat tambahan `sign·log1p` dan
# standardisasi; untuk model pohon transformasi monoton ini tidak mengubah hasil, jadi tidak dipakai.

# %%
def slog(x):
    return np.sign(x) * np.log1p(np.abs(x))


def make_pre(feats, scaled=False):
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
    ct = ColumnTransformer(parts, sparse_threshold=0)
    if not scaled:
        return ct
    return Pipeline([('ct', ct), ('log', FunctionTransformer(slog)), ('sc', StandardScaler())])


class MLPNet(torch.nn.Module):
    def __init__(self, d, k, h, p):
        super().__init__()
        layers, prev = [], d
        for w in h:
            layers += [torch.nn.Linear(prev, w), torch.nn.BatchNorm1d(w), torch.nn.ReLU(), torch.nn.Dropout(p)]
            prev = w
        self.f = torch.nn.Sequential(*layers, torch.nn.Linear(prev, k))

    def forward(self, x):
        return self.f(x)


class CNN1DNet(torch.nn.Module):
    def __init__(self, d, k, h, p):
        super().__init__()
        nn = torch.nn
        self.f = nn.Sequential(nn.Conv1d(1, 32, 3, padding=1), nn.BatchNorm1d(32), nn.ReLU(),
                               nn.Conv1d(32, 64, 3, padding=1), nn.BatchNorm1d(64), nn.ReLU(), nn.AdaptiveMaxPool1d(4))
        self.c = nn.Sequential(nn.Flatten(), nn.Linear(256, h[0]), nn.ReLU(), nn.Dropout(p), nn.Linear(h[0], k))

    def forward(self, x):
        return self.c(self.f(x.unsqueeze(1)))


class CNN2DNet(torch.nn.Module):
    """Vektor fitur diberi padding lalu dibentuk ulang menjadi citra side×side (tanpa makna spasial)."""

    def __init__(self, d, k, h, p):
        super().__init__()
        nn = torch.nn
        self.side = max(2, math.ceil(math.sqrt(d)))
        self.pad = self.side * self.side - d
        self.f = nn.Sequential(nn.Conv2d(1, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
                               nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.AdaptiveAvgPool2d(2))
        self.c = nn.Sequential(nn.Flatten(), nn.Linear(256, h[0]), nn.ReLU(), nn.Dropout(p), nn.Linear(h[0], k))

    def forward(self, x):
        x = torch.nn.functional.pad(x, (0, self.pad)).view(-1, 1, self.side, self.side)
        return self.c(self.f(x))


class ResNetNet(torch.nn.Module):
    """ResNet tabular (Gorishniy dkk., 2021): blok residual BN-Linear-ReLU-Dropout-Linear, lebar h[0], len(h) blok."""

    def __init__(self, d, k, h, p):
        super().__init__()
        nn, w = torch.nn, h[0]
        self.inp = nn.Linear(d, w)
        self.blocks = nn.ModuleList(nn.Sequential(nn.BatchNorm1d(w), nn.Linear(w, 2 * w), nn.ReLU(), nn.Dropout(p),
                                                  nn.Linear(2 * w, w), nn.Dropout(p)) for _ in h)
        self.out = nn.Sequential(nn.BatchNorm1d(w), nn.ReLU(), nn.Linear(w, k))

    def forward(self, x):
        x = self.inp(x)
        for b in self.blocks:
            x = x + b(x)
        return self.out(x)


class FTTNet(torch.nn.Module):
    """FT-Transformer (Gorishniy dkk., 2021): tiap kolom hasil preprocessing menjadi token (w·x + b), ditambah token
    [CLS], lalu encoder Transformer pre-norm. Ukuran ringkas (d=64, 3 lapis, 8 head) agar muat di GPU 16 GB."""

    def __init__(self, d, k, h, p, dim=64, layers=3, heads=8):
        super().__init__()
        nn = torch.nn
        self.w = nn.Parameter(torch.randn(d, dim) * dim ** -0.5)
        self.b = nn.Parameter(torch.zeros(d, dim))
        self.cls = nn.Parameter(torch.randn(1, 1, dim) * dim ** -0.5)
        layer = nn.TransformerEncoderLayer(dim, heads, dim_feedforward=2 * dim, dropout=p, batch_first=True,
                                           norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.out = nn.Sequential(nn.LayerNorm(dim), nn.ReLU(), nn.Linear(dim, k))

    def forward(self, x):
        t = x.unsqueeze(-1) * self.w + self.b
        t = torch.cat([self.cls.expand(len(x), -1, -1), t], 1)
        return self.out(self.enc(t)[:, 0])


class DCNv2Net(torch.nn.Module):
    """DCNv2 (Wang dkk., 2021), susunan paralel: 3 lapis cross x0 * (W x + b) + x (interaksi fitur eksplisit) di
    samping MLP selebar h, lalu digabung ke satu lapis keluaran."""

    def __init__(self, d, k, h, p, layers=3):
        super().__init__()
        nn = torch.nn
        self.cross = nn.ModuleList(nn.Linear(d, d) for _ in range(layers))
        deep, w = [], d
        for v in h:
            deep += [nn.Linear(w, v), nn.BatchNorm1d(v), nn.ReLU(), nn.Dropout(p)]
            w = v
        self.deep = nn.Sequential(*deep)
        self.out = nn.Linear(d + w, k)

    def forward(self, x):
        c = x
        for layer in self.cross:
            c = x * layer(c) + c
        return self.out(torch.cat([c, self.deep(x)], 1))


class TorchNet:
    """Pembungkus ala scikit-learn: early stopping pada 10% data latih (acak), Adam, cross-entropy."""
    ARCH = {'mlp': MLPNet, 'cnn1d': CNN1DNet, 'cnn2d': CNN2DNet, 'resnet': ResNetNet, 'ftt': FTTNet, 'dcnv2': DCNv2Net}
    chunk = 16384   # baris per potongan saat evaluasi/prediksi

    def __init__(self, arch, n_classes, seed, hidden='256-128', lr=1e-3, dropout=0.1, epochs=None, batch=4096):
        self.arch, self.k, self.seed, self.hidden, self.lr, self.dropout = arch, n_classes, seed, hidden, lr, dropout
        self.epochs, self.batch = epochs or CFG['nn_epochs'], batch
        if arch == 'ftt':   # atensi O(token²) per baris: batch dan potongan lebih kecil agar muat di memori
            self.batch, self.chunk = min(batch, 1024), 2048

    def _h(self):
        h = self.hidden
        return [int(v) for v in (h if isinstance(h, (list, tuple)) else str(h).split('-'))]

    def fit(self, X, y):
        torch.manual_seed(self.seed)
        rng = np.random.default_rng(self.seed)
        n = len(X)
        idx = rng.permutation(n)
        nv = max(2, int(n * 0.1))
        va, tr = idx[:nv], idx[nv:]
        Xt, yt = torch.as_tensor(X, dtype=torch.float32), torch.as_tensor(y, dtype=torch.long)
        if self.arch == 'tabm':
            net = need('tabm', 'tabm').TabM.make(n_num_features=X.shape[1], d_out=self.k).to(DEVICE)
        else:
            net = self.ARCH[self.arch](X.shape[1], self.k, self._h(), self.dropout).to(DEVICE)
        opt = torch.optim.Adam(net.parameters(), lr=self.lr)
        ce = torch.nn.CrossEntropyLoss()
        # TabM mengeluarkan (baris, kepala, kelas): tiap kepala dinilai terhadap label yang sama
        lossf = ce if self.arch != 'tabm' else lambda o, t: ce(o.flatten(0, 1), t.repeat_interleave(o.shape[1]))
        best, bad, state, self.history = np.inf, 0, None, []
        for ep in range(self.epochs):
            net.train()
            perm = tr[rng.permutation(len(tr))]
            for b in range(0, len(perm), self.batch):
                ib = perm[b:b + self.batch]
                if len(ib) < 2:
                    continue
                opt.zero_grad()
                loss = lossf(net(Xt[ib].to(DEVICE)), yt[ib].to(DEVICE))
                loss.backward()
                opt.step()
            net.eval()
            with torch.no_grad():
                vl = sum(lossf(net(Xt[va[b:b + self.chunk]].to(DEVICE)), yt[va[b:b + self.chunk]].to(DEVICE)).item() *
                         len(va[b:b + self.chunk]) for b in range(0, len(va), self.chunk)) / len(va)
            self.history.append(vl)
            if vl < best - 1e-4 or state is None:
                best, bad = vl, 0
                state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
            else:
                bad += 1
                if bad >= 2:
                    break
        net.load_state_dict(state)
        self.net = net.cpu().eval()
        return self

    def predict_proba(self, X):
        self.net.to(DEVICE)
        out = []
        with torch.no_grad():
            for b in range(0, len(X), self.chunk):
                xb = torch.as_tensor(X[b:b + self.chunk], dtype=torch.float32).to(DEVICE)
                out.append(torch.softmax(self.net(xb), 1).cpu().numpy())
        self.net.cpu()
        return np.concatenate(out)

    def predict(self, X):
        return self.predict_proba(X).argmax(1)


def need(module, pip_name):
    """Impor paket opsional; pasang lewat pip bila belum ada (Kaggle/Colab: internet harus aktif)."""
    import importlib
    try:
        return importlib.import_module(module)
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', pip_name], check=True)
        return importlib.import_module(module)


def pad_proba(P, seen, k):
    """Kolom probabilitas untuk kelas yang tidak muncul di data latih diisi 0, agar indeks kolom = indeks kelas."""
    out = np.zeros((len(P), k), np.float32)
    out[:, np.asarray(seen, int)] = P
    return out


class TabNetModel:
    """TabNet (Arik & Pfister, 2021) lewat pytorch-tabnet. Early stopping pada 10% data latih (acak), sama dengan
    TorchNet. Setelah latih, jaringan dipindah ke CPU agar berkas model bisa dimuat di mesin tanpa GPU."""

    def __init__(self, n_classes, seed, n_d=16, lr=2e-2, epochs=None, batch=4096):
        self.k, self.seed, self.n_d, self.lr = n_classes, seed, n_d, lr
        self.epochs, self.batch = epochs or CFG['nn_epochs'], batch

    def fit(self, X, y):
        tn = need('pytorch_tabnet.tab_model', 'pytorch-tabnet')
        rng = np.random.default_rng(self.seed)
        idx = rng.permutation(len(X))
        nv = max(2, int(len(X) * 0.1))
        va, tr = idx[:nv], idx[nv:]
        va = va[np.isin(y[va], y[tr])]   # pytorch-tabnet menolak kelas validasi yang tidak ada di data latih
        self.clf = tn.TabNetClassifier(n_d=self.n_d, n_a=self.n_d, seed=self.seed, device_name=DEVICE, verbose=0,
                                       optimizer_params=dict(lr=self.lr))
        # Early stopping memakai balanced accuracy, bukan logloss: logloss pytorch-tabnet gagal bila set validasi tidak
        # memuat semua kelas latih (kelas langka seperti ICMP Flood).
        self.clf.fit(X[tr], y[tr], eval_set=[(X[va], y[va])], eval_metric=['balanced_accuracy'],
                     max_epochs=self.epochs, patience=2, batch_size=self.batch, virtual_batch_size=256)
        self.history = list(self.clf.history['val_0_balanced_accuracy'])
        self._to('cpu')
        return self

    def _to(self, dev):
        self.clf.network.to(dev)
        self.clf.device = torch.device(dev)

    def predict_proba(self, X):
        self._to(DEVICE)
        P = self.clf.predict_proba(X)
        self._to('cpu')
        return pad_proba(P, self.clf.classes_, self.k)

    def predict(self, X):
        return self.predict_proba(X).argmax(1)


class TabMModel(TorchNet):
    """TabM (Gorishniy dkk., 2025): ensemble MLP hemat parameter, k=32 kepala. Setelan bawaan paket `tabm`, tanpa
    tuning; early stopping sama dengan TorchNet. Loss = rata-rata cross-entropy per kepala, prediksi = rata-rata
    probabilitas antar-kepala."""

    def __init__(self, n_classes, seed, lr=2e-3, epochs=None, batch=4096):
        self.arch, self.k, self.seed, self.lr, self.dropout, self.hidden = 'tabm', n_classes, seed, lr, 0.1, '512'
        self.epochs, self.batch = epochs or CFG['nn_epochs'], batch

    def predict_proba(self, X):
        self.net.to(DEVICE)
        out = []
        with torch.no_grad():
            for b in range(0, len(X), self.chunk):
                xb = torch.as_tensor(X[b:b + self.chunk], dtype=torch.float32).to(DEVICE)
                out.append(torch.softmax(self.net(xb), -1).mean(1).cpu().numpy())
        self.net.cpu()
        return np.concatenate(out)


class RealMLPModel:
    """RealMLP-TD (Holzmueller dkk., 2024) lewat pytabkit: default hasil meta-learning, tanpa tuning. Penyimpangan dari
    default demi waktu: batch 4096 (bukan 256) dan epoch maksimum CFG['nn_epochs']; validasi 10% data latih."""

    def __init__(self, n_classes, seed, epochs=None, batch=4096):
        self.k, self.seed = n_classes, seed
        self.epochs, self.batch = epochs or CFG['nn_epochs'], batch

    def fit(self, X, y):
        pk = need('pytabkit', 'pytabkit')
        self.clf = pk.RealMLP_TD_Classifier(device=DEVICE, random_state=self.seed, n_epochs=self.epochs,
                                            batch_size=self.batch, val_fraction=0.1, verbosity=0)
        self.clf.fit(X, y)
        return self

    def predict_proba(self, X):
        P = np.concatenate([self.clf.predict_proba(X[b:b + 65536]) for b in range(0, len(X), 65536)])
        return pad_proba(P, self.clf.classes_, self.k)

    def predict(self, X):
        return self.predict_proba(X).argmax(1)


class TabPFNModel:
    """TabPFN v2 (Hollmann dkk., 2025): model fondasi in-context, bobot tidak dilatih pada data ini. Konteks latih
    dibatasi CFG['cap']['tabpfn'] baris (subsampel terstratifikasi di fit_predict, dicatat di `train_cap`)."""

    def __init__(self, n_classes, seed):
        self.k, self.seed = n_classes, seed

    def fit(self, X, y):
        tp = need('tabpfn', 'tabpfn')
        from tabpfn.constants import ModelVersion
        self.clf = tp.TabPFNClassifier.create_default_for_version(
            ModelVersion.V2, device=DEVICE, random_state=self.seed, ignore_pretraining_limits=True)
        self.clf.fit(X, y)
        return self

    def predict_proba(self, X):
        P = np.concatenate([self.clf.predict_proba(X[b:b + 10_000]) for b in range(0, len(X), 10_000)])
        return pad_proba(P, self.clf.classes_, self.k)

    def predict(self, X):
        return self.predict_proba(X).argmax(1)


def make_model(name, params, seed, n_classes):
    xgb_kw = dict(tree_method='hist', device=DEVICE, random_state=seed, n_jobs=-1,
                  eval_metric='logloss' if n_classes == 2 else 'mlogloss')
    if name == 'majority':
        return DummyClassifier(strategy='most_frequent')
    if name == 'random':
        return DummyClassifier(strategy='stratified', random_state=seed)
    if name == 'dt':
        return DecisionTreeClassifier(random_state=seed, **params)
    if name == 'rf':
        return RandomForestClassifier(random_state=seed, n_jobs=-1, **params)
    if name == 'xgb':
        return xgb.XGBClassifier(**xgb_kw, **params)
    if name == 'lgbm':
        return lgb.LGBMClassifier(random_state=seed, n_jobs=-1, verbose=-1, min_child_weight=1.0, **params)
    if name == 'cat':
        return cb.CatBoostClassifier(random_seed=seed, verbose=0, thread_count=-1, allow_writing_files=False,
                                     task_type='GPU' if DEVICE == 'cuda' else 'CPU',
                                     loss_function='MultiClass' if n_classes > 2 else 'Logloss', **params)
    if name == 'lr':
        return LogisticRegression(max_iter=300, **params)
    if name == 'svm':
        return LinearSVC(dual=False, random_state=seed, **params)
    if name == 'knn':
        return KNeighborsClassifier(n_jobs=-1, **params)
    if name in TorchNet.ARCH:
        return TorchNet(name, n_classes, seed, **params)
    if name == 'tabnet':
        return TabNetModel(n_classes, seed, **params)
    if name == 'tabpfn':
        return TabPFNModel(n_classes, seed)
    if name == 'tabm':
        return TabMModel(n_classes, seed, **params)
    if name == 'realmlp':
        return RealMLPModel(n_classes, seed, **params)
    if name == 'ens':
        return VotingClassifier([
            ('lr', LogisticRegression(max_iter=300)),
            ('rf', RandomForestClassifier(n_estimators=100, max_depth=20, n_jobs=-1, random_state=seed)),
            ('xgb', xgb.XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, **xgb_kw))], voting='soft')
    raise ValueError(name)


def infer(model, X, classes):
    """Mengembalikan (prediksi label asli, matriks probabilitas atau None, skor biner atau None)."""
    if hasattr(model, 'predict_proba'):
        P = np.asarray(model.predict_proba(X))
        if P.ndim == 1:
            P = np.c_[1 - P, P]
        return classes[P.argmax(1)], P, (P[:, 1] if P.shape[1] == 2 else None)
    pred = classes[np.asarray(model.predict(X)).astype(int).ravel()]
    score = model.decision_function(X) if len(classes) == 2 and hasattr(model, 'decision_function') else None
    return pred, None, score


def subsample(tr, y, cap, seed):
    if cap is None or len(tr) <= cap:
        return tr
    try:
        return np.sort(train_test_split(tr, train_size=cap, stratify=y[tr], random_state=seed)[0])
    except ValueError:
        return np.sort(np.random.default_rng(seed).choice(tr, cap, replace=False))


def fit_predict(name, params, seed, feats, tr, te, y):
    tr = subsample(tr, y, CFG['cap'].get(name), seed)
    classes = np.unique(y[tr])
    pre = make_pre(feats, scaled=name in SCALED)
    t = time.time()
    Xtr = pre.fit_transform(df.loc[tr, feats]).astype(np.float32)
    model = make_model(name, params, seed, len(classes))
    model.fit(Xtr, np.searchsorted(classes, y[tr]))
    fit_s = time.time() - t
    t = time.time()
    Xte = pre.transform(df.loc[te, feats]).astype(np.float32)
    pred, P, score = infer(model, Xte, classes)
    pred_s = time.time() - t
    return dict(pred=pred, P=P, score=score, fit_s=fit_s, pred_s=pred_s, pre=pre, model=model, classes=classes, tr=tr,
                size=len(pickle.dumps((pre, model if name not in REFIT else None))))

# %% [markdown]
# ## 5. Tuning per konfigurasi, metrik, penyimpanan model

# %%
GRIDS = {
    'majority': [{}], 'random': [{}], 'ens': [{}],
    'dt': list(ParameterGrid({'max_depth': [10, 20, None], 'min_samples_leaf': [1, 5, 20]})),
    'rf': list(ParameterGrid({'n_estimators': [100], 'max_depth': [20, None], 'min_samples_leaf': [1, 5]})),
    'xgb': list(ParameterGrid({'n_estimators': [100, 300], 'max_depth': [4, 6, 8],
                               'learning_rate': [0.05, 0.1, 0.2], 'subsample': [0.8, 1.0]})),
    'lgbm': list(ParameterGrid({'n_estimators': [100, 300], 'num_leaves': [31, 63, 127],
                                'learning_rate': [0.05, 0.1, 0.2], 'subsample': [0.8, 1.0], 'subsample_freq': [1]})),
    'cat': list(ParameterGrid({'iterations': [300, 600], 'depth': [6, 8], 'learning_rate': [0.1, 0.2]})),
    'lr': list(ParameterGrid({'C': [0.1, 1.0, 10.0]})),
    'svm': list(ParameterGrid({'C': [0.1, 1.0]})),
    'knn': list(ParameterGrid({'n_neighbors': [5, 15], 'weights': ['uniform', 'distance']})),
    'mlp': list(ParameterGrid({'hidden': ['256-128', '512-256'], 'lr': [1e-3, 3e-3]})),
    'cnn1d': list(ParameterGrid({'lr': [1e-3, 3e-3]})),
    'cnn2d': list(ParameterGrid({'lr': [1e-3, 3e-3]})),
    'ftt': list(ParameterGrid({'lr': [3e-4, 1e-3]})),
}
MAX_TRIALS = {'xgb': 8, 'lgbm': 8, 'cat': 8}   # random search; dt/rf/lainnya: grid penuh
if MODE == 'SMOKE':
    GRIDS = {k: v[:2] for k, v in GRIDS.items()}
TUNED_PATH = os.path.join(OUT, f'tuned_{TAG}.json')
TUNED = json.load(open(TUNED_PATH)) if os.path.exists(TUNED_PATH) else {}
if STAGE == 'RUN' and MODE == 'FULL':
    # setelan dt/rf/xgb dari notebook lama (paper v2) bila dilampirkan, agar angkanya bisa direproduksi
    for f_ in prev_files('tuned_params.json'):
        old = json.load(open(f_))
        TUNED.update({k: v for k, v in old.items() if k not in TUNED and k.split('|')[0] in MODELS})
        print(f'setelan lama dimuat dari {f_}: {len(old)} kunci')


def clean(v):
    if v is None or isinstance(v, (str, bool, np.bool_)):
        return v if not isinstance(v, np.bool_) else bool(v)
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if isinstance(v, (int, np.integer)):
        return int(v)
    return float(v)


def macro_f1(yt, yp):
    return f1_score(yt, yp, labels=np.unique(yt), average='macro', zero_division=0)


def tune_split(tr, y):
    sub = tr
    if len(tr) > CFG['tune_rows']:
        try:
            sub, _ = train_test_split(tr, train_size=CFG['tune_rows'], stratify=y[tr], random_state=0)
        except ValueError:
            sub = np.random.default_rng(0).choice(tr, CFG['tune_rows'], replace=False)
    a, b = next(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(sub, y[sub], df.flow.values[sub]))
    return sub, a, b


def tune(name, data, scen, target, tr, y, feat):
    key = f'{name}|{data}|{scen}|{target}|{feat}'
    if name in BASE or name in NO_TUNE:
        return {}
    if key in TUNED:
        return TUNED[key]
    grid = GRIDS[name]
    if len(grid) > MAX_TRIALS.get(name, len(grid)):
        pick = np.random.default_rng(0).choice(len(grid), MAX_TRIALS[name], replace=False)
        grid = [grid[i] for i in sorted(pick)]
    sub, a, b = tune_split(tr, y)
    best, best_s, t = None, -1, time.time()
    for p in grid:
        s = macro_f1(y[sub[b]], fit_predict(name, p, 0, FEATS[feat], sub[a], sub[b], y)['pred'])
        if s > best_s:
            best, best_s = p, s
    best = {k: clean(v) for k, v in best.items()}
    TUNED[key] = best
    json.dump(TUNED, open(TUNED_PATH, 'w'), indent=1)
    print(f'  tuning {key}: {best} (val macro-F1 {best_s:.4f}, {len(grid)} kombinasi, {time.time() - t:.0f} s)')
    return best


def group_mode(f, v):
    s = pd.DataFrame({'f': f, 'v': v}).groupby(['f', 'v']).size().reset_index(name='n')
    return s.sort_values(['f', 'n']).drop_duplicates('f', keep='last').set_index('f')['v']


def ece(y_true, pred, P, bins=15):
    conf = P.max(1)
    hit = (pred == y_true).astype(float)
    e = np.linspace(0, 1, bins + 1)
    b = np.clip(np.digitize(conf, e) - 1, 0, bins - 1)
    return float(sum(abs(hit[b == i].mean() - conf[b == i].mean()) * (b == i).mean() for i in range(bins) if (b == i).any()))


def metrics(y9t, pred, target, score=None, flows=None, prefix='', P=None):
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
        if score is not None and yt.min() != yt.max():
            r['pr_auc'] = average_precision_score(yt, score)
        if P is not None and P.shape[1] == 2:
            r['brier'] = float(np.mean((P[:, 1] - yt) ** 2))
    if P is not None:
        r['ece'] = ece(yt, pred, P)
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


def fname(key):
    return key.replace('|', '__')


def save_run(key, name, fp, te, feats, keep_proba):
    """Simpan setiap model (joblib, terkompresi) dan prediksinya (npz). KNN: preprocessing + indeks latih."""
    obj = dict(key=key, name=name, feats=feats, classes=fp['classes'], pre=fp['pre'],
               model=None if name in REFIT else fp['model'],
               knn_params=fp['model'].get_params() if name == 'knn' else None,
               knn_train_idx=fp['tr'].astype(np.int32) if name in REFIT else None,   # nama kunci lama, untuk REFIT
               versions=dict(sklearn=sklearn.__version__, xgboost=xgb.__version__, lightgbm=lgb.__version__,
                             catboost=cb.__version__, torch=torch.__version__))
    joblib.dump(obj, os.path.join(MODEL_DIR, fname(key) + '.joblib'), compress=3)
    arr = dict(te=te.astype(np.int32), pred=fp['pred'].astype(np.int8))
    if keep_proba and fp['P'] is not None:
        arr['proba'] = fp['P'].astype(np.float16)
        arr['classes'] = fp['classes']
    np.savez_compressed(os.path.join(PRED_DIR, fname(key) + '.npz'), **arr)


def load_model(path):
    """Muat model tersimpan; model REFIT (KNN, TabPFN) dibangun ulang dari indeks latih (butuh `df` dan MODE sama)."""
    obj = joblib.load(path)
    if obj['name'] in REFIT:
        tr = obj['knn_train_idx']
        parts = obj['key'].replace('E12|', '').split('|')
        y_ = Y9[parts[0]]
        y_ = y_ if '|9c' in obj['key'] else (y_ != BEN).astype(np.int16)
        X_ = obj['pre'].transform(df.loc[tr, obj['feats']]).astype(np.float32)
        m_ = KNeighborsClassifier(**obj['knn_params']) if obj['name'] == 'knn' else \
            make_model(obj['name'], {}, int(parts[3]) if parts[2] in ('P1', 'P3a', 'P3b') else 0, len(obj['classes']))
        obj['model'] = m_.fit(X_, np.searchsorted(obj['classes'], y_[tr]))
    return obj

# %% [markdown]
# ## 6. Explainability per run
#
# Untuk run `rep=0` pada konfigurasi kunci (`EXPLAIN_CFGS`):
# - **Permutation importance** (semua model, agnostik model): penurunan macro-F1 saat satu fitur asli diacak,
#   dihitung pada sampel data uji. Bisa dibandingkan antar-keluarga.
# - **SHAP TreeExplainer** (model pohon: `dt`, `rf`, `xgb`, `lgbm`, `cat`): rata-rata |SHAP| per kelas per fitur asli
#   (kolom one-hot dan penanda kosong dijumlahkan kembali ke fiturnya).

# %%
EXPLAIN_CFGS = {('B', 'F2', 'P3b', '9c'), ('B', 'F2', 'P1', '9c'), ('B', 'F3', 'P3b', '9c'), ('B', 'F2', 'P3b', 'bin')}
TREE = {'dt', 'rf', 'xgb', 'lgbm', 'cat'}


class RawModel:
    """Pre + model dalam ruang fitur asli, agar permutation importance mengacak kolom asli."""

    def __init__(self, pre, model, classes):
        self.pre, self.model, self.classes = pre, model, classes

    def fit(self, X, y):
        return self

    def predict(self, X):
        return infer(self.model, self.pre.transform(X).astype(np.float32), self.classes)[0]


def orig_name(n):
    part, rest = n.split('__', 1)
    if rest.startswith('missingindicator_'):
        return rest[len('missingindicator_'):]
    if part == 'cat':
        for c in CAT:
            if rest == c or rest.startswith(c + '_'):
                return c
    return rest


def explain(key, name, fp, te, feats, y_te):
    out = []
    rng = np.random.default_rng(0)
    n = min(CFG['perm_rows'], len(te))
    pick = np.sort(rng.choice(len(te), n, replace=False))
    Xraw = df.loc[te[pick], feats]
    t = time.time()
    pi = permutation_importance(RawModel(fp['pre'], fp['model'], fp['classes']), Xraw, y_te[pick],
                                scoring=lambda est, X, y: macro_f1(y, est.predict(X)), n_repeats=3, random_state=0)
    out.append(dict(key=key + '|perm', run=key, model=name, method='perm', rev=REV,
                    imp=dict(zip(feats, pi.importances_mean.round(6).tolist())),
                    std=dict(zip(feats, pi.importances_std.round(6).tolist())), sec=time.time() - t))
    if name in TREE:
        try:
            import shap
            t = time.time()
            ns = min(CFG['shap_rows'] // (3 if name == 'rf' else 1), n)
            ct = fp['pre']
            Xs_ = ct.transform(Xraw.iloc[:ns]).astype(np.float32)
            sv = shap.TreeExplainer(fp['model']).shap_values(Xs_, check_additivity=False)
            a = np.stack(sv) if isinstance(sv, list) else np.asarray(sv)
            if not isinstance(sv, list):
                a = a.transpose(2, 0, 1) if a.ndim == 3 else a[None]
            names = [orig_name(c) for c in ct.get_feature_names_out()]
            per = pd.DataFrame(np.abs(a).mean(1), columns=names).T.groupby(level=0).sum().T  # kelas × fitur asli
            lab = [CLASSES[c] for c in fp['classes']] if key.endswith('9c') and len(per) == len(fp['classes']) else \
                [f'c{i}' for i in range(len(per))]
            out.append(dict(key=key + '|shap', run=key, model=name, method='shap', rev=REV,
                            imp=per.sum(0).round(6).to_dict(),
                            per_class={l: per.iloc[i].round(6).to_dict() for i, l in enumerate(lab)},
                            sec=time.time() - t))
        except Exception as e:  # explainability opsional: jangan hentikan run panjang
            print(f'  SHAP dilewati untuk {key}: {type(e).__name__}: {e}')
    return out

# %% [markdown]
# ## 7. Rencana eksperimen
#
# Setiap slot model di notebook lama kini diisi **semua model** (`LEARN`); baseline (`majority`, `random`) di slot
# yang dulu berisi `majority`. Kunci run sama formatnya dengan notebook lama (`data|fitur|skenario|rep|model|target`).

# %%
SEEDS, FOLDS = CFG['seeds'], list(range(CFG['n_folds']))
PLAN = {}


def add(exp, data, feat, scen, model, target, reps):
    for rep in reps:
        key = f'{data}|{feat}|{scen}|{rep}|{model}|{target}'
        PLAN.setdefault(key, dict(key=key, data=data, feat=feat, scen=scen, rep=rep, model=model,
                                  target=target, family=FAMILY[model], exps=[]))
        if exp not in PLAN[key]['exps']:
            PLAN[key]['exps'].append(exp)


for exp in RUN_EXPS:
    if exp == 'E1':
        for f in ['F0', 'Seq', 'Offset']:
            for tg in ['9c', 'bin']:
                for m in LEARN:
                    add('E1', 'A', f, 'P1', m, tg, SEEDS)
    if exp == 'E4':
        for d in ['A', 'B']:
            for f in ['F1', 'F2']:
                for s in ['P3a', 'P3b']:
                    for m in BASE:
                        add('E4', d, f, s, m, '9c', [0])
                    for m in LEARN:
                        add('E4', d, f, s, m, '9c', SEEDS)
    if exp == 'E5':
        for f in ['F2', 'F3']:
            for s in ['P3a', 'P3b']:
                for tg in ['9c', 'bin']:
                    for m in LEARN:
                        add('E5', 'B', f, s, m, tg, SEEDS)
    if exp == 'E10':
        for f in ['F2', 'Fsrc', 'Fdst']:
            for s in ['P1', 'P3a', 'P3b']:
                for m in LEARN:
                    add('E10', 'B', f, s, m, '9c', SEEDS)
    if exp == 'E3':
        for d in ['A', 'B', 'C']:
            for m in BASE:
                add('E3', d, 'F2', 'P1', m, '9c', [0])
            for m in LEARN:
                add('E3', d, 'F2', 'P1', m, '9c', SEEDS)
                add('E3', d, 'F2', 'P2pola', m, '9c', FOLDS)
                add('E3', d, 'F2', 'P2flow', m, '9c', FOLDS)
    if exp == 'E8':
        for d in ['S1', 'S2']:
            for m in LEARN:
                add('E8', d, 'F2', 'P1', m, '9c', SEEDS)
                add('E8', d, 'F2', 'P2flow', m, '9c', FOLDS)
                for s in ['P3a', 'P3b']:
                    add('E8', d, 'F2', s, m, '9c', SEEDS)
counts = pd.Series([p['model'] for p in PLAN.values()]).value_counts()
print(f'{len(PLAN)} run unik di seluruh rencana; per model:', counts.to_dict())
if STAGE == 'RUN':
    PLAN = {k: v for k, v in PLAN.items() if v['model'] in MODELS and (not SCENS or v['scen'] in SCENS)}
    if PART_N > 1:
        # Bagi rata: per model, grup konfigurasi (semua rep satu setelan tuning) dibagikan ke bagian dengan beban
        # terkecil, bobot = jumlah rep × baris data. Setiap bagian mendapat porsi yang sama dari setiap model,
        # jadi waktunya mirip tanpa perlu tahu kecepatan tiap model. Rep satu grup tidak terpisah (tuning tidak dobel).
        groups = {}
        for k, v in PLAN.items():
            groups.setdefault((v['model'], v['data'], v['feat'], v['scen'], v['target']), []).append(k)
        keep = set()
        for m in MODELS:
            load = [0] * PART_N
            mg = sorted(((g, ks) for g, ks in groups.items() if g[0] == m),
                        key=lambda gk: (-len(gk[1]) * len(VERS[gk[0][1]]), gk[0]))
            for g, ks in mg:
                p = load.index(min(load))
                load[p] += len(ks) * len(VERS[g[1]])
                if p == PART_K - 1:
                    keep.update(ks)
        PLAN = {k: v for k, v in PLAN.items() if k in keep}
    order = {m: i for i, m in enumerate(MODELS)}
    PLAN = dict(sorted(PLAN.items(), key=lambda kv: (order[kv[1]['model']], kv[0])))
    print(f'shard {TAG}: {len(PLAN)} run untuk {MODELS}')
    fig, ax = plt.subplots(figsize=(8, 3.5))
    counts.reindex(BASE + LEARN).fillna(0).plot.bar(
        ax=ax, color=[COLORS[FAMILY[m]] if m in MODELS else '#cccccc' for m in BASE + LEARN])
    ax.set_title(f'Jumlah run per model (berwarna = dijalankan di shard {TAG})')
    savefig(fig, f'plan_{TAG}.png')

# %% [markdown]
# ## 8. STAGE = RUN: jalankan shard
#
# Pembagian: **P1** acak terstratifikasi (latih 85%, tes 15%), **P2-pola**/**P2-flow** `StratifiedGroupKFold` 5 fold
# dengan grup pola 46 fitur / flow 5-tuple, **P3a** latih BS1 uji BS2, **P3b** latih BS2 uji BS1. **P4** = baris uji P3
# yang pola 46 fiturnya tidak ada di data latih (awalan `p4_`). Setiap run langsung ditulis ke `results_<shard>.jsonl`,
# model ke `models/`, prediksi ke `preds/`, sehingga sesi yang terputus bisa dilanjutkan.

# %%
RES_PATH = os.path.join(OUT, f'results_{TAG}.jsonl')
CONF_PATH = os.path.join(OUT, f'confusions_{TAG}.jsonl')
SYN_PATH = os.path.join(OUT, f'synflood_{TAG}.jsonl')
EXPL_PATH = os.path.join(OUT, f'explain_{TAG}.jsonl')
SPLITS = {}


def split(data, scen, rep, y):
    idx = VERS[data]
    if scen == 'P1':
        return train_test_split(idx, test_size=0.15, stratify=y[idx], random_state=rep)
    if scen in ('P2pola', 'P2flow'):
        if (data, scen) not in SPLITS:
            groups = (df.pat if scen == 'P2pola' else df.flow).values[idx]
            SPLITS[(data, scen)] = list(StratifiedGroupKFold(CFG['n_folds'], shuffle=True, random_state=0)
                                        .split(idx, y[idx], groups))
        a, b = SPLITS[(data, scen)][rep]
        return idx[a], idx[b]
    bs = df.bs.values[idx]
    tr_bs = 1 if scen == 'P3a' else 2
    return idx[bs == tr_bs], idx[bs != tr_bs]


def append(path, rec):
    with open(path, 'a') as f:
        f.write(json.dumps(rec, default=lambda o: None if o is None else (o.item() if hasattr(o, 'item') else str(o))) + '\n')


def run_one(spec):
    d, f, s, rep, m, tg = spec['data'], spec['feat'], spec['scen'], spec['rep'], spec['model'], spec['target']
    y9 = Y9[d]
    y = y9 if tg == '9c' else (y9 != BEN).astype(np.int16)
    tr, te = split(d, s, rep, y9)
    params = tune(m, d, s, tg, tr, y, f)
    seed = rep if s in ('P1', 'P3a', 'P3b') else 0
    fp = fit_predict(m, params, seed, FEATS[f], tr, te, y)
    pred = fp['pred']
    rec = dict(spec, params=json.dumps(params), n_train=len(fp['tr']), train_cap=CFG['cap'].get(m), n_test=len(te),
               fit_s=fp['fit_s'], pred_us_per_row=fp['pred_s'] / len(te) * 1e6, model_bytes=fp['size'], shard=TAG,
               rev=REV, device=DEVICE, gpu=torch.cuda.get_device_name(0) if DEVICE == 'cuda' else None, epochs_run=len(getattr(fp['model'], 'history', [])) or None)
    rec.update(metrics(y9[te], pred, tg, fp['score'], df.flow.values[te], P=fp['P']))
    if s in ('P3a', 'P3b'):
        new = ~np.isin(df.pat.values[te], df.pat.values[tr])
        rec['p4_frac'] = float(new.mean())
        if new.any():
            rec.update(metrics(y9[te][new], pred[new], tg, None if fp['score'] is None else fp['score'][new],
                               prefix='p4_'))
    save_run(spec['key'], m, fp, te, FEATS[f], keep_proba=(rep == 0 and d == 'B' and s in ('P1', 'P3a', 'P3b')))
    yt = y9[te] if tg == '9c' else (y9[te] != BEN).astype(int)
    if rep == 0 and s in ('P1', 'P3a', 'P3b'):
        labels = list(range(len(CLASSES))) if tg == '9c' else [0, 1]
        append(CONF_PATH, dict(key=spec['key'], labels=labels, cm=confusion_matrix(yt, pred, labels=labels).tolist()))
    if rep == 0 and d == 'B' and s == 'P3b':
        syn = y9[te] == C['SYNFlood']
        sub = df.loc[te[syn], ['State', 'sTtl']].assign(pred=[CLASSES[p] if tg == '9c' else ['Benign', 'Attack'][p]
                                                               for p in pred[syn]])
        tab = sub.groupby(['State', 'sTtl', 'pred']).size().reset_index(name='n')
        append(SYN_PATH, dict(key=spec['key'], rows=tab.to_dict('records')))
    if rep == 0 and (d, f, s, tg) in EXPLAIN_CFGS and m not in BASE:
        for e in explain(spec['key'], m, fp, te, FEATS[f], yt):
            append(EXPL_PATH, e)
    append(RES_PATH, rec)   # terakhir: run dianggap selesai hanya jika semua artefaknya tersimpan
    return rec


if STAGE == 'RUN':
    DONE = {json.loads(l)['key'] for l in open(RES_PATH)} if os.path.exists(RES_PATH) else set()
    todo = [p for p in PLAN.values() if p['key'] not in DONE]
    print(f'sudah selesai {len(PLAN) - len(todo)} / {len(PLAN)}; sisa {len(todo)}')
    skipped = []
    for i, spec in enumerate(todo):
        if time.time() - T0 > CFG['budget_h'] * 3600:
            skipped.append(spec['key'])
            continue
        rec = run_one(spec)
        print(f"[{i + 1}/{len(todo)}] {spec['key']} {spec['exps']} macroF1={rec['macro_f1']:.4f} "
              f"fpr={rec['fpr']:.4%} fit={rec['fit_s']:.0f}s t={((time.time() - T0) / 60):.0f}m")
    json.dump(skipped, open(os.path.join(OUT, f'skipped_{TAG}.json'), 'w'), indent=1)
    print(f'selesai dalam {(time.time() - T0) / 3600:.2f} jam; sisa untuk sesi estafet berikutnya: {len(skipped)}')
    if skipped:
        print('>>> BELUM SELESAI. Simpan versi ini, lalu jalankan lagi dengan output versi ini sebagai input.')
    else:
        print('>>> SHARD SELESAI.')

# %% [markdown]
# ### 8.1 Visualisasi hasil shard (progres sejauh ini)

# %%
if STAGE == 'RUN' and os.path.exists(RES_PATH):
    Rs = pd.read_json(RES_PATH, lines=True)
    main = Rs[(Rs.data == 'B') & (Rs.feat == 'F2') & (Rs.target == '9c')]
    if not main.empty:
        piv = main.pivot_table(index='model', columns='scen', values='macro_f1', aggfunc='mean')
        fig, ax = plt.subplots(1, 2, figsize=(15, 0.6 * len(piv) + 2.5))
        im = ax[0].imshow(piv.values, cmap='RdYlGn', vmin=0.3, vmax=1, aspect='auto')
        ax[0].set_xticks(range(piv.shape[1]))
        ax[0].set_xticklabels(piv.columns)
        ax[0].set_yticks(range(piv.shape[0]))
        ax[0].set_yticklabels(piv.index)
        for a_ in range(piv.shape[0]):
            for b_ in range(piv.shape[1]):
                if not np.isnan(piv.values[a_, b_]):
                    ax[0].text(b_, a_, f'{piv.values[a_, b_]:.3f}', ha='center', va='center', fontsize=8)
        ax[0].set_title(f'Shard {TAG}: macro-F1 data B, F2, 9 kelas')
        fig.colorbar(im, ax=ax[0])
        ft_ = Rs.groupby('model')['fit_s'].sum().div(60)
        ft_.plot.barh(ax=ax[1], color=[COLORS[FAMILY[m]] for m in ft_.index])
        ax[1].set_title('Total waktu latih per model (menit)')
        savefig(fig, f'run_{TAG}_progres.png')

# %% [markdown]
# ## 9. STAGE = TUNE (E12): Grid vs Random vs Optuna-TPE pada 2 model terbaik
#
# - **Model terbaik** = rata-rata macro-F1 per flow pada data B, F2, P3b (BS2→BS1), 9 kelas, dari hasil semua shard
#   (`PIPELINE_TOP2=xgb,lgbm` untuk menentukan sendiri).
# - **Anggaran sama**: jumlah percobaan Random dan TPE = ukuran grid. Validasi: sampel latih, dipisah per flow, hanya di
#   BS latih (tanpa mengintip BS uji). `default` = setelan bawaan library, sebagai pembanding manfaat tuning.
# - Setelan terbaik tiap metode dilatih ulang pada seluruh data latih dengan semua *seed*, lalu diuji di BS lain.
#   Pertanyaannya: apakah tuning menaikkan skor lintas BS, atau hanya skor validasi?

# %%
def I(lo, hi, grid): return ('int', lo, hi, grid)
def L(lo, hi, grid): return ('log', lo, hi, grid)
def U(lo, hi, grid): return ('float', lo, hi, grid)
def K(choices): return ('cat', choices, None, choices)


SPACES = {
    'xgb': {'n_estimators': I(100, 600, [100, 300]), 'max_depth': I(3, 10, [4, 6, 8]),
            'learning_rate': L(0.02, 0.3, [0.05, 0.1, 0.2]), 'subsample': U(0.6, 1.0, [0.8, 1.0])},
    'lgbm': {'n_estimators': I(100, 600, [100, 300]), 'num_leaves': I(15, 255, [31, 63, 127]),
             'learning_rate': L(0.02, 0.3, [0.05, 0.1, 0.2]), 'subsample': U(0.6, 1.0, [0.8, 1.0]),
             'subsample_freq': K([1])},
    'cat': {'iterations': I(200, 800, [300, 600]), 'depth': I(4, 10, [6, 8]),
            'learning_rate': L(0.03, 0.3, [0.05, 0.1, 0.2]), 'l2_leaf_reg': L(1, 10, [1, 3, 9])},
    'rf': {'n_estimators': I(50, 300, [100, 200]), 'max_depth': I(5, 40, [10, 20, 40]),
           'min_samples_leaf': I(1, 20, [1, 5]), 'max_features': K(['sqrt', 'log2'])},
    'dt': {'max_depth': I(4, 40, [10, 20, 30, 40]), 'min_samples_leaf': I(1, 50, [1, 5, 20]),
           'criterion': K(['gini', 'entropy'])},
    'lr': {'C': L(1e-3, 100, [0.01, 0.1, 1, 10, 100]), 'class_weight': K([None, 'balanced'])},
    'svm': {'C': L(1e-3, 100, [0.01, 0.1, 1, 10]), 'class_weight': K([None, 'balanced'])},
    'knn': {'n_neighbors': I(3, 50, [3, 5, 15, 31]), 'weights': K(['uniform', 'distance']), 'p': K([1, 2])},
    'mlp': {'lr': L(1e-4, 1e-2, [3e-4, 1e-3, 3e-3]), 'dropout': U(0.0, 0.5, [0.0, 0.2]),
            'hidden': K(['256-128', '512-256'])},
    'cnn1d': {'lr': L(1e-4, 1e-2, [3e-4, 1e-3, 3e-3]), 'dropout': U(0.0, 0.5, [0.0, 0.2])},
    'cnn2d': {'lr': L(1e-4, 1e-2, [3e-4, 1e-3, 3e-3]), 'dropout': U(0.0, 0.5, [0.0, 0.2])},
    'resnet': {'lr': L(1e-4, 1e-2, [3e-4, 1e-3, 3e-3]), 'dropout': U(0.0, 0.5, [0.0, 0.2])},
    'ftt': {'lr': L(3e-5, 3e-3, [1e-4, 3e-4, 1e-3]), 'dropout': U(0.0, 0.3, [0.0, 0.1])},
    'tabnet': {'n_d': K([8, 16, 32]), 'lr': L(5e-3, 5e-2, [1e-2, 2e-2])},
}


def sample_random(space, rng):
    p = {}
    for k, (kind, lo, hi, _) in space.items():
        if kind == 'int':
            p[k] = int(rng.integers(lo, hi + 1))
        elif kind == 'log':
            p[k] = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
        elif kind == 'float':
            p[k] = float(rng.uniform(lo, hi))
        else:
            p[k] = lo[int(rng.integers(len(lo)))]
    return p


def suggest(trial, space):
    p = {}
    for k, (kind, lo, hi, _) in space.items():
        if kind == 'int':
            p[k] = trial.suggest_int(k, lo, hi)
        elif kind in ('log', 'float'):
            p[k] = trial.suggest_float(k, lo, hi, log=kind == 'log')
        else:
            p[k] = trial.suggest_categorical(k, lo)
    return p


def optuna_dists(space):
    import optuna
    d = {}
    for k, (kind, lo, hi, _) in space.items():
        if kind == 'cat':
            d[k] = optuna.distributions.CategoricalDistribution(lo)
        elif kind == 'int':
            d[k] = optuna.distributions.IntDistribution(lo, hi)
        else:
            d[k] = optuna.distributions.FloatDistribution(lo, hi, log=kind == 'log')
    return d


def load_all(pattern, exclude=()):
    files = prev_files(pattern) + sorted(glob.glob(os.path.join(OUT, pattern)))
    files = [f for f in files if not any(x in os.path.basename(f) for x in exclude)]
    frames = [pd.read_json(f, lines=True).assign(_src=os.path.dirname(f)) for f in files if os.path.getsize(f)]
    if not frames:
        return pd.DataFrame()
    R_ = pd.concat(frames, ignore_index=True)
    rev = R_['rev'].fillna(1) if 'rev' in R_ else 1
    stale = (R_.model == 'lgbm') & (rev < REV) if 'model' in R_ else pd.Series(False, index=R_.index)
    if stale.any():
        print(f'  {pattern}: {int(stale.sum())} baris lgbm revisi lama dibuang (rev < {REV})')
        R_ = R_[~stale]
    for k_ in ('key', 'trial_id'):
        if k_ in R_:
            return R_.drop_duplicates(k_, keep='last').reset_index(drop=True)
    return R_


def pick_top2():
    env = [m for m in os.environ.get('PIPELINE_TOP2', '').split(',') if m]
    if env:
        return env
    R_ = load_all('results_*.jsonl', exclude=('results_tune',))
    if R_.empty:
        raise RuntimeError('Hasil shard tidak ditemukan. Lampirkan output ketiga shard atau set PIPELINE_TOP2.')
    q_ = R_[(R_.data == 'B') & (R_.feat == 'F2') & (R_.scen == 'P3b') & (R_.target == '9c') & R_.model.isin(list(SPACES))]
    rank = q_.groupby('model')['flow_macro_f1'].mean().sort_values(ascending=False)
    print('peringkat (macro-F1 per flow, B F2 P3b 9c):\n', rank.round(4).to_string())
    return list(rank.index[:2])


if STAGE == 'TUNE':
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    TOP2 = pick_top2()
    print('E12 untuk model:', TOP2)
    TR_PATH = os.path.join(OUT, 'trials_tune.jsonl')
    RT_PATH = os.path.join(OUT, 'results_tune.jsonl')
    done_res = {json.loads(l)['key'] for l in open(RT_PATH)} if os.path.exists(RT_PATH) else set()
    y9 = Y9['B']

    def read_trials(prefix):
        if not os.path.exists(TR_PATH):
            return []
        return [t_ for t_ in map(json.loads, open(TR_PATH)) if t_['trial_id'].startswith(prefix)]

    stop = False
    for m in TOP2:
        space = SPACES[m]
        grid = list(ParameterGrid({k: v[3] for k, v in space.items()}))
        budget = min(CFG['e12_trials'] or len(grid), len(grid))
        for scen in ['P3b', 'P3a']:
            tr, te = split('B', scen, 0, y9)
            sub, a, b = tune_split(tr, y9)
            for method in ['default', 'grid', 'random', 'tpe']:
                if time.time() - T0 > CFG['budget_h'] * 3600:
                    stop = True
                if stop:
                    break
                pre_id = f'{m}|{scen}|{method}|'
                trials = read_trials(pre_id)
                done_i = {t_['i'] for t_ in trials}

                def record(i, p):
                    t_ = time.time()
                    s_ = macro_f1(y9[sub[b]], fit_predict(m, p, 0, FEATS['F2'], sub[a], sub[b], y9)['pred'])
                    append(TR_PATH, dict(trial_id=pre_id + str(i), model=m, scen=scen, method=method, i=i, rev=REV,
                                         params=json.dumps({k: clean(v) for k, v in p.items()}), val=s_,
                                         sec=time.time() - t_))
                    return s_

                if method == 'grid':
                    cand = grid if budget >= len(grid) else [grid[i] for i in sorted(
                        np.random.default_rng(0).choice(len(grid), budget, replace=False))]
                    for i, p in enumerate(cand):
                        if i not in done_i:
                            record(i, p)
                elif method == 'random':
                    rng = np.random.default_rng(0)
                    for i in range(budget):
                        p = sample_random(space, rng)   # tetap ditarik agar urutan acak sama saat dilanjutkan
                        if i not in done_i:
                            record(i, p)
                elif method == 'tpe':
                    study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=0))
                    dists = optuna_dists(space)
                    for t_ in sorted(trials, key=lambda t_: t_['i']):   # lanjutkan studi yang terputus
                        study.add_trial(optuna.trial.create_trial(params=json.loads(t_['params']), value=t_['val'],
                                                                  distributions=dists))
                    for i in range(len(trials), budget):
                        tr_ = study.ask()
                        study.tell(tr_, record(i, suggest(tr_, space)))
                    try:
                        imp = optuna.importance.get_param_importances(study)
                        json.dump({k: float(v) for k, v in imp.items()},
                                  open(os.path.join(OUT, f'optuna_importance_{m}_{scen}.json'), 'w'), indent=1)
                    except Exception as e:
                        print('  importance Optuna dilewati:', e)
                trials = read_trials(pre_id)
                best = {} if method == 'default' else json.loads(max(trials, key=lambda t_: t_['val'])['params'])
                best_val = None if method == 'default' else max(t_['val'] for t_ in trials)
                for rep in SEEDS:
                    key = f'E12|B|F2|{scen}|{rep}|{m}|9c|{method}'
                    if key in done_res:
                        continue
                    fp = fit_predict(m, best, rep, FEATS['F2'], tr, te, y9)
                    rec = dict(key=key, exps=['E12'], data='B', feat='F2', scen=scen, rep=rep, model=m, target='9c',
                               family=FAMILY[m], method=method, rev=REV, params=json.dumps(best), best_val=best_val,
                               n_trials=len(trials), fit_s=fp['fit_s'], n_train=len(fp['tr']),
                               pred_us_per_row=fp['pred_s'] / len(te) * 1e6)
                    rec.update(metrics(y9[te], fp['pred'], '9c', None, df.flow.values[te], P=fp['P']))
                    save_run(key, m, fp, te, FEATS['F2'], keep_proba=False)
                    append(RT_PATH, rec)
                    print(f"  {key}: val={best_val} test macroF1={rec['macro_f1']:.4f} flow={rec['flow_macro_f1']:.4f}")
    print('>>> TUNE BELUM SELESAI: estafet.' if stop else '>>> TUNE SELESAI.')

# %% [markdown]
# ## 10. STAGE = ANALYZE: gabungkan semua shard
#
# Lampirkan output terbaru ketiga shard (dan `TUNE` bila ada). Bila dataset hasil notebook lama (`results.jsonl`
# paper v2) ikut dilampirkan, bagian 10.1 memeriksa apakah run dt/rf/xgb terulang dengan angka yang sama.

# %%
if STAGE == 'ANALYZE':
    R = load_all('results_*.jsonl', exclude=('results_tune', 'results_all'))
    if R.empty:
        raise RuntimeError('Tidak ada results_<shard>.jsonl. Lampirkan output shard sebagai input.')
    R.to_json(os.path.join(OUT, 'results_all.jsonl'), orient='records', lines=True)
    R['family'] = R.model.map(FAMILY)
    # prediksi diambil dari folder output yang sama dengan baris hasil yang dipakai (bukan menurut urutan path)
    PRED_FILES = {fname(k): os.path.join(s, 'preds', fname(k) + '.npz') for k, s in zip(R.key, R._src)}
    PRED_FILES = {k: f for k, f in PRED_FILES.items() if os.path.exists(f)}
    EXPL = load_all('explain_*.jsonl')
    TRIALS = load_all('trials_tune.jsonl')
    RT = load_all('results_tune.jsonl')
    print(f'{len(R)} run dari shard {sorted(R.shard.dropna().unique()) if "shard" in R else "?"}; '
          f'{len(PRED_FILES)} file prediksi; {len(EXPL)} explain; {len(TRIALS)} trial E12')
    print(R.groupby(['family', 'model']).size().to_string())

# %% [markdown]
# ### 10.1 Reproduksi: run dt/rf/xgb vs notebook lama (paper v2)

# %%
if STAGE == 'ANALYZE':
    old_f = prev_files('results.jsonl')
    if old_f and MODE == 'FULL':
        OLD = pd.read_json(old_f[0], lines=True).set_index('key')
        both = R.set_index('key').join(OLD[['macro_f1']], rsuffix='_lama', how='inner')
        both['selisih'] = (both.macro_f1 - both.macro_f1_lama).abs()
        print(f'{len(both)} run sama kunci; selisih macro-F1 maks {both.selisih.max():.5f}, '
              f'median {both.selisih.median():.5f}')
        print(both.sort_values('selisih', ascending=False)[['macro_f1', 'macro_f1_lama', 'selisih']].head(10).to_string())
        both[['macro_f1', 'macro_f1_lama', 'selisih']].to_csv(os.path.join(OUT, 'reproduksi_vs_lama.csv'))
    else:
        print('results.jsonl notebook lama tidak dilampirkan (atau MODE=SMOKE): pemeriksaan reproduksi dilewati')

# %% [markdown]
# ### 10.2 Ringkasan per eksperimen dan papan peringkat

# %%
COLS = ['macro_f1', 'macro_f1_noICMP', 'acc', 'mcc', 'fpr', 'det_rate', 'flow_macro_f1', 'flow_fpr', 'flow_det_rate',
        'rec_SYNFlood', 'rec_UDPScan', 'det_SYNFlood', 'ece', 'brier', 'pr_auc', 'p4_frac', 'p4_macro_f1', 'fit_s',
        'pred_us_per_row', 'model_bytes']
GRP = ['data', 'feat', 'scen', 'model', 'target']


def summary(R_, exp):
    sub = R_[R_['exps'].apply(lambda e: exp in e)]
    if sub.empty:
        return None
    cols = [c for c in COLS if c in sub]
    g = sub.groupby(GRP)[cols]
    out = g.mean().round(4).astype(str) + ' ± ' + g.std().fillna(0).round(4).astype(str)
    out.insert(0, 'runs', g.size())
    return out


def q(R_, **kw):
    m_ = np.ones(len(R_), bool)
    for k, v in kw.items():
        m_ &= (R_[k] == v).values
    return R_[m_]


def gmean(R_, col):
    return R_.groupby('model')[col].mean() if col in R_ else pd.Series(dtype=float)


if STAGE == 'ANALYZE':
    for exp in RUN_EXPS:
        s = summary(R, exp)
        if s is not None:
            s.to_csv(os.path.join(OUT, f'summary_{exp}.csv'))
    R.groupby(GRP)[[c for c in R if c.startswith('rec_')]].mean().round(4).to_csv(
        os.path.join(OUT, 'summary_recall_per_class.csv'))
    B9 = q(R, data='B', feat='F2', target='9c')
    B9b = q(B9, scen='P3b')
    LB = pd.DataFrame({
        'family': pd.Series(FAMILY),
        'P1 macroF1': gmean(q(B9, scen='P1'), 'macro_f1'),
        'P2flow macroF1': gmean(q(B9, scen='P2flow'), 'macro_f1'),
        'P3a macroF1': gmean(q(B9, scen='P3a'), 'macro_f1'),
        'P3b macroF1': gmean(B9b, 'macro_f1'),
        'P3b macroF1 std': B9b.groupby('model').macro_f1.std(),
        'P3b flow macroF1': gmean(B9b, 'flow_macro_f1'),
        'P3b recall SYN (flow)': gmean(B9b, 'flow_rec_SYNFlood'),
        'P3b FPR flow': gmean(B9b, 'flow_fpr'),
        'bin F2 P3b SYN terdeteksi': gmean(q(R, data='B', feat='F2', scen='P3b', target='bin'), 'det_SYNFlood'),
        'bin F3 P3b SYN terdeteksi': gmean(q(R, data='B', feat='F3', scen='P3b', target='bin'), 'det_SYNFlood'),
        'ECE P3b': gmean(B9b, 'ece'),
        'fit (s)': gmean(B9b, 'fit_s'),
        'inferensi (µs/baris)': gmean(B9b, 'pred_us_per_row'),
        'ukuran (MB)': gmean(B9b, 'model_bytes') / 1e6,
    }).dropna(subset=['P3b macroF1']).sort_values('P3b flow macroF1', ascending=False)
    LB['jatuh P1→P3b'] = LB['P1 macroF1'] - LB['P3b macroF1']
    LB.round(4).to_csv(os.path.join(OUT, 'leaderboard.csv'))
    print(LB.round(4).to_string())

# %% [markdown]
# ### 10.3 Perbandingan model dan keluarga: heatmap, penurunan lintas BS, sebaran per keluarga

# %%
def heat(ax, piv, title, vmin=0.3, fmt='{:.3f}', cmap='RdYlGn'):
    im = ax.imshow(piv.values.astype(float), cmap=cmap, vmin=vmin, vmax=1, aspect='auto')
    ax.set_xticks(range(piv.shape[1]))
    ax.set_xticklabels(piv.columns, rotation=30, ha='right', fontsize=8)
    ax.set_yticks(range(piv.shape[0]))
    ax.set_yticklabels(piv.index, fontsize=8)
    for a_ in range(piv.shape[0]):
        for b_ in range(piv.shape[1]):
            v_ = piv.values[a_, b_]
            if not pd.isna(v_):
                ax.text(b_, a_, fmt.format(v_), ha='center', va='center', fontsize=7)
    ax.set_title(title)
    return im


if STAGE == 'ANALYZE':
    order_m = list(LB.index)
    fig, ax = plt.subplots(1, 2, figsize=(17, 0.45 * len(order_m) + 3))
    for j_, col in enumerate(['macro_f1', 'flow_macro_f1']):
        piv = B9.pivot_table(index='model', columns='scen', values=col, aggfunc='mean').reindex(order_m)
        piv = piv[[c for c in ['P1', 'P2pola', 'P2flow', 'P3a', 'P3b'] if c in piv]]
        heat(ax[j_], piv, f'{col}: data B, F2, 9 kelas (urut menurut P3b per flow)')
    savefig(fig, 'an_01_heatmap_model_skenario.png')

    fig, ax = plt.subplots(1, 2, figsize=(17, 6))
    for m_ in order_m:
        r_ = LB.loc[m_]
        ax[0].plot([0, 1], [r_['P1 macroF1'], r_['P3b macroF1']], '-o', color=COLORS[FAMILY[m_]], alpha=0.8)
        ax[0].text(1.02, r_['P3b macroF1'], m_, fontsize=8, va='center')
    ax[0].set_xticks([0, 1])
    ax[0].set_xticklabels(['P1 acak', 'P3b BS2→BS1'])
    ax[0].set_xlim(-0.1, 1.25)
    ax[0].set_title('Penurunan macro-F1 saat pindah BS (warna = keluarga)')
    for fam, col in COLORS.items():
        ax[0].plot([], [], color=col, label=fam)
    ax[0].legend(fontsize=7, loc='lower left')
    p3 = q(R, data='B', target='9c')
    p3 = p3[p3.scen.isin(['P3a', 'P3b']) & p3.feat.isin(['F2', 'F3'])]
    fams = [f for f in COLORS if f in set(p3.family)]
    ax[1].boxplot([p3[p3.family == f].macro_f1.dropna() for f in fams])
    ax[1].set_xticks(range(1, len(fams) + 1))
    ax[1].set_xticklabels(fams, rotation=30)
    ax[1].set_title('Sebaran macro-F1 lintas BS per keluarga (P3a+P3b, F2+F3, semua seed)')
    savefig(fig, 'an_02_penurunan_dan_keluarga.png')

# %% [markdown]
# ### 10.4 Jalan pintas TTL/hop dan trade-off biaya (Pareto)

# %%
if STAGE == 'ANALYZE':
    fig, ax = plt.subplots(1, 3, figsize=(20, 5.5))
    tt = LB[['bin F2 P3b SYN terdeteksi', 'bin F3 P3b SYN terdeteksi']].dropna()
    for k_, (m_, r_) in enumerate(tt.iterrows()):
        ax[0].plot([r_.iloc[0], r_.iloc[1]], [k_, k_], '-', color='#999999')
        ax[0].scatter(r_.iloc[0], k_, color='#C44E52', zorder=3, label='F2 (dengan TTL)' if k_ == 0 else None)
        ax[0].scatter(r_.iloc[1], k_, color='#55A868', zorder=3, label='F3 (tanpa TTL/hop)' if k_ == 0 else None)
    ax[0].set_yticks(range(len(tt)))
    ax[0].set_yticklabels(tt.index)
    ax[0].legend(fontsize=8)
    ax[0].set_title('SYN Flood terdeteksi BS2→BS1 (biner): efek TTL per model')
    for k_, col in enumerate(['inferensi (µs/baris)', 'ukuran (MB)']):
        a_ = ax[k_ + 1]
        for m_, r_ in LB.iterrows():
            a_.scatter(max(r_[col], 1e-6), r_['P3b flow macroF1'], color=COLORS[FAMILY[m_]], s=60)
            a_.annotate(m_, (max(r_[col], 1e-6), r_['P3b flow macroF1']), fontsize=8, xytext=(4, 2),
                        textcoords='offset points')
        a_.set_xscale('log')
        a_.set_xlabel(col + ' (log)')
        a_.set_ylabel('macro-F1 per flow P3b')
        a_.set_title(f'Pareto: kualitas lintas BS vs {col.split(" ")[0]}')
    savefig(fig, 'an_03_ttl_pareto.png')

# %% [markdown]
# ### 10.5 Uji statistik: Friedman + Nemenyi (diagram *critical difference*)
#
# "Dataset" = setiap konfigurasi (data, fitur, skenario, target) yang dijalankan semua model pembelajar; nilai =
# rata-rata macro-F1 antar-seed/fold. Model yang terhubung garis tebal tidak berbeda signifikan (α = 0,05).

# %%
Q05 = {2: 1.960, 3: 2.343, 4: 2.569, 5: 2.728, 6: 2.850, 7: 2.949, 8: 3.031, 9: 3.102, 10: 3.164, 11: 3.219,
       12: 3.268, 13: 3.313, 14: 3.354}


def cd_diagram(tab, title, fname_):
    tab = tab.dropna(axis=1, thresh=max(1, int(0.9 * len(tab)))).dropna(axis=0)
    k, N = tab.shape[1], tab.shape[0]
    if N < 3 or k < 3:
        print(f'{title}: data kurang untuk uji Friedman (N={N}, k={k})')
        return None
    ranks = tab.rank(axis=1, ascending=False).mean().sort_values()
    p = friedmanchisquare(*[tab[c] for c in tab]).pvalue
    cd = Q05[k] * np.sqrt(k * (k + 1) / (6 * N))
    fig, ax = plt.subplots(figsize=(11, 0.32 * k + 2))
    ax.set_xlim(0.5, k + 0.5)
    ax.set_ylim(-k - 1, 2)
    ax.hlines(0, 1, k, color='k')
    for r_ in range(1, k + 1):
        ax.vlines(r_, -0.1, 0.1, color='k')
        ax.text(r_, 0.3, str(r_), ha='center', fontsize=8)
    ax.hlines(1.2, 1, 1 + cd, color='#C44E52', lw=3)
    ax.text(1 + cd / 2, 1.4, f'CD = {cd:.2f}', ha='center', fontsize=8, color='#C44E52')
    for i_, (m_, r_) in enumerate(ranks.items()):
        y_ = -(i_ + 1)
        ax.plot([r_, r_], [0, y_], color=COLORS[FAMILY[m_]], lw=1)
        ax.text(r_ + 0.05, y_, f'{m_} ({r_:.2f})', fontsize=8, va='center', color=COLORS[FAMILY[m_]])
    vals, row = ranks.values, 0
    for i_ in range(k):
        j_ = max(j for j in range(i_, k) if vals[j] - vals[i_] <= cd)
        if j_ > i_ and (i_ == 0 or vals[j_] - vals[i_ - 1] > cd):
            ax.hlines(-0.4 - 0.25 * row, vals[i_], vals[j_], color='k', lw=4, alpha=0.6)
            row += 1
    ax.axis('off')
    ax.set_title(f'{title}\nFriedman p = {p:.2e}, N = {N} konfigurasi, k = {k} model (peringkat 1 = terbaik)')
    savefig(fig, fname_)
    return ranks


if STAGE == 'ANALYZE':
    L_ = R[R.model.isin(LEARN)]
    tab_all = L_.groupby(['data', 'feat', 'scen', 'target', 'model']).macro_f1.mean().unstack('model')
    rk_all = cd_diagram(tab_all, 'Semua konfigurasi', 'an_04_cd_semua.png')
    rk_x = cd_diagram(tab_all[tab_all.index.get_level_values('scen').isin(['P3a', 'P3b'])],
                      'Hanya lintas BS (P3a, P3b)', 'an_05_cd_lintas_bs.png')
    pd.DataFrame({k_: v_ for k_, v_ in {'rank_semua': rk_all, 'rank_lintas_bs': rk_x}.items() if v_ is not None}
                 ).to_csv(os.path.join(OUT, 'rank_friedman.csv'))   # cd_diagram = None bila model/konfigurasi < 3

# %% [markdown]
# ### 10.6 Kalibrasi probabilitas (biner, BS2→BS1)
#
# Model yang yakin tetapi salah berbahaya bagi operator: ambang alarm tidak bisa diandalkan. Kurva reliabilitas dari
# probabilitas yang disimpan (`preds/*.npz`, rep 0).

# %%
if STAGE == 'ANALYZE':
    fig, ax = plt.subplots(1, 2, figsize=(15, 5.5))
    ax[0].plot([0, 1], [0, 1], 'k--', lw=1)
    yb_all = (Y9['B'] != BEN).astype(int)
    for m_ in LEARN:
        f_ = PRED_FILES.get(fname(f'B|F2|P3b|0|{m_}|bin'))
        if f_ is None:
            continue
        z = np.load(f_)
        if 'proba' not in z:
            continue
        pt, pp = calibration_curve(yb_all[z['te']], z['proba'][:, 1].astype(float), n_bins=10, strategy='quantile')
        ax[0].plot(pp, pt, '-o', ms=3, color=COLORS[FAMILY[m_]], label=m_)
    ax[0].legend(fontsize=7)
    ax[0].set_xlabel('probabilitas serangan (prediksi)')
    ax[0].set_ylabel('fraksi serangan sebenarnya')
    ax[0].set_title('Kurva reliabilitas, biner, B F2 BS2→BS1')
    if 'ece' in R:
        e_ = q(R, data='B', feat='F2', scen='P3b').groupby(['model', 'target']).ece.mean().unstack().reindex(order_m)
        e_.plot.barh(ax=ax[1])
        ax[1].invert_yaxis()
        ax[1].set_title('Expected Calibration Error (lebih kecil = lebih jujur)')
    savefig(fig, 'an_06_kalibrasi.png')

# %% [markdown]
# ### 10.7 Explainability: fitur apa yang dipakai tiap keluarga, dan apakah itu fitur yang bergeser?

# %%
if STAGE == 'ANALYZE' and not EXPL.empty:
    perm = EXPL[EXPL.method == 'perm']
    run_cfg = perm.run.str.split('|', expand=True)
    perm = perm.assign(data=run_cfg[0], feat=run_cfg[1], scen=run_cfg[2], target=run_cfg[5])
    P3 = perm[(perm.feat == 'F2') & (perm.scen == 'P3b') & (perm.target == '9c')]
    if not P3.empty:
        IM = pd.DataFrame(list(P3.imp), index=P3.model.values).groupby(level=0).mean()
        top = IM.mean().sort_values(ascending=False).index[:15]
        fig, ax = plt.subplots(1, 2, figsize=(19, 0.45 * len(IM) + 3), gridspec_kw={'width_ratios': [3, 2]})
        heat(ax[0], IM[top].reindex([m for m in order_m if m in IM.index]),
             'Permutation importance (turun macro-F1), B F2 BS2→BS1', vmin=0, fmt='{:.2f}', cmap='Blues')
        IM.to_csv(os.path.join(OUT, 'perm_importance_P3b.csv'))
        for m_ in IM.index:
            v_ = IM.loc[m_].reindex(KS.index).fillna(0)
            ax[1].scatter(KS.values, v_.values, s=12, color=COLORS[FAMILY[m_]], alpha=0.6, label=m_)
        for c_ in KS.index[:6]:
            ax[1].annotate(c_, (KS[c_], IM[c_].max() if c_ in IM else 0), fontsize=7)
        ax[1].set_xlabel('pergeseran BS1 vs BS2 (KS)')
        ax[1].set_ylabel('importance')
        ax[1].legend(fontsize=6, ncol=2)
        ax[1].set_title('Model yang bergantung pada fitur yang bergeser akan jatuh lintas BS')
        savefig(fig, 'an_07_permutation_importance.png')
        P1_ = perm[(perm.feat == 'F2') & (perm.scen == 'P1') & (perm.target == '9c')]
        if not P1_.empty:
            a1 = pd.DataFrame(list(P1_.imp), index=P1_.model.values).groupby(level=0).mean()
            common = [m for m in order_m if m in a1.index and m in IM.index][:6]
            fig, axs = plt.subplots(1, len(common), figsize=(4 * len(common), 4.5), squeeze=False)
            for a_, m_ in zip(axs[0], common):
                t_ = pd.DataFrame({'P1': a1.loc[m_], 'P3b': IM.loc[m_]})
                t_.loc[t_.max(axis=1).sort_values(ascending=False).index[:8]].plot.barh(ax=a_)
                a_.invert_yaxis()
                a_.set_title(m_)
            fig.suptitle('Fitur penting: acak (P1) vs lintas BS (P3b)')
            savefig(fig, 'an_08_importance_p1_vs_p3b.png')
    sh = EXPL[(EXPL.method == 'shap') & EXPL.run.str.startswith('B|F2|P3b|0|') & EXPL.run.str.endswith('|9c')]
    if not sh.empty:
        fig, axs = plt.subplots(1, len(sh), figsize=(6 * len(sh), 5), squeeze=False)
        for a_, (_, r_) in zip(axs[0], sh.iterrows()):
            pc = pd.DataFrame(r_.per_class)
            pc = pc.loc[pc.sum(axis=1).sort_values(ascending=False).index[:12]]
            heat(a_, pc / max(pc.values.max(), 1e-12), f'SHAP |nilai| per kelas: {r_.model}', vmin=0, fmt='{:.2f}',
                 cmap='Purples')
        savefig(fig, 'an_09_shap_per_kelas.png')

# %% [markdown]
# ### 10.8 Analisis kesalahan (B, F2, BS2→BS1, 9 kelas, rep 0)
#
# Semua model diuji pada baris yang sama (seluruh BS1), sehingga kesalahan bisa dibandingkan baris per baris:
# matriks konfusi, recall per kelas, *hard examples* (salah di hampir semua model), kemiripan kesalahan antar-model
# (dasar ensemble), pola baru (P4) vs pola yang sudah dikenal, dan SYN Flood per nilai sTtl.

# %%
if STAGE == 'ANALYZE':
    y9b = Y9['B']
    PR, te0 = {}, None
    for m_ in order_m:
        f_ = PRED_FILES.get(fname(f'B|F2|P3b|0|{m_}|9c'))
        if f_ is not None:
            z = np.load(f_)
            if te0 is None:
                te0 = z['te']
            if len(z['te']) == len(te0) and (z['te'] == te0).all():
                PR[m_] = z['pred'].astype(int)
    if PR:
        yt0 = y9b[te0]
        n_ = len(PR)
        cols_ = 5
        rows_ = math.ceil(n_ / cols_)
        fig, axs = plt.subplots(rows_, cols_, figsize=(4.2 * cols_, 4 * rows_), squeeze=False)
        for a_, (m_, p_) in zip(axs.flat, PR.items()):
            cm = confusion_matrix(yt0, p_, labels=range(len(CLASSES))).astype(float)
            a_.imshow(cm / np.maximum(cm.sum(1, keepdims=True), 1), cmap='Blues', vmin=0, vmax=1)
            a_.set_xticks(range(len(CLASSES)))
            a_.set_xticklabels([c[:6] for c in CLASSES], rotation=90, fontsize=6)
            a_.set_yticks(range(len(CLASSES)))
            a_.set_yticklabels([c[:8] for c in CLASSES], fontsize=6)
            a_.set_title(f'{m_} ({FAMILY[m_]})', fontsize=9)
        for a_ in list(axs.flat)[n_:]:
            a_.axis('off')
        fig.suptitle('Matriks konfusi ternormalisasi per baris, B F2 BS2→BS1')
        savefig(fig, 'an_10_konfusi_semua_model.png')

        RC = pd.DataFrame({m_: [(p_[yt0 == k] == k).mean() if (yt0 == k).any() else np.nan for k in range(len(CLASSES))]
                           for m_, p_ in PR.items()}, index=CLASSES).T
        WR = np.array([p_ != yt0 for p_ in PR.values()])
        learn_ix = [i for i, m_ in enumerate(PR) if m_ in LEARN]   # baseline tidak ikut menghitung hard examples
        miss = WR[learn_ix].sum(0)
        hard = miss >= math.ceil(0.8 * len(learn_ix))
        J = pd.DataFrame([[(WR[i] & WR[j]).sum() / max((WR[i] | WR[j]).sum(), 1) for j in range(n_)] for i in range(n_)],
                         index=list(PR), columns=list(PR))
        fig, ax = plt.subplots(1, 3, figsize=(22, 0.4 * n_ + 3.5))
        heat(ax[0], RC, 'Recall per kelas', vmin=0, fmt='{:.2f}')
        ax[1].hist(miss, bins=np.arange(len(learn_ix) + 2) - 0.5, color='#4C72B0', log=True)
        ax[1].set_xlabel('jumlah model pembelajar yang salah pada baris itu')
        ax[1].set_title(f'Sebaran kesalahan per baris; hard examples (≥80% model salah): {hard.sum():,}')
        heat(ax[2], J, 'Kemiripan kesalahan (Jaccard); rendah = cocok di-ensemble', vmin=0, fmt='{:.2f}',
             cmap='Oranges')
        savefig(fig, 'an_11_recall_hard_jaccard.png')
        RC.round(4).to_csv(os.path.join(OUT, 'recall_per_kelas_P3b.csv'))

        HE = df.loc[te0[hard], ['Attack Type', 'State', 'sTtl', 'Proto']]
        fig, ax = plt.subplots(1, 3, figsize=(20, 4.5))
        if len(HE):
            HE['Attack Type'].value_counts().plot.bar(ax=ax[0], color='#C44E52')
            (HE.State.astype(str) + ' / ' + HE.sTtl.astype(str)).value_counts().head(12).plot.barh(ax=ax[1],
                                                                                                 color='#8172B3')
            ax[1].invert_yaxis()
        ax[0].set_title('Hard examples per kelas sebenarnya')
        ax[1].set_title('Hard examples: State / sTtl terbanyak')
        tr0, _ = split('B', 'P3b', 0, y9b)
        new0 = ~np.isin(df.pat.values[te0], df.pat.values[tr0])
        er = pd.DataFrame({m_: {'pola dikenal': (p_[~new0] != yt0[~new0]).mean() if (~new0).any() else np.nan,
                                'pola baru (P4)': (p_[new0] != yt0[new0]).mean() if new0.any() else np.nan}
                           for m_, p_ in PR.items()}).T
        er.plot.bar(ax=ax[2])
        ax[2].set_title(f'Tingkat kesalahan: pola dikenal vs pola baru ({new0.mean():.1%} baris uji pola baru)')
        ax[2].tick_params(axis='x', rotation=45)
        savefig(fig, 'an_12_hard_examples_p4.png')
        HE.astype(str).value_counts().head(30).to_csv(os.path.join(OUT, 'hard_examples_top.csv'))

        syn = yt0 == C['SYNFlood']
        if syn.any():
            ttl_v = df.sTtl.values[te0][syn]
            SY = pd.DataFrame({m_: pd.Series(p_[syn] == C['SYNFlood']).groupby(ttl_v).mean() for m_, p_ in PR.items()}).T
            SY = SY[[c for c in pd.Series(ttl_v).value_counts().index[:8] if c in SY.columns]]
            fig, ax = plt.subplots(figsize=(10, 0.4 * n_ + 2.5))
            heat(ax, SY, 'Recall SYN Flood BS1 per nilai sTtl (kolom = sTtl terbanyak)', vmin=0, fmt='{:.2f}')
            savefig(fig, 'an_13_synflood_per_ttl.png')

# %% [markdown]
# ### 10.9 E12: hasil studi tuning

# %%
if STAGE == 'ANALYZE' and not TRIALS.empty:
    TRIALS = TRIALS.sort_values(['model', 'scen', 'method', 'i'])
    groups = list(TRIALS.groupby(['model', 'scen']))
    fig, axs = plt.subplots(1, len(groups), figsize=(6 * len(groups), 4.5), squeeze=False)
    for a_, ((m_, s_), g_) in zip(axs[0], groups):
        for meth, gg in g_.groupby('method'):
            a_.plot(gg.i.values + 1, gg.val.cummax().values, '-o', ms=3, label=meth)
        a_.set_title(f'{m_} {s_}: skor validasi terbaik sejauh ini')
        a_.set_xlabel('percobaan ke-')
        a_.legend()
    savefig(fig, 'an_14_tuning_konvergensi.png')
if STAGE == 'ANALYZE' and not RT.empty:
    S12 = RT.groupby(['model', 'scen', 'method']).agg(
        val=('best_val', 'first'), test_macro_f1=('macro_f1', 'mean'), test_std=('macro_f1', 'std'),
        test_flow=('flow_macro_f1', 'mean'), trials=('n_trials', 'first'), fit_s=('fit_s', 'mean')).round(4)
    S12['gap val-test'] = S12.val - S12.test_macro_f1
    print(S12.to_string())
    S12.to_csv(os.path.join(OUT, 'summary_E12.csv'))
    fig, ax = plt.subplots(figsize=(12, 4.5))
    piv = S12.test_macro_f1.unstack('method')
    err = S12.test_std.unstack('method').fillna(0)
    piv.plot.bar(ax=ax, yerr=err, capsize=2)
    ax.set_ylim(max(0, np.nanmin(piv.values) - 0.05), 1)
    ax.set_title('E12: macro-F1 uji lintas BS per metode tuning (anggaran sama)')
    savefig(fig, 'an_15_tuning_hasil.png')
    for f_ in prev_files('optuna_importance_*.json') + glob.glob(os.path.join(OUT, 'optuna_importance_*.json')):
        print(os.path.basename(f_), json.load(open(f_)))

# %% [markdown]
# ### 10.10 Ringkasan utama (angka paper v2 + angka baru)

# %%
def pick(R_, q_, col):
    s = R_.query(q_)[col] if col in R_ else pd.Series(dtype=float)
    return f'{s.mean():.4f} ± {s.std():.4f} (n={len(s)})' if len(s) else 'belum dijalankan'


if STAGE == 'ANALYZE':
    HEAD = {
        'E1 DT Seq+Offset, A, acak, 9 kelas: macro-F1': pick(R, "feat=='F0' and data=='A' and target=='9c' and model=='dt'", 'macro_f1'),
        'E3 XGB B acak: macro-F1': pick(R, "data=='B' and scen=='P1' and model=='xgb' and feat=='F2' and target=='9c'", 'macro_f1'),
        'E3 XGB B per flow: macro-F1': pick(R, "data=='B' and scen=='P2flow' and model=='xgb'", 'macro_f1'),
        'E4 XGB B F2 BS2->BS1: macro-F1': pick(R, "data=='B' and feat=='F2' and scen=='P3b' and model=='xgb' and target=='9c'", 'macro_f1'),
        'E5 XGB biner B F2 BS2->BS1: SYN Flood terdeteksi': pick(R, "model=='xgb' and data=='B' and feat=='F2' and scen=='P3b' and target=='bin'", 'det_SYNFlood'),
        'E5 XGB biner B F3 BS2->BS1: SYN Flood terdeteksi': pick(R, "model=='xgb' and data=='B' and feat=='F3' and scen=='P3b' and target=='bin'", 'det_SYNFlood'),
    }
    if len(LB):
        best = LB.index[0]
        HEAD[f'Model terbaik lintas BS (P3b per flow): {best}'] = f"{LB.loc[best, 'P3b flow macroF1']:.4f}"
        HEAD['Model dengan P3b macro-F1 < 0,95'] = ', '.join(LB.index[LB['P3b macroF1'] < 0.95])
        HEAD['Rentang P3b macro-F1 antar-model'] = f"{LB['P3b macroF1'].min():.4f} – {LB['P3b macroF1'].max():.4f}"
    for k, v in HEAD.items():
        print(f'{k:60s} {v}')
    json.dump(HEAD, open(os.path.join(OUT, 'headline_zoo.json'), 'w'), indent=1)
    print('\nfile hasil:', sorted(os.listdir(OUT)))
