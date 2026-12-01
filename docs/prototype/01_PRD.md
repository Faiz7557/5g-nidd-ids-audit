# 01 · Product Requirement Document: NIDD Gate

> **Agent-driven.** Orkestrator (Opus 5.5 High) memiliki dokumen ini dan satu-satunya yang boleh mengubah prioritas atau kriteria terima. Eksekutor (Sonnet 5.5 Medium) membaca §5–§6 untuk task yang ia kerjakan. Ringan (Haiku 5.5 High) memakai §8 (klaim) dan §9 (glosarium) saat menulis copy. Setiap requirement punya ID `FR-xx` / `NFR-xx`; task di [06](06_IMPLEMENTATION_PLAN.md) merujuk ID ini, dan review Orkestrator mencentang ID yang sudah terpenuhi.

---

## 1. Ringkasan satu kalimat

**NIDD Gate memberi tahu pengelola jaringan apakah sebuah IDS berbasis machine learning benar-benar siap dipasang di base station lain, sebelum angka "akurasi 99%" dari lab dipercaya.**

Tagline: ***"Akurasi 99% di lab bukan izin pasang di base station lain."*** (EN: *"99% in the lab is not a licence to deploy at the next cell site."*)

## 2. Masalah

Penelitian tim pada 5G-NIDD (1.215.890 record Argus, 2 base station, 9 kelas) menunjukkan skor tinggi yang dilaporkan bisa berasal dari hal yang tidak ada hubungannya dengan kemampuan mendeteksi serangan:

| # | Sumber skor menyesatkan | Bukti dari run final Kaggle (243 run) |
|---|---|---|
| 1 | **Penanda posisi bocor** (`Seq`, `Offset`) | Decision Tree hanya dengan `Seq`+`Offset`, data A, split acak: akurasi 98,12%, macro-F1 0,8597 |
| 2 | **Label salah** | 281.529 record Benign di BS1 adalah salinan paket UDP Flood BS2. Batas atas akurasi data A = 76,85%; XGBoost mencapai 76,53% |
| 3 | **Unit evaluasi keliru** (baris ≠ flow) | 88,26% baris tes acak berbagi flow dengan data latih. Macro-F1 per flow (P2-flow) 0,9715 ± 0,0547 vs acak 0,9964 |
| 4 | **Pindah lokasi** (uji antar-BS) | XGBoost data B: acak 0,9964 → latih BS2 uji BS1 0,9023. Peringkat model terbalik: DT 0,9683 > RF 0,9586 > XGB 0,9023 |
| 5 | **Jalan pintas TTL/hop** | Deteksi SYN Flood biner BS2→BS1: dengan TTL 40,09%, tanpa TTL/hop 99,96% |

Paper menjelaskan semua ini dalam 36 halaman. Pengelola jaringan tidak membaca 36 halaman sebelum memutuskan memasang IDS. Mereka butuh satu layar yang menjawab "boleh dipasang atau tidak, dan kenapa".

**Celah yang diisi:** riset web (1 Des 2026) tidak menemukan dashboard prototype berbasis 5G-NIDD. Karya terkait berhenti di analisis model atau XAI (BiTAD, MDPI *Future Internet* 17(11); Uccello & Nadjm-Tehrani). Pitfall evaluasi ML keamanan sudah dikatalogkan (Arp dkk., USENIX Security 2022), tetapi belum ada alat yang menerapkannya sebagai *gate* sebelum deploy.

## 3. Tujuan, non-goal, anti-goal

**Tujuan**
- G1. Dalam ≤ 30 detik, penilai bisa menjawab "IDS konfigurasi X siap dipasang di BS lain atau tidak, dan apa alasan terkuatnya".
- G2. Kelima sumber skor menyesatkan bisa didemokan secara interaktif, bukan hanya dibaca.
- G3. Bukti bisa ditelusuri: setiap angka di layar bisa diklik sampai ke run, confusion matrix, atau log audit asalnya.
- G4. Menunjukkan sudut pandang **manajemen jaringan**: FPR diterjemahkan menjadi alarm palsu per jam, recall menjadi serangan yang lolos per jenis, dan halaman dipetakan ke FCAPS (ITU-T M.3400).
- G5. Bisa dicoba orang luar: upload CSV Argus sendiri dan mendapat laporan kesiapan.

**Non-goal**
- IDS produksi yang memblokir trafik. NIDD Gate hanya mengevaluasi dan mensimulasikan.
- Melatih ulang 243 eksperimen di server. Hasil diambil dari run Kaggle final.
- Capture paket live dari jaringan sungguhan. Replay memakai sampel data 5G-NIDD.
- Dataset 5G lain (NetsLab-5GORAN-IDD, 5GAD-2022). Masuk roadmap.

**Anti-goal (gagal walaupun "jalan")**
- Dashboard yang menampilkan angka 99% di depan tanpa konteks. Itu mengulang masalah yang diaudit.
- Angka yang tidak bisa ditelusuri ke `results.jsonl` atau log audit.
- AI yang mengarang angka. Model bahasa hanya menulis kalimat dari fakta yang disiapkan server.
- Warna sebagai satu-satunya penanda status.

## 4. Pengguna

| Persona (peran demo) | Pertanyaan di kepalanya | Halaman utama |
|---|---|---|
| **Network Manager** (pengambil keputusan) | "Boleh saya pasang model ini di BS baru? Apa risikonya?" | Readiness, Ilusi 99%, sign-off |
| **Security Analyst** (pemilih model) | "Model dan fitur mana yang tahan pindah lokasi? Kenapa SYN Flood lolos?" | Evidence, Model card, Data Trust |
| **NOC Operator** (yang menerima alarm) | "Berapa alarm palsu per jam yang akan saya terima? Serangan apa yang lolos?" | Live Replay, triase alarm |
| **Dosen / juri** (penilai) | "Masuk input, keluar output yang sesuai penelitian? Apa hubungannya dengan Manajemen Jaringan?" | Jalur demo (03 §6) |

Peran dipilih dari header, tanpa login (log keputusan README §4).

## 5. Fitur dan prioritas

P0 = wajib ada untuk demo UAS. P1 = wajib untuk portfolio/lomba. P2 = jika waktu cukup.

| ID | Fitur | Prioritas | Kriteria terima |
|---|---|---|---|
| **FR-01** | **Deployment Readiness (hero, `/`)**: pilih model, set fitur, versi data, BS latih → BS uji | P0 | Vonis (Siap / Validasi dulu / Tidak siap) + kalimat headline otomatis + maks. 4 KPI + 5 gate audit + recall per jenis serangan. Mengganti pilihan memperbarui semua dalam < 300 ms (data pra-hitung). Kombinasi yang tidak dieksperimenkan dinonaktifkan dengan alasan |
| **FR-02** | Penerjemahan operasional | P0 | FPR tampil sebagai "alarm palsu per jam" (per flow dan per record), dihitung dari laju Benign per jam per BS (05 §2.1 `meta`). Recall tampil sebagai "x dari 10 serangan tertangkap" + jumlah yang lolos |
| **FR-03** | **Ilusi 99% (`/illusion`)**: perjalanan skor dari angka yang dilaporkan ke angka yang jujur | P0 | Langkah berurutan (bocor posisi → label salah → unit flow → pindah BS → TTL), setiap langkah dengan angka run asal dan tombol "lihat bukti". Bisa dipakai sebagai alur presentasi |
| **FR-04** | **Data Trust (`/trust`)**: 8 temuan audit sebagai kartu *ditemukan → yang rusak → yang kami lakukan* | P0 | 8 kartu dari tabel `audit_findings`, masing-masing menautkan log audit sumber. Plus datasheet dataset dan checklist pitfall (Arp dkk.) yang dipetakan ke gate |
| **FR-05** | **Evidence Explorer (`/evidence`)**: 243 run | P1 | Filter eksperimen/data/fitur/skenario/model/target; tabel ringkas mean ± std; detail run dengan confusion matrix, recall per kelas, metrik per flow, parameter tuning |
| **FR-06** | **Live Replay (`/replay`)**: simulasi layar NOC | P1 | Memutar sampel flow BS uji sesuai urutan `StartTime` (kecepatan 1×–60×) lewat model live terpilih. Menampilkan feed alarm, alarm/jam berjalan, serangan lolos per jenis. Toggle "pakai TTL/hop" memperlihatkan SYN Flood lolos vs tertangkap |
| **FR-07** | Triase alarm | P1 | Operator menandai alarm *Benar* / *Palsu* / *Ragu*; tersimpan di `app.db` dengan peran dan waktu; ringkasan triase tampil di Replay dan dipakai Readiness sebagai catatan |
| **FR-08** | Sign-off deployment | P1 | Network Manager menyimpan keputusan (Setujui pilot / Tolak / Minta validasi lokal) + catatan untuk satu konfigurasi; riwayat tampil di Readiness. Label `Demo` |
| **FR-09** | **Cek data Anda (`/check`)**: upload CSV Argus | P1 | Menerima format `Combined.csv` atau `fields_preserved` (≤ 50 MB, ≤ 300.000 baris). Menjalankan cek audit (05 §4.6) + prediksi model live. Bila ada label: metrik + vonis readiness. File mentah dihapus setelah diproses. Ada 2 sampel CSV yang bisa diunduh untuk dicoba |
| **FR-10** | Model card (`/models/[id]`) | P1 | Per model live: data latih, fitur, parameter, metrik antar-BS, kelemahan yang diketahui, penggunaan yang dimaksud. Format mengikuti Model Cards (Mitchell dkk.) |
| **FR-11** | Asisten AI (OpenAI) | P1 | Panel samping "Tanya NIDD Gate": menjelaskan halaman yang sedang dibuka dan menjawab pertanyaan **hanya** dari fakta yang disusun server. Setiap jawaban berlabel sumber (`AI` / `Template`). Tanpa API key, panel tetap bekerja dengan jawaban templat |
| **FR-12** | Bilingual ID/EN | P1 | Semua teks UI punya dua bahasa; toggle di header; pilihan tersimpan di cookie; format angka mengikuti bahasa (ID: koma desimal) |
| **FR-13** | Guided tour | P1 | Tur per halaman (3–6 langkah) yang bisa diulang dari sidebar; tur pertama otomatis sekali per perangkat |
| **FR-14** | PWA | P2 | Installable (manifest + ikon + service worker). Offline: halaman Readiness terakhir tetap terbaca dari cache, dengan label "offline" |
| **FR-15** | Pencarian global (Ctrl K) | P2 | Mencari halaman, temuan audit, kelas serangan, dan kunci run |
| **FR-16** | Unduh laporan | P2 | Laporan Readiness dan hasil Cek data bisa diunduh sebagai JSON dan dicetak rapi (CSS print) |

## 6. Kebutuhan non-fungsional

| ID | Kebutuhan | Target |
|---|---|---|
| NFR-01 | Ketertelusuran angka | 100% angka hasil penelitian di UI berasal dari `nidd.db`; tes membandingkan angka kunci dengan `headline.json` |
| NFR-02 | Kinerja | Readiness interaktif < 300 ms per perubahan (warm). First load halaman < 3 s di 4G. Upload 300.000 baris selesai < 60 s |
| NFR-03 | Aksesibilitas | Status = warna + ikon + kata; kontras teks ≥ 4,5:1; semua kontrol bisa dipakai keyboard; target sentuh ≥ 44 px di HP |
| NFR-04 | Responsif | Tanpa scroll horizontal di 375 px; bottom nav di < 768 px |
| NFR-05 | Keamanan | API key OpenAI hanya di server API; upload divalidasi dan dibatasi; rate limit; tanpa eksekusi isi file; tanpa PII di log (02 §7) |
| NFR-06 | Ketahanan | API mati/tidur (Spaces cold start) → UI menampilkan status "membangunkan server" + coba ulang otomatis, bukan layar kosong |
| NFR-07 | Reproduksibilitas | `python -m pipeline.build` membangun ulang `nidd.db` dari `kaggle_results/`; model live dari data Etsin dengan seed tetap |
| NFR-08 | Biaya | Rp 0 di luar pemakaian OpenAI; batas panggilan AI per jam di server |

## 7. Metrik keberhasilan (diuji sebelum presentasi)

1. **Tes 5 detik**: tunjukkan halaman Readiness ke orang non-teknis 5 detik. Ia bisa menyebut vonis dan satu alasan.
2. **Jalur demo 3 menit** (03 §6) berjalan tanpa error di laptop dan HP.
3. **Angka kunci cocok**: 98,12%; 76,85%; 0,9964 → 0,9023; 40,09% → 99,96%; DT 0,9683 > RF 0,9586 > XGB 0,9023 (tes otomatis).
4. **Upload sampel** menghasilkan laporan dalam < 60 s.
5. Lighthouse (mobile) Accessibility ≥ 90, PWA installable.

## 8. Klaim yang boleh dan dilarang (berlaku untuk UI, copy AI, README, dan deck)

**Boleh**
- "Pada 5G-NIDD, skor acak 0,9964 turun ke 0,9023 saat model dipindah dari BS2 ke BS1."
- "281.529 record Benign di BS1 terbukti salinan paket UDP Flood BS2 (IP, port acak, IP-ID, waktu sama)."
- "Tanpa TTL/hop, deteksi SYN Flood biner antar-BS naik dari 40,09% ke 99,96%."
- "Menerapkan checklist pitfall Arp dkk. (2022) sebagai gate sebelum deploy."

**Dilarang**
- Generalisasi ke semua jaringan 5G atau dataset lain ("IDS 5G selalu gagal").
- Angka uji awal yang tidak tereproduksi (XGBoost B BS2→BS1 99,33% / 0,9686).
- Menyebut ICMP Flood dievaluasi andal: hanya ada 1 flow per BS. Selalu tampilkan catatan.
- Menyebut H5 (efek per flow) didukung penuh. Statusnya *didukung sebagian*: penurunan per flow terutama berasal dari ICMP.
- Menyebut alarm/jam sebagai angka produksi. Itu proyeksi dari laju trafik dataset (label `Estimasi`).

## 9. Glosarium UI (istilah model → yang tampil)

| Istilah internal | ID (default) | EN |
|---|---|---|
| FPR | Alarm palsu per jam (+ "x dari 1.000 trafik normal ditandai") | False alarms per hour |
| Recall / detection rate per kelas | "x dari 10 serangan {jenis} tertangkap" | "catches x in 10 {type} attacks" |
| Macro-F1 | Skor rata-rata semua jenis | Average score across attack types |
| P1 (split acak) | Uji di lab (acak) | Lab test (random split) |
| P2-flow | Uji per sesi (flow tidak bocor) | Per-session test |
| P3a / P3b | Pindah lokasi: BS1→BS2 / BS2→BS1 | Move site: BS1→BS2 / BS2→BS1 |
| Data A / B / C | Asli (label salah ikut) / Bersih (salinan dibuang) / Bersih + tanpa duplikat pola | Original / Cleaned / Cleaned + deduplicated |
| F1 / F2 / F3 / Fsrc / Fdst | 46 fitur + Seq/Offset / 46 fitur / tanpa TTL-hop / sisi sumber / sisi tujuan | same, translated |
| Leakage | Bocoran | Leak |
| Shortcut feature | Jalan pintas | Shortcut |

Istilah teknis asli hanya muncul di panel "Lihat perhitungan" (tertutup default) dan di Evidence Explorer.

## 10. Rilis dan roadmap

| Rilis | Isi |
|---|---|
| **v1 UAS** (P0) | Readiness, Ilusi 99%, Data Trust, bilingual dasar, deploy |
| **v1.1 Portfolio** (P1) | Evidence, Replay + triase, sign-off, Cek data, model card, AI, tour |
| v1.2 (P2) | PWA offline, Ctrl K, unduh laporan |
| Roadmap (tidak dibangun) | Dataset 5G lain, ekstraksi ulang fitur dari PCAP, model dua tahap (biner tanpa TTL → klasifikasi jenis dengan TTL), integrasi alarm ke SIEM (syslog/webhook) |

## 11. Asumsi dan risiko

| Risiko | Dampak | Mitigasi |
|---|---|---|
| HF Spaces tidur setelah tidak dipakai | Demo pertama lambat (cold start ~30–60 s) | Banner "membangunkan server"; buka URL API 5 menit sebelum presentasi (03 §6) |
| Kuota/biaya OpenAI | Panel AI gagal | Batas per jam + cache + fallback templat (FR-11) |
| Penilai bertanya angka yang beda dengan deck | Kredibilitas | Semua angka dari `nidd.db` (NFR-01); deck lama memakai angka uji awal, beri tahu di presentasi |
| Upload CSV berbahaya/berukuran besar | API down | Validasi + batas ukuran + timeout + rate limit (02 §7) |
| Model live berbeda tipis dari run Kaggle | Angka Replay ≠ angka Evidence | Replay berlabel "model demo, dilatih ulang dengan seed 0"; Readiness tetap memakai angka run Kaggle |
