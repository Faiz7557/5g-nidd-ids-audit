# NIDD Gate: Dokumen Perencanaan Prototype

> Prototype dashboard dari penelitian UAS Manajemen Jaringan *Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset*.
> Nama kerja produk: **NIDD Gate** (boleh diganti; cukup ubah konstanta `BRAND` di `dashboard/web/lib/brand.ts`).
> Disusun 1 Des 2026. Status: **disetujui untuk dibangun**.

## 1. Urutan baca

| # | Dokumen | Isi | Dibaca wajib oleh |
|---|---|---|---|
| 1 | [01_PRD.md](01_PRD.md) | Masalah, pengguna, fitur, prioritas, kriteria terima, klaim yang boleh/dilarang | Semua agent |
| 2 | [02_TRD.md](02_TRD.md) | Arsitektur, stack, aturan mesin readiness, NFR, keamanan, deploy | Orkestrator, Eksekutor |
| 3 | [03_APP_FLOW.md](03_APP_FLOW.md) | Peta halaman, navigasi, alur per persona, state layar | Orkestrator, Eksekutor web |
| 4 | [04_DESIGN_BRIEF.md](04_DESIGN_BRIEF.md) | Bahasa status, token, tipografi, komponen, aturan copy & chart | Eksekutor web, Ringan (copy/i18n) |
| 5 | [05_BACKEND_SCHEMA.md](05_BACKEND_SCHEMA.md) | Skema SQLite (`nidd.db`, `app.db`), artefak model, kontrak API | Orkestrator, Eksekutor pipeline/API |
| 6 | [06_IMPLEMENTATION_PLAN.md](06_IMPLEMENTATION_PLAN.md) | Task per task (TDD), penugasan model, jalur paralel, verifikasi | Orkestrator (memecah), Eksekutor/Ringan (1 task masing-masing) |

Kalau dua dokumen bertentangan, urutan kebenaran: **05 (kontrak) > 02 (aturan teknis) > 01 (produk) > 03 > 04 > 06**. Orkestrator memperbaiki dokumen yang kalah, lalu mencatatnya di §4.

## 2. Model operasi agent (berlaku untuk semua dokumen)

Semua pekerjaan dijalankan oleh tiga peran. Setiap task di dokumen 06 sudah diberi peran.

| Peran | Model | Effort | Cara menjalankan | Tanggung jawab |
|---|---|---|---|---|
| **Orkestrator** | Claude Opus 5.5 (`claude-opus-5-5`) | **High** | Sesi utama Claude Code. Pilih model *Opus 5.5* dan effort *High* di pemilih model aplikasi desktop (atau `claude --model claude-opus-5-5` di terminal) | Membaca keenam dokumen; memiliki kontrak (skema DB, API, aturan readiness); memecah dan mengirim task; me-review setiap diff terhadap kriteria terima; integrasi; verifikasi akhir; memperbarui dokumen bila keputusan berubah |
| **Eksekutor** | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | **Medium** | Subagent `nidd-executor` (`.claude/agents/nidd-executor.md`) | Mengerjakan satu task implementasi per dispatch dengan TDD; melaporkan diff + output tes |
| **Ringan** | Claude Haiku 5.5 (`claude-haiku-5-5`) | **High** | Subagent `nidd-light` (`.claude/agents/nidd-light.md`) | String i18n, copy UI, fixture, kamus data, update dokumen, perbaikan lint, pemindahan file, cek screenshot |

### 2.1 Aturan dispatch

1. **Satu dispatch = satu task** dari dokumen 06. Prompt dispatch memakai templat §2.3. Jangan kirim seluruh plan ke subagent.
2. **Batas file.** Subagent hanya menyentuh file di blok *Files* task-nya. Butuh file lain → berhenti dan lapor.
3. **Zona terlarang untuk Ringan.** `nidd-light` tidak pernah mengubah: mesin readiness (`dashboard/api/app/readiness.py`), validasi upload (`dashboard/api/app/upload/`), pembangun fakta AI (`dashboard/api/app/ai/facts.py`), atau angka di `nidd.db`. Task yang ternyata menyentuh logika dialihkan ke `nidd-executor`.
4. **Eskalasi.** Eksekutor gagal membuat tes hijau dua kali berturut-turut → Orkestrator mengambil alih atau memecah ulang task. Pertanyaan produk (bukan teknis) → Orkestrator bertanya ke pengguna.
5. **Paralel** hanya untuk task di jalur berbeda (lihat 06 §3) yang set file-nya tidak beririsan. Task dalam satu jalur berjalan berurutan.
6. **Review gate.** Orkestrator me-review setiap task sebelum task berikutnya di jalur yang sama dimulai: tes hijau, tidak keluar batas file, angka cocok dengan sumber (05 §6), copy lolos aturan 04 §6.
7. **Angka.** Tidak ada agent yang mengetik angka hasil penelitian secara manual di kode UI. Semua angka datang dari `nidd.db` lewat API. Pengecualian hanya untuk copy statis yang ditandai `// source: <file>` dan dicek Orkestrator.

### 2.2 Perintah verifikasi standar

```powershell
# pipeline + API (dari folder dashboard)
python -m pytest pipeline/tests api/tests -q
# web
npm --prefix web run lint
npm --prefix web run build
npm --prefix web run test:e2e
```

### 2.3 Templat prompt dispatch (diisi Orkestrator)

```text
Task: <ID dan judul dari 06_IMPLEMENTATION_PLAN.md>
Baca dulu: docs/prototype/06_IMPLEMENTATION_PLAN.md bagian Task <ID>, plus <bagian dokumen lain yang dirujuk task>.
File yang boleh disentuh: <salin blok Files>
Interface yang dipakai / dihasilkan: <salin blok Interfaces>
Selesai jika: semua langkah task dicentang, perintah verifikasi task lulus.
Laporkan: status (DONE / BLOCKED), daftar file berubah, output tes terakhir (ringkas), pertanyaan terbuka.
Jangan commit di luar langkah commit task. Jangan ubah dokumen di docs/prototype kecuali task memintanya.
```

## 3. Hubungan dengan penelitian

Dashboard **tidak melatih ulang eksperimen**. Angka evaluasi berasal dari run FULL Kaggle (243 run, Tesla T4) di `paper/script/kaggle_results/`. Pipeline dashboard hanya:
- memindahkan hasil itu ke SQLite;
- melatih sedikit model "live" (8 model) untuk Replay dan Upload;
- mengambil sampel replay dari data resmi Etsin.

Angka *uji awal* di deck proposal (misalnya XGBoost B BS2→BS1 99,33% / 0,9686) **tidak tereproduksi dan tidak boleh dipakai**. Yang dipakai adalah angka resmi run ulang.

## 4. Log keputusan

| Tanggal | Keputusan | Alasan |
|---|---|---|
| 2026-12-01 | Tujuan: UAS + portfolio/lomba → deploy online publik | Jawaban pengguna |
| 2026-12-01 | Hero: **Deployment Readiness** ("Siapkah IDS ini dipasang di base station lain?") | Jawaban pengguna; analog *Shutdown Readiness* di caliber-final |
| 2026-12-01 | Stack: Next.js (web) + FastAPI (inferensi Python) | Jawaban pengguna |
| 2026-12-01 | Ekstra: bilingual ID/EN, upload CSV, guided tour + PWA, asisten AI **OpenAI API** | Jawaban pengguna |
| 2026-12-01 | Repo publik `Faiz7557/5g-nidd-ids-audit`. Tidak di-push: `data/`, `Dataset/`, `Contoh Kating/`, `PPT/`, folder caliber-final | Jawaban pengguna; batas 100 MB GitHub; lisensi Slidesgo; milik orang lain |
| 2026-12-01 | Deploy: web di Vercel, API di Hugging Face Spaces (Docker) | Keputusan Orkestrator: Spaces gratis memberi RAM cukup untuk XGBoost + pandas; Render gratis 512 MB rawan OOM |
| 2026-12-01 | Tanpa login. Peran demo dipilih dari header (cookie) | Keputusan Orkestrator: prototype publik, tidak ada data pribadi; login menambah permukaan serangan tanpa nilai demo |
| 2026-12-01 | Bahasa default **Indonesia**, toggle EN | Keputusan Orkestrator: penilai UAS berbahasa Indonesia; EN untuk portfolio |
