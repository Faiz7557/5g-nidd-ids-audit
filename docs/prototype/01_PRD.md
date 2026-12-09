# 01 · Product Requirement Document: NIDD Gate

> **Agent-driven.**
>
> | Peran | Model · effort | Hak atas dokumen ini | Bagian yang dibaca |
> |---|---|---|---|
> | Orkestrator | Claude Opus 5.5 · High (sesi utama) | Pemilik tunggal. Satu-satunya yang boleh mengubah prioritas, kriteria terima, dan daftar klaim (§8) | Seluruh dokumen; §7 dan §8 saat review |
> | Eksekutor (`nidd-executor`) | Claude Sonnet 5.5 · Medium | Baca saja | §5–§6 untuk FR/NFR yang dirujuk task-nya |
> | Ringan (`nidd-light`) | Claude Haiku 5.5 · High | Baca saja | §8 (klaim) dan §9 (glosarium) saat menulis copy |
>
> Setiap requirement punya ID `FR-xx` / `NFR-xx`. Task di [06](06_IMPLEMENTATION_PLAN.md) merujuk ID ini, dan review Orkestrator mencentang ID yang sudah terpenuhi.
>
> **Versi 2 (1 Des 2026):** disinkronkan dengan paper v2 (setelah simulasi peer review lima kursi, `paper/review/00_editorial_decision.md`). Ringkasan perubahan ada di [README §5](README.md).

---

## 1. Ringkasan satu kalimat

**NIDD Gate memberi tahu pengelola jaringan apakah sebuah IDS berbasis machine learning siap dipasang di base station lain, sebelum angka "akurasi 99%" dari lab dipercaya.**

Tagline: ***"Akurasi 99% di lab bukan izin pasang di base station lain."*** (EN: *"99% in the lab is not a licence to deploy at the next cell site."*)

NIDD Gate adalah operasionalisasi protokol evaluasi enam langkah di paper (subbab 5.6, Gambar `fig_checklist`). Ia **bukan IDS produksi** dan tidak memblokir trafik.

## 2. Masalah

Penelitian tim pada 5G-NIDD (1.215.890 record Argus, 2 base station, 9 kelas) menunjukkan bahwa skor 99% bertumpu pada **penanda posisi yang menutupi konflik label**. Setelah salinan dibuang, skor kembali hampir sempurna, tetapi **rata-rata yang tinggi menyembunyikan satu jenis serangan yang hampir seluruhnya lolos di base station lain**. Lima lapis sumber skor (sama dengan abstrak grafis paper, `fig_abstract`):

| # | Lapis | Bukti dari run final Kaggle (243 run) |
|---|---|---|
| 0 | **Dilaporkan** | Paper asli: 99,48% (multikelas) dan 99,95% (biner), pembagian acak, fitur termasuk `Seq`/`Offset` (Samarakoon dkk., 2022a). Angka rujukan, bukan run kami |
| 1 | **Bocoran posisi** (`Seq`, `Offset`) | Decision Tree hanya dengan `Seq`+`Offset`, data A, acak: akurasi 98,12%, macro-F1 0,8597 |
| 2 | **Label salah** | 281.529 record Benign di BS1 adalah salinan tingkat paket dari UDP Flood BS2. Batas akurasi data A tanpa `Seq`/`Offset` = 76,85%; XGBoost mencapai 76,53% |
| 3 | **Label bersih** (salinan dibuang, data B) | Macro-F1 XGBoost acak 0,9964. Per flow hampir tidak berubah (tanpa ICMP 0,9961 → 0,9934). Angka 0,9715 per flow berasal dari satu *fold* yang memuat kedua flow ICMP. Flow 5-tuple lebih halus daripada sesi, jadi P2-flow belum memisahkan sesi |
| 4 | **Pindah base station** | XGBoost data B: BS1→BS2 0,9942, BS2→BS1 0,9023 (per flow 0,8359; recall SYN Flood per flow 3,37%). Pada BS2→BS1 XGBoost terendah di ketiga *seed*; urutan DT (0,9683 ± 0,0007) dan RF (0,9586 ± 0,0112) bergantung *seed* |
| 5 | **Jalan pintas TTL/hop** | XGBoost biner BS2→BS1: SYN Flood terdeteksi 40,09% dengan TTL, 99,96% tanpa TTL/hop. Imbalannya FPR per flow naik 0,025% → 0,511% (≈ 0,5 → 9,4 alarm palsu/jam di BS1). Efek ini khas XGBoost: DT dan RF dengan TTL tetap mendeteksi 100% dan 98,65% SYN Flood |

Hasil akhirnya: dari **16 konfigurasi lintas BS** di Tabel 5.1 paper, aturan vonis NIDD Gate memberi **0 Siap, 8 Validasi dulu, 8 Tidak siap**.

Paper berisi 33 halaman (inti 20). Pengelola jaringan tidak membacanya sebelum memutuskan memasang IDS. Mereka butuh satu layar yang menjawab "boleh dipasang atau tidak, dan kenapa".

**Celah yang diisi:** riset web (1 Des 2026) tidak menemukan dashboard prototype berbasis 5G-NIDD. Karya terkait berhenti di analisis model atau XAI (BiTAD, MDPI *Future Internet* 17(11); Uccello & Nadjm-Tehrani). Pitfall evaluasi ML keamanan sudah dikatalogkan (Arp dkk., USENIX Security 2022), tetapi belum ada alat yang menerapkannya sebagai *gate* sebelum deploy.

## 3. Tujuan, non-goal, anti-goal

**Tujuan**
- G1. Dalam ≤ 30 detik, penilai bisa menjawab "IDS konfigurasi X siap dipasang di BS lain atau tidak, dan apa alasan terkuatnya".
- G2. Kelima lapis sumber skor bisa didemokan secara interaktif, bukan hanya dibaca.
- G3. Bukti bisa ditelusuri: setiap angka di layar bisa diklik sampai ke run, confusion matrix, atau log audit asalnya.
- G4. Menunjukkan sudut pandang **manajemen jaringan**: FPR diterjemahkan menjadi alarm palsu per flow per jam di BS uji, recall menjadi serangan yang lolos per jenis, dan halaman dipetakan ke FCAPS (ITU-T M.3400).
- G5. Bisa dicoba orang luar: upload CSV Argus sendiri dan mendapat laporan kesiapan.
- G6. **Paritas dengan paper**: vonis untuk 16 konfigurasi Tabel 5.1 sama persis dengan `paper/script/readiness.py`.

**Non-goal**
- IDS produksi yang memblokir trafik. NIDD Gate hanya mengevaluasi dan mensimulasikan.
- Melatih ulang 243 eksperimen di server. Hasil diambil dari run Kaggle final.
- Capture paket live dari jaringan sungguhan. Replay memakai sampel data 5G-NIDD.
- Dataset 5G lain (NetsLab-5GORAN-IDD, 5GAD-2022). Masuk roadmap.
- Kalibrasi ambang gate dengan operator. Ambang di v1 adalah heuristik dan diberi label begitu.

**Anti-goal (gagal walaupun "jalan")**
- Dashboard yang menampilkan angka 99% di depan tanpa konteks. Itu mengulang masalah yang diaudit.
- Angka yang tidak bisa ditelusuri ke `results.jsonl` atau log audit.
- Angka atau vonis yang berbeda dengan paper untuk konfigurasi yang sama.
- AI yang mengarang angka. Model bahasa hanya menulis kalimat dari fakta yang disiapkan server.
- Warna sebagai satu-satunya penanda status.

## 4. Pengguna

| Persona (peran demo) | Pertanyaan di kepalanya | Halaman utama |
|---|---|---|
| **Network Manager** (pengambil keputusan) | "Boleh saya pasang model ini di BS baru? Apa risikonya?" | Kesiapan, Ilusi 99%, sign-off |
| **Security Analyst** (pemilih model) | "Model dan fitur mana yang tahan pindah BS? Kenapa SYN Flood lolos?" | Bukti, model card, Data Trust |
| **NOC Operator** (yang menerima alarm) | "Berapa alarm palsu per jam yang akan saya terima? Serangan apa yang lolos?" | Replay NOC, triase alarm |
| **Dosen / juri** (penilai) | "Masuk input, keluar output yang sesuai penelitian? Apa hubungannya dengan Manajemen Jaringan?" | Jalur demo (03 §6) |

Peran dipilih dari header, tanpa login (log keputusan README §4).

## 5. Fitur dan prioritas

P0 = wajib ada untuk demo UAS. P1 = wajib untuk portfolio/lomba. P2 = jika waktu cukup.

| ID | Fitur | Prioritas | Kriteria terima |
|---|---|---|---|
| **FR-01** | **Deployment Readiness (hero, `/`)**: pilih model, set fitur, versi data, BS latih → BS uji, target | P0 | Vonis (Siap / Validasi dulu / Tidak siap) + kalimat headline otomatis + maks. 4 KPI + 5 gate audit + deteksi per jenis serangan (per record dan per flow). Mengganti pilihan memperbarui semua dalam < 300 ms (data pra-hitung). Kombinasi yang tidak dieksperimenkan dinonaktifkan dengan alasan. Catatan tetap: "Ambang gate adalah heuristik yang belum dikalibrasi dengan operator" dan "BS lain juga berarti sesi, hari, dan perangkat penyerang yang berbeda" |
| **FR-02** | Penerjemahan operasional | P0 | FPR tampil sebagai "alarm palsu per jam" **per flow di BS uji** (02 §5.3), hanya untuk data B; data A menampilkan "tidak dihitung" beserta alasannya. Per record hanya di "Lihat perhitungan". Deteksi tampil sebagai "x dari 10 serangan tertangkap" + jumlah record yang lolos |
| **FR-03** | **Ilusi 99% (`/illusion`)**: perjalanan skor dari angka yang dilaporkan ke vonis | P0 | Enam kartu berurutan sama dengan abstrak grafis paper: Dilaporkan → Bocoran posisi → Label salah → Label bersih → Pindah BS → Jalan pintas TTL, lalu ringkasan vonis (jumlah Siap / Validasi dulu / Tidak siap). Setiap kartu memuat angka run asal, catatan batas, dan tombol "lihat bukti". Bisa dipakai sebagai alur presentasi |
| **FR-04** | **Data Trust (`/trust`)**: 8 temuan audit sebagai kartu *ditemukan → yang rusak → yang kami lakukan* | P0 | 8 kartu dari tabel `audit_findings`, masing-masing menautkan log audit sumber. Plus **protokol evaluasi 6 langkah** (paper `fig_checklist`) yang dipetakan ke gate/cek, checklist pitfall (Arp dkk.), dan datasheet dataset |
| **FR-05** | **Evidence Explorer (`/evidence`)**: 243 run | P1 | Filter eksperimen/data/fitur/skenario/model/target; tabel ringkas mean ± std; nilai per *seed* bila ada > 1 run; detail run dengan confusion matrix, recall per kelas, metrik per flow, parameter tuning |
| **FR-06** | **Replay NOC (`/replay`)**: simulasi layar NOC | P1 | Memutar sampel flow BS uji sesuai garis waktu (kecepatan 1×–60×) lewat model live terpilih. Menampilkan feed alarm, alarm/jam berjalan, serangan lolos per jenis. Toggle "pakai TTL/hop" memperlihatkan **dua sisi**: SYN Flood lolos vs tertangkap, dan alarm palsu/jam sebelum vs sesudah |
| **FR-07** | Triase alarm | P1 | Operator menandai alarm *Benar* / *Palsu* / *Ragu*; tersimpan di `app.db` dengan peran dan waktu; ringkasan triase tampil di Replay dan Kesiapan |
| **FR-08** | Sign-off deployment | P1 | Network Manager menyimpan keputusan (Setujui pilot / Tolak / Minta validasi lokal) + catatan untuk satu konfigurasi; riwayat tampil di Kesiapan. Label `Demo` |
| **FR-09** | **Cek data Anda (`/check`)**: upload CSV Argus | P1 | Menerima format `Combined.csv` atau `fields_preserved` (≤ 50 MB, ≤ 300.000 baris). Menjalankan cek audit U1–U8 (05 §4.6) + prediksi model live. Bila ada label: metrik + vonis. File mentah dihapus setelah diproses. Ada 2 sampel CSV yang bisa diunduh |
| **FR-10** | Model card (`/models/[id]`) | P1 | Per model live: data latih, fitur, parameter, metrik antar-BS, kelemahan yang diketahui (§2 lapis 4–5, TTL/port bisa diatur penyerang, tuning sekali pada *seed* 0/*fold* 0, suara per flow baru ada setelah flow selesai), penggunaan yang dimaksud (membaca trafik setelah terowongan GTP-U dilepas, di sisi server MEC). Format Model Cards (Mitchell dkk.) |
| **FR-11** | Asisten AI (OpenAI) | P1 | Panel samping "Tanya NIDD Gate": menjelaskan halaman yang sedang dibuka dan menjawab pertanyaan **hanya** dari fakta yang disusun server. Setiap jawaban berlabel sumber (`AI` / `Template`). Tanpa API key, panel tetap bekerja dengan jawaban templat |
| **FR-12** | Bilingual ID/EN | P1 | Semua teks UI punya dua bahasa; toggle di header; pilihan tersimpan di cookie; format angka mengikuti bahasa (ID: koma desimal) |
| **FR-13** | Guided tour | P1 | Tur per halaman (2–6 langkah) yang bisa diulang dari menu nav; tur pertama otomatis sekali per perangkat |
| **FR-14** | PWA | P2 | Installable (manifest + ikon + service worker). Offline: halaman Kesiapan terakhir tetap terbaca dari cache, dengan label "offline" |
| **FR-15** | Pencarian global (Ctrl K) | P2 | Mencari halaman, temuan audit, kelas serangan, dan kunci run |
| **FR-16** | Unduh laporan | P2 | Laporan Kesiapan dan hasil Cek data bisa diunduh sebagai JSON dan dicetak rapi (CSS print) |

## 6. Kebutuhan non-fungsional

| ID | Kebutuhan | Target |
|---|---|---|
| NFR-01 | Ketertelusuran angka | 100% angka hasil penelitian di UI berasal dari `nidd.db`; tes membandingkan angka kunci dengan `headline.json` dan `results.jsonl` |
| NFR-02 | Kinerja | Kesiapan interaktif < 300 ms per perubahan (warm). First load halaman < 3 s di 4G. Upload 300.000 baris selesai < 60 s |
| NFR-03 | Aksesibilitas | Status = warna + ikon + kata; kontras teks ≥ 4,5:1; semua kontrol bisa dipakai keyboard; target sentuh ≥ 44 px di HP |
| NFR-04 | Responsif | Tanpa scroll horizontal di 375 px; bottom nav di < 768 px |
| NFR-05 | Keamanan | API key OpenAI hanya di server API; upload divalidasi dan dibatasi; rate limit; tanpa eksekusi isi file; tanpa PII di log (02 §7) |
| NFR-06 | Ketahanan | API mati/tidur (Spaces cold start) → UI menampilkan status "membangunkan server" + coba ulang otomatis, bukan layar kosong |
| NFR-07 | Reproduksibilitas | `python -m pipeline.build` membangun ulang `nidd.db` dari `kaggle_results/`; model live dari data Etsin dengan seed tetap |
| NFR-08 | Biaya | Rp 0 di luar pemakaian OpenAI; batas panggilan AI per jam di server |
| **NFR-09** | **Paritas paper** | Tes otomatis: vonis dan status G1–G5 untuk 16 konfigurasi Tabel 5.1 paper sama dengan daftar acuan di 02 §5.6. Bila paper dibangun ulang dengan hasil baru, daftar acuan diperbarui Orkestrator lebih dulu |

## 7. Metrik keberhasilan (diuji sebelum presentasi)

1. **Tes 5 detik**: tunjukkan halaman Kesiapan ke orang non-teknis 5 detik. Ia bisa menyebut vonis dan satu alasan.
2. **Jalur demo 3 menit** (03 §6) berjalan tanpa error di laptop dan HP.
3. **Angka kunci cocok** (tes otomatis): 98,12%; 76,85%; 0,9964 → 0,9023 (per flow 0,8359); recall SYN Flood per flow 3,37%; SYN Flood biner 40,09% → 99,96%; alarm palsu/jam konfigurasi bawaan < 1; 9,2 dari 10 serangan tertangkap.
4. **Paritas vonis** (tes otomatis): 16 konfigurasi Tabel 5.1 → 0 Siap, 8 Validasi dulu, 8 Tidak siap. Seluruh 34 konfigurasi hero → 0 Siap, 11 Validasi dulu, 23 Tidak siap (anggaran 10).
5. **Upload sampel** menghasilkan laporan dalam < 60 s.
6. Lighthouse (mobile) Accessibility ≥ 90, PWA installable.

## 8. Klaim yang boleh dan dilarang (berlaku untuk UI, copy AI, README, dan deck)

**Boleh**
- "Skor 99% pada 5G-NIDD bertumpu pada penanda posisi yang menutupi konflik label."
- "281.529 record Benign di BS1 adalah salinan tingkat paket dari UDP Flood BS2 (IP, port sumber, IP-ID, dan waktu sama). Kami membuang salinan itu."
- "Pada 5G-NIDD, macro-F1 XGBoost 0,9964 pada uji acak turun ke 0,9023 saat dilatih di BS2 dan diuji di BS1."
- "Rata-rata tetap di atas 0,90, tetapi recall SYN Flood per flow hanya 3,37%."
- "Tanpa TTL/hop, deteksi SYN Flood XGBoost biner antar-BS naik dari 40,09% ke 99,96%, dengan imbalan beberapa alarm palsu per jam."
- "Penurunan akurasi yang dilaporkan Abraheem dkk. (2026) konsisten dengan batas 76,85%."
- "Menerapkan protokol evaluasi enam langkah dan checklist pitfall Arp dkk. (2022) sebagai gate sebelum deploy."
- "Dari 16 konfigurasi lintas BS, tidak satu pun berstatus Siap tanpa validasi lokal."

**Dilarang**
- Generalisasi ke semua jaringan 5G atau dataset lain ("IDS 5G selalu gagal").
- "99% hanya mengukur cara data dibagi." Data B tetap ≈ 0,99 di hampir semua skema.
- "Label diperbaiki." Yang benar: salinan dibuang. Pelabelan per titik perekaman bisa jadi keputusan desain pembuat dataset.
- "76,85% menjelaskan angka Abraheem dkk." Gunakan "konsisten dengan".
- "Membuang TTL menurunkan alarm palsu." Per flow, alarm palsu justru naik.
- "TTL adalah jalan pintas untuk semua model." Efeknya khas XGBoost.
- "DT lebih baik daripada RF" atau peringkat tetap lain. Yang boleh: XGBoost terendah pada BS2→BS1 di ketiga *seed*; urutan DT dan RF bergantung *seed*.
- "Model gagal karena lokasi geografis." BS lain sekaligus berarti sesi, hari rekam, perangkat penyerang, dan titik perekaman yang berbeda.
- "Uji per flow = uji per sesi." Flow 5-tuple lebih halus daripada sesi.
- Angka uji awal yang tidak tereproduksi (XGBoost B BS2→BS1 99,33% / 0,9686).
- Menyebut ICMP Flood dievaluasi andal: hanya ada dua flow (satu per BS). Selalu tampilkan catatan.
- Menyebut H4 atau H6 sebagai temuan pasti (keduanya eksploratif), atau H5/H6 didukung penuh (keduanya "Sebagian").
- Menyebut alarm/jam sebagai angka produksi. Itu proyeksi dari laju trafik dataset (label `Estimasi`). Ambang 1 dan 100 alarm/jam hanya ilustrasi.
- Menyebut ambang gate sebagai standar. Itu heuristik yang belum dikalibrasi (label `Heuristik`).
- Menyebut NIDD Gate sudah diuji pengguna atau desain dua tahap sudah diuji sebagai satu pipeline.

## 9. Glosarium UI (istilah model → yang tampil)

| Istilah internal | ID (default) | EN |
|---|---|---|
| FPR per flow | Alarm palsu per jam (+ "x dari 1.000 flow normal ditandai") | False alarms per hour |
| Recall / detection rate per kelas | "x dari 10 serangan {jenis} tertangkap" | "catches x in 10 {type} attacks" |
| Macro-F1 | Skor rata-rata semua jenis | Average score across attack types |
| P1 (split acak) | Uji di lab (acak) | Lab test (random split) |
| P2-pola | Uji per pola (pola fitur tidak bocor) | Per-pattern test |
| P2-flow | Uji per flow (flow tidak bocor; sesi masih bisa bocor) | Per-flow test |
| P3a / P3b | Pindah BS: latih BS1 → uji BS2 / latih BS2 → uji BS1 | Move site: BS1→BS2 / BS2→BS1 |
| Data A / B / C | Asli (salinan berlabel Benign ikut) / Bersih (salinan dibuang) / Bersih + tanpa duplikat pola | Original / Cleaned / Cleaned + deduplicated |
| F1 / F2 / F3 / Fsrc / Fdst | 46 fitur + Seq/Offset / 46 fitur / tanpa TTL-hop / sisi sumber / sisi tujuan | same, translated |
| Grup A | Salinan UDP Flood BS2 di BS1 | Group A copies |
| Leakage | Bocoran | Leak |
| Shortcut feature | Jalan pintas | Shortcut |
| Ambang gate | Ambang heuristik | Heuristic threshold |

Istilah teknis asli hanya muncul di panel "Lihat perhitungan" (tertutup default) dan di Bukti.

## 10. Rilis dan roadmap

| Rilis | Isi |
|---|---|
| **v1 UAS** (P0) | Kesiapan, Ilusi 99%, Data Trust, bilingual dasar, deploy |
| **v1.1 Portfolio** (P1) | Bukti, Replay + triase, sign-off, Cek data, model card, AI, tour |
| v1.2 (P2) | PWA offline, Ctrl K, unduh laporan |
| Roadmap (tidak dibangun) | Uji NIDD Gate dengan pengelola jaringan dan kalibrasi ambang; desain dua tahap (detektor biner tanpa TTL → penamaan jenis dengan TTL → suara per flow) diuji sebagai satu pipeline; lebih dari dua lokasi uji; dataset 5G lain; ekstraksi ulang fitur dari PCAP; rilis daftar indeks grup A sebagai artefak terbuka; integrasi alarm ke SIEM (syslog/webhook) |

## 11. Asumsi dan risiko

| Risiko | Dampak | Mitigasi |
|---|---|---|
| HF Spaces tidur setelah tidak dipakai | Demo pertama lambat (cold start ~30–60 s) | Banner "membangunkan server"; buka URL API 5 menit sebelum presentasi (03 §6) |
| Kuota/biaya OpenAI | Panel AI gagal | Batas per jam + cache + fallback templat (FR-11) |
| Penilai membandingkan layar dengan paper | Kredibilitas | Semua angka dari `nidd.db` (NFR-01); vonis diuji paritas dengan paper (NFR-09); deck lama memakai angka uji awal, beri tahu di presentasi |
| Ambang gate dipertanyakan | Vonis dianggap sewenang-wenang | Label `Heuristik`, ambang tampil di "Lihat perhitungan", satu konstanta `THRESHOLDS` untuk kalibrasi |
| Upload CSV berbahaya/berukuran besar | API down | Validasi + batas ukuran + timeout + rate limit (02 §7) |
| Model live berbeda tipis dari run Kaggle | Angka Replay ≠ angka Bukti | Replay berlabel "model demo, dilatih ulang dengan seed 0"; Kesiapan tetap memakai angka run Kaggle |
