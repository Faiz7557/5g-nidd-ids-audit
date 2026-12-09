# 5G-NIDD IDS Audit · NIDD Gate

Final project (UAS) for the Network Management course (Manajemen Jaringan), Program Studi Teknologi Sains Data, FTMM, Universitas Airlangga.

**Paper:** *Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset* (`paper/output/`).

**Prototype (planned):** **NIDD Gate**, a dashboard that answers one question: *is this ML intrusion detector ready to be deployed at another cell site?* Planning documents are in [`docs/prototype/`](docs/prototype/README.md).

## Key findings (final Kaggle run, 243 runs)

| Finding | Number |
|---|---|
| Position markers leak labels | Decision Tree on `Seq` + `Offset` only: 98.12% accuracy |
| Mislabelled records | 281,529 Benign records at BS1 are copies of BS2 UDP Flood; accuracy ceiling 76.85% |
| Rows are not flows | 88.26% of random-split test rows share a flow with training data |
| Moving to another base station | XGBoost macro-F1 0.9964 (random) → 0.9023 (train BS2, test BS1); ranking flips DT 0.9683 > RF 0.9586 > XGB 0.9023 |
| TTL shortcut | Binary SYN Flood detection BS2→BS1: 40.09% with TTL/hop, 99.96% without |

## Repository layout

| Path | Content |
|---|---|
| `docs/prototype/` | PRD, TRD, App Flow, Design Brief, Backend Schema, Implementation Plan (agent-driven) |
| `paper/` | Paper generator (`paper/script/build.py`), Kaggle results, rendered output |
| `notebook/` | Experiment pipeline notebook (Kaggle) and `results.zip` |
| `audit_resmi_5gnidd/` | Audit scripts and logs on the official dataset |
| `CLAUDE.md`, `.claude/agents/` | Orchestration setup for Claude Code (Opus orchestrator, Sonnet executor, Haiku light tasks) |

## Data

Raw data is **not** in this repository. Download the official 5G-NIDD files from Etsin (DOI [10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361](https://doi.org/10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361), CC BY 4.0) into `data/5gnidd_resmi/`. See `audit_resmi_5gnidd/00_unduh_paket_etsin.sh`.

Dataset: Samarakoon, S. et al. (2022). *5G-NIDD: A Comprehensive Network Intrusion Detection Dataset Generated over 5G Wireless Network.*

## Menjalankan

Dari `dashboard/`:

```bash
pip install -r requirements.txt
uvicorn api.app.main:app --port 8000          # API, http://localhost:8000/health
cd web && npm ci && npm run dev               # UI, http://localhost:3000
```

Opsional: salin `dashboard/api/.env.example` ke `dashboard/api/.env` dan isi `OPENAI_API_KEY` untuk jawaban AI (tanpa key, mode templat). Jangan commit `.env`. Image Docker API (port 7860):

```bash
docker build -f api/Dockerfile -t nidd-api .
docker run --rm -p 7860:7860 nidd-api
```

## Deploy

1. Buat Space Hugging Face (SDK Docker) dan token write di <https://huggingface.co/settings/tokens>.
2. Dari `dashboard/`: `$env:HF_TOKEN="..."; python -m deploy.push_space --space <owner>/nidd-gate-api` (tambahkan `--dry-run` untuk melihat daftar file tanpa mengunggah).
3. Di Space: *Settings* > *Variables and secrets*, pasang secret `OPENAI_API_KEY` dan `CORS_ORIGINS` (URL Vercel).
4. Di Vercel: import repo, Root Directory `dashboard/web`, env `NEXT_PUBLIC_API_URL` dan `API_URL` = URL Space.
5. Cek `<API>/health`: `"ai":"openai"`.

## Team

Arya Putra Permana, Bunga Amanda Aurora, Faiz Iqbal I'tishom, Muhammad Firdaus, Ryan Zufar Ahmadi.
