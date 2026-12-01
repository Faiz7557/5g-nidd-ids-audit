# Paper UAS Manajemen Jaringan: audit 5G-NIDD

Paper: *Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset*.

**Versi 2 (1 Des 2026):** inti (Abstrak sampai VI. Conclusion) ≤ 20 halaman, lalu VII. References dan Lampiran A sampai E. Isi sudah direvisi berdasarkan simulasi peer review lima kursi (lihat `review/00_editorial_decision.md`).

## 1. Aturan utama

- **Semua edit lewat `script/`, lalu jalankan `python build.py`.** File di `output/` adalah hasil generate. Jangan diedit manual, karena akan tertimpa pada build berikutnya.
- PDF dibuat **dari DOCX** oleh Microsoft Word, jadi isi dan layout keduanya sama sejak awal.
- **Batas inti 20 halaman.** Build mencetak `inti (s.d. VI. Conclusion): mulai VI di hlm X, References di hlm Y`. Y tidak boleh lebih dari 20 (References boleh mulai di halaman yang sama dengan akhir Conclusion). Kalau teks inti ditambah, pindahkan gambar/tabel ke lampiran.

## 2. Cara regenerate

```powershell
cd "paper\script"
pip install -r requirements.txt
python build.py            # gambar -> cek -> DOCX -> PDF -> render halaman ke script\_render\
python build.py --no-pdf   # hanya DOCX (kalau Word tidak tersedia)
python readiness.py        # self-check aturan vonis NIDD Gate (contoh wajib TRD §5.2)
```

- Converter: `docx2pdf` (butuh Microsoft Word). Word kadang melempar error `RPC failed` saat `Quit()` setelah PDF selesai; `build.py` sudah menanganinya (cek waktu modifikasi PDF).
- Alternatif tanpa Word: `soffice --headless --convert-to pdf output\*.docx` (LibreOffice). Layout bisa sedikit bergeser karena metrik font berbeda; cek ulang halaman.
- Halaman PDF dirender ke `script/_render/page_XX.png` untuk dicek visual.

### Hasil Kaggle

Hasil run FULL notebook `notebook/5g-nidd-pipeline-eksperimen-inti.ipynb` (Tesla T4, 243 run, 2,39 jam, 0 dilewati) ada di `script/kaggle_results/` dan identik byte-per-byte dengan isi `notebook/results.zip` (dicek SHA-256, 1 Des 2026). Kalau notebook di-run ulang, ganti isi folder itu, jalankan `python build.py`, lalu baca ulang kalimat yang menyebut angka secara harfiah (mis. 2.820, 1.328, 644, 2.856, 2.871 di 4.4 dan 4.5; diambil dari confusions/synflood_breakdown seed 0, dan 1.832/1.134 flow per jam di Lampiran B).

## 3. Peta file

| File | Isi |
|---|---|
| `script/content.py` | **Seluruh isi paper**: judul, penulis, abstrak, abstrak grafis, bab I sampai VI, `REFS()` (posisi Daftar Pustaka), lalu Lampiran A sampai E. Bab ditandai komentar `# ===== I. INTRODUCTION` dst. Fungsi `V()`, `T()`, `DELTA()`, `ALARMF()` (alarm palsu per flow per jam), `MISSED()` (record serangan lolos), `SEEDS()` (nilai per seed) mengambil hasil Kaggle |
| `script/figures.py` | Semua gambar, satu fungsi per gambar, plus persamaan (`EQUATIONS`). Gambar baru v2: `fig_abstract`, `fig_shortcut`, `fig_niddgate`, `fig_readiness`, `fig_niddgate_ui` |
| `script/readiness.py` | Mesin vonis NIDD Gate (gate G1 sampai G5 dan aturan vonis dari `docs/prototype/02_TRD.md` §5) yang diterapkan pada hasil Kaggle. Dipakai `fig_readiness`, `fig_niddgate_ui`, `fig_abstract`, dan angka di teks 5.6 |
| `script/audit_data.py` | Angka audit final (terverifikasi). `python audit_data.py` mengecek konsistensi internal |
| `script/results.py` | Pembaca `results.jsonl`; format angka gaya Indonesia (koma desimal) |
| `script/references.py` | Daftar pustaka APA 7, diurutkan otomatis |
| `script/checks.py` | Cek otomatis: em dash, overlap label gambar, gambar hilang, rujukan rusak, gambar/tabel tak dirujuk, pustaka tak dikutip |
| `script/style.py` | Palet dan gaya matplotlib |
| `script/build.py` | Perakit DOCX (layout template kating), abstrak grafis, blok `refs` dan `pagebreak`, penomoran lampiran berhuruf, konversi PDF, render, laporan halaman inti |
| `script/kaggle_results/` | Hasil notebook Kaggle |
| `review/` | Laporan lima kursi simulasi peer review + `00_editorial_decision.md` (keputusan, tindak lanjut, butir yang sengaja belum ditangani) |

Markup di teks `content.py`: `*miring*`, `**tebal**`, `[[placeholder kuning]]`, `~subskrip~`, rujukan `{fig:nama}`, `{tab:nama}`, `{eq:nama}` yang otomatis menjadi "Gambar 4.2", "Tabel 3.1", "Persamaan (2.1)". Nomor mengikuti bab; di lampiran nomornya berhuruf ("Gambar C.1"), karena heading bab lampiran diawali `Lampiran X.`. Dalam f-string, rujukan ditulis dengan kurung ganda: `{{fig:nama}}`.

## 4. Keputusan yang sudah diambil

- **Bahasa:** Indonesia, judul dan nama bab berbahasa Inggris seperti contoh kating.
- **Alur & template:** mengikuti `Contoh Kating/KELOMPOK 7_UAS_MANJAR.pdf` dan `UAS_Kelompok 4.pdf`: judul, penulis, abstrak terstruktur, Keywords, I sampai VI, VII. References. Tambahan v2: abstrak grafis tanpa nomor di bawah Keywords, dan Lampiran A sampai E setelah References (permintaan user: inti 20 halaman, lampiran sebanyak mungkin).
- **Isi lampiran:** A konteks + rumus pendukung; B detail data, desain, laju alarm, lingkungan komputasi; C audit tambahan + uji pendahuluan (eksploratif); D tabel dan gambar hasil lengkap E1 sampai E8; E bahan diskusi (journey, hipotesis, FCAPS, alarm, keandalan, protokol, rancangan layar NIDD Gate).
- **Layout:** US Letter, margin 1 inci, Times New Roman 12 pt, spasi 1,15, rata kiri-kanan, indent 0,5 inci; abstrak 9 pt; heading 14 pt; caption dan tabel 10 pt. Nomor halaman di footer.
- **Visual:** 38 gambar dan 17 tabel. Matriks vonis NIDD Gate di inti berupa tabel asli (Tabel 5.1); versi visualnya ada di Lampiran E. Palet dari skill dataviz; gambar NIDD Gate memakai token status dari `docs/prototype/04_DESIGN_BRIEF.md` §3.1 (Lolos/Waspada/Gagal/N/A selalu dengan simbol dan kata).
- **Gaya bahasa:** formal akademik, **tanpa em dash** (dicek otomatis), gaya humanize: tanpa kosakata khas AI, tanpa paralelisme "bukan X melainkan Y", tanpa penutup retoris.
- **Sitasi:** APA 7 dengan "dkk." dan "t.t.".
- **Penulis:** 5 anggota + NIM, afiliasi Teknologi Sains Data, FTMM, Universitas Airlangga.
- **Pembingkaian setelah review (jangan dikembalikan):** tesisnya "penanda posisi menutupi konflik label; setelah dibersihkan, rata-rata tinggi menyembunyikan kegagalan satu kelas lintas BS", bukan "99% hanya mengukur cara data dibagi". "Lintas BS" = juga lintas sesi, hari, perangkat penyerang, titik capture. Unit independen = sesi; P2-flow tidak memisahkan sesi. Alarm palsu dihitung **per flow per BS uji**. Efek TTL dinyatakan khas XGBoost. H4/H6 eksploratif; H5 dan H6 "Sebagian".
- **Label vonis NIDD Gate** tetap "Siap / Validasi dulu / Tidak siap" supaya sama dengan spec prototype; di teks disebut heuristik yang belum dikalibrasi.

## 5. Catatan teknis

- **Gaya tabel IEEE** (`build.table()`): judul di atas (`TABEL n` lalu judul huruf kapital kecil), tiga garis horizontal (atas 1,5 pt, bawah header 0,75 pt, bawah 1,5 pt), tanpa garis tegak dan tanpa arsiran, sel rapat, catatan 8 pt di bawah tabel. Simbol gate memakai √ × ! – karena Times New Roman tidak punya ✓ ✗ (yang hilang saat diekspor Word).
- **Lebar kolom tabel:** Word mengabaikan `cell.width` dari python-docx kecuali `tblGrid/gridCol` diisi dan `tblLayout=fixed`. Sudah ditangani di `build.table()`.
- **Tabel terpotong:** hanya 4 baris pertama yang keep-with-next; header berulang di halaman berikut. Aturan "tabel kecil tidak boleh terpotong" sudah dicoba dan membuat 4 halaman inti bolong 25 sampai 35%, jadi dikembalikan.
- **Nomor persamaan:** persamaan adalah gambar inline; nomornya dinaikkan dengan `w:position`. Paragraf tepat sebelum persamaan diberi keep-with-next.
- **Simbol di gambar:** Segoe UI tidak punya ✓ ✕ ◆ ■. Teks simbol memakai `family=SYM` ("Segoe UI Symbol").
- **Abstrak grafis** dirender lebar 5,75 inci (bukan 6,5) supaya muat di halaman 1; caption harus satu baris.
- **Ruang kosong halaman:** Word tidak bisa memecah gambar, jadi gambar yang tidak muat pindah halaman dan meninggalkan ruang kosong. `build.py` mencetak `PERINGATAN ruang kosong > 1 inci` beserta nomor halamannya. Cara menutupnya meniru float IEEE: naikkan paragraf/tabel berikutnya ke atas gambar itu di `content.py`, atau ubah `width=`. Urutan blok di 4.1, 4.3, 4.4, 4.5, 5.2/5.3, 5.5, 5.6 dan seluruh lampiran sudah disusun untuk ini, jadi setiap edit teks bisa menggeser halaman: jalankan build dan perhatikan peringatannya. Lampiran sengaja tidak diawali page break.
- **Asterisk literal** di teks terbaca sebagai miring. Hindari `s*`; tulis "berawalan s".
- **Uji pendahuluan vs hasil final:** Gambar C.4 (TTL SYN Flood) dan C.5 (sumber vs tujuan) memakai angka uji pendahuluan dari `audit_resmi_5gnidd/log/`, sehingga ditaruh di Lampiran C dan tidak dikutip di bab inti.
- **ICMP Flood per flow:** pada data B kedua flow ICMP jatuh di fold 4 (recall 0%); pada S1 keduanya di fold berbeda (recall 99,6% dan 99,8%). Macro-F1 per fold dirata-rata atas kelas yang ada di fold itu (`labels=np.unique(yt)` di notebook).
- **Tuning:** `tune()` di notebook di-cache dari seed 0/fold 0 lalu dipakai ulang; ditulis jujur di 3.2.3 dan keterbatasan.
- **Laju alarm:** 1.832 flow Benign/jam di BS1 dan 1.134 di BS2 (data B) berasal dari `docs/prototype/02_TRD.md` §4 (garis waktu 4,38 jam per BS); disimpan di `readiness.FLOWS_PER_HOUR`.
- **Konsol Windows:** jalankan dengan `PYTHONIOENCODING=utf8` kalau `python figures.py` gagal mencetak simbol.
- **Halaman:** 33 halaman total; inti sampai hlm 18 (VI dan References mulai di hlm 18), References hlm 18 sampai 20, Lampiran hlm 20 sampai 33. Sisa ruang terbesar: hlm 12 (~0,8 inci) dan hlm 32 (~1,3 inci, sebelum halaman terakhir yang berisi dua gambar besar).
- **Ejaan dan istilah:** "prototipe" (KBBI), "alat" untuk tool, "titik perekaman" untuk capture point; istilah asing yang tidak lazim dimiringkan (*seed*, *fold*, *tuning*, *flood*, *port scan*, *detection rate*, *hyperparameter*), sedangkan record, flow, base station, recall, macro-F1 diperlakukan sebagai istilah teknis tegak.

## 6. Checklist sebelum selesai

- [ ] `python build.py` lolos semua cek (tanpa `CEK GAGAL`) dan References mulai paling lambat di hlm 20.
- [ ] `python readiness.py` lolos (contoh wajib TRD).
- [ ] Buka setiap PNG di `script/figures/`: label tidak tertutup, legend tidak menimpa data.
- [ ] Tidak ada `PERINGATAN ruang kosong` dari build (kecuali yang sudah dicatat di atas).
- [ ] Buka setiap halaman di `script/_render/`: gambar tidak terpotong, caption tidak terpisah dari gambar, heading tidak yatim, nomor halaman benar, tidak ada ruang kosong besar di halaman inti.
- [ ] DOCX identik dengan PDF (PDF dibuat Word dari DOCX; buka DOCX di Word dan cocokkan jumlah halaman).
- [x] Jumlah placeholder kuning = 0.
- [x] Tidak ada em dash (dicek otomatis).

## 7. Sumber

Daftar lengkap ada di `script/references.py`. Status verifikasi:

- Diverifikasi lewat pencarian web (1 Des 2026): Ericsson Mobility Report Nov 2025, Cloudflare DDoS Report 2025 Q4, BSSN via Infobank (paper menulis "lebih dari 5 miliar"), Komdigi via Bisnis.com, Siriwardhana dkk. 2025, Bouke & Abdullah 2024, Engelen dkk. 2021, Lanvin dkk. 2023, Apruzzese dkk. 2023, Geirhos dkk. 2020, Ahmad dkk. 2018, Uccello & Nadjm-Tehrani 2026, **Tavallaee dkk. 2009** (DOI 10.1109/CISDA.2009.5356528), **Layeghy & Portmann 2023** (DOI 10.1016/j.compeleceng.2023.108692).
- Dari dokumen elaborasi tim: Samarakoon dkk. 2022, Abraheem dkk. 2026, trungdatrung 2026, Arp dkk. 2022, Kapoor & Narayanan 2023, Flood dkk. 2024, OpenArgus.
- **Perlu dicek ulang sebelum dikumpulkan:** nama penulis Lassoued dkk. 2026, versi/rilis 3GPP TS 33.501, halaman Flood dkk. 2024. Kandidat rujukan tambahan dari reviewer Domain ada di `review/00_editorial_decision.md` (belum diverifikasi, belum dimasukkan).
- Referensi klasik (Breiman, Chen & Guestrin, Pedregosa, Chicco & Jurman, Kaufman dkk., McHugh, Axelsson, Ring dkk., Northcutt dkk., Grinsztajn dkk., ITU-T M.3400) ditulis dari metadata yang umum dikenal; DOI sebaiknya diklik sekali sebelum pengumpulan.
- Semua angka audit: `audit_resmi_5gnidd/log/*.txt` dan `Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md`.
