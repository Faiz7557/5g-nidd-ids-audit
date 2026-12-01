# 03 · App Flow Document: NIDD Gate

> **Agent-driven.** Orkestrator (Opus 5.5 High) memiliki peta halaman (§1) dan jalur demo (§6). Eksekutor web (Sonnet 5.5 Medium) membangun halaman sesuai urutan section di §3. Urutan section = urutan di layar, dan tiap section punya ID (`R-A`, `R-B`, ...) yang dirujuk task di 06 dan atribut `data-tour` di kode. Ringan (Haiku 5.5 High) menulis langkah tur (§5) dan copy state (§4) dalam dua bahasa.
> Setiap judul halaman adalah **pertanyaan**. Setiap halaman dibuka dengan **satu kalimat jawaban** dari data (aturan caliber-final yang dipertahankan).

---

## 1. Peta halaman

| # | Route | Judul (ID / EN) | Persona utama | FCAPS | FR | Prio |
|---|---|---|---|---|---|---|
| 1 | `/` | **Siapkah IDS ini dipasang di base station lain?** / *Is this IDS ready for another cell site?* | Manager | Security, Configuration | FR-01, 02, 08 | P0 |
| 2 | `/illusion` | **Dari mana angka 99% itu datang?** / *Where does the 99% come from?* | Semua, juri | Performance | FR-03 | P0 |
| 3 | `/trust` | **Bisakah datanya dipercaya?** / *Can we trust the data?* | Analyst, juri | Fault, Security | FR-04 | P0 |
| 4 | `/replay` | **Apa yang akan dilihat operator NOC?** / *What would the NOC see?* | Operator | Fault, Security | FR-06, 07 | P1 |
| 5 | `/evidence` | **Apa kata 243 eksperimen?** / *What do 243 experiments say?* | Analyst | Performance | FR-05 | P1 |
| 5a | `/evidence/[key]` | **Run {key}: apa yang benar dan salah?** / *Run {key}: what went right and wrong?* | Analyst | Performance | FR-05 | P1 |
| 6 | `/check` | **Bagaimana dengan data Anda sendiri?** / *What about your own data?* | Analyst, juri | Configuration | FR-09 | P1 |
| 6a | `/check/[id]` | **Hasil cek: {nama file}** / *Check result: {file}* | Analyst | Configuration | FR-09, 16 | P1 |
| 7 | `/models/[id]` | **Model {nama}: untuk apa, dan di mana lemahnya?** / *Model {name}: what for, and where is it weak?* | Analyst | Configuration | FR-10 | P1 |

Global: asisten AI (panel kanan, FR-11), pencarian Ctrl K (FR-15), toggle bahasa (FR-12), pemilih peran demo, tur (FR-13), PWA (FR-14).

Footer di semua halaman: "Data: 5G-NIDD (Samarakoon dkk., 2022), CC BY 4.0 · Hasil: run Kaggle final, 243 run · Prototype UAS Manajemen Jaringan, Universitas Airlangga".

## 2. Navigasi

```
DESKTOP ≥ 1024 px (sidebar kiri 240 px, bisa diciutkan ke 64 px)
 ┌──────────────────┬─────────────────────────────────────────────────────────────────┐
 │ ◆ NIDD Gate      │ Header: breadcrumb · [Cari… Ctrl K] · [ID|EN] · [Peran ▾] · [✦ Tanya] │
 │ ──────────────── ├─────────────────────────────────────────────────────────────────┤
 │ Putuskan         │                                                                 │
 │  ● Kesiapan  (/) │                     isi halaman                                 │
 │  ○ Ilusi 99%     │                                                                 │
 │ Periksa          │                                                                 │
 │  ○ Replay NOC    │                                                                 │
 │  ○ Bukti (243)   │                                                                 │
 │  ○ Data Trust    │                                                     ┌────────┐  │
 │ Coba             │                                                     │ panel  │  │
 │  ○ Cek data Anda │                                                     │ AI     │  │
 │ ──────────────── │                                                     │ (geser)│  │
 │ ? Tur halaman    │                                                     └────────┘  │
 │ Vonis terakhir:  │                                                                 │
 │ [Tidak siap] XGB │                                                                 │
 └──────────────────┴─────────────────────────────────────────────────────────────────┘

TABLET 768–1023 px: sidebar mini (ikon + tooltip), header sama.

HP < 768 px: header ringkas (logo · ID|EN · ✦) + bottom nav 4 tab, tinggi 64 px
 [Kesiapan] [Replay] [Cek] [Lainnya ▸ Ilusi 99%, Bukti, Data Trust, Peran, Tur]
```

Grup sidebar mengikuti alur kerja: **Putuskan** (jawaban), **Periksa** (bukti), **Coba** (data sendiri). "Vonis terakhir" di kaki sidebar mengingat konfigurasi terakhir di halaman Kesiapan (localStorage) dan membukanya kembali saat diklik.

### 2.1 State di URL

Konfigurasi selalu ada di query string supaya tautan bisa dibagikan dan tombol kembali bekerja:
- `/?model=xgb&feat=F2&data=B&train=2&target=9c&budget=10`
- `/replay?model=xgb&feat=F3&train=2&speed=30`
- `/evidence?exp=E4&data=B&scen=P3b`

Nilai tidak valid diganti default diam-diam: `xgb, F2, B, 2, 9c, 10`. Default ini sengaja dipilih karena hasilnya `not_ready`, sehingga halaman pertama langsung menunjukkan masalah.

## 3. Isi tiap halaman (urutan section = urutan di layar)

### 3.1 Kesiapan (`/`), hero

| ID | Section | Isi | Interaksi |
|---|---|---|---|
| R-A | **Bar konfigurasi** | Pilihan bersegmen: Model (DT / RF / XGBoost) · Fitur (46+Seq/Offset / 46 / tanpa TTL-hop / sisi sumber / sisi tujuan) · Data (Asli / Bersih) · Arah (Latih BS1→uji BS2 / Latih BS2→uji BS1) · Target (9 jenis / serangan-atau-bukan) | Pilihan tanpa bukti di `run_summary` dinonaktifkan dan diberi tooltip "Tidak dieksperimenkan". Perubahan apa pun langsung memperbarui R-B s/d R-G dari data yang sudah dimuat (`GET /readiness/all`) |
| R-B | **Vonis + headline** | Chip vonis besar (Siap / Validasi dulu / Tidak siap) + kalimat headline dari API | Teks berubah live. Ini momen demo |
| R-C | **4 KPI** | Serangan tertangkap (x dari 10) · Alarm palsu per jam (per sesi, tag `Estimasi`) · Skor di lab vs di lokasi baru (mis. 0,9964 → 0,9023) · Gate lolos (mis. 2 dari 5) | Setiap KPI bisa diklik: tertangkap → R-E, alarm → `/replay` dengan konfigurasi sama, skor → `/illusion`, gate → R-D |
| R-D | **5 gate audit** | Baris G1–G5: status + satu kalimat "kenapa" + tautan "lihat bukti" | Klik bukti → `/trust#<temuan>` atau `/evidence/<key>` |
| R-E | **Per jenis serangan** | 8 jenis serangan + Benign: bar deteksi (x dari 10), jumlah lolos, status. ICMP Flood selalu "Tidak cukup data" | Klik jenis → `/evidence/<key>` dengan baris confusion matrix kelas itu disorot |
| R-F | **Anggaran alarm** | Slider 1–100 alarm palsu/jam (default 10) + kalimat: "Tim NOC Anda sanggup menangani {n} alarm palsu per jam" | Mengubah slider memanggil ulang `/readiness/all?budget=` (debounce 250 ms) |
| R-G | **Bandingkan cepat** | 3 alternatif dengan vonis terbaik (urut: vonis, lalu deteksi minimum), mis. "DT, 46 fitur, BS2→BS1: Validasi dulu" | Klik kartu → menerapkan konfigurasi itu |
| R-H | **Sign-off** (peran Manager) | Tombol: Setujui pilot / Minta validasi lokal / Tolak + catatan; riwayat 5 keputusan terakhir untuk konfigurasi ini. Tag `Demo` | Peran lain melihat riwayat saja dengan teks "Hanya Network Manager yang bisa sign-off (peran demo)" |
| R-I | **Lihat perhitungan** (tertutup) | Nilai mentah: macro-F1, flow_macro_f1, fpr, flow_fpr, det per kelas, laju Benign/jam, ambang gate, kunci run | Tautan "unduh laporan JSON" (FR-16) |

### 3.2 Ilusi 99% (`/illusion`)

| ID | Section | Isi |
|---|---|---|
| I-A | Headline | "Skor 0,9964 di lab menjadi 0,9023 di base station lain, dan ada empat jebakan lain di sepanjang jalan." |
| I-B | **Tangga skor** | 5 anak tangga vertikal. Satu klik membuka satu anak tangga (mode presentasi: tombol "Lanjut" / tombol panah): 1) Bocoran posisi: Seq+Offset saja → akurasi 98,12%. 2) Label salah: batas atas 76,85%, XGB 76,53%. 3) Baris ≠ flow: 88,26% baris tes berbagi flow, macro-F1 per sesi 0,9715 ± 0,0547. 4) Pindah lokasi: 0,9964 → 0,9023, peringkat model terbalik. 5) Jalan pintas TTL: SYN Flood 40,09% → 99,96% tanpa TTL/hop |
| I-C | Grafik pendamping per anak tangga | 1: bar akurasi Seq/Offset/F0. 2: bar akurasi vs garis batas atas. 3: dot plot P1 vs P2-pola vs P2-flow. 4: slope chart peringkat DT/RF/XGB lab → lokasi baru. 5: bar SYN Flood dengan vs tanpa TTL |
| I-D | "Lalu apa?" | 3 kalimat rekomendasi operasional + tombol "Periksa konfigurasi Anda" → `/` |

Semua angka di I-B datang dari endpoint `/illusion` (05 §4.3) dan bisa diklik → `/evidence/<key>`.

### 3.3 Data Trust (`/trust`)

| ID | Section | Isi |
|---|---|---|
| T-A | Headline | "Kami memeriksa data resmi sebelum memakainya, dan menemukan 8 jebakan." |
| T-B | **8 kartu temuan** | Format: *Ditemukan* → *Yang rusak kalau diabaikan* → *Yang kami lakukan* + angka kunci + tautan log audit (`audit_resmi_5gnidd/log/0x_*.txt` di GitHub). Anchor `#F1`–`#F8` |
| T-C | **Checklist pitfall** | Pitfall Arp dkk. yang relevan (sampling bias, label inaccuracy, data snooping, spurious correlations, inappropriate performance measures, lab-only evaluation), masing-masing dipetakan ke gate G1–G5 dan status di penelitian ini |
| T-D | **Datasheet 5G-NIDD** | Ringkasan gaya *Datasheets for Datasets*: asal, testbed (2 BS, Oulu), komposisi kelas per BS, format, lisensi, batasan yang diketahui (ICMP 1 flow/BS, Benign didominasi satu aliran UDP) |
| T-E | Versi data | Tabel A / B / C / S1 / S2: jumlah baris dan arti |

### 3.4 Replay NOC (`/replay`)

| ID | Section | Isi | Interaksi |
|---|---|---|---|
| P-A | Kontrol | Model live (XGB / DT) · Fitur (46 / tanpa TTL-hop) · Arah (BS1→BS2 / BS2→BS1) · Kecepatan 1×, 10×, 30×, 60× · Play/Pause/Ulang | Ganti model/fitur → putar ulang dari awal |
| P-B | Headline berjalan | "Jam ke-{h} di BS{b}: {a} alarm, {f} di antaranya palsu. {m} serangan lolos." | |
| P-C | 3 penghitung | Alarm per jam (berjalan) · Serangan lolos · Alarm menunggu triase | |
| P-D | **Garis waktu** | Area chart per menit: trafik normal, serangan nyata (abu), alarm (warna status) | Arsiran pada saat serangan berlangsung |
| P-E | **Feed alarm** | Daftar terbaru di atas: waktu, jenis tebakan, jenis sebenarnya (bila "kunci jawaban" aktif), IP termasking, tombol triase Benar / Palsu / Ragu | Triase hanya untuk peran Operator/Analyst |
| P-F | Serangan lolos | Daftar per jenis + contoh baris yang lolos | Toggle "pakai TTL/hop" langsung memperlihatkan perbedaan SYN Flood |
| P-G | Ringkasan triase | Jumlah Benar/Palsu/Ragu per konfigurasi (dari `app.db`) | Tag `Demo` |

Catatan tetap di bawah P-A: "Model demo dilatih ulang dengan seed 0 pada data B. Replay memakai sampel ±25.000 flow per BS. Angka bisa berbeda sedikit dari Bukti."

### 3.5 Bukti (`/evidence`, `/evidence/[key]`)

| ID | Section | Isi |
|---|---|---|
| E-A | Headline | "243 run, 79 konfigurasi. Skor tertinggi di lab tidak menjamin skor tertinggi di lokasi baru." |
| E-B | Filter | Chip: eksperimen (E1, E3, E4, E5, E8, E10) · data · fitur · skenario · model · target |
| E-C | Tabel ringkas | Satu baris per konfigurasi: mean ± std macro-F1, macro-F1 per sesi, alarm per 1.000 normal, deteksi terendah, jumlah run. Bisa diurutkan |
| E-D | Detail run (`/evidence/[key]`) | Header konfigurasi · KPI · **confusion matrix** (grid CSS, sel besar diberi label) · recall dan presisi per kelas · metrik per sesi · rincian SYN Flood per State/TTL (bila ada) · parameter tuning · waktu latih/prediksi |

### 3.6 Cek data Anda (`/check`, `/check/[id]`)

| ID | Section | Isi |
|---|---|---|
| C-A | Headline | "Unggah CSV Argus dari base station Anda. Kami periksa jebakannya dan menguji model kami di atasnya." |
| C-B | Unggah | Drop zone + tombol pilih file + batas (CSV, ≤ 50 MB, ≤ 300.000 baris) + 2 tombol sampel ("Coba sampel BS1", "Coba sampel BS2") yang memanggil `POST /check/sample/{bs}` |
| C-C | Pilih model | Model live dan BS latih (default XGB, tanpa TTL-hop, latih BS2) |
| C-D | Progres | Langkah: Diterima → Struktur dicek → Jebakan dicek → Diprediksi → Selesai, dengan status per langkah |
| C-E | Hasil (`/check/[id]`) | Vonis (bila ada label) · 8 cek U1–U8 dalam format kartu gate · distribusi prediksi · metrik bila ada label · tombol unduh JSON |

### 3.7 Model card (`/models/[id]`)

Section berurutan: Ringkasan · Penggunaan yang dimaksud / tidak dimaksud · Data latih (BS, versi B, jumlah baris) · Fitur · Parameter · Metrik (latih BS ini, uji BS lain; dari run Kaggle setara + model live) · Kelemahan yang diketahui (TTL, ICMP, Benign satu aliran) · Tautan ke Replay dengan model ini.

## 4. State layar

| State | Pemicu | Tampilan |
|---|---|---|
| Memuat | Fetch berjalan | Skeleton sesuai bentuk section, tanpa spinner global |
| **Membangunkan server** | `/health` gagal atau timeout 5 s pada fetch pertama | Banner atas: "Server sedang dibangunkan (biasanya 30–60 detik)…" + coba ulang otomatis tiap 5 s, maksimal 24× |
| Gagal | Error 5xx setelah server bangun | Kartu "Ada yang salah. Coba lagi" + kode error kecil. Section lain tetap tampil |
| Kosong | Filter Evidence tanpa hasil; riwayat sign-off kosong | Satu kalimat + tombol reset filter |
| Tidak tersedia | Konfigurasi tanpa bukti | Kontrol dinonaktifkan + tooltip |
| Rate limit | 429 | Toast: "Batas demo tercapai. Coba lagi {menit} menit lagi." |
| Offline (PWA) | `navigator.onLine = false` | Chip "Offline" di header; halaman terakhir dari cache; aksi tulis dinonaktifkan |
| AI tanpa key | `/health.ai = template` | Label "Template" di jawaban + catatan kecil "AI belum aktif" |

## 5. Tur (FR-13)

Tur otomatis sekali per perangkat di halaman pertama yang dibuka (`localStorage nidd-tour-seen`), bisa diulang dari sidebar. Target ditandai `data-tour="<id>"`.

| Halaman | Langkah |
|---|---|
| `/` | 1. Selamat datang + tagline · 2. `config`: "Pilih IDS yang mau dipasang" · 3. `verdict`: "Ini jawabannya, dengan alasan terkuat" · 4. `gates`: "Lima jebakan yang kami periksa" · 5. `budget`: "Sesuaikan dengan kapasitas tim NOC Anda" · 6. `ask`: "Tanya apa saja tentang halaman ini" |
| `/illusion` | 1. `ladder`: "Klik setiap anak tangga" · 2. `evidence-link`: "Setiap angka punya bukti" |
| `/replay` | 1. `controls` · 2. `feed`: "Tandai alarm benar atau palsu" · 3. `ttl-toggle`: "Matikan TTL dan lihat SYN Flood" |
| `/evidence` | 1. `filters` · 2. `table` · 3. `cm`: "Baris = jenis sebenarnya, kolom = tebakan" |
| `/trust` | 1. `findings` · 2. `pitfalls` |
| `/check` | 1. `drop` · 2. `samples`: "Belum punya data? Pakai sampel" · 3. `progress` |

## 6. Jalur demo (3 menit, layar dirancang mengikuti ini)

0. **5 menit sebelum:** buka `<API>/health` (bangunkan Space), buka web, tutup tur.
1. **Kesiapan (40 s):** baca headline default (XGB, 46 fitur, BS2→BS1) → **Tidak siap**. Tunjuk G4 dan G5, lalu jenis SYN Flood.
2. Ganti Fitur → **tanpa TTL-hop** → vonis dan SYN Flood berubah live. Ganti Model → **DT**: peringkat terbalik.
3. **Ilusi 99% (50 s):** mode presentasi, 5 anak tangga.
4. **Replay (40 s):** kecepatan 60×, alarm masuk, triase satu alarm. Toggle TTL.
5. **Cek data (30 s):** klik "Coba sampel BS1" → laporan dengan 8 cek.
6. **Tanya AI (20 s):** "Kenapa model ini tidak siap?" → jawaban berlabel `AI` dengan angka dari fakta.
7. **HP:** buka PWA → tab Kesiapan → vonis terbaca di 375 px.

## 7. Alur per persona

**Network Manager:** `/` (default) → baca vonis → ubah anggaran alarm sesuai tim → bandingkan alternatif (R-G) → sign-off "Minta validasi lokal" + catatan.

**Security Analyst:** `/evidence` → filter E4 + P3b → urutkan per macro-F1 per sesi → buka run → confusion matrix → `/models/<id>` → `/trust#F8` (TTL).

**NOC Operator:** `/replay` → pilih konfigurasi yang akan dipasang → putar 30× → triase alarm → lihat ringkasan triase → kembali ke `/` (R-H menampilkan ringkasan triase untuk konfigurasi itu).

**Juri luar:** `/check` → sampel → hasil → klik vonis → `/` dengan konfigurasi model yang sama.
