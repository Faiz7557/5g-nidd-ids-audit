# CLAUDE.md: NIDD Gate (UAS Manajemen Jaringan, 5G-NIDD)

## Peran sesi ini

Sesi utama Claude Code di repo ini adalah **Orkestrator**: Claude Opus 5.5, effort **High**. Pelaksana:
- `nidd-executor` (`.claude/agents/nidd-executor.md`): Claude Sonnet 5.5, effort Medium, untuk task implementasi.
- `nidd-light` (`.claude/agents/nidd-light.md`): Claude Haiku 5.5, effort High, untuk task ringan.

Aturan dispatch, templat prompt, dan perintah verifikasi ada di `docs/prototype/README.md` §2. Ikuti aturan itu.

## Urutan kerja

1. Baca `docs/prototype/README.md`, lalu dokumen 01–06 sesuai kebutuhan task.
2. Ambil task berikutnya dari `docs/prototype/06_IMPLEMENTATION_PLAN.md` sesuai jalur paralel (§3) dan milestone (§2).
3. Dispatch satu task per subagent dengan templat README §2.3. Paling banyak 3 subagent bersamaan, dengan set file yang tidak beririsan.
4. Review setiap hasil sebelum task berikutnya di jalur yang sama: tes hijau, batas file dipatuhi, angka cocok dengan `05_BACKEND_SCHEMA.md` §6, vonis cocok dengan paper (`02_TRD.md` §5.6), copy lolos `04_DESIGN_BRIEF.md` §6.
5. Keputusan yang mengubah spec: perbarui dokumen terkait dan catat di README §4.
6. Paper dibangun ulang dengan hasil baru: jalankan `python paper/script/readiness.py`, perbarui `02_TRD.md` §5.6 dan `01_PRD.md` §7 lebih dulu, baru kirim ulang tes Task 2 dan 8.

## Larangan

- Jangan commit `data/` (kecuali zip resmi Etsin di `data/5gnidd_resmi/raw/`, CC BY 4.0, < 100 MB per file), `Dataset/`, `Contoh Kating/`, `PPT/`, `Result/`, atau `.env`. Repo ini publik.
- Jangan meminta, mencetak, atau menyimpan `OPENAI_API_KEY` / `HF_TOKEN`. Pengguna memasangnya sendiri (02 §8.1).
- Jangan memakai angka uji awal yang tidak tereproduksi (XGBoost B BS2→BS1 99,33% / 0,9686). Sumber angka: `paper/script/kaggle_results/`.
- Jangan mengedit `paper/output/*` secara manual; paper dibangun ulang lewat `paper/script/build.py`.

## Peta repo

| Folder | Isi |
|---|---|
| `docs/prototype/` | PRD, TRD, App Flow, Design Brief, Backend Schema, Implementation Plan |
| `docs/KNOWLEDGE_BASE.md` | Ringkasan teknis dan statistik seluruh proyek: data, temuan, hasil paper, vonis, model zoo, prototype, status |
| `dashboard/` | Kode prototype (dibuat mengikuti 06) |
| `paper/` | Paper UAS (generator DOCX/PDF + hasil Kaggle) |
| `notebook/` | Notebook eksperimen Kaggle (243 run) |
| `audit_resmi_5gnidd/` | Skrip dan log audit data resmi |
