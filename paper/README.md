# Paper UAS Manajemen Jaringan: audit 5G-NIDD

Paper: *Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset*.

## 1. Aturan utama

- **Semua edit lewat `script/`, lalu jalankan `python build.py`.** File di `output/` adalah hasil generate. Jangan diedit manual, karena akan tertimpa pada build berikutnya.
- PDF dibuat **dari DOCX** oleh Microsoft Word, jadi isi dan layout keduanya sama sejak awal.

## 2. Cara regenerate

```powershell
cd "paper\script"
pip install -r requirements.txt
python build.py            # gambar -> cek -> DOCX -> PDF -> render halaman ke script\_render\
python build.py --no-pdf   # hanya DOCX (kalau Word tidak tersedia)
```

- Converter: `docx2pdf` (butuh Microsoft Word). Word kadang melempar error `RPC failed` saat `Quit()` setelah PDF selesai; `build.py` sudah menanganinya (cek waktu modifikasi PDF).
- Alternatif tanpa Word: `soffice --headless --convert-to pdf output\*.docx` (LibreOffice). Layout bisa sedikit bergeser karena metrik font berbeda; cek ulang halaman.
- Halaman PDF dirender ke `script/_render/page_XX.png` untuk dicek visual.

### Status hasil Kaggle (1 Des 2026): SUDAH TERINTEGRASI

Hasil run FULL notebook `notebook/5g-nidd-pipeline-eksperimen-inti.ipynb` (Tesla T4, 243 run, 2,39 jam, 0 dilewati) sudah diekstrak dari `notebook/results.zip` ke `script/kaggle_results/`. Semua kalimat interpretasi bab IV sampai VI sudah ditulis ulang sesuai angka final; placeholder kuning = 0. Kalau notebook di-run ulang, ganti isi folder itu, jalankan `python build.py`, lalu baca ulang kalimat yang menyebut angka secara harfiah (mis. 2.820, 1.328, 644, 921, 1.207, 2.856 di subbab 4.4 dan 4.5; diambil dari confusions/synflood_breakdown seed 0).

### Memasukkan hasil Kaggle (prosedur awal, untuk run ulang)

1. Unduh isi `/kaggle/working` dari notebook `notebook/pipeline_eksperimen_inti.ipynb`.
2. Taruh `results.jsonl` (wajib), `confusions.jsonl`, `synflood_breakdown.jsonl`, `audit.json`, `tuned_params.json` di `script/kaggle_results/`.
3. Jalankan `python build.py`. Semua tabel bab IV, Gambar 4.8 sampai 4.15, Gambar 5.1, penanda di Gambar 5.2, angka di abstrak, dan angka di teks terisi otomatis.
4. **Wajib setelah itu:** cari teks bertanda kuning yang diawali `Interpretasi:`, `Sesuaikan`, `Hitung`, `Lengkapi`, serta kolom "Status" di Tabel 5.1 (`didukung / tidak`). Tulis ulang kalimatnya sesuai angka final langsung di `content.py`. Build mencetak jumlah placeholder yang tersisa; targetnya 0.
5. Uji coba tanpa merusak gambar final: `PAPER_RESULTS_DIR=<folder> PAPER_FIG_DIR=<folder lain> python figures.py`. Mode ini sudah diuji dengan output SMOKE notebook (angka SMOKE **tidak boleh** dipakai di paper).

## 3. Peta file

| File | Isi |
|---|---|
| `script/content.py` | **Seluruh isi paper**: judul, penulis, abstrak, bab I sampai VI, tabel, posisi gambar dan persamaan. Bab ditandai komentar `# ===== I. INTRODUCTION` dst. Fungsi `V()` (angka di teks), `T()` (sel tabel), dan `DELTA()` (naik/turun) mengambil hasil Kaggle |
| `script/figures.py` | Semua gambar, satu fungsi per gambar (`fig_context`, `fig_blocks`, `fig_e3`, ...), plus persamaan (`EQUATIONS`, dirender mathtext) |
| `script/audit_data.py` | Angka audit final (terverifikasi). `python audit_data.py` mengecek konsistensi internal |
| `script/results.py` | Pembaca `results.jsonl`; format angka gaya Indonesia (koma desimal) |
| `script/references.py` | Daftar pustaka APA 7, diurutkan otomatis |
| `script/checks.py` | Cek otomatis: em dash, overlap label gambar, gambar hilang, rujukan rusak, gambar/tabel tak dirujuk, pustaka tak dikutip |
| `script/style.py` | Palet dan gaya matplotlib |
| `script/build.py` | Perakit DOCX (layout template kating), konversi PDF, render |
| `script/kaggle_results/` | Hasil notebook Kaggle (results.jsonl, confusions.jsonl, synflood_breakdown.jsonl, audit.json, tuned_params.json, summary_*.csv) |

Markup di teks `content.py`: `*miring*`, `**tebal**`, `[[placeholder kuning]]`, `~subskrip~`, rujukan `{fig:nama}`, `{tab:nama}`, `{eq:nama}` yang otomatis menjadi "Gambar 4.2", "Tabel 3.1", "Persamaan (2.1)". Nomor mengikuti bab (Gambar 3.1 = gambar pertama bab III).

## 4. Keputusan yang sudah diambil

- **Bahasa:** Indonesia, judul dan nama bab berbahasa Inggris seperti contoh kating.
- **Alur & template:** mengikuti `Contoh Kating/KELOMPOK 7_UAS_MANJAR.pdf` dan `UAS_Kelompok 4.pdf`: judul, penulis, abstrak terstruktur (Background, Objective, Methods, Results, Conclusion), Keywords, I. Introduction, II. Related Works (tabel penelitian terdahulu + 2.1 Dasar Teori), III. Methods (3.1 Material, 3.2 Methodology + flowchart), IV. Result, V. Discussion, VI. Conclusion, VII. References.
- **Layout:** US Letter, margin 1 inci, Times New Roman 12 pt, spasi 1,15, rata kiri-kanan, indent baris pertama 0,5 inci; abstrak 9 pt; heading 14 pt tebal; caption dan tabel 10 pt (diukur dari PDF kating dengan PyMuPDF). Nomor halaman di footer ditambahkan.
- **Visual:** banyak (34 gambar, 15 tabel, 9 persamaan). Gambar tambahan setelah hasil final: `fig_rankflip` (slope chart peringkat model terbalik), `fig_seqoffset` (dumbbell efek Seq/Offset antar-BS), `fig_synflow` (alluvial SYN Flood per State/TTL), `fig_scorecard` (kerangka audit lima lapis, gaya scorecard konsultan), `fig_reliability` (matriks 2x2 keandalan deteksi gaya portofolio). `fig_e3` diganti dot plot, `fig_e4` diganti dua peta panas beranotasi. Palet dari skill dataviz (urutan kategorikal tetap: biru, oranye, aqua, kuning, ...); merah status hanya untuk "lolos/salah" dan selalu disertai label teks.
- **Gaya bahasa:** formal akademik, **tanpa em dash** (dicek otomatis), dan sudah melewati audit humanize (ai-paraphrase): tanpa kosakata khas AI, tanpa paralelisme "bukan sekadar X melainkan Y", tanpa penutup retoris.
- **Sitasi:** APA 7 dengan "dkk." dan "t.t." (tanpa tahun).
- **Penulis:** 5 anggota + NIM, afiliasi Teknologi Sains Data, FTMM, Universitas Airlangga.

## 5. Catatan teknis

- **Lebar kolom tabel:** Word mengabaikan `cell.width` dari python-docx kecuali `tblGrid/gridCol` diisi dan `tblLayout=fixed`. Sudah ditangani di `build.table()`.
- **Nomor persamaan:** persamaan adalah gambar inline; nomornya dinaikkan dengan `w:position` agar sejajar tengah. Paragraf tepat sebelum persamaan diberi keep-with-next.
- **Simbol di gambar:** Segoe UI tidak punya ✓ ◐ ★ ▲ ▼. Teks simbol memakai `family=SYM` ("Segoe UI Symbol"); fallback font matplotlib tidak bekerja untuk teks tebal.
- **Ruang kosong halaman:** gambar diberi keep-with-next ke caption, sehingga gambar tinggi bisa pindah halaman. Atur lewat argumen `width=` di `FIG(...)` (inci, maks 6,3). Setelah hasil Kaggle masuk, gambar placeholder (tinggi 1,9 inci) diganti grafik asli (2,3 sampai 3,4 inci), jadi pagination bab IV pasti bergeser: cek ulang `_render`.
- **Asterisk literal** di teks terbaca sebagai miring. Hindari `s*`; tulis "berawalan s".
- **Uji pendahuluan vs hasil final:** Gambar 4.6 (TTL SYN Flood) dan 4.7 (sumber vs tujuan) memakai angka audit/uji pendahuluan dari `audit_resmi_5gnidd/log/`, dan captionnya menyebut "uji pendahuluan". Versi final keduanya ada di E5 dan E10.

- **ICMP Flood per flow:** pada data B, StratifiedGroupKFold menaruh kedua flow ICMP (1.155 record) di fold 4, jadi model fold itu tidak pernah melihat ICMP saat latih (recall 0%). Itu sebabnya macro-F1 P2-flow 0,9715 ± 0,0547; tanpa ICMP 0,9934. Ditulis eksplisit di 4.3, Gambar 4.14 (tanda *), dan keterbatasan.
- **Penghitung placeholder** di `build.py` dulu ikut menghitung `[[` dari repr list tabel (false positive 15). Sudah diganti hanya menghitung string isi.
- **Pagination bab V:** lebar `fig_journey` 5,3 inci dan `fig_scorecard` 5,4 inci dipilih supaya hlm. 27 sampai 28 tidak bolong. Kalau teks bab V ditambah, cek ulang `_render`.
- **Konsol Windows:** jalankan dengan `PYTHONIOENCODING=utf8` (Git Bash) kalau `python figures.py` gagal mencetak simbol ≈.
- **Halaman:** 36 halaman final (34 gambar, 15 tabel).

## 6. Checklist sebelum selesai

- [ ] `python build.py` lolos semua cek (tanpa `CEK GAGAL`).
- [ ] Buka setiap PNG di `script/figures/`: label tidak tertutup, legend tidak menimpa data.
- [ ] Buka setiap halaman di `script/_render/`: gambar tidak terpotong, caption tidak terpisah dari gambar, heading tidak yatim, nomor halaman benar.
- [ ] DOCX identik dengan PDF (PDF dibuat Word dari DOCX; buka DOCX di Word dan cocokkan jumlah halaman).
- [x] Jumlah placeholder kuning = 0 (hasil Kaggle sudah masuk).
- [ ] Tidak ada em dash (dicek otomatis).

## 7. Sumber

Daftar lengkap ada di `script/references.py`. Status verifikasi:

- Diverifikasi lewat pencarian web (1 Des 2026): Ericsson Mobility Report Nov 2025 (sekitar 2,8 miliar langganan 5G Q3 2025), Cloudflare DDoS Report 2025 Q4 (47,1 juta serangan 2025, +121%), BSSN via Infobank (5,2 miliar anomali 2025; sumber lain menyebut 5,1 sampai 5,5 miliar, sehingga paper menulis "lebih dari 5 miliar"), Komdigi via Bisnis.com (6,33% permukiman terjangkau 5G 2025, target 8,5% 2026), Siriwardhana dkk. 2025, Bouke & Abdullah 2024, Engelen dkk. 2021, Lanvin dkk. 2023, Apruzzese dkk. 2023, Geirhos dkk. 2020, Ahmad dkk. 2018, Uccello & Nadjm-Tehrani 2026.
- Dari dokumen elaborasi tim (sudah dibaca sebagian oleh tim): Samarakoon dkk. 2022, Abraheem dkk. 2026, trungdatrung 2026, Arp dkk. 2022, Kapoor & Narayanan 2023, Flood dkk. 2024, OpenArgus.
- **Perlu dicek ulang sebelum dikumpulkan:** nama penulis Lassoued dkk. 2026 (DOI dari dokumen elaborasi; nama penulis belum terkonfirmasi lewat pencarian), versi/rilis 3GPP TS 33.501, dan halaman Flood dkk. 2024.
- Referensi klasik (Breiman, Chen & Guestrin, Pedregosa, Chicco & Jurman, Kaufman dkk., McHugh, Axelsson, Ring dkk., Northcutt dkk., Grinsztajn dkk., ITU-T M.3400) ditulis dari metadata yang umum dikenal; DOI sebaiknya diklik sekali sebelum pengumpulan.
- Semua angka audit: `audit_resmi_5gnidd/log/*.txt` dan `Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md`.
