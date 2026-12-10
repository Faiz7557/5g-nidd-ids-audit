# NIDD Gate: Dokumen Perencanaan Prototype

> Prototype dashboard dari penelitian UAS Manajemen Jaringan *Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset*.
> Nama kerja produk: **NIDD Gate** (boleh diganti; cukup ubah konstanta `BRAND` di `dashboard/web/lib/brand.ts`).
> Disusun 1 Des 2026. **Versi 2** (1 Des 2026): disinkronkan dengan paper v2 setelah simulasi peer review (33 halaman, subbab 5.6 NIDD Gate, Tabel 5.1). Status: **disetujui untuk dibangun**; `dashboard/` belum dimulai.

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
6. **Review gate.** Orkestrator me-review setiap task sebelum task berikutnya di jalur yang sama dimulai: tes hijau, tidak keluar batas file, angka cocok dengan sumber (05 §6), vonis cocok dengan paper (02 §5.6), copy lolos aturan 04 §6.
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

**Paper dan prototipe memakai satu aturan vonis.** `paper/script/readiness.py` adalah implementasi acuan mesin readiness; Tabel 5.1, `fig_readiness`, `fig_niddgate_ui`, dan abstrak paper dihitung dengannya. Prototipe mengimplementasikan ulang aturan yang sama di `dashboard/api/app/readiness.py` dan dijaga oleh tes paritas (02 §5.6, NFR-09). Bila hasil Kaggle diganti dan paper dibangun ulang, Orkestrator memperbarui 02 §5.6 dan 01 §7 lebih dulu, baru kemudian kode.

Pembingkaian paper v2 yang wajib diikuti di UI dan copy: penanda posisi menutupi konflik label; setelah salinan dibuang, rata-rata tinggi menyembunyikan kegagalan satu kelas lintas BS. Rinciannya di 01 §2 dan §8.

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
| 2026-12-01 (v2) | Spec disinkronkan dengan paper v2 dan `paper/review/00_editorial_decision.md` | Permintaan pengguna: prototipe harus sesuai paper terbaru |
| 2026-12-01 (v2) | `paper/script/readiness.py` = implementasi acuan; tes paritas 16 konfigurasi (02 §5.6) | Paper sudah mempublikasikan vonis; layar tidak boleh berbeda |
| 2026-12-01 (v2) | Alarm/jam hanya data B, per flow di BS uji; data A "tidak dihitung" | Sama dengan paper; FPR data A berasal dari salinan berlabel Benign |
| 2026-12-01 (v2) | Gate N/A → vonis paling baik Validasi dulu | Keputusan Orkestrator: tanpa skor lab, penurunan pindah BS tidak terukur. Tanpa aturan ini XGBoost F3 biner menjadi satu-satunya "Siap". Tidak mengubah vonis paper |
| 2026-12-01 (v2) | Ambang gate diberi label `Heuristik` | Paper 5.6: ambang belum dikalibrasi dengan pengguna |
| 2026-12-01 (v2) | P2-flow disebut "uji per flow", bukan "per sesi"; tidak ada peringkat tetap DT/RF; TTL selalu dua sisi | Review R1 C1, R1 M2/DA M1, DA C2 |
| 2026-12-01 (v2) | Ilusi 99% = 6 kartu abstrak grafis; Data Trust + protokol 6 langkah dan keterbatasan; Bukti + tabel vonis paper | Menyamakan alur demo dengan paper |
| 2026-12-09 | M1: laju trafik dibulatkan seperti paper (durasi 0,01 jam, laju bilangan bulat) | Laju mentah (1832,76 / 1135,26) membuat alarm/jam di layar beda dengan Tabel 5.1 (24,8 vs 24,7). Tes kini menuntut nilai persis sama dengan acuan |
| 2026-12-09 | M1: target NFR-02 (< 300 ms) diuji pada build produksi (`E2E_PROD=1`), setelah hidrasi (`data-hydrated`) | Dev server tidak teroptimasi dan melambat saat mesin sibuk; NFR-02 menyebut halaman *warm* |
| 2026-12-09 | M1: Task 15 dipecah 15a (komponen cerita) + 15b (halaman), e2e Ilusi dan Trust di file sendiri | Menghindari dua subagent menjalankan build/dev server dan menyunting `pages.spec.ts` bersamaan |
| 2026-12-09 | Template visual **seluruh app**: Glyph Fan Motion (MIT), salinan di `template/glyph-fan/`. Netral oklch + Inter + nav atas *pill* untuk semua halaman; cerita *scroll* enam adegan hanya di `/illusion` dengan fallback mode kartu. Sidebar diganti nav atas. Warna status tidak berubah | Jawaban pengguna. Warna status tetap supaya layar Kesiapan cocok dengan `fig_niddgate_ui`. Gambar template tidak dipakai (di-host pihak lain, dibuat AI) |
| 2026-12-09 | `runs.model` tidak lagi dibatasi ke 4 model (05 §2.2) | Model zoo (14 model) akan diimpor di M3 tanpa migrasi. Spec lain untuk zoo ditunda sampai hasilnya lengkap |
| 2026-12-10 | Zoo ditutup di 1.693 run. Sisa 504 run CPU (`knn`, `dt`, `rf`, `svm` 69) tidak dijalankan; diganti 580 run `resnet`/`tabnet`/`realmlp`/`dcnv2` (`results/model_zoo/manjar/`). `tabm` (1 run) dibuang. `dt`/`rf` di dashboard tetap dari 243 run paper | Jawaban pengguna. Bagian CPU butuh 2–3 sesi lagi (`AUDIT_model_zoo.md` §4) |
| 2026-12-10 | Zoo masuk `nidd.db` dengan `source='zoo'` (Task 2b). Kesiapan, Ilusi, paritas, dan `meta.n_runs` hanya membaca `paper`; zoo tampil di Bukti dengan filter sumber | Keputusan Orkestrator: vonis paper (Tabel 5.1) tidak boleh berubah karena model baru; zoo tetap bisa ditelusuri |
| 2026-12-10 | M2: label triase "Serangan nyata / Alarm palsu / Ragu" (03 §3.4 diperbarui) | Kata "Benar/Palsu" ambigu: benar soal apa |
| 2026-12-10 | M2: vonis Cek data memakai `assess` dengan `lab=None`, jadi G4 selalu N/A dan upload paling baik "Validasi dulu". U7 hanya menilai kelas dengan ≥ 30 baris (heuristik) | Tanpa skor lab, penurunan pindah BS tidak terukur (sama dengan aturan gate N/A v2) |
| 2026-12-10 | M2: `dt-F3-bs{1,2}` memakai setelan bawaan DT (tidak ada `tuned_params` F3 untuk DT); macro-F1 lintas BS sekitar 0,86 | Paper tidak menuning DT F3. Ditampilkan apa adanya di kartu model |
| 2026-12-10 | M2: readiness membaca `run_summary` dengan `source='paper'` secara eksplisit; tes `test_zoo_never_reaches_readiness` | Menjaga Tabel 5.1 dari impor zoo berikutnya |
| 2026-12-10 | M2: batas upload juga dicek dari `Content-Length` sebelum multipart di-spool; e2e memakai `app.db` sementara per run | 02 §7; triase upsert membuat tes flaky bila `app.db` persisten |
| 2026-12-10 | M3 (Task 26) kode selesai: Task 1–24 + 2b selesai. Cek akhir: pytest 110, vitest 15, lint/tsc bersih, e2e dev 127 lulus (3 skip sah), e2e prod 115 lulus, NFR-02 108–128 ms, Lighthouse mobile `/` Accessibility 100, paritas 16 konfigurasi hijau, `git grep` key kosong. Celah FR-08 (panel sign-off) dan FR-16 (unduh/cetak) ditutup saat review. Sisa: Task 25 langkah akun (Docker lokal, Space, Vercel) dan gladi jalur demo 03 §6 oleh pengguna | Review Opus |
| 2026-12-07 | Library chart: Recharts 3 → **Apache ECharts 6** (impor modular, wrapper sendiri; skill `echarts`). `ConfusionGrid` tetap CSS grid | Jawaban pengguna: semua chart app memakai ECharts. `dashboard/` belum dibuat, jadi tidak ada kode yang diganti |

## 5. Ringkasan perubahan versi 2

| Dokumen | Perubahan utama |
|---|---|
| [01 PRD](01_PRD.md) | Masalah ditulis ulang sebagai lima lapis paper v2; FR-01/02/03/04/06/10 diperbarui; NFR-09 paritas paper; angka kunci dan klaim boleh/dilarang mengikuti hasil review |
| [02 TRD](02_TRD.md) | Implementasi acuan `readiness.py`; laju trafik hanya data B; alarm `null` untuk data A; aturan gate N/A; §5.5 ringkasan 34 konfigurasi; §5.6 tabel paritas |
| [03 App Flow](03_APP_FLOW.md) | Kesiapan mengikuti `fig_niddgate_ui` (+ R-J batas tafsir); Ilusi 6 kartu + vonis; Data Trust + protokol dan keterbatasan; Bukti + nilai per *seed* dan tabel vonis; jalur demo diperbarui |
| [04 Design Brief](04_DESIGN_BRIEF.md) | Tag `Heuristik`/`Rujukan`; `AttackBar` per flow; aturan copy 8–11; aturan grafik per *seed* dan trade-off TTL |
| [05 Backend Schema](05_BACKEND_SCHEMA.md) | `meta` laju B saja; tabel `protocol_steps`; `Assessment` dengan `flow_rec` dan alarm nullable; `/illusion` 6 kartu; `seeds` di detail run; `/audit/protocol`; angka contoh nyata |
| [06 Implementation Plan](06_IMPLEMENTATION_PLAN.md) | Tabel peran dan §4 ringkasan penugasan; tes baru di Task 2, 3, 4, 6, 8 (`test_parity.py`), 14–18; grep klaim di Task 23; cek paritas di Task 26 |
