# Audit Data Resmi 5G-NIDD, Kecocokan dengan Rancangan, dan Pengembangan Ide

> Dokumen pendamping untuk [Elaborasi_Topik2_5G-NIDD.md](Elaborasi_Topik2_5G-NIDD.md).
> Disusun 1 Desember 2026 dari data resmi yang diunduh dari Etsin (Fairdata, University of Oulu).
> Semua angka di sini bisa ditelusuri ke skrip dan log di folder [`audit_resmi_5gnidd/`](audit_resmi_5gnidd/).

## Daftar isi

1. [Ringkasan](#1-ringkasan)
2. [Data resmi yang diunduh](#2-data-resmi-yang-diunduh)
3. [Hasil audit](#3-hasil-audit)
4. [Kecocokan dengan rancangan di dokumen elaborasi](#4-kecocokan-dengan-rancangan-di-dokumen-elaborasi)
5. [Kurasi data dan rancangan](#5-kurasi-data-dan-rancangan)
6. [Pengembangan ide](#6-pengembangan-ide)
7. [Apakah perlu menambah data?](#7-apakah-perlu-menambah-data)
8. [Yang belum terverifikasi](#8-yang-belum-terverifikasi)
9. [Lampiran: cara mengulang](#9-lampiran-cara-mengulang)

---

## 1. Ringkasan

Data resmi menjawab dua pertanyaan yang sebelumnya masih berupa dugaan, dan memunculkan empat temuan baru.

| No. | Temuan | Status sebelumnya | Status sekarang |
|---|---|---|---|
| 1 | `Combined.csv` Kaggle identik dengan file resmi | Bergantung pada Abraheem dkk. | **Terbukti langsung** (SHA-256 sama) |
| 2 | Segmen 1 dan 2 adalah BS1 dan BS2 | Dugaan kuat | **Terbukti**: 20 dari 20 file per serangan cocok dengan 20 blok |
| 3 | 281.529 Benign di BS1 adalah salinan UDP Flood BS2 | Bergantung pada proyek GitHub | **Terbukti mandiri**: paketnya sama (IP, port acak, IP-ID, waktu) |
| 4 | Aturan pelabelan | Tidak diketahui | **Baru**: label serangan = flow dari IP penyerang BS tersebut ke server `10.41.150.68` |
| 5 | Server target tidak pernah menerima trafik Benign | Tidak diketahui | **Baru**: hanya grup A yang Benign ke target. Model yang hanya memakai fitur sumber tetap ≈ setara 46 fitur |
| 6 | Satu flow dipecah menjadi banyak baris | Tidak diketahui | **Baru**: 55% baris adalah record `Status`; 88,26% baris tes acak berbagi flow 5-tuple dengan data latih |
| 7 | Jumlah sampel efektif | Dianggap 1.155 ICMP Flood | **Baru**: ICMP Flood hanya **1 flow per BS**; 57% Benign per BS berasal dari **satu** aliran UDP |
| 8 | Efek TTL pada SYN Flood | Tercatat di uji biner | **Diperluas**: pada model 9 kelas 46 fitur, 2.871 SYN Flood juga lolos sebagai Benign. Angka 71,06% di dokumen elaborasi **tidak tereproduksi** dengan 46 fitur |

**Kesimpulan untuk kebutuhan data:** penelitian inti **tidak perlu tambahan dataset**. File resmi yang sudah diunduh (sekitar 110 MB) lebih lengkap dari salinan Kaggle dan cukup untuk semua eksperimen inti. Keterbatasan yang tersisa (ICMP Flood hanya 2 flow, Benign kurang beragam) **tidak bisa diselesaikan dengan menambah baris** dari dataset yang sama. Rinciannya ada di [Bagian 7](#7-apakah-perlu-menambah-data).

---

## 2. Data resmi yang diunduh

**Sumber:** Etsin (Fairdata), dataset `9d13ef28-2ca7-44b0-9950-225359afac65`, DOI [10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361](https://doi.org/10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361), lisensi **CC BY 4.0**, akses terbuka tanpa login. Diakses 30 November–1 Desember 2026.

Unduhan per file lewat Etsin menghasilkan HTTP 500. Karena itu, file diambil dari **paket unduhan** yang sudah dibuat server. Setiap file dicek dengan SHA-256 dari metadata Metax.

| File | Ukuran | SHA-256 (awal) | Cocok dengan metadata | Lokasi |
|---|---:|---|:---:|---|
| `README.pdf` | 0,15 MB | `9a8540d4…` | ✅ | `data/5gnidd_resmi/extract/readme/` |
| `Combined.zip` → `Combined.csv` | 28,0 MB → 275 MB | zip `07531b25…`, csv `fa36f808…` | ✅ | `data/5gnidd_resmi/extract/` |
| `BS1_each_attack_csv.zip` | 24,6 MB | `b0e28ce9…` | ✅ | idem, 10 CSV |
| `BS2_each_attack_csv.zip` | 18,1 MB | `7ca4f391…` | ✅ | idem, 10 CSV |
| `BTS1_BTS2_fields_preserved.zip` | 46,5 MB | `625f4d17…` | ✅ | idem, 1 CSV 113 kolom |

**Tidak diunduh:**

| File | Ukuran | Alasan |
|---|---:|---|
| `BS1.zip`, `BS2.zip` (PCAP asli) | 2,37 + 1,56 GB | Tidak diperlukan untuk klaim utama; lihat [Bagian 7](#7-apakah-perlu-menambah-data) |
| `BS1_GTP_removed.zip`, `BS2 GTP removed.zip` | 2,33 + 1,53 GB | Sama |
| `BS1/BS2_each_attack_argus.zip` | 14 + 10,7 MB | Isinya sama dengan CSV per serangan; perlu klien `ra` |
| `BTS_1.zip`, `BTS_2.zip` | 14 + 10,7 MB | Redundan: CSV per serangan sudah membuktikan segmen = BS. Unduhan satuan gagal (HTTP 500) dan belum ada paketnya |
| `Encoded.zip` | 30,6 MB | Versi ter-encode dari Combined; tidak menambah informasi |

> **Catatan:** folder `data/topik2_5gnidd/` dan `uji_awal_5gnidd/` yang disebut dokumen elaborasi **tidak ada di folder UAS ini**. Karena `Combined.csv` resmi identik dengan salinan Kaggle, file di `data/5gnidd_resmi/extract/Combined.csv` bisa langsung dipakai oleh skrip uji awal.

---

## 3. Hasil audit

### 3.1 Isi README resmi

README menyebut tahapan file: PCAP → PCAP tanpa GTP → Argus → CSV per serangan → `BTS_[X]` (gabungan per base station) → `Combined` (gabungan kedua base station) → `Encoded`. `BTS1_BTS2_fields_preserved` adalah gabungan kedua base station **dengan semua field asli**, termasuk kolom yang kosong.

### 3.2 Kesamaan file

SHA-256 `Combined.csv` resmi adalah `fa36f80859585f474504ca69eb951a079b35145537976c86b00aae3aab46ee59`, sama persis dengan salinan Kaggle di dokumen elaborasi (Bagian 5.2).

`BTS1_BTS2_fields_preserved.csv` berukuran 1.215.890 × 113. Urutan barisnya **sama 1:1** dengan `Combined.csv`: semua sel di 52 kolom bersama identik. File ini hanya menambah 61 kolom mentah.

### 3.3 Segmen adalah base station

Jumlah baris **dan** jumlah Benign di setiap file per serangan sama persis dengan blok yang ditemukan dari `Combined.csv`.

| Sesi | File BS1 | Baris = blok | Benign | File BS2 | Baris = blok | Benign |
|---|---|---:|---:|---|---:|---:|
| SYN Scan | `SYNScan1.csv` | 11.450 = blok 1 | 1.431 | `SYNScan2.csv` | 11.526 = blok 11 | 1.502 |
| TCP Connect Scan | `TCPConnect1.csv` | 11.645 = blok 2 | 1.623 | `TCPConnect2.csv` | 11.653 = blok 12 | 1.623 |
| UDP Scan | `UDPScan1.csv` | 10.043 = blok 3 | 2.156 | `UDPScan2.csv` | 10.305 = blok 13 | 2.286 |
| ICMP Flood | `ICMPFlood1.csv` | 18.279 = blok 4 | 17.666 | `ICMPFlood2.csv` | 14.452 = blok 14 | 13.910 |
| UDP Flood | `UDPFlood1.csv` | 467.717 = blok 5 | 291.906 | `UDPFlood2.csv` | 286.197 = blok 15 | 4.668 |
| SYN Flood | `SYNFlood1.csv` | 44.636 = blok 6 | 39.844 | `SYNFlood2.csv` | 14.108 = blok 16 | 9.179 |
| HTTP Flood | `Goldeneye1.csv` | 93.803 = blok 7 | 17.682 | `Goldeneye2.csv` | 93.650 = blok 17 | 28.959 |
| Slowloris | `Slowloris1.csv` | 31.015 = blok 8 | 24.808 | `Slowloris2.csv` | 12.656 = blok 18 | 5.609 |
| Torshammer | `Torshammer1.csv` | 38.120 = blok 9 | 8.235 | `Torshammer2.csv` | 31.669 = blok 19 | 1.684 |
| Hanya Benign | `SSH1.csv` | 1.608 = blok 10 | 1.608 | `SSH2.csv` | 1.358 = blok 20 | 1.358 |

**Kesimpulan:** segmen 1 = **BS1** dan segmen 2 = **BS2**. Blok "hanya Benign" adalah sesi **SSH**. Istilah "segmen" di dokumen elaborasi sekarang boleh diganti dengan "BS1/BS2".

### 3.4 Reproduksi angka audit di dokumen elaborasi

Semua angka audit utama tereproduksi dari file resmi dengan skrip baru yang ditulis terpisah ([01_audit_combined.py](audit_resmi_5gnidd/01_audit_combined.py)):

| Klaim di dokumen elaborasi | Hasil dari file resmi | Status |
|---|---|:---:|
| 1.215.890 × 52, distribusi 9 kelas, 477.737 Benign | Sama | ✅ |
| 2 segmen, `Offset` turun 19 kali, 20 blok (Bagian 6.7) | Sama, termasuk jumlah baris dan Benign per blok | ✅ |
| 281.529 pasangan; 281.528 identik di 46 fitur; 1 pasangan beda di `Cause`/`State` | Sama | ✅ |
| Batas akurasi data asli 76,85% (632.382 dan 632.391 baris bertentangan) | 76,8458% dan 76,8455%; jumlah baris sama | ✅ |
| Setelah grup A dibuang: 100% (biner) dan 99,9996% (9 kelas, 9 baris) | Sama | ✅ |
| Baris berlebih 807.235 (A) dan 559.414 (B); 374.947 setelah deduplikasi | Sama | ✅ |
| Sebaran `State`/TTL SYN Flood per segmen (Bagian 7.5) | Sama | ✅ |
| 15.529 Benign segmen 2 dengan TTL 64/255 | 15.529 | ✅ |

Ada satu catatan metode. Pencocokan berurutan pada **46 fitur** hanya menemukan 281.009 pasangan, karena satu pasangan yang berbeda di `Cause`/`State` menggeser penyelarasan. Pencocokan berurutan pada **44 fitur** (tanpa `Cause` dan `State`) menemukan 281.529 pasangan. Aturan ini yang dipakai untuk membuat [`grupA_idx.npy`](audit_resmi_5gnidd/grupA_idx.npy). Cara yang lebih sederhana dan lebih jelas adalah memakai data mentah: `Label == Benign` dan `DstAddr == 10.41.150.68` di blok 5 (lihat 3.5).

### 3.5 Asal grup A: paket yang sama terekam di kedua base station

Di `UDPFlood1.csv`, grup A adalah **281.529 baris Benign dengan tujuan server target `10.41.150.68`**. Grup A dibandingkan baris demi baris dengan 281.529 baris UDP Flood di `UDPFlood2.csv` ([03_audit_csv_mentah.py](audit_resmi_5gnidd/03_audit_csv_mentah.py)):

| Kolom | Kesamaan berurutan |
|---|---:|
| `StartTime`, `LastTime`, `SrcAddr`, `DstAddr`, `Sport` (65.508 nilai berbeda), `Dport`, `sIpId`, `dIpId`, `Dur`, byte, paket, TTL, dan semua fitur lain | **100%** |
| `Cause`, `State` | 99,9996% (1 baris) |
| `Rank`, `Seq`, `Offset`, `IdleTime` | 0%. Ini kolom pembukuan record, bukan isi trafik |

Waktu mulai, port sumber acak, dan IP-ID yang sama di 281.529 baris tidak mungkin muncul secara kebetulan. Jadi, **paket yang sama persis tercatat di data kedua base station**.

| Bukti | Nilai |
|---|---|
| IP sumber grup A | `10.155.15.7` |
| IP penyerang UDP Flood **BS2** | `10.155.15.7` |
| IP penyerang UDP Flood **BS1** | `10.155.15.4` |
| Waktu grup A (menit) | :03–:04 untuk burst utama (281.016 baris), lalu sekitar 60 per menit sampai :13. Sama dengan UDP Flood BS2 |
| Waktu burst penyerang BS1 | :58 (175.228 baris) |
| Apakah flood BS1 juga muncul di data BS2? | **Tidak.** Duplikasinya hanya satu arah |
| Flow Benign lain ke server target di seluruh dataset | **0** |

**Aturan pelabelan yang terlihat dari data:** sebuah flow diberi label serangan jika **sumbernya IP penyerang di base station itu** dan **tujuannya server target**. Flood dari penyerang BS2 ikut terekam di BS1, tetapi IP-nya bukan penyerang BS1, sehingga diberi label Benign.

Kesimpulan ini sejalan dengan proyek GitHub [4] di dokumen elaborasi, tetapi sekarang **dibuktikan sendiri** dari data resmi. Penyebab teknis kenapa capture BS1 berisi trafik BS2 (misalnya titik capture yang sama-sama melihat jalur menuju MEC) **belum bisa dipastikan** tanpa PCAP.

### 3.6 IP penyerang dan koreksi `--rand-source`

| Base station | Serangan (IP sumber) |
|---|---|
| BS1 | HTTP Flood `.3`, ICMP Flood `.9`, SYN Flood `.4`, SYN Scan `.1`, Slowloris `.0`, Torshammer `.4`, TCP Connect `.1`, UDP Flood `.4`, UDP Scan `.9` |
| BS2 | HTTP Flood `.6`, ICMP Flood `.3`, SYN Flood `.3`, SYN Scan `.14`, Slowloris `.6`, Torshammer `.3`, TCP Connect `.14`, UDP Flood `.7`, UDP Scan `.3` |

Semua IP berada di `10.155.15.x`. Ada tiga hal penting:

1. **Setiap sesi serangan hanya punya satu IP sumber.** Opsi `--rand-source` yang disebut paper tidak terlihat di data, mungkin karena jaringan seluler tidak meneruskan paket dengan IP palsu. Catatan di Bagian 6.3 dokumen elaborasi perlu dikoreksi.
2. **IP penyerang berganti antarsesi** dan muncul sebagai Benign di sesi lain. Contohnya, `10.155.15.3` menjadi penyerang di 5 sesi BS2 dan HTTP Flood BS1, tetapi juga muncul sebagai Benign di file BS1 lainnya. IP tidak boleh dipakai sebagai fitur.
3. Karena label ditentukan dari IP, **IP sumber dan tujuan saja sudah hampir sama dengan label**. Mengeluarkan IP dan port dari fitur, seperti yang dilakukan paper, adalah keputusan yang benar.

### 3.7 Server target tidak pernah menerima trafik Benign

Semua serangan menuju `10.41.150.68`, sedangkan trafik Benign menuju server lain (`10.41.150.66` di BS1, `.67` di BS2) dan alamat lain. Akibatnya, fitur dari sisi tujuan bisa menjadi **sidik jari server target**:

| Flow TCP | Nilai `dTtl` |
|---|---|
| Ke server target | 59 (222.247 flow) atau kosong (41.506) |
| Bukan ke server target | 117, 64, 63, atau kosong |

Sebuah uji awal dilakukan untuk melihat apakah model memanfaatkan sidik jari ini ([04_pilot_sumber_vs_tujuan.py](audit_resmi_5gnidd/04_pilot_sumber_vs_tujuan.py)). Setelannya: XGBoost 9 kelas, data B, satu seed, tanpa tuning.

| Fitur | Pembagian | Akurasi | Macro-F1 | FPR | Detection rate |
|---|---|---:|---:|---:|---:|
| 46 fitur (F2) | Acak | 99,71% | 0,9961 | 0,0000% | 99,9991% |
| | BS1 → BS2 | 99,64% | 0,9944 | 0,0593% | 100% |
| | BS2 → BS1 | 98,69% | 0,8986 | 0,0056% | 99,0490% |
| **Hanya sisi tujuan** (14 fitur `d*`, `Dst*`, `SynAck`) | Acak | 79,74% | 0,6334 | **74,62%** | 100% |
| | BS1 → BS2 | 85,07% | 0,6523 | 73,63% | 100% |
| | BS2 → BS1 | 73,85% | 0,6109 | 75,48% | 100% |
| **Hanya sisi sumber** (14 fitur `Proto`, `s*`, `Src*`) | Acak | 99,49% | 0,9937 | 0,0187% | 99,9991% |
| | BS1 → BS2 | 99,41% | 0,9906 | 0,0777% | 99,9885% |
| | BS2 → BS1 | 98,45% | 0,9045 | 0,0167% | 99,0945% |

**Cara membaca:**

- Fitur sisi tujuan saja **tidak cukup**. Banyak flow Benign dan serangan sama-sama tidak punya respons dari tujuan, sehingga sekitar 74% Benign dikira serangan.
- Fitur sisi sumber saja hampir menyamai 46 fitur. Jadi, skor tinggi pada data bersih **tidak terutama berasal dari sidik jari server target**.
- Ini **hasil negatif yang berguna**: dugaan "jalan pintas server tujuan" bisa diuji dan, pada uji awal ini, tidak didukung. Keterbatasan desainnya (target tidak pernah menerima Benign) tetap harus dilaporkan.

### 3.8 Satu flow dipecah menjadi banyak baris

Argus menulis record **`Start`** saat flow dimulai dan record **`Status`** secara berkala selama flow masih aktif. Data B terdiri dari 513.198 record `Status` (54,9%), 420.461 `Start`, dan 702 `Shutdown`.

Flow 5-tuple (`SrcAddr`, `DstAddr`, `Sport`, `Dport`, `Proto`) dipakai untuk mengukur dampaknya ([05_struktur_flow_dan_ttl.py](audit_resmi_5gnidd/05_struktur_flow_dan_ttl.py)):

| Ukuran | Nilai |
|---|---:|
| Baris tes acak (70:30, data B) yang flow-nya juga ada di data latih | **88,26%** |
| Benign / HTTP Flood / Slowrate DoS / UDP Flood / ICMP Flood | 95,3% / 98,5% / 97,4% / 92,6% / **100%** |
| SYN Flood / SYN Scan / TCP Connect Scan / UDP Scan | 30,7% / 0,4% / 0,1% / 0,2% |

Artinya, pada pembagian acak, sebagian besar baris tes adalah **potongan lain dari flow yang sudah dilihat model**. Skema P2 di dokumen elaborasi (pembagian per pola 46 fitur) tidak menangkap hal ini, karena record `Status` dari flow yang sama bisa punya nilai fitur berbeda.

#### Jumlah sampel efektif

| Kelas | Baris BS1 | Flow unik BS1 | Baris BS2 | Flow unik BS2 | Porsi flow terbesar |
|---|---:|---:|---:|---:|---:|
| Benign | 125.430 | 8.022 | 70.778 | 4.969 | **56,7% / 57,3%** |
| HTTP Flood | 76.121 | 13.892 | 64.691 | 13.575 | 0% |
| **ICMP Flood** | 613 | **1** | 542 | **1** | **100%** |
| SYN Flood | 4.792 | 2.632 | 4.929 | 4.924 | 0,1% |
| SYN Scan | 10.019 | 9.995 | 10.024 | 10.000 | 0% |
| Slowrate DoS | 36.092 | 9.879 | 37.032 | 10.205 | 0% |
| TCP Connect Scan | 10.022 | 10.018 | 10.030 | 10.026 | 0% |
| UDP Flood | 175.811 | 65.305 | 281.529 | 65.508 | 0% |
| UDP Scan | 7.887 | 7.877 | 8.019 | 8.008 | 0,1% |

Dua hal penting:

1. **ICMP Flood hanya terdiri dari satu sesi ping per base station** (ICMP ID `0x1270` di BS1 dan `0x156f` di BS2). Pada pembagian acak, recall ICMP Flood hanya mengukur kemampuan mengenali potongan lain dari sesi yang sama. Uji antar-BS untuk ICMP Flood berarti **1 flow latih dan 1 flow tes**.
2. **57% baris Benign di setiap BS berasal dari satu aliran**: UDP tanpa port dari `10.255.248.200` ke server MEC (`.66` atau `.67`), satu paket 74 byte, 71.075 baris di BS1 dan 40.547 di BS2. Keragaman trafik Benign jauh lebih kecil daripada yang terlihat dari jumlah barisnya.

### 3.9 TTL dan SYN Flood: hasil ulang

Model XGBoost 9 kelas dilatih di BS2 dan diuji pada SYN Flood BS1 (data B, 3 seed, hasilnya identik):

| `State` | `sTtl` | Jumlah | Prediksi dengan 46 fitur | Prediksi tanpa TTL/hop (42) |
|---|---:|---:|---|---|
| `REQ` | 63 | 1.385 | TCP Connect Scan 1.385 | SYN Scan 1.321, TCP Connect 55, UDP Scan 6, Benign 3 |
| `RST` | 63 | 536 | SYN Flood 536 | SYN Flood 536 |
| `RST` | **64** | 2.866 | **Benign 2.866** | SYN Flood 2.866 |
| `RST` | **255** | 5 | **Benign 5** | SYN Flood 5 |
| **Recall SYN Flood** | | | **11,2%** | **71,1%** |

Semua 4.792 flow SYN Flood BS1 berasal dari IP penyerang yang sama (`10.155.15.4`) menuju server target. Jadi, flow ber-TTL 64 atau 255 adalah **serangan asli dengan label yang benar**. Perbedaannya kemungkinan berasal dari konfigurasi atau jalur penyerang.

**Dibandingkan dengan dokumen elaborasi:**

- Bagian 7.5 mencatat efek TTL hanya di uji biner. Hasil ini menunjukkan **efek yang sama juga terjadi di model 9 kelas**: 2.871 SYN Flood lolos sebagai Benign.
- Bagian 7.6 dan 9.4 mencatat recall SYN Flood 71,06% untuk 46 fitur. Di sini angka itu **hanya muncul tanpa TTL/hop**. Dengan 46 fitur, hasilnya 11,2%. Pada arah BS2 → BS1, akurasi 46 fitur juga 98,69% dengan macro-F1 0,8986, bukan 99,33% dan 0,9686.
- Lingkungan yang dipakai berbeda: Python 3.13.7, pandas 2.3.2, scikit-learn 1.7.1, XGBoost 3.0.5. Dokumen elaborasi memakai Python 3.11.5, pandas 3.0.1, scikit-learn 1.8.0, XGBoost 3.2.0. Penyebab selisih belum diketahui. **Jalankan ulang skrip `04_eksperimen.py` dan `05_diagnosis.py` di lingkungan asli** dan periksa daftar fiturnya sebelum mengutip angka 71,06%.

### 3.10 Kolom tambahan di `fields_preserved`

| Kolom | Isi | Boleh dipakai sebagai fitur? |
|---|---|---|
| `SrcAddr`, `DstAddr`, `Sport`, `Dport` | IP dan port | **Tidak.** Hampir setara dengan label (3.5–3.7). Pakai hanya untuk audit dan pengelompokan flow |
| `StartTime`, `LastTime` | Waktu dalam format `MM:SS.s`; jam hilang saat ekspor | **Tidak langsung.** Bisa dipakai untuk urutan waktu di dalam sesi |
| `sIpId`, `dIpId` | IP-ID paket | **Tidak.** Penanda paket, berguna untuk audit salinan |
| `IdleTime` | Hanya 17 nilai, praktis satu nilai per file | **Tidak.** Penanda file atau sesi, mirip `Seq`/`Offset` |
| `Rank` | Nomor baris di dalam file | **Tidak.** Penanda posisi |
| `Dir`, `Flgs`, `TcpOpt`, `sVlan` | Arah flow, flag Argus, opsi TCP, VLAN | Mungkin. Perlu diuji seperti kelompok F4 |
| Jitter dan *inter-packet time* (`SIntPkt`, `DstJitter`, dan lainnya), `*AppBytes`, `Retrans` | Kosong atau konstan | Tidak ada informasi |

### 3.11 Waktu serangan dibandingkan jadwal paper

Menit kemunculan serangan di data tidak selalu cocok dengan jadwal di paper. Burst UDP Flood BS1 ada di menit :58, sedangkan jadwal menyebut 15.55–16.05. SYN Flood BS1 muncul di menit :44–:52, sedangkan jadwal menyebut 10.35–10.45. UDP Scan muncul di menit :28–:37 (BS1) dan :30–:38 (BS2), yaitu sekitar 10 menit. Ini **tidak sesuai** dengan jadwal "14.45–15.15" di paper, dan mendukung catatan (b) di Bagian 5.4 dokumen elaborasi bahwa jadwal UDP Scan kemungkinan salah ketik. Karena jamnya hilang, jadwal hanya bisa dicocokkan pada tingkat menit.

---

## 4. Kecocokan dengan rancangan di dokumen elaborasi

> **Status:** semua tindakan di tabel ini sudah diterapkan ke [Elaborasi_Topik2_5G-NIDD.md](Elaborasi_Topik2_5G-NIDD.md) pada 1 Desember 2026 dan ditandai **[Pembaruan]**. Yang belum dikerjakan adalah menjalankan ulang skrip uji awal di lingkungan asli (tabel E4, baris B 2 → 1).

| Bagian di elaborasi | Status | Tindakan |
|---|---|---|
| 5.2 Bukti kesamaan file | ✅ Terbukti langsung | Ganti kalimat "bergantung pada keterangan Abraheem dkk." dengan hash file resmi Etsin |
| 5.4 Jadwal serangan, catatan (b) | ✅ Didukung data | Tambahkan bukti menit dari 3.11 |
| 6.3 Catatan `--rand-source` | ❌ **Perlu dikoreksi** | Data menunjukkan satu IP sumber per sesi serangan |
| 6.7 Segmen | ✅ **Terbukti** = BS1/BS2 | Ganti "segmen" dengan "BS1/BS2"; tambahkan nama file per blok dan sesi SSH |
| 7.1 `Seq`/`Offset` | ✅ Tetap | Tambahkan `IdleTime` dan `Rank` sebagai penanda posisi lain di data mentah |
| 7.2 Penyebab salinan | ✅ **Terbukti mandiri** | Ganti dasar bukti dari GitHub ke analisis sendiri (3.5). GitHub cukup jadi pembanding |
| 7.2 Cara menangani | ✅ Diperkuat | Tambahkan alasan baru: tanpa membuang grup A, **paket yang sama ada di data latih dan tes** pada uji antar-BS |
| 7.3 Pola berulang | ⚠️ Perlu dilengkapi | Jelaskan bahwa sebagian besar pengulangan berasal dari record `Status` Argus (3.8) |
| 7.5 TTL | ⚠️ **Perlu diperluas** | Efek TTL juga terjadi di 9 kelas; semua SYN Flood TTL 64/255 berasal dari penyerang asli |
| 7.6 SYN Flood `REQ` | ⚠️ Tidak tereproduksi persis | Hasil di sini: `REQ` → TCP Connect Scan (46 fitur) atau SYN Scan (42 fitur) |
| 7.7 `dTos` dan fitur lain | ⚠️ Perlu dilengkapi | Tambahkan temuan server target (3.7) dan uji sisi sumber dan tujuan |
| 8.2 Versi data | ✅ Tetap, dengan tambahan | Lihat 5.2 |
| 8.5 Pembagian P2 | ❌ **Perlu diubah** | Tambahkan P2-flow: pengelompokan berdasarkan flow 5-tuple |
| 8.11 Matriks eksperimen | ⚠️ Terlalu besar | Pangkas, lihat 6.4 |
| 9.4 Tabel E4, baris B 2 → 1 | ❌ Tidak tereproduksi | Jalankan ulang di lingkungan asli sebelum dikutip |
| 11 Keterbatasan | ⚠️ Perlu diperbarui | Hapus "segmen belum terbukti" dan "label belum dibuktikan". Tambahkan sampel efektif ICMP, keragaman Benign, dan target tanpa Benign |
| 12.1 Tahap 4 | ✅ **Selesai** | Data resmi sudah diunduh dan diaudit |
| 12.5 Daftar periksa "segmen → base station" | ✅ Terpenuhi | Centang |
| 13 Pertanyaan dosen no. 6, 7, 11 | ✅ Jawaban bisa diperkuat | Pakai bukti 3.3 dan 3.5 |

---

## 5. Kurasi data dan rancangan

### 5.1 File kerja

Pakai **`BTS1_BTS2_fields_preserved.csv`** sebagai file kerja utama. Isinya sama dengan `Combined.csv`, ditambah kolom mentah untuk audit dan pengelompokan.

| Peran kolom | Kolom |
|---|---|
| **Fitur model (F2, 46)** | Sama dengan dokumen elaborasi |
| **Target** | `Label` (biner), `Attack Type` (9 kelas) |
| **Meta, hanya untuk pembagian dan analisis** | `bs` (dari indeks yang kembali ke nol), `flow_id` (5-tuple), `Cause`, `StartTime`, `SrcAddr`, `DstAddr` |
| **Dilarang** | Indeks, `Seq`, `Offset`, `Rank`, `IdleTime`, IP, port, `sIpId`, `dIpId`, `Attack Tool` |

### 5.2 Versi data

| Kode | Versi | Baris | Aturan | Perubahan |
|---|---|---:|---|---|
| **A** | Asli | 1.215.890 | — | Tetap |
| **B** | Tanpa grup A | 934.361 | Buang baris BS1 dengan `Label = Benign` **dan** `DstAddr = 10.41.150.68` | **Aturan lebih sederhana** dan bisa diperiksa langsung |
| **C** | B setelah deduplikasi pola | 374.947 | Tetap | Tetap |
| **S1** | Grup A diberi label UDP Flood | 1.215.890 | Tetap | Secara semantik, ini label yang **benar dari sudut pandang BS1** (paketnya memang serangan). Tetapi untuk uji antar-BS, paket yang sama akan ada di data latih dan tes |
| **S2** | Tanpa grup A dan B | 652.832 | Tetap | Tetap |

### 5.3 Pemangkasan lingkup

Lingkup di dokumen elaborasi terlalu besar untuk UAS. Usulan:

| Prioritas | Eksperimen |
|---|---|
| **Inti** | E1 (kebocoran `Seq`/`Offset`), E3 revisi (unit evaluasi), E4 (antar-BS dua arah + pola baru), E5 (TTL), E8 (S1/S2), E10 baru (sisi sumber dan tujuan) |
| **Tambahan jika sempat** | E7 (efisiensi), E6/F4 (fitur testbed), E11 baru (urutan waktu) |
| **Dibuang** | Logistic Regression (cukup tebakan mayoritas + 3 model pohon); 5 seed untuk semua kombinasi (pakai 3 seed untuk inti) |

---

## 6. Pengembangan ide

### 6.1 Judul dan pesan utama

**Judul yang diusulkan:**
*Akurasi 99% yang Menyesatkan: Audit Forensik Label, Struktur Record, dan Jalan Pintas pada Sistem Deteksi Intrusi 5G (5G-NIDD)*

**Pesan utama:** pada 5G-NIDD, skor yang dilaporkan dipengaruhi oleh tiga hal yang tidak berhubungan dengan kemampuan mendeteksi serangan:

1. **Label yang salah**, yang sekarang bisa dibuktikan pada tingkat paket.
2. **Unit evaluasi yang keliru**: baris bukan flow, sehingga data latih dan tes berbagi flow yang sama.
3. **Jalan pintas** seperti TTL, yang hanya terlihat pada uji antar-base-station.

Penelitian ini mengukur ketiganya, lalu memberi cara evaluasi yang lebih jujur bagi pengelola jaringan.

### 6.2 Pertanyaan penelitian (revisi)

| Kode | Pertanyaan | Perubahan |
|---|---|---|
| **RQ1** | Seberapa besar kebocoran dari penanda posisi (`Seq`, `Offset`) terhadap skor? | Tetap |
| **RQ2** | Bagaimana label salah (grup A) dibuktikan dari data mentah, dan seberapa besar dampaknya terhadap batas akurasi dan hasil antar-BS? | Diperkuat dengan bukti tingkat paket |
| **RQ3** | Seberapa besar skor berubah jika unit evaluasi diganti dari baris ke pola dan ke flow? | **Baru**, dari temuan 3.8 |
| **RQ4** | Seberapa baik model dari satu base station bekerja di base station lain, dan fitur apa (TTL, sisi tujuan) yang membuatnya gagal? | Menggabungkan RQ3 dan RQ4 lama, ditambah uji sumber vs tujuan |
| **RQ5** | Berapa fitur minimum yang tetap menjaga recall setiap serangan dan FPR antar-BS? | Tetap, tetapi diuji antar-BS |

### 6.3 Hipotesis tambahan

| Kode | Hipotesis | Bukti awal |
|---|---|---|
| **H6** | Pembagian acak menaikkan skor karena data latih dan tes berbagi flow yang sama | 88,26% baris tes berbagi flow dengan data latih |
| **H7** | Model tidak bergantung pada sidik jari server target | Didukung oleh uji awal: fitur sisi sumber ≈ 46 fitur; fitur sisi tujuan saja FPR ≈ 74% |
| **H8** | TTL menjadi jalan pintas pada model biner **dan** 9 kelas | Didukung oleh uji awal: 2.871 SYN Flood lolos di kedua jenis model |

### 6.4 Matriks eksperimen (revisi)

| Kode | Eksperimen | Data | Fitur | Pembagian | RQ |
|---|---|---|---|---|---|
| **E1** | Kebocoran posisi | A | F0 | P1 | RQ1 |
| **E3** | **Unit evaluasi**: acak vs per pola vs per flow | A, B, C | F2 | P1, P2-pola, **P2-flow** | RQ2, RQ3 |
| **E4** | Antar-BS dua arah + pola baru | A, B | F1, F2 | P3a, P3b, P4 | RQ1, RQ2, RQ4 |
| **E5** | TTL dan hop, biner dan 9 kelas | B | F2, F3 | P3, P4 | RQ4 |
| **E8** | Sensitivitas label | S1, S2 | F2 | P1–P4 | RQ2 |
| **E10** | **Sisi sumber vs sisi tujuan** | B | F2, F-src, F-dst | P1, P3 | RQ4 |
| E7 | Efisiensi (tambahan) | B, C | F5 | P2-flow, P3 | RQ5 |
| E11 | **Urutan waktu di dalam sesi** (tambahan) | B | F2 | Latih di menit awal, uji di menit akhir | RQ4 |

**P2-flow:** `StratifiedGroupKFold` dengan grup `flow_id`. Karena ICMP Flood hanya punya 2 flow, kelas ini **tidak bisa dievaluasi dengan P2-flow**. Laporkan ICMP Flood terpisah, dan laporkan macro-F1 dengan dan tanpa ICMP Flood.

**Laporan per flow (tambahan untuk E3 dan E4):** selain metrik per baris, gabungkan prediksi per flow dengan suara terbanyak, lalu hitung recall dan FPR per flow. Dari sisi operasional, ini lebih dekat dengan cara admin melihat alarm.

### 6.5 Sudut pandang manajemen jaringan

| Aspek | Usulan |
|---|---|
| **Alarm palsu** | Terjemahkan FPR menjadi jumlah alarm. Data B berisi sekitar 196.000 record Benign dalam sekitar 8 jam, atau kira-kira 24.500 record per jam. FPR 0,128% berarti sekitar 31 alarm palsu per jam; FPR 0,002% kurang dari 1 per jam. Hitung ulang per flow pada hasil akhir |
| **Serangan lolos** | Laporkan detection rate **per jenis serangan**, karena satu jenis (SYN Flood TTL 64) bisa lolos sementara rata-ratanya tetap 99% |
| **Pemakaian di lokasi baru** | Uji antar-BS adalah simulasi paling dekat dengan memasang model di base station lain. Rekomendasikan validasi lokal sebelum model dipakai |
| **Model dua tahap** | Tahap 1 deteksi biner tanpa TTL/hop (tidak ada SYN Flood yang lolos di uji awal), tahap 2 klasifikasi jenis dengan TTL (membantu UDP Scan vs UDP Flood). Masih usulan, perlu diuji |
| **Desain pengumpulan data** | Rekomendasi untuk pembuat dataset: label berbasis IP/waktu harus memperhitungkan trafik yang terekam di lebih dari satu titik capture, dan server target sebaiknya juga menerima trafik normal |

### 6.6 Struktur laporan (penyesuaian)

| Bagian laporan | Isi baru |
|---|---|
| Methods | Tambahkan "Verifikasi data resmi" (Bagian 2 dan 3.2–3.3 dokumen ini) dan aturan label (3.5) |
| Results | Urutan: audit data → unit evaluasi → antar-BS → TTL → sumber vs tujuan → efisiensi |
| Discussion | Tiga sumber skor menyesatkan (6.1), implikasi operasional (6.5), keterbatasan sampel (3.8) |

---

## 7. Apakah perlu menambah data?

### 7.1 Keputusan

| Kebutuhan | Perlu? | Alasan |
|---|:---:|---|
| `fields_preserved` dan CSV per serangan resmi | ✅ **Sudah diunduh, wajib dipakai** | Membuktikan segmen = BS, asal salinan, struktur flow, dan aturan label |
| PCAP BS1/BS2 (sekitar 3,9 GB tanpa GTP, 3,9 GB asli) | ⬜ Opsional | Hanya untuk menjelaskan **kenapa** capture BS1 berisi trafik BS2, atau untuk ekstraksi ulang fitur dengan alat lain. Klaim utama sudah terbukti tanpa PCAP |
| `BTS_1`, `BTS_2`, `Encoded`, file Argus | ❌ Tidak | Redundan dengan file yang sudah ada |
| Dataset tambahan untuk memperbanyak sampel | ❌ Tidak untuk inti | Lihat 7.2 |
| Data sintetis (SMOTE dan sejenisnya) | ❌ Tidak | Kombinasi fitur jaringan bisa tidak realistis, dan tidak menambah keragaman flow |

### 7.2 Kenapa tidak perlu menambah data untuk inti penelitian

1. **Masalah utama penelitian ini adalah kualitas dan cara evaluasi, bukan jumlah.** Data B masih punya 934.361 baris dan lebih dari 230.000 flow.
2. **Kekurangan yang ada tidak bisa ditutup dengan menambah baris.** ICMP Flood hanya 2 sesi dan Benign didominasi satu aliran. Masalah ini berasal dari desain pengambilan data, bukan dari kurangnya baris. Sikap yang tepat adalah **melaporkannya sebagai keterbatasan** dan mengevaluasi per flow.
3. **Dataset 5G lain tidak bisa langsung digabung.** NetsLab-5GORAN-IDD memakai flow Zeek, sedangkan 5GC PFCP dan 5GAD-2022 berisi serangan ke core 5G. Menggabungkannya berarti melakukan **studi lintas dataset**, yang butuh ekstraksi ulang fitur dari PCAP dengan alat yang sama. Itu topik penelitian sendiri.

### 7.3 Kalau ada waktu lebih (pekerjaan lanjutan)

| Opsi | Kegunaan | Biaya |
|---|---|---|
| Unduh PCAP tanpa GTP (3,9 GB), jalankan Argus atau CICFlowMeter | Menjelaskan mekanisme duplikasi dan menguji apakah temuan bergantung pada alat ekstraksi | Unduhan sekitar 3,9 GB (lambat dari Etsin, sekitar 15 KB/s per koneksi saat diuji), perlu WSL atau Linux |
| Uji lintas dataset dengan NetsLab-5GORAN-IDD | Generalisasi ke testbed 5G lain | Perlu PCAP dan ekstraksi fitur yang sama; lebih cocok untuk penelitian lanjutan |

---

## 8. Yang belum terverifikasi

| Hal | Status |
|---|---|
| Mekanisme teknis kenapa trafik penyerang BS2 terekam di BS1 | Belum diketahui; butuh PCAP atau keterangan pembuat dataset |
| Penyebab selisih recall SYN Flood (71,06% vs 11,2%) dengan 46 fitur | Belum diketahui; jalankan ulang skrip asli |
| Uji sumber vs tujuan (3.7) | Satu seed, tanpa tuning; perlu diulang dengan setelan akhir |
| Isi `BTS_1.csv`/`BTS_2.csv` | Tidak diunduh; diasumsikan sama dengan gabungan CSV per serangan, sesuai README |
| Penamaan blok "hanya Benign" sebagai sesi SSH | Dari nama file resmi (`SSH1.csv`, `SSH2.csv`); isi sesinya belum diperiksa lebih jauh |

---

## 9. Lampiran: cara mengulang

### 9.1 Struktur folder

```text
UAS/
├── data/5gnidd_resmi/
│   ├── raw/            paket unduhan dari Etsin (zip)
│   └── extract/        Combined.csv, BTS1_BTS2_fields_preserved.csv,
│                       BS1_each_attack_csv/, BS2_each_attack_csv/, readme/
└── audit_resmi_5gnidd/
    ├── 00_unduh_paket_etsin.sh
    ├── 01_audit_combined.py
    ├── 02_cek_segmen_dan_salinan.py
    ├── 03_audit_csv_mentah.py
    ├── 04_pilot_sumber_vs_tujuan.py
    ├── 05_struktur_flow_dan_ttl.py
    ├── grupA_idx.npy   indeks 281.529 baris grup A (mulai dari 0)
    └── log/            hasil setiap skrip
```

### 9.2 Perintah

Jalankan dari folder `audit_resmi_5gnidd`. Flag `-P` mencegah folder skrip ikut masuk ke `sys.path`.

```powershell
python -P 01_audit_combined.py "..\data\5gnidd_resmi\extract\Combined.csv"
```

```powershell
python -P 02_cek_segmen_dan_salinan.py "..\data\5gnidd_resmi\extract"
```

```powershell
python -P 03_audit_csv_mentah.py "..\data\5gnidd_resmi\extract"
```

```powershell
python -P 04_pilot_sumber_vs_tujuan.py "..\data\5gnidd_resmi\extract\Combined.csv" grupA_idx.npy
```

```powershell
python -P 05_struktur_flow_dan_ttl.py "..\data\5gnidd_resmi\extract\BTS1_BTS2_fields_preserved.csv" grupA_idx.npy
```

`01_audit_combined.py` menulis `grupA_idx.npy` di folder tempat skrip dijalankan.

**Lingkungan:** Windows 11, Python 3.13.7, pandas 2.3.2, NumPy 2.2.6, scikit-learn 1.7.1, XGBoost 3.0.5.

### 9.3 Unduh ulang data resmi

Unduhan per file dari Etsin gagal (HTTP 500), jadi skrip memakai paket yang sudah dibuat server. Pakai **Git Bash**:

```bash
bash 00_unduh_paket_etsin.sh pkg_fields_preserved.zip 9d13ef28-2ca7-44b0-9950-225359afac65_w0m37vqp.zip 44722604
```

Nama paket lain: `_xt4_p48l.zip` (Combined, 26.837.177 byte), `_y8kia9x1.zip` (CSV per serangan BS1+BS2, 41.165.956 byte), dan `__f273x5o.zip` (README, 137.049 byte). Server tidak mendukung lanjut unduh (*resume*), jadi file yang terputus harus diunduh ulang dari awal.
