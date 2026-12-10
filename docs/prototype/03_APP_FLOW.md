# 03 · App Flow Document: NIDD Gate

> **Agent-driven.**
>
> | Peran | Model · effort | Hak atas dokumen ini | Bagian yang dibaca |
> |---|---|---|---|
> | Orkestrator | Claude Opus 5.5 · High | Pemilik peta halaman (§1), urutan section (§3), dan jalur demo (§6) | Seluruh dokumen; §6 saat gladi |
> | Eksekutor web (`nidd-executor`) | Claude Sonnet 5.5 · Medium | Baca saja; membangun halaman sesuai urutan section §3 | §2–§4 dan section halaman task-nya |
> | Ringan (`nidd-light`) | Claude Haiku 5.5 · High | Baca saja; menulis teks tur (§5) dan copy state (§4) dalam dua bahasa | §4, §5 |
>
> Urutan section = urutan di layar. Tiap section punya ID (`R-A`, `R-B`, ...) yang dirujuk task di 06 dan atribut `data-tour` di kode.
> Setiap judul halaman adalah **pertanyaan**. Setiap halaman dibuka dengan **satu kalimat jawaban** dari data (aturan caliber-final yang dipertahankan).
>
> **Versi 2 (1 Des 2026):** halaman Kesiapan mengikuti rancangan layar di paper (`paper/script/figures/fig_niddgate_ui.png`, Lampiran E); Ilusi 99% mengikuti lima lapis abstrak grafis (`fig_abstract.png`); Data Trust menampilkan protokol enam langkah (`fig_checklist.png`).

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

Gaya nav mengikuti template Glyph Fan (`.gf-nav`, 04 §1): bar atas 64 px, tanpa sidebar.

```
DESKTOP ≥ 1024 px
 ┌──────────────────────────────────────────────────────────────────────────────────────┐
 │ ◆ NIDD Gate   Kesiapan  Ilusi 99%  Data Trust  Bukti  Replay  Cek data               │
 │                                [Tidak siap · XGB] [Cari Ctrl K] [ID|EN] [Peran ▾] [Tanya →] │
 ├──────────────────────────────────────────────────────────────────────────────────────┤
 │  Judul pertanyaan besar (WordReveal)                                       ┌────────┐ │
 │  isi halaman, lebar maks. 1200 px, gutter clamp(16px, 2.8vw, 40px)         │ panel  │ │
 │                                                                            │ AI     │ │
 │                                                                            └────────┘ │
 └──────────────────────────────────────────────────────────────────────────────────────┘

TABLET 768–1023 px: logo · tombol "Menu" (panel `--rail` berisi tautan + Tur) · ID|EN · [Tanya →]

HP < 768 px: bar ringkas (logo · ID|EN · Tanya) + bottom nav 4 tab, tinggi 64 px
 [Kesiapan] [Replay] [Cek] [Lainnya ▸ Ilusi 99%, Bukti, Data Trust, Peran, Tur]
```

Urutan tautan mengikuti alur kerja: putuskan (Kesiapan, Ilusi 99%), periksa (Data Trust, Bukti, Replay), coba (Cek data). Tautan halaman aktif tebal 600 dengan warna `--ink`, lainnya `--ink-3` (template `.gf-cur`). Chip "Vonis terakhir" di nav mengingat konfigurasi terakhir di halaman Kesiapan (localStorage) dan membukanya kembali saat diklik. Tombol *pill* tinta "Tanya →" membuka panel AI. Di `/illusion`, nav yang sama melayang di atas adegan pertama.

### 2.1 State di URL

Konfigurasi selalu ada di query string supaya tautan bisa dibagikan dan tombol kembali bekerja:
- `/?model=xgb&feat=F2&data=B&train=2&target=9c&budget=10`
- `/replay?model=xgb&feat=F3&train=2&speed=30`
- `/evidence?exp=E4&data=B&scen=P3b`

Nilai tidak valid diganti default diam-diam: `xgb, F2, B, 2, 9c, 10`. Default ini sengaja dipilih karena hasilnya `not_ready`, sehingga halaman pertama langsung menunjukkan masalah. Default ini juga konfigurasi yang digambar di `fig_niddgate_ui` paper, jadi layar pertama bisa dicocokkan langsung dengan paper.

## 3. Isi tiap halaman (urutan section = urutan di layar)

### 3.1 Kesiapan (`/`), hero

Rujukan visual: `paper/script/figures/fig_niddgate_ui.png`. Untuk konfigurasi bawaan, layar harus menampilkan angka yang sama dengan gambar itu: vonis Tidak siap, 9,2 dari 10 serangan tertangkap, "< 1" alarm palsu/jam, skor 0,9964 → 0,9023, 2 dari 5 gate lolos, alasan terkuat G4.

| ID | Section | Isi | Interaksi |
|---|---|---|---|
| R-A | **Bar konfigurasi** | Pilihan bersegmen: Model (DT / RF / XGBoost) · Fitur (46+Seq/Offset / 46 / tanpa TTL-hop / sisi sumber / sisi tujuan) · Data (Asli / Bersih) · Arah (Latih BS1→uji BS2 / Latih BS2→uji BS1) · Target (9 jenis / serangan-atau-bukan) | Pilihan tanpa bukti di `run_summary` dinonaktifkan dan diberi tooltip "Tidak dieksperimenkan". Perubahan apa pun langsung memperbarui R-B s/d R-G dari data yang sudah dimuat (`GET /readiness/all`) |
| R-B | **Vonis + headline** | Chip vonis besar (Siap / Validasi dulu / Tidak siap) + kalimat headline dari API + baris "Alasan terkuat" | Teks berubah live. Ini momen demo |
| R-C | **4 KPI** | Serangan tertangkap (x dari 10) · Alarm palsu per jam (per flow di BS uji, tag `Estimasi`; data A: "tidak dihitung") · Skor di lab → di BS baru (mis. 0,9964 → 0,9023) · Gate lolos (mis. 2 dari 5) | Setiap KPI bisa diklik: tertangkap → R-E, alarm → `/replay` dengan konfigurasi sama, skor → `/illusion#site`, gate → R-D |
| R-D | **5 gate audit** | Baris G1–G5: status + satu kalimat "kenapa" + tautan "lihat bukti". Di bawah daftar: catatan tetap "Ambang adalah heuristik yang belum dikalibrasi dengan operator" (tag `Heuristik`) | Klik bukti → `/trust#<temuan>` atau `/evidence/<key>` |
| R-E | **Per jenis serangan** | 7 jenis serangan + ICMP Flood + Benign: bar deteksi per record (x dari 10), deteksi per flow di baris kedua bila ada, jumlah record lolos, status. ICMP Flood selalu "Tidak cukup data (dua flow)". Contoh bawaan: SYN Flood 4,1 dari 10 per record, 0,3 dari 10 per flow | Klik jenis → `/evidence/<key>` dengan baris confusion matrix kelas itu disorot |
| R-F | **Anggaran alarm** | Slider 1–100 alarm palsu/jam (default 10) + kalimat: "Tim NOC Anda sanggup menangani {n} alarm palsu per jam." Catatan kecil: "Batas 1 dan 100 hanya ilustrasi." Dinonaktifkan dengan alasan bila data A | Mengubah slider memanggil ulang `/readiness/all?budget=` (debounce 250 ms) |
| R-G | **Bandingkan cepat** | 3 alternatif dengan vonis terbaik (urut: vonis, lalu deteksi minimum), mis. "XGBoost, tanpa TTL-hop, BS2→BS1: Validasi dulu". Pada data penelitian tidak ada konfigurasi Siap; kalimat di atas kartu: "Tidak ada konfigurasi yang Siap tanpa validasi lokal." (muncul bila 0 `ready` di `/readiness/all`) | Klik kartu → menerapkan konfigurasi itu |
| R-H | **Sign-off** (peran Manager) | Tombol: Setujui pilot / Minta validasi lokal / Tolak + catatan; riwayat 5 keputusan terakhir untuk konfigurasi ini. Tag `Demo` | Peran lain melihat riwayat saja dengan teks "Hanya Network Manager yang bisa sign-off (peran demo)" |
| R-I | **Lihat perhitungan** (tertutup) | Nilai mentah: macro-F1, flow_macro_f1, fpr, flow_fpr, det dan flow_rec per kelas, laju Benign/jam, ambang gate (tag `Heuristik`), alarm per record, kunci run | Tautan "unduh laporan JSON" (FR-16) |
| R-J | **Batas tafsir** (satu baris di kaki halaman) | "BS lain dalam data ini juga berarti sesi, hari rekam, dan perangkat penyerang yang berbeda. Hasil belum berlaku untuk jaringan operator." | Link "baca keterbatasan" → `/trust#limits` |

### 3.2 Ilusi 99% (`/illusion`)

| ID | Section | Isi |
|---|---|---|
| I-A | Headline | "Skor 99% bertumpu pada penanda posisi yang menutupi label salah. Setelah dibersihkan, satu jenis serangan hampir seluruhnya lolos di base station lain." |
| I-B | **Tangga skor** | 6 kartu berurutan, sama dengan abstrak grafis paper. Satu klik membuka satu kartu (mode presentasi: tombol "Lanjut" / tombol panah). 0) **Dilaporkan**: 99,48% akurasi multikelas paper asli (tag "angka rujukan"). 1) **Bocoran posisi**: Seq+Offset saja → akurasi 98,12%. 2) **Label salah**: batas 76,85%, XGBoost 76,53%. 3) **Label bersih**: macro-F1 0,9964 di lab; per flow hampir sama (tanpa ICMP 0,9961 → 0,9934). Catatan: "Flow lebih halus daripada sesi. Hanya uji antar-BS yang memisahkan sesi." 4) **Pindah BS**: 0,9964 → 0,9023 (per flow 0,8359); SYN Flood per flow 3,37%. Catatan: "XGBoost terendah di ketiga *seed*; urutan DT dan RF bergantung *seed*." 5) **Jalan pintas TTL**: SYN Flood biner 40,09% → 99,96% tanpa TTL/hop; alarm palsu ≈ 0,5 → 9,4 per jam. Catatan: "Efek ini khas XGBoost." |
| I-C | Grafik pendamping per kartu | 0: tidak ada. 1: bar akurasi Seq/Offset/F0. 2: bar akurasi vs garis batas atas. 3: dot plot P1 vs P2-pola vs P2-flow, dengan dan tanpa ICMP. 4: slope chart DT/RF/XGB lab → BS baru dengan titik per *seed* (RF tanpa titik lab). 5: dua bar berdampingan: SYN Flood tertangkap dan alarm palsu/jam, dengan vs tanpa TTL |
| I-D | **Vonis** | Tiga angka: jumlah Siap / Validasi dulu / Tidak siap dari `/readiness/all` (anggaran 10). Kalimat: "Tidak ada konfigurasi yang Siap tanpa validasi lokal." |
| I-E | "Lalu apa?" | Tiga rekomendasi paper: pisahkan sesi saat uji; uji lintas BS dalam dua arah; laporkan recall per serangan dan alarm palsu per jam. Tombol "Periksa konfigurasi Anda" → `/` |

**Bentuk (v3): cerita *scroll* template Glyph Fan** (04 §1, komponen `IllusionStory`). Enam adegan template dipetakan ke I-A s/d I-E:

| Adegan template | Isi NIDD Gate |
|---|---|
| 1. Ikon piksel berubah jadi huruf, tumpukan kartu naik | Judul "Akurasi 99%" tersusun dari ikon piksel jaringan (paket, server, gembok, antena). Tumpukan 8 kartu = 8 temuan audit. Kartu 0 **Dilaporkan** (tag `Rujukan`) |
| 2. Kartu berhamburan, judul kedua dua warna dengan chip perangkat | Kartu 1 **Bocoran posisi** dan 2 **Label salah**: "Skor 99% bertumpu pada [chip BS] penanda posisi / yang menutupi label salah" + angka 98,12% dan 76,85% |
| 3. Kartu membentuk kipas yang berputar | Kartu 3 **Label bersih**: kipas 9 kartu kelas, skor lab 0,9964 |
| 4. Chip membesar jadi langit, kamera menyelam ke layar | Kartu 4 **Pindah BS**: chip = base station; menyelam ke BS1, 0,9964 → 0,9023, SYN Flood per flow 3,37% |
| 5. Kalimat panjang di latar hitam dengan stiker | Kartu 5 **Jalan pintas TTL**: kalimat dua sisi, stiker angka 40,09% → 99,96% dan alarm ≈ 0,5 → 9,4 per jam, catatan "khas XGBoost" |
| 6. Catatan tempel terbang dan menumpuk | I-D **Vonis** (0 Siap / 8 Validasi dulu / 8 Tidak siap) lalu I-E tiga rekomendasi + tombol "Periksa konfigurasi Anda" |

Setiap adegan punya anchor yang sama (`#reported` … `#ttl`) dan tombol "lihat bukti". Mode kartu (`LadderStep`, tombol Lanjut/Kembali, panah keyboard) tetap ada: otomatis saat *reduced motion*, lewat `?mode=cards`, atau tombol "Mode kartu" di nav. Mode presentasi demo memakai mode kartu atau *scroll*, pilihan presenter.

Semua angka di I-B datang dari endpoint `/illusion` (05 §4.3). Angka kartu 1–5 bisa diklik → `/evidence/<key>`; kartu 0 menautkan rujukan Samarakoon dkk. (2022a). Anchor `#reported`, `#leak`, `#labels`, `#clean`, `#site`, `#ttl`.

### 3.3 Data Trust (`/trust`)

| ID | Section | Isi |
|---|---|---|
| T-A | Headline | "Kami memeriksa data resmi sebelum memakainya, dan menemukan 8 jebakan." |
| T-B | **8 kartu temuan** | Format: *Ditemukan* → *Yang rusak kalau diabaikan* → *Yang kami lakukan* + angka kunci + tautan log audit (`audit_resmi_5gnidd/log/0x_*.txt` di GitHub). Anchor `#F1`–`#F8`. Kartu F2 memuat tafsiran alternatif: pelabelan per titik perekaman bisa jadi keputusan desain pembuat dataset |
| T-C | **Protokol 6 langkah** | Sama dengan `fig_checklist` paper: 1) Verifikasi berkas (SHA-256) · 2) Audit label lintas titik perekaman · 3) Buang penanda (Seq, Offset, Rank, IdleTime, IP, port) · 4) Bagi per sesi (flow 5-tuple saja belum cukup) · 5) Uji lintas BS dua arah · 6) Laporkan recall per serangan dan alarm palsu per jam. Setiap langkah menunjuk gate (G1–G5) atau cek upload (U1–U8) yang menjalankannya, atau "di luar prototipe". Anchor `#protocol` |
| T-D | **Checklist pitfall** | Pitfall Arp dkk. yang relevan (sampling bias, label inaccuracy, data snooping, spurious correlations, inappropriate performance measures, lab-only evaluation), masing-masing dipetakan ke gate G1–G5 dan status di penelitian ini |
| T-E | **Datasheet 5G-NIDD** | Ringkasan gaya *Datasheets for Datasets*: asal, testbed (2 BS, Oulu, NSA opsi 3a), titik baca IDS (setelah terowongan GTP-U dilepas, di sisi server MEC), komposisi kelas per BS, format, lisensi, batasan yang diketahui (ICMP dua flow, ±57% Benign tiap BS dari satu aliran UDP) |
| T-F | Versi data | Tabel A / B / C / S1 / S2: jumlah baris dan arti |
| T-G | **Keterbatasan** | Lima butir dari paper 5.7: dua BS saja (BS = sesi, hari, perangkat penyerang, titik perekaman); mekanisme salinan dan TTL belum pasti tanpa PCAP; sampel efektif kecil; penyederhanaan *tuning*; suara per flow baru ada setelah flow selesai dan hanya DoS/*port scan*. Anchor `#limits` |

### 3.4 Replay NOC (`/replay`)

| ID | Section | Isi | Interaksi |
|---|---|---|---|
| P-A | Kontrol | Model live (XGB / DT) · Fitur (46 / tanpa TTL-hop) · Arah (BS1→BS2 / BS2→BS1) · Kecepatan 1×, 10×, 30×, 60× · Play/Pause/Ulang | Ganti model/fitur → putar ulang dari awal |
| P-B | Headline berjalan | "Jam ke-{h} di BS{b}: {a} alarm, {f} di antaranya palsu. {m} serangan lolos." | |
| P-C | 3 penghitung | Alarm per jam (berjalan) · Serangan lolos · Alarm menunggu triase | |
| P-D | **Garis waktu** | Area chart per menit: trafik normal, serangan nyata (abu), alarm (warna status) | Arsiran pada saat serangan berlangsung |
| P-E | **Feed alarm** | Daftar terbaru di atas: waktu, jenis tebakan, jenis sebenarnya (bila "kunci jawaban" aktif), IP termasking, tombol triase Serangan nyata / Alarm palsu / Ragu | Triase hanya untuk peran Operator/Analyst |
| P-F | Serangan lolos | Daftar per jenis + contoh baris yang lolos | Toggle "pakai TTL/hop" langsung memperlihatkan dua sisi: SYN Flood yang lolos dan alarm palsu/jam, sebelum dan sesudah. Untuk model DT, catatan "efek TTL terukur kuat pada XGBoost" |
| P-G | Ringkasan triase | Jumlah Serangan nyata / Alarm palsu / Ragu per model (dari `app.db`) | Tag `Demo` |

Catatan tetap di bawah P-A: "Model demo dilatih ulang dengan seed 0 pada data B. Replay memakai sampel ±25.000 flow per BS. Angka bisa berbeda sedikit dari Bukti."

### 3.5 Bukti (`/evidence`, `/evidence/[key]`)

| ID | Section | Isi |
|---|---|---|
| E-A | Headline | "243 run, 79 konfigurasi. Skor tertinggi di lab tidak menjamin skor tertinggi di lokasi baru." |
| E-B | Filter | Chip: eksperimen (E1, E3, E4, E5, E8, E10) · data · fitur · skenario · model · target |
| E-C | Tabel ringkas | Satu baris per konfigurasi: mean ± std macro-F1, macro-F1 per flow, alarm per 1.000 flow normal, deteksi terendah, jumlah run. Bisa diurutkan |
| E-D | Detail run (`/evidence/[key]`) | Header konfigurasi · KPI · nilai per *seed* bila konfigurasi punya > 1 run · **confusion matrix** (grid CSS, sel besar diberi label) · recall dan presisi per kelas · metrik per flow · rincian SYN Flood per State/TTL (bila ada) · parameter tuning (catatan: dipilih sekali pada *seed* 0/*fold* 0) · waktu latih/prediksi |
| E-E | **Tabel vonis paper** | 16 konfigurasi Tabel 5.1 dengan G1–G5 dan vonis, diambil dari `/readiness/all`. Kalimat: "Tabel ini sama dengan Tabel 5.1 paper." Anchor `#verdicts` |

### 3.6 Cek data Anda (`/check`, `/check/[id]`)

| ID | Section | Isi |
|---|---|---|
| C-A | Headline | "Unggah CSV Argus dari base station Anda. Kami periksa jebakannya dan menguji model kami di atasnya." |
| C-B | Unggah | Drop zone + tombol pilih file + batas (CSV, ≤ 50 MB, ≤ 300.000 baris) + 2 tombol sampel ("Coba sampel BS1", "Coba sampel BS2") yang memanggil `POST /check/sample/{bs}` |
| C-C | Pilih model | Model live dan BS latih (default XGB, tanpa TTL-hop, latih BS2) |
| C-D | Progres | Langkah: Diterima → Struktur dicek → Jebakan dicek → Diprediksi → Selesai, dengan status per langkah |
| C-E | Hasil (`/check/[id]`) | Vonis (bila ada label) · 8 cek U1–U8 dalam format kartu gate · distribusi prediksi · metrik bila ada label · tombol unduh JSON |

### 3.7 Model card (`/models/[id]`)

Section berurutan: Ringkasan · Penggunaan yang dimaksud (evaluasi sebelum pasang; membaca trafik setelah terowongan GTP-U dilepas di sisi server MEC) / tidak dimaksud (memblokir trafik, jaringan operator tanpa validasi lokal) · Data latih (BS, versi B, jumlah baris) · Fitur · Parameter (dipilih sekali pada *seed* 0/*fold* 0) · Metrik (latih BS ini, uji BS lain; dari run Kaggle setara + model live) · Kelemahan yang diketahui (TTL dan port bisa diatur penyerang sehingga menjadi celah *evasion*; jalan pintas TTL pada XGBoost; ICMP dua flow; Benign didominasi satu aliran; suara per flow baru tersedia setelah flow selesai) · Tautan ke Replay dengan model ini.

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

Tur otomatis sekali per perangkat di halaman pertama yang dibuka (`localStorage nidd-tour-seen`), bisa diulang dari menu nav ("Tur halaman"). Target ditandai `data-tour="<id>"`.

| Halaman | Langkah |
|---|---|
| `/` | 1. Selamat datang + tagline · 2. `config`: "Pilih IDS yang mau dipasang" · 3. `verdict`: "Ini jawabannya, dengan alasan terkuat" · 4. `gates`: "Lima jebakan yang kami periksa" · 5. `budget`: "Sesuaikan dengan kapasitas tim NOC Anda" · 6. `ask`: "Tanya apa saja tentang halaman ini" |
| `/illusion` | 1. `ladder`: "Klik setiap lapis, dari angka yang dilaporkan sampai vonis" · 2. `evidence-link`: "Setiap angka punya bukti" · 3. `verdicts`: "Berapa konfigurasi yang benar-benar Siap?" |
| `/replay` | 1. `controls` · 2. `feed`: "Tandai alarm benar atau palsu" · 3. `ttl-toggle`: "Matikan TTL dan lihat SYN Flood" |
| `/evidence` | 1. `filters` · 2. `table` · 3. `cm`: "Baris = jenis sebenarnya, kolom = tebakan" |
| `/trust` | 1. `findings` · 2. `protocol`: "Enam langkah yang dijalankan NIDD Gate" · 3. `pitfalls` |
| `/check` | 1. `drop` · 2. `samples`: "Belum punya data? Pakai sampel" · 3. `progress` |

## 6. Jalur demo (3 menit, layar dirancang mengikuti ini)

0. **5 menit sebelum:** buka `<API>/health` (bangunkan Space), buka web, tutup tur.
1. **Kesiapan (40 s):** baca headline default (XGB, 46 fitur, BS2→BS1) → **Tidak siap**, 9,2 dari 10 tertangkap, < 1 alarm/jam. Tunjuk G4 dan G5, lalu SYN Flood (0,3 dari 10 per flow). Kalimat kunci: "Rata-rata tinggi, tetapi satu jenis serangan hampir seluruhnya lolos."
2. Ganti Fitur → **tanpa TTL-hop** → vonis menjadi **Validasi dulu**, SYN Flood tertangkap, alarm palsu naik ke ≈ 9/jam. Ganti Model → **DT** (46 fitur): XGBoost ternyata terendah di arah ini.
3. **Ilusi 99% (50 s):** mode presentasi, 6 kartu, berakhir di "0 konfigurasi Siap".
4. **Replay (40 s):** kecepatan 60×, alarm masuk, triase satu alarm. Toggle TTL: dua sisi trade-off.
5. **Cek data (30 s):** klik "Coba sampel BS1" → laporan dengan 8 cek.
6. **Tanya AI (20 s):** "Kenapa model ini tidak siap?" → jawaban berlabel `AI` dengan angka dari fakta.
7. **HP:** buka PWA → tab Kesiapan → vonis terbaca di 375 px.

Bila penilai bertanya soal paper, buka `/evidence#verdicts`: tabelnya sama dengan Tabel 5.1.

## 7. Alur per persona

**Network Manager:** `/` (default) → baca vonis → ubah anggaran alarm sesuai tim → bandingkan alternatif (R-G) → sign-off "Minta validasi lokal" + catatan.

**Security Analyst:** `/evidence` → filter E4 + P3b → urutkan per macro-F1 per flow → buka run → nilai per *seed* + confusion matrix → `/models/<id>` → `/trust#F8` (TTL) → `/trust#protocol`.

**NOC Operator:** `/replay` → pilih konfigurasi yang akan dipasang → putar 30× → triase alarm → lihat ringkasan triase → kembali ke `/` (R-H menampilkan ringkasan triase untuk konfigurasi itu).

**Juri luar:** `/check` → sampel → hasil → klik vonis → `/` dengan konfigurasi model yang sama.
