# Elaborasi Topik 2: Keandalan IDS 5G Berbasis Machine Learning

> **Judul yang diusulkan**
> *Audit Kebocoran Fitur dan Konsistensi Label serta Evaluasi Antarsegmen pada Sistem Deteksi Intrusi 5G Berbasis Machine Learning*

| Keterangan | Isi |
|---|---|
| **Mata kuliah** | Manajemen Jaringan (UAS) |
| **Dataset** | 5G-NIDD, file `Combined.csv` |
| **Tugas ML** | Klasifikasi biner (benign/malicious) dan klasifikasi 9 kelas |
| **Status** | Rancangan penelitian dan hasil uji awal (30 November 2026); diperbarui dengan audit data resmi (1 Desember 2026) |

> ⚠️ **Semua hasil model di dokumen ini adalah uji awal** dengan satu *seed* (42), tanpa *tuning*. Angkanya dipakai untuk menentukan arah penelitian, **bukan sebagai hasil akhir laporan**. Statistik dataset (jumlah baris, kelas, duplikat) dihitung dari seluruh file.

> 🔎 **Pembaruan 1 Desember 2026:** data resmi 5G-NIDD dari Etsin sudah diunduh dan diaudit. Rincian, skrip, dan log ada di [Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md](Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md) dan folder [`audit_resmi_5gnidd/`](audit_resmi_5gnidd/). Bagian yang berubah ditandai **[Pembaruan]**.

## Daftar isi

1. [Ringkasan](#1-ringkasan)
2. [Latar belakang](#2-latar-belakang)
3. [Rumusan masalah dan tujuan](#3-rumusan-masalah-dan-tujuan)
4. [Penelitian terkait dan posisi penelitian](#4-penelitian-terkait-dan-posisi-penelitian)
5. [Asal dan proses pembuatan dataset](#5-asal-dan-proses-pembuatan-dataset)
6. [Karakteristik dataset](#6-karakteristik-dataset)
7. [Hasil audit dataset](#7-hasil-audit-dataset)
8. [Metode penelitian](#8-metode-penelitian)
9. [Hasil uji awal](#9-hasil-uji-awal)
10. [Pembahasan awal](#10-pembahasan-awal)
11. [Keterbatasan](#11-keterbatasan)
12. [Rencana pengerjaan](#12-rencana-pengerjaan)
13. [Kemungkinan pertanyaan dosen](#13-kemungkinan-pertanyaan-dosen)
14. [Glosarium](#14-glosarium)
15. [Referensi](#15-referensi)
16. [Lampiran: cara mengulang uji awal](#16-lampiran-cara-mengulang-uji-awal)

---

## 1. Ringkasan

Intrusion Detection System (IDS) memantau trafik jaringan dan menandai aktivitas yang mencurigakan. Pada dataset 5G-NIDD, model ML bisa mencapai akurasi sekitar 99,9%. Penelitian ini bertanya: **apakah model benar-benar mengenali serangan, atau memanfaatkan masalah di dataset?**

Ada lima temuan awal:

| No. | Temuan | Bukti utama |
|---|---|---|
| 1 | **`Seq` dan `Offset` membocorkan informasi** | Decision Tree yang hanya memakai dua kolom ini mencapai akurasi 97,99% untuk 9 kelas |
| 2 | **Ada data yang hampir sama persis dengan label berbeda** | 281.529 baris Benign di segmen 1 berpasangan, dengan urutan yang sama, dengan 281.529 baris UDP Flood di segmen 2 |
| 3 | **Masalah label merusak uji antarsegmen** | Di data asli, recall UDP Flood dari segmen 1 ke segmen 2 adalah 0%. Di arah sebaliknya, FPR-nya 69,18% |
| 4 | **Membersihkan salinan mengubah kesimpulan** | Tanpa `Seq` dan `Offset`, akurasi XGBoost 9 kelas dengan pembagian acak berubah dari 76,19% menjadi 99,70% |
| 5 | **TTL punya dua efek** | TTL membantu membedakan UDP Scan dari UDP Flood, tetapi membuat 2.871 SYN Flood lolos pada satu uji biner antarsegmen |

**Gagasan utamanya:** skor rendah setelah `Seq` dan `Offset` dibuang tidak selalu berarti fitur trafiknya buruk. Pada dataset ini, sebagian besar penurunannya terkait **data hampir identik yang diberi label berbeda**. Setelah masalah itu ditangani, model masih perlu diuji di segmen lain karena kelemahan seperti ketergantungan pada TTL tidak terlihat di pembagian acak.

**Yang tidak diklaim:** penelitian ini bukan yang pertama membahas `Seq` dan `Offset`, dan bukan yang pertama melaporkan masalah 281.529 baris. Posisinya dijelaskan di [Bagian 4](#4-penelitian-terkait-dan-posisi-penelitian).

**[Pembaruan] Hasil audit data resmi (1 Desember 2026):**

| No. | Temuan | Bukti utama |
|---|---|---|
| 6 | **Segmen 1 = BS1, segmen 2 = BS2** | Jumlah baris dan Benign di 20 file per serangan resmi sama persis dengan 20 blok |
| 7 | **Grup A adalah paket UDP Flood BS2 yang juga terekam di BS1** | Waktu, IP sumber `10.155.15.7` (penyerang BS2), port acak, dan IP-ID identik di 281.529 pasangan |
| 8 | **Label ditentukan dari IP** | Serangan = flow dari IP penyerang BS tersebut ke server `10.41.150.68`. Server ini tidak pernah menerima Benign selain grup A |
| 9 | **Satu flow menjadi banyak baris** | 55% baris adalah record `Status` Argus; 88,26% baris tes acak berbagi flow 5-tuple dengan data latih |
| 10 | **Sampel efektif kecil** | ICMP Flood hanya 1 flow per BS; 57% Benign per BS berasal dari satu aliran UDP |
| 11 | **TTL juga berpengaruh di model 9 kelas** | 2.871 SYN Flood lolos sebagai Benign saat model dilatih di BS2 dan diuji di BS1 |

Semua angka audit lama (batas akurasi, jumlah salinan, deduplikasi) **tereproduksi persis** dari file resmi.

---

## 2. Latar belakang

### 2.1 Kenapa 5G?

5G dirancang dengan perlindungan yang lebih baik daripada generasi sebelumnya, misalnya dukungan untuk menyembunyikan identitas pelanggan dan peningkatan perlindungan integritas data. Penerapannya bergantung pada arsitektur dan konfigurasi operator. Acuan utamanya adalah 3GPP TS 33.501 [12].

Namun, autentikasi dan enkripsi tidak otomatis menjawab pertanyaan: **apakah perangkat yang sudah terhubung sedang menyerang?** Perangkat pelanggan yang sah tetap bisa terinfeksi *malware*, lalu dipakai untuk DoS atau *port scan*. Karena itu, IDS **melengkapi** keamanan bawaan 5G, bukan menggantikannya.

| Karakteristik 5G | Manfaat | Tantangan keamanan |
|---|---|---|
| Banyak perangkat | Mendukung IoT dalam skala besar | Perangkat yang lemah bisa menjadi bagian dari botnet |
| Kapasitas tinggi | Transfer data lebih cepat | Perangkat yang terinfeksi dapat mengirim trafik lebih besar |
| Edge computing (MEC) | Server lebih dekat dengan pengguna | Titik yang harus dilindungi lebih tersebar |
| Banyak komponen berbasis software | Lebih fleksibel | Risiko bug dan salah konfigurasi |

> Tabel di atas menjelaskan konteks 5G secara umum. **Tidak semua risikonya diuji di dataset ini.**

### 2.2 Apa yang sebenarnya diserang?

| Jenis serangan | Contoh | Ada di 5G-NIDD? |
|---|---|:---:|
| **Ke sistem 5G** | Serangan sinyal radio, *signalling*, atau core network | ❌ |
| **Lewat jaringan 5G** | DoS dan *port scan* ke server | ✅ |

```text
Penyerang           Modem 5G           Pico base station          Server target
(Raspberry Pi 4) -> (Huawei)  -- 5G -> (Nokia)            -> ... -> (Ubuntu di MEC)
                                            |
                                            +-- trafik direkam di dua base station
```

DoS dan *port scan* **bukan serangan khusus 5G**. Dataset ini tetap relevan karena trafiknya direkam di jaringan uji 5G yang berfungsi, dengan penyerang yang terhubung lewat 5G dan target di MEC [1]. Istilah yang tepat adalah **IDS untuk trafik yang melewati jaringan 5G**, bukan **deteksi semua serangan terhadap 5G**.

### 2.3 Masalah yang ingin diselesaikan

**Masalah keamanan.** Dataset ini berisi 1.215.890 flow dari sekitar 8 jam perekaman. Trafik sebanyak itu sulit diperiksa satu per satu, sehingga ML dapat membantu mengenali polanya.

**Masalah penelitian.** Model yang terlihat bagus saat diuji belum tentu dapat diandalkan:

```text
Skor uji sangat tinggi
        |
        +-- Karena mengenali perilaku serangan?     -> ini yang diharapkan
        +-- Karena mengenali posisi data di file?   -> kebocoran fitur
        +-- Karena data latih dan tes sangat mirip? -> duplikasi
        +-- Karena mengenali ciri tool/testbed?     -> jalan pintas
```

IDS yang dievaluasi dengan cara yang keliru dapat menimbulkan dua risiko:

- **False negative:** serangan dianggap normal, sehingga target tidak terlindungi.
- **False positive:** trafik normal dianggap serangan. Admin bisa kewalahan, dan pengguna sah bisa ikut terblokir jika responsnya otomatis.

### 2.4 Hubungan dengan Manajemen Jaringan

| Aspek | Hubungannya dengan penelitian |
|---|---|
| **Manajemen keamanan** | Mendeteksi DoS dan *port scan* dari data flow |
| **Manajemen gangguan** | Membantu mengenali serangan yang dapat mengganggu layanan |
| **Manajemen performa** | Mengukur alarm palsu, waktu prediksi, dan ukuran model |
| **Pemantauan jaringan** | Memakai ringkasan flow dari Argus, bukan isi paket |

---

## 3. Rumusan masalah dan tujuan

### 3.1 Pertanyaan penelitian

- **RQ1 - Kebocoran fitur:** Seberapa besar pengaruh `Seq` dan `Offset` terhadap performa model?
- **RQ2 - Kualitas data:** Bagaimana label yang bertentangan dan pola duplikat memengaruhi performa dan batas akurasi?
- **RQ3 - Generalisasi:** Seberapa baik model yang dilatih di satu segmen bekerja di segmen lain?
- **RQ4 - Ketergantungan fitur:** Bagaimana pengaruh TTL dan fitur lain yang mungkin membawa ciri tool atau testbed?
- **RQ5 - Efisiensi:** Seberapa sedikit fitur yang bisa dipakai tanpa menurunkan recall kelas penting dan menaikkan FPR?
- **RQ6 - Unit evaluasi [Pembaruan]:** Seberapa besar skor berubah jika data dibagi per baris, per pola fitur, atau per flow 5-tuple?

RQ4 juga mencakup **fitur sisi tujuan**, karena server target tidak pernah menerima trafik Benign ([Bagian 7.7](#77-fitur-lain-yang-perlu-diuji)).

### 3.2 Tujuan

1. Mengaudit fitur, duplikasi, dan konsistensi label secara terukur dan dapat diulang.
2. Membandingkan model di data asli dan data yang sudah dibersihkan.
3. Membandingkan pembagian acak, pembagian per pola, dan uji antarsegmen dua arah.
4. Menjelaskan kesalahan model, terutama pada SYN Flood dan UDP Scan.
5. Menilai performa deteksi bersama waktu prediksi dan ukuran model.

### 3.3 Hipotesis

| Kode | Hipotesis | Status dari uji awal |
|---|---|---|
| **H1** | `Seq` dan `Offset` saja dapat memprediksi banyak label | **Didukung** |
| **H2** | Label yang bertentangan menurunkan performa dan batas akurasi model tanpa `Seq` dan `Offset` | **Didukung** |
| **H3** | Performa turun pada uji antarsegmen | **Bergantung pada versi data, arah, dan kelas** |
| **H4** | TTL dapat menjadi jalan pintas yang kurang stabil | **Didukung pada SYN Flood arah BS2 → BS1, biner dan 9 kelas** [Pembaruan] |
| **H5** | Fitur dapat dikurangi tanpa penurunan besar | **Sebagian didukung**; perlu diuji antarsegmen |
| **H6** | Pembagian acak menaikkan skor karena data latih dan tes berbagi flow yang sama | **Baru**; 88,26% baris tes acak berbagi flow dengan data latih |
| **H7** | Model tidak bergantung pada sidik jari server target | **Baru**; didukung uji awal: fitur sisi sumber saja ≈ 46 fitur |

"Didukung" berarti sesuai dengan uji awal, **belum terbukti secara umum**.

### 3.4 Kontribusi yang diusulkan

1. **Audit yang dapat diulang dari `Combined.csv`:** mencocokkan salinan baris demi baris dan menghitung batas akurasi dari pola fitur yang bertentangan.
2. **Evaluasi 9 kelas dan biner** dengan dan tanpa salinan yang bermasalah.
3. **Uji antarsegmen dua arah**, termasuk khusus untuk pola yang tidak ada di data latih.
4. **Analisis efek TTL** pada tingkat kelas, bukan hanya akurasi keseluruhan.
5. **Pengurangan fitur** yang mempertimbangkan recall tiap kelas, FPR, waktu prediksi, dan ukuran model.
6. **[Pembaruan] Bukti tingkat paket dari data resmi** untuk asal salinan dan aturan pelabelan, tanpa bergantung pada sumber yang belum melalui *peer review*.
7. **[Pembaruan] Evaluasi per flow**, karena satu flow Argus bisa muncul di banyak baris.

Kontribusinya adalah **gabungan audit dan evaluasinya**. Kebaruannya masih perlu dicek lewat pencarian pustaka yang lebih lengkap.

---

## 4. Penelitian terkait dan posisi penelitian

### 4.1 Penelitian yang paling dekat

| Sumber | Yang dilakukan atau dilaporkan | Hubungan dengan penelitian ini |
|---|---|---|
| **Samarakoon dkk. (2022)** [1] | Membuat 5G-NIDD. Memakai pembagian 70:30, lalu menguji Decision Tree, Random Forest, KNN, Naive Bayes, dan MLP | `Seq` dan `Offset` menempati peringkat 1 dan 2 (biner) serta 4 dan 9 (multikelas) berdasarkan ANOVA |
| **Abraheem dkk. (2026)** [3] | Menguji klasifikasi **biner** dengan pembagian acak per baris. Tanpa `Seq` dan `Offset`, akurasi Top-10 turun menjadi 71,18% (XGBoost) dan 71,16% (Random Forest) | Sudah membahas pengaruh kedua kolom. Uji antarsesi dan antar-base-station serta klasifikasi multikelas disebut sebagai pekerjaan lanjutan |
| **Proyek GitHub `trungdatrung` (2026)** [4] | Melaporkan 281.529 salinan UDP Flood berlabel Benign. Juga melatih model di BS1 dan mengujinya di BS2 pada data yang sudah dibersihkan | Temuannya sejalan dengan audit kita, dan **[Pembaruan]** sekarang sudah kita buktikan sendiri dari data resmi. Tidak ada publikasi jurnal atau konferensi yang disebutkan di halaman yang diperiksa |
| **Uccello & Nadjm-Tehrani (2026)** [5] | Membandingkan metode penjelasan fitur untuk deteksi intrusi 5G | `Seq` dan `Offset` dilaporkan tetap dipakai. Arti `Offset` yang dilaporkan tampak berbeda dari manual Argus, tetapi bagian itu baru dibaca lewat ringkasan sehingga **perlu dicek langsung sebelum dikutip** |

### 4.2 Hasil yang dilaporkan paper asli

Hasil ini memakai 10 fitur teratas dan merupakan rata-rata dari 10 pengulangan [1]:

| Model | Akurasi biner | Akurasi multikelas |
|---|---:|---:|
| Decision Tree | 99,90% | 99,17% |
| Random Forest | 99,95% | 99,48% |
| MLP | 99,85% | 99,50% |
| Naive Bayes | 96,35% | 40,99% |

Hasil KNN tidak dimasukkan ke tabel ringkas ini.

### 4.3 Landasan metodologi

| Sumber | Relevansi |
|---|---|
| **Sommer & Paxson (2010)** [6] | Tantangan menerapkan ML pada deteksi intrusi |
| **Engelen dkk.** [7] | Contoh audit dataset IDS pada CICIDS2017 |
| **Arp dkk. (2022)** [8] | Kesalahan umum dalam penelitian ML untuk keamanan, termasuk label yang tidak akurat dan korelasi semu |
| **Kapoor & Narayanan (2023)** [9] | Dampak kebocoran data pada penelitian berbasis ML |
| **Flood dkk. (2024)** [10] | Masalah desain dalam dataset IDS, termasuk keragaman data dan label yang tidak jelas |

### 4.4 Celah penelitian

| Aspek | Paper asli [1] | Abraheem dkk. [3] | Proyek GitHub [4] | Usulan kita |
|---|:---:|:---:|:---:|:---:|
| Uji tanpa `Seq` dan `Offset` | Tidak terlihat | ✅ | Tidak dijelaskan | ✅ |
| Klasifikasi 9 kelas | ✅ | ❌ | Tidak terlihat | ✅ |
| Membahas 281.529 salinan | Tidak terlihat | Tidak terlihat | ✅ | ✅ |
| Uji antar-base-station atau antarsegmen | Tidak terlihat | ❌ (pekerjaan lanjutan) | Satu arah: BS1 ke BS2 | ✅ Dua arah |
| Hasil khusus pola yang belum ada di data latih | Tidak terlihat | Tidak terlihat | Tidak terlihat | ✅ |
| Uji fitur TTL per kelas dan antarsegmen | Tidak terlihat | Tidak terlihat | Tidak terlihat | ✅ |
| Bukti asal salinan dari data resmi tingkat paket [Pembaruan] | Tidak terlihat | Tidak terlihat | Disebut memakai *timestamp* dan 5-tuple; kodenya belum diperiksa | ✅ |
| Evaluasi per flow 5-tuple [Pembaruan] | Tidak terlihat | Tidak terlihat | Tidak terlihat | ✅ |

> **"Tidak terlihat" berarti tidak ditemukan di bagian yang diperiksa**, bukan bukti bahwa hal itu tidak dilakukan. Tabel ini wajib dicek lagi dengan membaca semua sumber secara lengkap.

### 4.5 Status pembacaan sumber

| Sumber | Status |
|---|---|
| Paper asli 5G-NIDD [1] | Bagian pengumpulan, pemrosesan, pemilihan fitur, dan hasil utama dibaca; tabel hasil belum dibaca seluruhnya |
| Abraheem dkk. [3] | Dibaca sebagian: abstrak, pendahuluan, audit data, hasil utama, pembahasan, dan sebagian keterbatasan |
| Proyek GitHub [4] | README dan dua laporan dibaca lewat ekstraksi otomatis; kode pembersihannya belum diperiksa |
| Uccello & Nadjm-Tehrani [5] | Sebagian berdasarkan ringkasan otomatis |
| Artikel deskripsi dataset [2] dan landasan metodologi [6]-[10] | Keterangan diperiksa lewat hasil pencarian atau daftar pustaka; isi lengkap belum dibaca |
| Bouke & Abdullah (2024), Patnaik dkk. (2026), Lassoued dkk. (2026) | **Belum dibaca.** Keterangannya baru didapat dari [3]. Akses ke artikel Lassoued dkk. ditolak saat pengecekan |
| Penelitian antar-dataset 5G-NIDD dan NetsLab-5GORAN-IDD | Baru ditemukan lewat hasil pencarian; belum dibaca |
| README resmi 5G-NIDD (Etsin) [Pembaruan] | Dibaca lengkap |

Daftar sumber yang perlu dibaca ada di [Bagian 15.3](#153-sumber-yang-masih-perlu-dibaca).

---

## 5. Asal dan proses pembuatan dataset

### 5.1 Sumber file

| Keterangan | Isi |
|---|---|
| **Dataset** | 5G-NIDD |
| **Sumber resmi** | [IEEE DataPort](https://ieee-dataport.org/documents/5g-nidd-comprehensive-network-intrusion-detection-dataset-generated-over-5g-wireless), DOI [10.21227/xtep-hv36](https://doi.org/10.21227/xtep-hv36) |
| **Tempat download** | [Kaggle, `humera11/5g-nidd-dataset`](https://www.kaggle.com/datasets/humera11/5g-nidd-dataset) |
| **Tanggal akses** | 30 November 2026 |
| **File** | `data/topik2_5gnidd/Combined.csv`, sekitar 275 MB |
| **Sumber resmi tambahan [Pembaruan]** | [Etsin](https://etsin.fairdata.fi/dataset/9d13ef28-2ca7-44b0-9950-225359afac65), DOI [10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361](https://doi.org/10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361), CC BY 4.0, akses terbuka. Diunduh 1 Desember 2026 ke `data/5gnidd_resmi/` |
| **File resmi yang dipakai [Pembaruan]** | `Combined.csv`, `BTS1_BTS2_fields_preserved.csv` (113 kolom), `BS1_each_attack_csv/`, `BS2_each_attack_csv/`, `README.pdf` |
| **Ukuran data** | 1.215.890 baris × 52 kolom |

### 5.2 Bukti kesamaan dengan file resmi

Abraheem dkk. [3] menyatakan bahwa mereka memakai `Combined.csv` dari IEEE DataPort dan mencantumkan SHA-256 file tersebut. Hasilnya **sama persis** dengan file yang kita download dari Kaggle:

```text
fa36f80859585f474504ca69eb951a079b35145537976c86b00aae3aab46ee59
```

Jadi, **file Kaggle kita identik dengan file yang dipakai Abraheem dkk.**

**[Pembaruan]** `Combined.csv` resmi yang diunduh langsung dari Etsin juga punya hash yang sama. Jadi, **file Kaggle terbukti identik dengan file resmi**, tanpa bergantung pada keterangan Abraheem dkk. Paket zip resmi juga cocok dengan SHA-256 dari metadata Etsin.

Hash ini membuktikan kesamaan **isi file**, bukan kebenaran label. Masalah label juga ada di file yang dipakai Abraheem dkk., jadi tidak muncul karena file tersebut diunggah ke Kaggle.

### 5.3 Lingkungan pengambilan data

Berdasarkan paper asli [1]:

| Komponen | Keterangan |
|---|---|
| **Lokasi** | 5G Test Network (5GTN), University of Oulu, Finlandia |
| **Arsitektur** | 5G Non-Standalone (NSA), opsi 3a |
| **Base station** | Dua Nokia Flexi Zone Indoor Pico |
| **Penyerang** | Raspberry Pi 4 dengan Ubuntu, terhubung lewat modem 5G Huawei |
| **Target** | Server Ubuntu di MEC |
| **Benign** | Perangkat seluler dalam jaringan, dengan trafik HTTP, HTTPS, SSH, dan SFTP |
| **Tanggal** | 26 dan 29 Agustus 2022 |
| **Durasi total** | Sekitar 8 jam |

### 5.4 Jadwal serangan

Setiap sesi DoS direkam selama 30 menit. Masing-masing penyerang aktif selama 10 menit, termasuk **5 menit saat keduanya menyerang bersamaan**.

| Serangan | Tanggal | Perekaman | Penyerang BS1 | Penyerang BS2 |
|---|---|---|---|---|
| ICMP Flood | 26/08/2022 | 14.45-15.15 | 14.50-15.00 | 14.55-15.05 |
| **UDP Flood** | 26/08/2022 | 15.50-16.20 | **15.55-16.05** | **16.00-16.10** |
| SYN Flood | 29/08/2022 | 10.30-11.00 | 10.35-10.45 | 10.40-10.50 |
| HTTP Flood | 29/08/2022 | 13.15-13.45 | 13.20-13.30 | 13.25-13.35 |
| Slowloris | 29/08/2022 | 14.10-14.40 | 14.15-14.25 | 14.20-14.30 |
| Torshammer | 29/08/2022 | 14.45-15.15 (a) | 14.50-15.00 | 14.55-15.05 |

Jadwal *port scan* pada 26 Agustus 2022: SYN Scan 12.20-12.30, TCP Connect Scan 12.45-12.55, dan UDP Scan 14.45-15.15 (b).

- **(a)** Paper menulis akhir sesi sebagai "3.15am". Berdasarkan jadwal lainnya, ini kemungkinan salah ketik.
- **(b)** Paper menyebut sesi *port scan* berlangsung 10 menit, tetapi jadwal UDP Scan tertulis 30 menit dan sama dengan ICMP Flood. **[Pembaruan]** Di data resmi, UDP Scan muncul di menit :28–:37 (BS1) dan :30–:38 (BS2), yaitu sekitar 10 menit. Jadwal di paper kemungkinan salah ketik. Jam tidak bisa dicek karena kolom waktu hanya menyimpan menit dan detik.
- **[Pembaruan]** Menit serangan lain juga tidak selalu cocok dengan jadwal. Contohnya, burst UDP Flood BS1 ada di menit :58 dan SYN Flood BS1 di :44–:52. Jadwal paper sebaiknya dianggap perkiraan.

### 5.5 Proses pembuatan data

```text
Trafik direkam di dua base station (PCAP)
        |
        v
Lapisan GTP-U dihapus dengan TraceWrangler
        |
        v
Argus mengubah paket menjadi flow (112 fitur)
        |
        v
Data diberi label benign/malicious, jenis serangan, dan tool
        |
        v
Data tiap sesi digabung per base station
        |
        v
Data kedua base station digabung menjadi Combined.csv
```

Menurut paper, IP dan port dikeluarkan saat pemilihan fitur karena dapat mengidentifikasi serangan secara langsung. Paper juga mencantumkan PCAP, file Argus, CSV per sesi, `BTS_X.csv`, `Combined.csv`, dan `Encoded.csv` dalam dataset resmi [1].

`Combined.csv` tidak punya IP, port, *timestamp*, atau penanda base station.

**[Pembaruan]** `BTS1_BTS2_fields_preserved.csv` resmi berisi baris yang sama dengan `Combined.csv` dalam urutan yang sama (semua sel di 52 kolom bersama identik), ditambah 61 kolom mentah. Contohnya `SrcAddr`, `DstAddr`, `Sport`, `Dport`, `StartTime` (format `MM:SS.s`, jamnya hilang), `sIpId`, `Dir`, dan `TcpOpt`. File ini dipakai untuk audit dan pengelompokan flow, **bukan sebagai sumber fitur**. Kolom jitter dan *inter-packet time* kosong semua.

---

## 6. Karakteristik dataset

### 6.1 Arti satu baris

Satu baris mewakili **satu rekaman flow Argus**, yaitu ringkasan komunikasi jaringan. Baris ini bukan satu paket dan bukan satu perangkat. Satu serangan dapat menghasilkan sangat banyak flow.

### 6.2 Distribusi kelas

| Kelas | Tool | Jumlah | Persentase |
|---|---|---:|---:|
| Benign | - | 477.737 | 39,29% |
| UDP Flood | Hping3 | 457.340 | 37,61% |
| HTTP Flood | Goldeneye | 140.812 | 11,58% |
| Slowrate DoS | Slowloris dan Torshammer | 73.124 | 6,01% |
| TCP Connect Scan | Nmap | 20.052 | 1,65% |
| SYN Scan | Nmap | 20.043 | 1,65% |
| UDP Scan | Nmap | 15.906 | 1,31% |
| SYN Flood | Hping3 | 9.721 | 0,80% |
| ICMP Flood | Hping3 | 1.155 | 0,09% |
| **Total** | | **1.215.890** | **100%** |

- **Biner:** 477.737 benign (39,29%) dan 738.153 malicious (60,71%).
- **Multikelas:** Benign sekitar **414 kali lebih banyak** daripada ICMP Flood.
- **Slowrate DoS:** 13.254 flow dari Slowloris dan 59.870 dari Torshammer.

Karena kelasnya tidak seimbang, akurasi tidak boleh menjadi satu-satunya metrik.

**[Pembaruan] Jumlah baris tidak sama dengan jumlah flow.** Argus menulis record `Start` saat flow dimulai dan record `Status` secara berkala selama flow aktif. Pada data tanpa grup A, 54,9% baris adalah record `Status`. Jumlah flow 5-tuple unik per kelas:

| Kelas | Flow unik BS1 | Flow unik BS2 | Catatan |
|---|---:|---:|---|
| Benign | 8.022 | 4.969 | **57% baris** di tiap BS berasal dari satu aliran UDP `10.255.248.200` → server MEC |
| HTTP Flood | 13.892 | 13.575 | |
| **ICMP Flood** | **1** | **1** | Satu sesi ping per BS |
| SYN Flood | 2.632 | 4.924 | |
| SYN Scan | 9.995 | 10.000 | |
| Slowrate DoS | 9.879 | 10.205 | |
| TCP Connect Scan | 10.018 | 10.026 | |
| UDP Flood | 65.305 | 65.508 | |
| UDP Scan | 7.877 | 8.008 | |

Hasil ICMP Flood pada pembagian acak hanya mengukur kemampuan mengenali potongan lain dari sesi yang sama.

### 6.3 Penjelasan serangan

| Kelas | Cara kerja sederhana |
|---|---|
| **UDP Flood** | Mengirim banyak paket UDP ke target |
| **ICMP Flood** | Mengirim banyak permintaan ICMP echo |
| **SYN Flood** | Mengirim banyak permintaan koneksi TCP yang tidak diselesaikan |
| **HTTP Flood** | Mengirim banyak permintaan HTTP ke server web |
| **Slowrate DoS** | Mempertahankan koneksi dengan pengiriman yang sangat lambat |
| **SYN Scan** | Mencari port terbuka menggunakan paket SYN |
| **TCP Connect Scan** | Mencari port terbuka dengan mencoba koneksi TCP penuh |
| **UDP Scan** | Memeriksa port menggunakan paket UDP |

Paper menyebut Hping3 dijalankan dengan opsi `--rand-source`, yaitu IP sumber acak [1]. **[Pembaruan] Data resmi tidak menunjukkan hal itu:** setiap sesi serangan hanya punya **satu IP sumber**, misalnya UDP Flood BS1 dari `10.155.15.4` dan UDP Flood BS2 dari `10.155.15.7`. Kemungkinan, jaringan seluler tidak meneruskan paket dengan IP palsu. IP penyerang juga berganti antarsesi dan muncul sebagai Benign di sesi lain. Karena itu, IP tetap **tidak boleh** dipakai sebagai fitur.

### 6.4 Distribusi protokol

| Protokol | Jumlah | Persentase |
|---|---:|---:|
| UDP | 903.040 | 74,27% |
| TCP | 278.671 | 22,92% |
| ICMP | 29.636 | 2,44% |
| Lainnya (ARP, SCTP, LLDP, LLC, dan IPv6-ICMP) | 4.543 | 0,37% |

Sebanyak **429.851 dari 477.737 flow Benign (89,98%) adalah UDP**. Setelah 281.529 salinan yang ditemukan di [Bagian 7.2](#72-temuan-2-salinan-dengan-label-bertentangan) dibuang, jumlahnya menjadi **148.322 dari 196.208 (75,59%)**.

### 6.5 Median beberapa fitur

| Kelas | Durasi (detik) | Jumlah paket | Jumlah byte |
|---|---:|---:|---:|
| Benign | 0,000 | 1 | 74 |
| UDP Flood | 2,277 | 2 | 84 |
| HTTP Flood | 0,000 | 2 | 132 |
| Slowrate DoS | 3,671 | 8 | 798 |
| SYN Flood | 0,018 | 3 | 166 |
| ICMP Flood | 0,002 | 2 | 84 |
| SYN Scan | 0,000 | 1 | 58 |
| TCP Connect Scan | 0,000 | 1 | 74 |
| UDP Scan | 0,000 | 1 | 42 |

Median dihitung dari **data asli**, jadi median Benign juga dipengaruhi oleh salinan yang dibahas di Bagian 7.2. Durasi nol wajar untuk flow yang hanya berisi satu paket.

### 6.6 Nilai kosong

| Fitur | Kosong | Kemungkinan arti |
|---|---:|---|
| `dVid` | 99,8% | Informasi VLAN tujuan tidak tersedia |
| `sVid` | 90,6% | Informasi VLAN sumber tidak tersedia |
| `DstWin` | 85,4% | Bukan TCP, atau informasi dari tujuan tidak tersedia |
| `DstTCPBase` | 81,1% | Bukan TCP, atau informasi dari tujuan tidak tersedia |
| `SrcWin` | 80,1% | Umumnya bukan TCP; sebagian flow TCP juga kosong |
| `dTtl`, `dHops`, `dTos`, `dDSb` | 77,6% | Umumnya informasi dari arah tujuan tidak tersedia |
| `SrcTCPBase`, `SrcGap`, `DstGap` | 77,1% | Umumnya bukan TCP |

Untuk fitur TCP, semua flow UDP kosong di `SrcWin`, `DstWin`, `SrcTCPBase`, `DstTCPBase`, dan `SrcGap`. Artinya, **nilai kosong juga membawa informasi** tentang protokol atau respons. Mengisi semuanya dengan rata-rata dapat mengaburkan arti tersebut.

### 6.7 Pembagian blok dan segmen

- Nomor indeks kembali ke nol satu kali, sehingga data terbagi menjadi **dua segmen**.
- `Offset` selalu naik di dalam setiap blok dan turun tepat **19 kali**, sehingga terdapat **20 blok**.

| Sesi | Blok segmen 1 | Baris | Benign | Blok segmen 2 | Baris | Benign |
|---|:---:|---:|---:|:---:|---:|---:|
| SYN Scan | 1 | 11.450 | 1.431 | 11 | 11.526 | 1.502 |
| TCP Connect Scan | 2 | 11.645 | 1.623 | 12 | 11.653 | 1.623 |
| UDP Scan | 3 | 10.043 | 2.156 | 13 | 10.305 | 2.286 |
| ICMP Flood | 4 | 18.279 | 17.666 | 14 | 14.452 | 13.910 |
| **UDP Flood** | **5** | **467.717** | **291.906** | **15** | **286.197** | **4.668** |
| SYN Flood | 6 | 44.636 | 39.844 | 16 | 14.108 | 9.179 |
| HTTP Flood | 7 | 93.803 | 17.682 | 17 | 93.650 | 28.959 |
| Slowloris | 8 | 31.015 | 24.808 | 18 | 12.656 | 5.609 |
| Torshammer | 9 | 38.120 | 8.235 | 19 | 31.669 | 1.684 |
| Hanya Benign | 10 | 1.608 | 1.608 | 20 | 1.358 | 1.358 |
| **Total** | | **728.316** | **406.959** | | **487.574** | **70.778** |

Tiap blok berisi **paling banyak satu jenis serangan dan satu tool**. Sembilan sesi serangan di dua segmen menghasilkan 18 blok, sesuai dengan 18 PCAP yang disebut paper. Dua blok lainnya hanya berisi Benign.

**[Pembaruan] Segmen 1 = BS1 dan segmen 2 = BS2 sudah terbukti.** Jumlah baris dan jumlah Benign di setiap file per serangan resmi sama persis dengan blok di atas:

| Blok | File BS1 | Blok | File BS2 |
|:---:|---|:---:|---|
| 1 | `SYNScan1.csv` | 11 | `SYNScan2.csv` |
| 2 | `TCPConnect1.csv` | 12 | `TCPConnect2.csv` |
| 3 | `UDPScan1.csv` | 13 | `UDPScan2.csv` |
| 4 | `ICMPFlood1.csv` | 14 | `ICMPFlood2.csv` |
| 5 | `UDPFlood1.csv` | 15 | `UDPFlood2.csv` |
| 6 | `SYNFlood1.csv` | 16 | `SYNFlood2.csv` |
| 7 | `Goldeneye1.csv` | 17 | `Goldeneye2.csv` |
| 8 | `Slowloris1.csv` | 18 | `Slowloris2.csv` |
| 9 | `Torshammer1.csv` | 19 | `Torshammer2.csv` |
| 10 | `SSH1.csv` | 20 | `SSH2.csv` |

Blok "hanya Benign" adalah sesi **SSH**. Di dokumen ini, istilah **"segmen 1/2"** dan **"BS1/BS2"** sekarang dipakai dengan arti yang sama. Laporan akhir sebaiknya memakai "BS1/BS2".

### 6.8 Kamus kolom

Arti fitur berikut diringkas dari manual klien Argus [11]. Nama di CSV dicocokkan dengan nama field Argus. Arti kolom label berasal dari paper asli.

| Kelompok | Kolom | Arti |
|---|---|---|
| **Indeks** | Kolom pertama tanpa nama | Nomor baris hasil ekspor; bukan fitur |
| **Penanda rekaman** | `Seq` | Nomor urut Argus |
| | `Offset` | Posisi byte rekaman dalam file atau *stream* |
| **Durasi** | `Dur` | Durasi total rekaman |
| | `RunTime` | Total waktu aktif flow |
| | `Mean`, `Sum`, `Min`, `Max` | Rata-rata, jumlah, minimum, dan maksimum durasi dari rekaman yang digabungkan |
| **Protokol dan status** | `Proto` | Protokol transaksi |
| | `State` | Status transaksi |
| | `Cause` | Penyebab rekaman dibuat, misalnya `Start` atau `Status` |
| **TOS dan DSCP** | `sTos`, `dTos` | Nilai byte TOS dari sumber dan tujuan |
| | `sDSb`, `dDSb` | Nilai *differentiated services* dari sumber dan tujuan |
| **TTL dan hop** | `sTtl`, `dTtl` | TTL arah sumber ke tujuan dan sebaliknya |
| | `sHops`, `dHops` | Perkiraan jumlah hop dari sumber dan tujuan |
| **Paket dan byte** | `TotPkts`, `SrcPkts`, `DstPkts` | Jumlah paket total dan per arah |
| | `TotBytes`, `SrcBytes`, `DstBytes` | Jumlah byte total dan per arah |
| | `sMeanPktSz`, `dMeanPktSz` | Rata-rata ukuran paket per arah |
| **Laju** | `Load`, `SrcLoad`, `DstLoad` | Bit per detik total dan per arah |
| | `Rate`, `SrcRate`, `DstRate` | Paket per detik total dan per arah |
| **Kehilangan data** | `Loss`, `SrcLoss`, `DstLoss`, `pLoss` | Jumlah dan persentase paket yang dikirim ulang atau hilang |
| | `SrcGap`, `DstGap` | Byte yang hilang dari aliran data per arah |
| **TCP** | `SrcWin`, `DstWin` | Nilai TCP *window advertisement* |
| | `SrcTCPBase`, `DstTCPBase` | Nomor urut dasar TCP |
| | `TcpRtt` | Waktu pembentukan koneksi, yaitu `SynAck` + `AckDat` |
| | `SynAck` | Waktu antara SYN dan SYN-ACK |
| | `AckDat` | Waktu antara SYN-ACK dan ACK |
| **VLAN** | `sVid`, `dVid` | ID VLAN sumber dan tujuan |
| **Label** | `Label` | Benign atau Malicious |
| | `Attack Type` | Benign atau salah satu dari 8 serangan |
| | `Attack Tool` | Benign atau tool yang dipakai |

**Jumlah kolom:** 1 indeks + 48 atribut Argus + 3 label/tool = 52. Setelah `Seq` dan `Offset` dikeluarkan, tersisa **46 fitur**.

**[Pembaruan]** Kolom tambahan di `BTS1_BTS2_fields_preserved.csv` yang **tidak boleh** dipakai sebagai fitur: `SrcAddr`, `DstAddr`, `Sport`, `Dport` (hampir setara label), `sIpId`, `dIpId` (penanda paket), `Rank` (nomor baris di file), `IdleTime` (17 nilai, praktis satu per file), dan `StartTime`/`LastTime` (penanda waktu sesi). Kolom `Dir`, `Flgs`, `TcpOpt`, dan `sVlan` boleh diuji sebagai tambahan seperti kelompok F4.

---

## 7. Hasil audit dataset

### 7.1 Temuan 1: `Seq` dan `Offset` membocorkan informasi

`Seq` dan `Offset` adalah informasi pencatatan Argus. Tiap blok hanya punya satu jenis serangan, sehingga **posisi data dapat membantu menebak labelnya**.

Uji awal Decision Tree di data asli dengan pembagian acak:

| Fitur | Target | Akurasi | Macro-F1 |
|---|---|---:|---:|
| `Offset` saja | 9 kelas | 38,07% | 0,1491 |
| `Seq` saja | 9 kelas | 60,21% | 0,2105 |
| **`Seq` + `Offset`** | 9 kelas | **97,99%** | 0,8524 |
| **`Seq` + `Offset`** | Biner | **98,48%** | 0,9841 |

Model mencapai **97,99% tanpa informasi protokol, ukuran paket, durasi, atau perilaku koneksi**. Hasil ini menunjukkan bahwa gabungan kedua kolom membawa informasi kuat tentang label. Hasil ini tidak menunjukkan bahwa kedua kolom sengaja dibuat untuk membocorkan label.

**Keputusan:** `Seq` dan `Offset` hanya dipakai untuk eksperimen kebocoran.

**[Pembaruan]** Data mentah resmi punya penanda posisi lain, yaitu `Rank` (nomor baris di setiap file) dan `IdleTime` (praktis satu nilai per file). Keduanya tidak ada di `Combined.csv`, tetapi tetap harus dikeluarkan jika memakai `fields_preserved`.

### 7.2 Temuan 2: salinan dengan label bertentangan

#### Apa yang ditemukan?

| Kelompok | Segmen | Blok | Label | Jumlah |
|---|:---:|:---:|---|---:|
| A | 1 | 5 | **Benign** | **281.529** |
| B | 2 | 15 | **UDP Flood** | **281.529** |

Kelompok B mencakup **semua UDP Flood di segmen 2**. Kedua kelompok dibandingkan sesuai urutan aslinya:

- **281.528 dari 281.529 pasangan (99,9996%)** punya nilai yang sama pada seluruh **46 fitur**.
- Satu pasangan berbeda hanya di `Cause` dan `State`.
- Dari kelompok A, 139.942 baris berdurasi lebih dari nol, sedangkan 141.587 berdurasi nol.
- Nilai `Seq` dan `Offset` selalu berbeda, sehingga masalah ini tidak terlihat jika duplikat dicari dengan memakai semua kolom. Tanpa kolom indeks, pencarian seperti itu hanya menemukan **21 duplikat**.

Jumlahnya setara dengan **58,93% dari seluruh kelas Benign**.

#### Kenapa ini tidak mungkin dianggap pola umum saja?

Pola umum, seperti satu paket UDP berukuran 42 byte, memang bisa muncul berulang. Namun, bukti berikut lebih kuat daripada sekadar kemiripan:

1. Jumlah kedua kelompok sama persis.
2. Hampir semua pasangan cocok **dengan urutan yang sama**.
3. Pada baris berdurasi lebih dari nol, kecocokannya mencakup nilai durasi hingga enam angka desimal. Ada 29.401 nilai durasi unik di antara 139.942 baris.
4. Semuanya berada di dua blok sesi UDP Flood.

#### Apa penyebabnya?

Jadwal paper menunjukkan bahwa kedua penyerang UDP Flood aktif bersamaan pada 16.00-16.05. Penyerang BS2 lalu masih aktif sampai 16.10. Proyek GitHub [4] menyatakan telah memeriksa *timestamp* dan *5-tuple* pada data Argus yang lebih lengkap. Proyek itu menyimpulkan bahwa UDP Flood dari penyerang BS2 juga muncul di data BS1, tetapi diberi label Benign.

**[Pembaruan] Kesimpulan itu sekarang dibuktikan sendiri dari data resmi.** Grup A di `UDPFlood1.csv` dibandingkan baris demi baris dengan grup B di `UDPFlood2.csv`:

| Kolom | Kesamaan berurutan |
|---|---:|
| `StartTime`, `LastTime`, `SrcAddr`, `DstAddr`, `Sport` (65.508 nilai), `Dport`, `sIpId`, `dIpId`, dan semua fitur trafik | **100%** |
| `Cause`, `State` | 99,9996% (1 baris) |
| `Rank`, `Seq`, `Offset`, `IdleTime` (pembukuan record) | 0% |

| Bukti lain | Nilai |
|---|---|
| IP sumber grup A | `10.155.15.7` = penyerang UDP Flood **BS2** |
| IP penyerang UDP Flood BS1 | `10.155.15.4` |
| Menit grup A | :03–:04 (burst utama), sama dengan UDP Flood BS2. Burst penyerang BS1 ada di :58 |
| Apakah flood BS1 juga muncul di BS2? | Tidak; duplikasinya satu arah |
| Flow Benign lain ke server target `10.41.150.68` | **0** di seluruh dataset |

Waktu, port acak, dan IP-ID yang sama di 281.529 baris berarti **paket yang sama persis tercatat di data kedua base station**. Pelabelannya mengikuti aturan "flow dari IP penyerang BS tersebut ke server target". Flood BS2 yang terekam di BS1 berasal dari IP yang bukan penyerang BS1, sehingga diberi label Benign.

Yang **belum** diketahui adalah penyebab teknis kenapa capture BS1 berisi trafik BS2. Untuk itu dibutuhkan PCAP atau keterangan pembuat dataset.

#### Batas akurasi akibat label bertentangan

Jika fitur yang sama punya label berbeda, model yang hanya memakai fitur itu tidak bisa benar untuk semuanya. Batas akurasi pada data dihitung dengan:

$$
\text{Akurasi maksimum} = \frac{1}{N}\sum_{p}\max_c n_{p,c}
$$

- $N$: jumlah semua baris
- $n_{p,c}$: jumlah baris dengan pola fitur $p$ dan kelas $c$

Contohnya, jika satu pola muncul pada 60 baris UDP Flood dan 40 baris Benign, paling banyak 60 baris dapat ditebak dengan benar.

| Data dengan 46 fitur | Target | Baris dengan pola bertentangan | Akurasi maksimum |
|---|---|---:|---:|
| Data asli | Biner | 632.382 (52,01%) | **76,85%** |
| Data asli | 9 kelas | 632.391 (52,01%) | **76,85%** |
| Setelah kelompok A dibuang | Biner | 0 | **100%** |
| Setelah kelompok A dibuang | 9 kelas | 9 | **99,9996%** |

Semua **632.382 baris** yang bertentangan pada klasifikasi biner adalah UDP. Di antaranya, 352.498 baris hanya punya **dua pola satu paket berukuran 42 byte**. Jumlah 632.382 ini mencakup kelompok A, kelompok B, dan UDP Flood dari segmen 1 dengan pola yang sama. Jadi, **jangan menyebut semuanya sebagai salinan**.

Sembilan baris yang tersisa pada klasifikasi 9 kelas terdiri dari 4 SYN Scan, 3 TCP Connect Scan, dan 2 UDP Scan.

> Akurasi maksimum di atas berlaku untuk **seluruh file, fitur yang dipakai, dan prediksi yang selalu sama untuk pola yang sama**. Nilainya bisa sedikit berbeda di data tes. Angka ini juga bukan target performa di dunia nyata.

#### Cara menangani salinan

**Perlakuan utama: buang 281.529 baris Benign di kelompok A.** Pasangan UDP Flood di segmen 2 tetap dipertahankan, sehingga informasi flow-nya tidak hilang. Alasannya:

1. Data cocok satu per satu dan berada di sesi UDP Flood.
2. **[Pembaruan]** Data resmi membuktikan bahwa grup A dan B adalah paket yang sama dari penyerang BS2. Proyek GitHub menghasilkan jumlah yang sama dan cukup dipakai sebagai pembanding.
3. Penghapusan ini didasarkan pada **kecocokan data**, bukan karena model salah memprediksinya.
4. **[Pembaruan]** Tanpa membuang grup A, **paket yang sama ada di data latih dan data tes** pada uji antar-BS.

**[Pembaruan] Aturan penghapusan yang lebih sederhana:** buang baris BS1 dengan `Label = Benign` **dan** `DstAddr = 10.41.150.68` (memakai `fields_preserved`). Hasilnya tepat 281.529 baris yang sama.

Label yang "benar" untuk grup A bergantung pada sudut pandang. Dari sisi BS1, paket itu memang serangan, sehingga S1 benar secara semantik. Tetapi pada uji antar-BS, S1 menempatkan paket yang sama di kedua sisi. Karena itu, perlakuan lain tetap harus diuji:

| Perlakuan | Tindakan | Tujuan |
|---|---|---|
| **Utama** | Buang kelompok A | Menghapus salinan, mempertahankan satu rekaman |
| **Sensitivitas 1** | Ubah label kelompok A menjadi UDP Flood | Menguji jika kedua rekaman memang harus dihitung sebagai serangan |
| **Sensitivitas 2** | Buang kelompok A dan B | Menguji jika label yang benar tidak dapat ditentukan |

Sensitivitas 2 membuang semua UDP Flood dari segmen 2, sehingga recall kelas itu tidak dapat dihitung saat segmen 2 menjadi data tes. **Kedua uji sensitivitas belum dijalankan.**

### 7.3 Temuan 3: banyak pola fitur berulang

Sebuah baris disebut **berlebih** jika baris sebelumnya punya 46 fitur dan jenis serangan yang sama.

| Versi data | Jumlah baris | Baris berlebih | Persentase |
|---|---:|---:|---:|
| Data asli | 1.215.890 | 807.235 | 66,39% |
| Setelah kelompok A dibuang | 934.361 | 559.414 | 59,87% |
| Setelah baris berlebih dibuang | 374.947 | 0 | 0% |

Pada pembagian acak data asli, **73,15% baris tes punya pola fitur yang juga ada di data latih**.

Tidak semua baris berlebih adalah data yang salah. Serangan flood memang menghasilkan banyak flow serupa, dan `Combined.csv` tidak punya *timestamp* untuk membedakan semuanya. Karena itu, hasil akan dilaporkan **dengan dan tanpa deduplikasi**.

**[Pembaruan]** Sebagian besar pengulangan berasal dari **struktur record Argus**: satu flow panjang menghasilkan banyak record `Status`. Pada pembagian acak 70:30 data B, **88,26% baris tes punya flow 5-tuple yang juga ada di data latih**:

| Kelas | Baris tes yang flow-nya ada di data latih |
|---|---:|
| ICMP Flood | 100% |
| HTTP Flood | 98,5% |
| Slowrate DoS | 97,4% |
| Benign | 95,3% |
| UDP Flood | 92,6% |
| SYN Flood | 30,7% |
| SYN Scan, TCP Connect Scan, UDP Scan | 0,1–0,4% |

Pembagian per pola 46 fitur tidak cukup, karena record dari flow yang sama bisa punya nilai fitur berbeda. Karena itu, ditambahkan pembagian **per flow** (P2-flow di [Bagian 8.5](#85-pembagian-data)).

Distribusi 374.947 baris setelah deduplikasi:

| Kelas | Jumlah |
|---|---:|
| HTTP Flood | 140.809 |
| UDP Flood | 76.179 |
| Slowrate DoS | 73.001 |
| Benign | 52.896 |
| TCP Connect Scan | 20.050 |
| SYN Flood | 9.721 |
| SYN Scan | 1.342 |
| ICMP Flood | 619 |
| **UDP Scan** | **330** |

Deduplikasi membuat SYN Scan dan UDP Scan **jauh lebih sedikit**, sehingga hasil kedua kelas menjadi kurang stabil.

### 7.4 Temuan 4: sebagian pola muncul di kedua segmen

Setelah kelompok A dibuang, sebagian baris tes masih punya pola yang sama dengan segmen lainnya:

| Kelas | Baris segmen 2 dengan pola di segmen 1 | Baris segmen 1 dengan pola di segmen 2 |
|---|---:|---:|
| UDP Scan | 98,2% | 98,3% |
| Benign | 73,7% | 72,3% |
| ICMP Flood | 53,0% | 46,2% |
| UDP Flood | 50,3% | 39,4% |
| Kelas lainnya | 0,0% | 0,0% |
| **Total** | **41,42%** | **37,61%** |

Nilai 0,0% adalah hasil pembulatan satu desimal. Kesamaan pola tidak selalu berarti salinan, terutama pada flow pendek yang dihasilkan oleh tool yang sama. Namun, hasil antarsegmen tetap perlu dipisahkan menjadi:

1. **Semua data tes**, untuk mempertahankan frekuensi flow yang direkam.
2. **Pola baru saja**, yaitu baris tes yang pola 46 fiturnya tidak ada di data latih.

### 7.5 Temuan 5: TTL punya dua efek

#### TTL membantu membedakan UDP Scan dan UDP Flood

| Kelas | Flow dengan satu paket | Pola umum |
|---|---:|---|
| UDP Scan | 15.863 | TTL bervariasi; 15.484 flow berukuran 42 byte |
| UDP Flood | 210.911 | Semua berukuran 42 byte dan punya TTL 63 |

Tanpa empat fitur TTL dan hop, **97,35% UDP Scan punya pola yang sama dengan UDP Flood**. Batas akurasi 9 kelas pada data bersih juga turun menjadi **98,339%**. Data per flow yang tersisa tidak cukup untuk membedakan sebagian besar kedua kelas ini.

#### TTL juga dapat membuat SYN Flood lolos

Sebaran TTL SYN Flood berbeda antarsegmen:

| Segmen | `State` | TTL sumber | Jumlah |
|:---:|---|---:|---:|
| 1 | `REQ` | 63 | 1.385 |
| 1 | `RST` | 63 | 536 |
| 1 | `RST` | **64** | **2.866** |
| 1 | `RST` | **255** | **5** |
| 2 | `RST` | 63 | 4.929 |

Di segmen 2, **semua flow dengan TTL sumber 64 atau 255 adalah Benign**: 11.764 flow dengan TTL 64 dan 3.765 flow dengan TTL 255. Model yang dilatih di segmen ini tidak pernah melihat serangan dengan kedua nilai tersebut. Saat XGBoost biner dilatih di segmen 2 dan diuji di segmen 1:

| Fitur | Serangan lolos | SYN Flood lolos | FPR |
|---|---:|---:|---:|
| 46 fitur | 2.876 | **2.871** | 0,002% |
| Tanpa TTL dan hop (42 fitur) | 228 | **0** | 0,128% |

Semua 2.871 SYN Flood yang lolos punya TTL 64 atau 255. Jumlahnya mencapai **59,91% dari SYN Flood segmen 1**, tetapi **akurasi biner keseluruhan tetap 99,36%**. Tanpa TTL dan hop, jumlah serangan lolos turun, sedangkan FPR naik dari 0,002% menjadi 0,128%. Serangan yang masih lolos adalah 205 Slowrate DoS, 16 UDP Scan, dan 7 HTTP Flood.

**Keputusan:** jangan langsung menyebut TTL sebagai fitur "baik" atau "buruk". Uji dengan dan tanpa TTL, lalu laporkan hasil tiap kelas.

**[Pembaruan]** Data resmi menunjukkan bahwa **semua 4.792 SYN Flood BS1**, termasuk yang ber-TTL 64 dan 255, berasal dari satu IP penyerang (`10.155.15.4`) menuju server target. Jadi, flow ber-TTL 64/255 adalah **serangan asli dengan label yang benar**. Perbedaan TTL kemungkinan berasal dari konfigurasi atau jalur penyerang. Efek TTL ini juga muncul di **model 9 kelas** (lihat 7.6).

### 7.6 Temuan 6: SYN Flood berbeda di kedua segmen

Segmen 1 punya **1.385 SYN Flood berstatus `REQ`**, sedangkan segmen 2 tidak punya. Median flow ini menunjukkan satu paket sumber, 54 byte, dan tanpa paket dari tujuan.

Saat XGBoost 9 kelas dilatih di segmen 2 dan diuji di segmen 1:

| `State` | Benign | SYN Flood | SYN Scan | TCP Connect Scan |
|---|---:|---:|---:|---:|
| `REQ` | 0 | **0** | **911** | **474** |
| `RST` | 2 | **3.405** | 0 | 0 |

Recall SYN Flood menjadi **3.405 ÷ 4.792 = 71,06%**. Semua flow `REQ` salah dikenali sebagai *port scan*, tetapi **tetap dikenali sebagai serangan**.

Ini berbeda dari temuan TTL:

| Model | Kesalahan utama | Dampak |
|---|---|---|
| **9 kelas** | SYN Flood `REQ` dikira *port scan* | Jenis serangan salah, tetapi tetap terdeteksi |
| **Biner, 46 fitur** | SYN Flood dengan TTL 64 atau 255 dikira Benign | Serangan benar-benar lolos |

**[Pembaruan] Hasil ulang dengan data resmi tidak cocok dengan tabel di atas.** XGBoost 9 kelas dilatih di BS2 dan diuji di BS1 (data B, 3 seed, hasilnya identik):

| `State` | `sTtl` | Jumlah | 46 fitur | Tanpa TTL/hop (42) |
|---|---:|---:|---|---|
| `REQ` | 63 | 1.385 | TCP Connect Scan 1.385 | SYN Scan 1.321, TCP Connect 55, UDP Scan 6, Benign 3 |
| `RST` | 63 | 536 | SYN Flood | SYN Flood |
| `RST` | 64 | 2.866 | **Benign** | SYN Flood |
| `RST` | 255 | 5 | **Benign** | SYN Flood |
| **Recall SYN Flood** | | | **11,2%** | **71,1%** |

Pada uji ulang ini, recall 71,06% hanya muncul **tanpa TTL/hop**. Dengan 46 fitur, 2.871 SYN Flood lolos sebagai Benign, sama seperti uji biner. Lingkungannya berbeda: Python 3.13.7, pandas 2.3.2, scikit-learn 1.7.1, XGBoost 3.0.5. **Jalankan ulang `04_eksperimen.py` dan `05_diagnosis.py` di lingkungan asli** dan periksa daftar fiturnya sebelum mengutip tabel di atas.

### 7.7 Fitur lain yang perlu diuji

| Fitur | Risiko | Status |
|---|---|---|
| `SrcTCPBase`, `DstTCPBase` | Nomor urut TCP bisa menjadi penanda koneksi atau tool | Belum diuji terpisah |
| `sVid`, `dVid` | VLAN bisa mencerminkan topologi testbed | Belum diuji terpisah |
| `sTos`, `dTos`, `sDSb`, `dDSb` | Bisa mencerminkan aplikasi atau konfigurasi jaringan | Belum diuji terpisah |
| `SrcWin`, `DstWin` | Bisa mencerminkan sistem operasi atau tool | Belum diuji terpisah |

`dTos` memiliki *feature importance* XGBoost tertinggi pada uji awal. Salah satu kemungkinan alasannya adalah pola nilai kosongnya:

- `dTos` kosong di **seluruh UDP Flood**, tetapi hanya di 5 dari 140.812 HTTP Flood.
- Pada data bersih, `dTos` juga kosong di 146.814 dari 196.208 flow Benign.

Jadi, `dTos` mungkin mewakili **ada atau tidaknya informasi dari tujuan**, bukan hanya nilai TOS. Penyebabnya belum dapat dipastikan dari *feature importance* saja.

#### [Pembaruan] Server target tidak pernah menerima trafik Benign

Semua serangan menuju `10.41.150.68`, sedangkan Benign menuju server lain (`.66` di BS1, `.67` di BS2). Fitur sisi tujuan bisa menjadi sidik jari server target. Contohnya, flow TCP ke target punya `dTtl` 59 atau kosong, sedangkan flow TCP lain punya 117, 64, 63, atau kosong.

Uji awal XGBoost 9 kelas pada data B (satu seed):

| Fitur | Acak (macro-F1 / FPR) | BS1 → BS2 | BS2 → BS1 |
|---|---|---|---|
| 46 fitur | 0,9961 / 0,00% | 0,9944 / 0,06% | 0,8986 / 0,01% |
| Hanya sisi tujuan (14 fitur `d*`, `Dst*`, `SynAck`) | 0,6334 / **74,62%** | 0,6523 / 73,63% | 0,6109 / 75,48% |
| Hanya sisi sumber (14 fitur `Proto`, `s*`, `Src*`) | 0,9937 / 0,02% | 0,9906 / 0,08% | 0,9045 / 0,02% |

Fitur sisi tujuan saja **tidak cukup**, sedangkan fitur sisi sumber hampir menyamai 46 fitur. Jadi, skor tinggi **tidak terutama berasal dari sidik jari server target**. Keterbatasan desain ini tetap harus dilaporkan dan diuji lagi di E10.

---

## 8. Metode penelitian

### 8.1 Alur umum

```text
[1] Verifikasi file dan SHA-256
        |
[2] Audit kolom, label, duplikat, dan segmen
        |
[3] Buat beberapa versi data
        |
[4] Bagi data: acak / per pola / antarsegmen
        |
[5] Preprocessing, dipelajari dari data latih saja
        |
[6] Latih dan tuning model
        |
[7] Uji: kebocoran, pembersihan, generalisasi, TTL, dan jumlah fitur
        |
[8] Analisis kesalahan dan kesimpulan
```

### 8.2 Versi data

| Kode | Versi | Baris | Kegunaan |
|---|---|---:|---|
| **A** | Data asli | 1.215.890 | Pembanding dengan penelitian sebelumnya |
| **B** | Data A tanpa 281.529 salinan Benign | 934.361 | **Data utama dengan frekuensi flow dipertahankan** |
| **C** | Data B setelah deduplikasi pola dan jenis serangan | 374.947 | Menguji pengaruh pengulangan pola |
| **S1** | Data A dengan label kelompok A diubah menjadi UDP Flood | 1.215.890 | Uji sensitivitas label |
| **S2** | Data A tanpa kelompok A dan B | 652.832 | Uji sensitivitas paling ketat |

Kode di skrip uji awal sedikit berbeda: **versi B di dokumen ini disebut `D`**, sedangkan **versi C disebut `E`**.

**[Pembaruan]** File kerja utama diganti menjadi `BTS1_BTS2_fields_preserved.csv`, yang barisnya sama dengan `Combined.csv`. Versi B dibuat dengan aturan `Label = Benign` dan `DstAddr = 10.41.150.68` di BS1. Indeks hasilnya disimpan di `audit_resmi_5gnidd/grupA_idx.npy`.

Aturan pembersihan ditetapkan **sebelum** pelatihan dan diterapkan sama untuk semua model. Untuk menemukan salinan, kedua segmen dan labelnya harus dibandingkan, termasuk baris yang nantinya masuk data tes. Ini wajib dijelaskan dan diuji lewat S1 dan S2. Hasil data asli juga tetap ditampilkan.

### 8.3 Kelompok fitur

| Kode | Isi | Jumlah | Tujuan |
|---|---|---:|---|
| **F0** | `Seq` + `Offset` | 2 | Mengukur kebocoran secara langsung |
| **F1** | Semua atribut Argus | 48 | Mengukur pengaruh `Seq` dan `Offset` |
| **F2** | F1 tanpa `Seq` dan `Offset` | 46 | **Kelompok fitur utama** |
| **F3** | F2 tanpa `sTtl`, `dTtl`, `sHops`, dan `dHops` | 42 | Menguji pengaruh TTL dan hop |
| **F4** | F3 tanpa nomor urut TCP, VLAN, dan TOS/DSCP | 34 | Uji sensitivitas yang lebih ketat |
| **F5** | 20, 10, dan 5 fitur terpilih | 20/10/5 | Mengukur efisiensi model |

F4 mengeluarkan `SrcTCPBase`, `DstTCPBase`, `sVid`, `dVid`, `sTos`, `dTos`, `sDSb`, dan `dDSb` dari F3. **F4 belum diuji.**

Indeks, `Label`, `Attack Type`, dan `Attack Tool` **tidak pernah dipakai sebagai fitur**. Target biner berasal dari `Label`, sedangkan target 9 kelas berasal dari `Attack Type`.

### 8.4 Preprocessing

Semua parameter berikut **hanya dipelajari dari data latih**, lalu diterapkan ke data validasi dan tes.

| Langkah | Perlakuan | Alasan |
|---|---|---|
| **Teks** | Hapus spasi berlebih | Menyamakan nilai kategori |
| **Kategori** (`Proto`, `State`, `Cause`, `sDSb`, `dDSb`) | One-hot encoding; kategori baru diabaikan | Tidak menciptakan urutan palsu |
| **Kode TOS** (`sTos`, `dTos`) | Perlakukan sebagai kategori dan bandingkan dengan numerik | Angka kode belum tentu menunjukkan urutan |
| **Nilai kosong numerik** | Isi dengan -1 dan tambahkan penanda nilai kosong | Mempertahankan informasi bahwa nilai tidak tersedia |
| **Skala** | `RobustScaler` untuk Logistic Regression | Lebih tahan terhadap nilai ekstrem |
| **Kelas tidak seimbang** | Bandingkan tanpa bobot dan bobot kelas seimbang | Tidak membuat data sintetis |

**SMOTE tidak dipakai di metode utama.** Data sintetis bisa menghasilkan kombinasi fitur jaringan yang tidak realistis. Jika diuji sebagai tambahan, SMOTE hanya boleh diterapkan di data latih setelah pembagian data.

Untuk versi A dan B, deduplikasi tidak dilakukan. Untuk C, deduplikasi dilakukan pada seluruh versi bersih sebelum pembagian, lalu satu pola hanya ditempatkan di satu bagian data.

> **Perbedaan dengan uji awal:** uji 46 fitur memakai kode angka untuk kategori. XGBoost menangani nilai kosong secara langsung, sedangkan Decision Tree dan Random Forest memakai nilai -1. Eksperimen akhir akan memakai preprocessing di tabel ini, jadi hasilnya bisa berbeda.

### 8.5 Pembagian data

| Kode | Skenario | Cara | Fungsi |
|---|---|---|---|
| **P1** | Acak | Latih 70%, validasi 15%, tes 15%, dengan proporsi kelas yang dijaga | Pembanding dengan evaluasi umum |
| **P2** | Per pola | Validasi silang `StratifiedGroupKFold` dengan 5 *fold*; satu pola hanya ada di satu *fold* | Mencegah pola yang sama masuk ke data latih dan tes |
| **P3a** | Segmen 1 ke 2 | Latih dan validasi dari segmen 1, tes di seluruh segmen 2 | Uji antarsegmen |
| **P3b** | Segmen 2 ke 1 | Latih dan validasi dari segmen 2, tes di seluruh segmen 1 | Uji antarsegmen dari arah sebaliknya |
| **P4** | Pola baru | Bagian tes P3 yang pola 46 fiturnya tidak ada di seluruh data latih dan validasi | Uji yang lebih ketat |
| **P2-flow** [Pembaruan] | Per flow | `StratifiedGroupKFold` 5 *fold* dengan grup flow 5-tuple (`SrcAddr`, `DstAddr`, `Sport`, `Dport`, `Proto`) | Mencegah record dari flow yang sama masuk ke data latih dan tes |

**[Pembaruan]** ICMP Flood hanya punya 2 flow, sehingga **tidak bisa dievaluasi dengan P2-flow**. Laporkan ICMP Flood secara terpisah, dan laporkan macro-F1 dengan dan tanpa ICMP Flood. Selain metrik per baris, laporkan juga metrik **per flow** dengan menggabungkan prediksi per flow lewat suara terbanyak.

Aturan penting:

- Validasi P3 dibuat dari segmen latih dengan pembagian per pola. **Segmen tes tidak dipakai untuk tuning, pemilihan fitur, atau penentuan ambang.**
- Di P2, *tuning* dilakukan di dalam data latih setiap *fold*.
- Pola P2 dan P4 selalu ditentukan dari **46 fitur**, termasuk ketika model memakai lebih sedikit fitur. Dengan begitu, semua kelompok fitur diuji pada baris yang sama. Pola yang tersisa bisa menjadi sama saat fiturnya dikurangi, sehingga perlu dilaporkan.
- Pada data B, pola dengan jenis serangan yang bertentangan tetap berada di satu kelompok.
- Semua hasil tetap disertai jumlah data tiap kelas, terutama pada P4.

### 8.6 Model

| Model | Alasan | Parameter awal yang diuji |
|---|---|---|
| **Tebakan mayoritas** | Batas bawah | Selalu memilih kelas terbanyak |
| **Logistic Regression** | Pembanding linear yang mudah dijelaskan | `C`: 0,01; 0,1; 1; 10 |
| **Decision Tree** | Ringan dan mudah dijelaskan | Kedalaman: 10, 20, atau tanpa batas; minimum data per daun: 1, 5, atau 20 |
| **Random Forest** | Lebih stabil daripada satu pohon | 100 atau 300 pohon; kedalaman 20 atau tanpa batas; minimum data per daun: 1 atau 5 |
| **XGBoost** | Cocok untuk data tabel dan pola nonlinear | 100 atau 300 pohon; kedalaman 4, 6, atau 8; *learning rate* 0,05; 0,1; atau 0,2; `subsample` 0,8 atau 1,0 |

Model yang punya lebih banyak kombinasi diuji dengan *random search*, misalnya hingga 20 kombinasi. Model dengan kombinasi lebih sedikit diuji seluruhnya. Setelan dipilih berdasarkan **macro-F1 validasi**.

**Kenapa tidak langsung memakai deep learning?** Fokus penelitian adalah kualitas dan evaluasi data tabel, bukan arsitektur. Model berbasis pohon cepat, kuat untuk data tabel, dan lebih mudah dianalisis. Model yang lebih kompleks juga tidak bisa melewati batas akurasi jika fitur yang sama punya label berbeda.

### 8.7 Pemilihan fitur

1. Pakai **data latih saja** untuk menghitung peringkat fitur.
2. Bandingkan ANOVA F-score, *mutual information*, dan *gain* XGBoost.
3. Gabungkan skor hasil one-hot kembali ke kolom asalnya.
4. Ambil 20, 10, dan 5 fitur asli teratas, lalu latih ulang modelnya.
5. Ukur kestabilan pilihan antar-*fold* atau antarsegmen dengan *Jaccard similarity*:

$$
J(X,Y)=\frac{|X\cap Y|}{|X\cup Y|}
$$

Nilai 1 berarti kedua daftar fitur sama, sedangkan nilai 0 berarti tidak ada fitur yang sama.

Model kecil **tidak otomatis lebih cepat**. Waktu prediksi dan ukuran model tetap harus diukur.

### 8.8 Metrik evaluasi

| Metrik | Arti | Kegunaan |
|---|---|---|
| **Macro-F1** | Rata-rata F1 dengan bobot sama untuk tiap kelas | **Metrik utama** |
| **Recall per kelas** | Bagian data suatu kelas yang berhasil dikenali | Menemukan kelas yang sulit dikenali |
| **Precision per kelas** | Ketepatan prediksi untuk suatu kelas | Menilai kesalahan jenis serangan |
| **FPR benign** | Bagian Benign yang dianggap sebagai serangan | Mengukur alarm palsu |
| **Detection rate** | Bagian serangan yang dikenali sebagai serangan apa pun | Memisahkan salah jenis dari serangan yang lolos |
| **MCC** | Ukuran hubungan prediksi dan label | Metrik tambahan untuk data tidak seimbang |
| **PR-AUC** | Performa di berbagai ambang untuk klasifikasi biner | Menilai model di luar satu ambang |
| **Akurasi** | Proporsi semua prediksi yang benar | Pembanding dengan penelitian lain |
| **Waktu prediksi dan ukuran model** | Biaya menjalankan model | Menilai efisiensi |

Rumus utama:

$$
\text{Precision}=\frac{TP}{TP+FP}
\qquad
\text{Recall}=\frac{TP}{TP+FN}
$$

$$
F1=\frac{2 \times \text{Precision} \times \text{Recall}}{\text{Precision}+\text{Recall}}
\qquad
\text{Macro-F1}=\frac{1}{K}\sum_{k=1}^{K}F1_k
$$

$$
FPR=\frac{\text{Benign yang diprediksi sebagai serangan}}{\text{Semua Benign}}
\qquad
\text{Detection rate}=\frac{\text{Serangan yang diprediksi sebagai serangan apa pun}}{\text{Semua serangan}}
$$

Pada model 9 kelas, SYN Flood yang dikira SYN Scan tetap masuk **detection rate**, tetapi mengurangi **recall SYN Flood**. Semua kelas dilaporkan, termasuk jika hasilnya 0. Jika suatu kelas tidak ada di data tes, recall-nya ditulis **tidak tersedia**, bukan 0.

### 8.9 Pengulangan dan analisis statistik

- **P1:** ulangi dengan 5 *seed*, lalu laporkan rata-rata dan standar deviasi.
- **P2:** laporkan rata-rata dan standar deviasi dari 5 *fold*. Jika sumber daya cukup, ulangi dengan beberapa pembagian.
- **P3:** ulangi pelatihan dengan 5 *seed*, tetapi segmen tesnya tetap sama. Standar deviasinya hanya mengukur variasi pelatihan, **bukan variasi antar-base-station**.
- **Interval kepercayaan P3 (opsional):** gunakan *bootstrap* per pola, bukan per baris, karena banyak baris berulang. Interval ini tetap **tidak mewakili base station atau jaringan baru**.
- **Perbandingan model:** tampilkan selisih skor berpasangan. Uji McNemar per baris tidak dijadikan dasar utama karena baris berulang tidak independen.

Dengan hanya dua segmen, penelitian ini **tidak bisa memperkirakan keragaman di seluruh base station**.

### 8.10 Pengukuran efisiensi

Pengukuran akhir dilakukan di satu komputer dengan setelan yang sama:

1. Catat CPU, RAM, sistem operasi, versi Python, dan versi library.
2. Tetapkan jumlah *thread*, misalnya 1 *thread*, untuk semua model.
3. Ukur satu data dan kelompok 10.000 data secara terpisah.
4. Lakukan pemanasan, ulangi minimal 10 kali, lalu laporkan median dan rentang antarkuartil.
5. Pisahkan waktu preprocessing dan prediksi.
6. Laporkan ukuran seluruh *pipeline* yang disimpan.

Waktu ini belum mencakup penangkapan paket dan pembentukan flow oleh Argus, sehingga **bukan latensi IDS dari awal sampai akhir**.

### 8.11 Matriks eksperimen

| Kode | Eksperimen | Data | Fitur | Pembagian | RQ | Status |
|---|---|---|---|---|---|:---:|
| **E1** | Uji kebocoran langsung | A | F0 | P1 | RQ1 | Uji awal* |
| **E2** | Meniru fitur paper dengan dan tanpa `Seq`/`Offset` | A, B | Top-10 paper | P1 | RQ1, RQ2 | Uji awal* |
| **E3** | Dampak pembersihan dan duplikasi | A, B, C | F2 | P1, P2 | RQ2 | Uji awal sebagian* |
| **E4** | Uji antarsegmen dua arah | A, B | F1, F2 | P3, P4 | RQ1-RQ3 | Uji awal sebagian* |
| **E5** | Pengaruh TTL dan hop | B | F2, F3 | P3, P4 | RQ4 | Uji awal sebagian* |
| **E6** | Uji fitur yang lebih ketat | B | F4 | P1-P4 | RQ4 | Belum |
| **E7** | Pemilihan fitur dan efisiensi | B, C | F5 | P2-P4 | RQ5 | Uji awal sebagian* |
| **E8** | Uji sensitivitas label | S1, S2 | F2 | P1-P4 | RQ2, RQ3 | Belum |
| **E9** | Penjelasan model dan analisis kesalahan | A, B | F2, F3 | P3, P4 | RQ3, RQ4 | Uji awal sebagian |
| **E10** [Pembaruan] | Fitur sisi sumber vs sisi tujuan | B | F2, F-src, F-dst | P1, P3 | RQ4 | Uji awal* |
| **E11** [Pembaruan] | Urutan waktu di dalam sesi: latih di menit awal, uji di menit akhir | B | F2 | Berdasarkan `StartTime` | RQ3 | Belum |

**[Pembaruan] Prioritas.** Lingkup ini terlalu besar untuk UAS.

| Prioritas | Eksperimen |
|---|---|
| **Inti** | E1, E3 (ditambah P2-flow), E4, E5, E8, E10 |
| **Tambahan jika sempat** | E6, E7, E9, E11 |

Logistic Regression boleh dibuang. Untuk eksperimen inti, 3 *seed* sudah cukup.

\* Uji awal memakai setelan sederhana dan **pembagian 70:30 tanpa data validasi** untuk skenario acak. Skenario per pola memakai satu pembagian 70:30, bukan 5 *fold*. Uji awal antarsegmen juga tidak memakai data validasi.

### 8.12 Analisis kesalahan dan penjelasan model

1. Buat confusion matrix untuk P1, P3a, dan P3b.
2. Pisahkan **serangan yang lolos** dari **serangan yang dikenali dengan jenis yang salah**.
3. Bandingkan `State`, protokol, TTL, jumlah paket, dan jumlah byte pada data yang benar dan salah.
4. Pakai SHAP pada XGBoost dan bandingkan fitur penting di P1, P3a, dan P3b.
5. Uji penjelasan SHAP dengan menghapus fitur terkait, lalu melatih ulang model.

SHAP menjelaskan **cara model memakai fitur**, bukan membuktikan bahwa fitur tersebut menyebabkan serangan. Karena itu, hasil SHAP perlu dibandingkan dengan uji penghapusan fitur.

---

## 9. Hasil uji awal

### 9.1 Setelan uji awal

| Keterangan | Setelan |
|---|---|
| ***Seed*** | 42 |
| **Pembagian acak** | Latih 70%, tes 30%, dengan proporsi jenis serangan yang dijaga |
| **Pembagian per pola** | Satu `GroupShuffleSplit` 70:30 |
| **Decision Tree** | Parameter bawaan scikit-learn |
| **Random Forest** | 100 pohon, kedalaman maksimum 20 |
| **XGBoost** | 100 pohon, kedalaman 6, *learning rate* 0,2, `tree_method=hist` |
| **Tuning dan bobot kelas** | Tidak dipakai |
| **Lingkungan** | Windows; AMD64 Family 25 Model 80; Python 3.11.5; pandas 3.0.1; NumPy 2.3.5; scikit-learn 1.8.0; XGBoost 3.2.0 |

Komposisi data A, B, dan C berbeda, sehingga skornya **tidak berasal dari data tes yang sama**. Angka "100,00%" adalah hasil pembulatan dan bisa tetap memiliki kesalahan.

### 9.2 E2: fitur teratas dari paper

Paper memakai 10 fitur teratas. Uji kita **bukan replikasi persis**:

- **Biner:** hanya 9 dari 10 fitur yang tersedia. Fitur `e` tidak ada di `Combined.csv`. Tanpa `Seq` dan `Offset`, tersisa 7 fitur.
- **Multikelas:** semua 10 fitur tersedia. Tanpa `Seq` dan `Offset`, tersisa 8 fitur.
- Implementasi, *hyperparameter*, dan jumlah pengulangannya berbeda dari paper.

| Data | Model | Target | Dengan `Seq`/`Offset` | Tanpa `Seq`/`Offset` | FPR tanpa keduanya |
|---|---|---|---:|---:|---:|
| **A (asli)** | Decision Tree | Biner | 99,95% | **76,76%** | 59,15% |
| | Random Forest | Biner | 99,95% | **76,76%** | 59,15% |
| | Decision Tree | 9 kelas | 99,82% | **75,84%** | 59,70% |
| | Random Forest | 9 kelas | 99,80% | **75,98%** | 59,70% |
| **B (bersih)** | Decision Tree | Biner | 99,99% | **99,90%** | 0,47% |
| | Random Forest | Biner | 99,99% | **99,90%** | 0,47% |
| | Decision Tree | 9 kelas | 99,83% | **98,72%** | 1,76% |
| | Random Forest | 9 kelas | 99,80% | **98,87%** | 1,76% |

Di data asli, hasil tanpa `Seq` dan `Offset` mendekati batas 76,85%. Setelah salinannya dibuang, performanya kembali tinggi.

### 9.3 E3: pengaruh pembersihan dan duplikasi

Klasifikasi 9 kelas dengan 46 fitur:

| Data dan pembagian | Model | Akurasi | Macro-F1 | FPR |
|---|---|---:|---:|---:|
| **A, acak** | Decision Tree | 72,36% | 0,9156 | 46,59% |
| | Random Forest | 74,56% | 0,9224 | 47,65% |
| | XGBoost | 76,19% | 0,9263 | 45,75% |
| **B, acak** | Decision Tree | 99,59% | 0,9947 | 0,01% |
| | Random Forest | 99,72% | 0,9966 | 0,00% |
| | XGBoost | 99,70% | 0,9957 | 0,00% |
| **C, per pola** | Decision Tree | 98,99% | 0,9838 | 0,04% |
| | Random Forest | 99,30% | 0,9860 | 0,01% |
| | XGBoost | 99,30% | 0,9845 | 0,01% |

Klasifikasi biner XGBoost dengan 46 fitur:

| Data dan pembagian | Akurasi | Macro-F1 | FPR | Detection rate |
|---|---:|---:|---:|---:|
| **A, acak** | 76,46% | 0,7337 | 46,09% | 91,06% |
| **B, acak** | 100,00% | 1,0000 | 0,00% | 100,00% |
| **C, per pola** | 100,00% | 0,9999 | 0,01% | 100,00% |

> **Macro-F1 saja bisa menyesatkan.** Di data A, XGBoost 9 kelas punya macro-F1 0,9263, tetapi **45,75% Benign dikira serangan**. Kesalahannya terpusat di dua dari sembilan kelas, sehingga tersamarkan oleh kelas lain.

Skor yang sangat tinggi di B dan C **belum membuktikan bahwa model siap dipakai**, karena semua data masih berasal dari testbed yang sama.

### 9.4 E4: uji antarsegmen

XGBoost untuk klasifikasi 9 kelas:

| Data | Latih → tes | Fitur | Akurasi | Macro-F1 | FPR | Recall UDP Flood | Recall SYN Flood |
|---|:---:|---|---:|---:|---:|---:|---:|
| **A** | 1 → 2 | 46 | **41,91%** | 0,8096 | 0,01% | **0,0%** | 99,8% |
| **A** | 1 → 2 | 46 + `Seq` + `Offset` | 78,55% | 0,9009 | 0,03% | 64,3% | 76,4% |
| **A** | 2 → 1 | 46 | **60,93%** | 0,8604 | **69,18%** | 100,0% | 71,1% |
| **A** | 2 → 1 | 46 + `Seq` + `Offset` | 59,09% | 0,8285 | 69,18% | 100,0% | 71,1% |
| **B** | 1 → 2 | 46 | **99,64%** | 0,9943 | 0,01% | 100,0% | 99,7% |
| **B** | 1 → 2 | 46 + `Seq` + `Offset` | 99,26% | 0,9851 | 0,08% | 100,0% | 93,0% |
| **B** | 2 → 1 | 46 | **99,33%** | 0,9686 | 0,01% | 100,0% | **71,1%** |
| **B** | 2 → 1 | 46 + `Seq` + `Offset` | 96,33% | 0,9366 | 0,01% | 100,0% | 71,1% |

Dengan 46 fitur, Random Forest menghasilkan pola serupa di data B: akurasi 99,68% dan macro-F1 0,9957 dari segmen 1 ke 2, serta 99,32% dan 0,9701 dari segmen 2 ke 1.

> **[Pembaruan]** Uji ulang XGBoost 46 fitur pada data B dari file resmi menghasilkan angka yang cocok untuk arah 1 → 2 (akurasi 99,64%, macro-F1 0,9944). Untuk arah 2 → 1, hasilnya **berbeda**: akurasi 98,69%, macro-F1 0,8986, dan recall SYN Flood 11,2%. Lihat [Bagian 7.6](#76-temuan-6-syn-flood-berbeda-di-kedua-segmen). Baris "B, 2 → 1, 46" di tabel ini belum boleh dikutip sebelum diulang di lingkungan asli.

**Cara membaca hasil data A:**

- **Segmen 1 → 2:** pola UDP Flood segmen 2 muncul sebagai Benign di data latih. Akibatnya, recall UDP Flood adalah 0,0% (setelah dibulatkan).
- **Segmen 2 → 1:** hampir semua salinan Benign diprediksi sebagai serangan. Jumlah salinan setara dengan **281.529 ÷ 406.959 = 69,18%** Benign di segmen 1, sama dengan FPR model.

Di data B, `Seq` dan `Offset` **menurunkan performa** antarsegmen. Pada arah 2 → 1, akurasinya turun dari 99,33% menjadi 96,33%, dan recall Slowrate DoS dari 97,3% menjadi 70,7%. Ini sesuai dengan dugaan bahwa posisi rekaman tidak stabil antarsegmen.

#### Hasil untuk pola baru saja

XGBoost dengan 46 fitur pada data B:

| Target | Latih → tes | Jumlah data | Akurasi | Macro-F1 | FPR | Detection rate |
|---|:---:|---:|---:|---:|---:|---:|
| 9 kelas | 1 → 2 | 285.629 | 99,39% | 0,9800 | 0,03% | 100,00% |
| 9 kelas | 2 → 1 | 278.742 | 98,92% | 0,9557 | 0,03% | 100,00% |
| Biner | 1 → 2 | 285.629 | 100,00% | 0,9998 | 0,07% | 100,00% |
| Biner | 2 → 1 | 278.742 | 98,97% | 0,9772 | 0,01% | 98,82% |

Performa tetap tinggi pada pola baru, sehingga hasilnya **tidak hanya berasal dari pola yang sama persis**. Namun, kedua segmen masih memakai testbed, target, dan tool yang sama.

### 9.5 E5: pengaruh TTL dan hop

XGBoost 9 kelas pada data B:

| Latih → tes | Fitur | Akurasi | Macro-F1 | FPR | Recall SYN Flood | Recall UDP Scan |
|:---:|---|---:|---:|---:|---:|---:|
| 1 → 2 | 46 | 99,64% | 0,9943 | 0,01% | 99,7% | 99,8% |
| 1 → 2 | Tanpa TTL dan hop (42) | 98,02% | 0,8848 | 0,04% | 99,9% | **1,6%** |
| 2 → 1 | 46 | 99,33% | 0,9686 | 0,01% | 71,1% | 99,8% |
| 2 → 1 | Tanpa TTL dan hop (42) | 97,53% | 0,8590 | 0,11% | 71,1% | **2,1%** |

Tanpa TTL dan hop, sebagian besar UDP Scan dikira UDP Flood: **7.835 dari 8.019** di arah 1 → 2 dan **7.681 dari 7.887** di arah 2 → 1. Jenis serangannya salah, tetapi sebagian besar **tetap dikenali sebagai serangan**.

Klasifikasi biner arah 2 → 1:

| Fitur | Serangan lolos | SYN Flood lolos | FPR |
|---|---:|---:|---:|
| 46 | 2.876 | **2.871** | 0,002% |
| Tanpa TTL dan hop (42) | 228 | **0** | 0,128% |

Model 46 fitur punya **akurasi 99,36%** dan **detection rate 99,11%**, tetapi 59,91% SYN Flood lolos. Karena itu, hasil biner juga harus dilaporkan **untuk setiap jenis serangan**.

### 9.6 E7: pengurangan fitur

XGBoost 9 kelas pada data C dengan satu pembagian per pola. Fitur dipilih berdasarkan *gain* dari data latih:

| Fitur | Akurasi | Macro-F1 | FPR | Recall UDP Scan | Latih (detik) | Prediksi (µs/flow) | Ukuran (MB) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 46 | 99,30% | 0,9844 | 0,01% | 89,8% | 13,2 | 5,02 | 1,47 |
| 20 | 99,30% | 0,9807 | 0,02% | 87,8% | 10,6 | 5,86 | 1,47 |
| **10** | **99,14%** | **0,9786** | **0,03%** | **92,9%** | **8,8** | **4,60** | **1,30** |
| 5 | 98,96% | 0,9526 | 0,37% | **68,4%** | 7,2 | 5,08 | 1,40 |

Sepuluh fitur teratas, dari skor tertinggi: `dTos`, `SrcWin`, `SrcBytes`, `DstWin`, `AckDat`, `sMeanPktSz`, `sTtl`, `SrcPkts`, `dTtl`, dan `Proto`. Lima fitur teratas adalah lima nama pertama.

- **10 fitur** terlihat menjanjikan: macro-F1 hanya turun sekitar 0,006, dan waktu latih turun sekitar 33%.
- **5 fitur** kurang baik: recall UDP Scan turun menjadi 68,4%, dan FPR naik.
- **Prediksi belum terbukti lebih cepat.** Model 20 fitur justru lebih lambat daripada 46 fitur. Tiap waktu prediksi adalah median dari tiga pengukuran, sehingga masih bisa dipengaruhi kondisi komputer.
- **Hasil antarsegmennya belum diuji.** Beberapa fitur yang terpilih, seperti TTL, `dTos`, dan TCP *window*, mungkin bergantung pada testbed.
- **UDP Scan hanya punya 330 baris di data C**, sehingga sedikit perubahan prediksi bisa banyak mengubah recall.

---

## 10. Pembahasan awal

### 10.1 Kenapa skor bisa tinggi, turun, lalu tinggi lagi?

```text
Data asli + Seq/Offset
    -> penanda posisi membantu membedakan data yang fiturnya sama
    -> skor acak sangat tinggi

Data asli - Seq/Offset
    -> fitur yang sama punya label berbeda
    -> akurasi dibatasi sekitar 76,85%

Data bersih - Seq/Offset
    -> sebagian besar label yang bertentangan sudah hilang
    -> skor kembali tinggi

Data bersih + uji antarsegmen
    -> rata-ratanya tetap tinggi
    -> tetapi kelemahan TTL dan SYN Flood terlihat
```

Dengan demikian, pernyataan **"skor turun karena `Seq` dan `Offset` adalah kebocoran"** benar, tetapi belum lengkap. `Seq` dan `Offset` membawa informasi posisi yang membantu model **menghindari dampak label bertentangan**. Ketika keduanya dibuang, masalah label menjadi terlihat.

### 10.2 Kenapa akurasi saja tidak cukup?

| Contoh | Angka yang terlihat baik | Masalah yang tersembunyi |
|---|---|---|
| XGBoost 9 kelas, data A, pembagian acak | Macro-F1 0,9263 | FPR 45,75% |
| XGBoost biner, data B, 2 → 1 | Akurasi 99,36% | 59,91% SYN Flood lolos |
| XGBoost 9 kelas tanpa TTL, data B, 1 → 2 | Akurasi 98,02% | Recall UDP Scan 1,6% |

Laporan akhir harus menampilkan **macro-F1, recall tiap kelas, FPR, dan confusion matrix** secara bersamaan.

### 10.3 Implikasi untuk pengelola jaringan

1. **Pilih model berdasarkan kebutuhan.** Model biner cocok untuk peringatan awal, sedangkan model multikelas membantu menentukan jenis serangan.
2. **Periksa hasil per serangan.** Rata-rata yang tinggi bisa menyembunyikan serangan yang sering lolos.
3. **Uji dengan trafik dari lokasi lain** sebelum model dipakai.
4. **Pertimbangkan model dua tahap.** Tahap pertama mendeteksi serangan tanpa TTL, sedangkan tahap kedua mengenali jenisnya dengan bantuan TTL. Ini masih **usulan yang belum diuji**. FPR tahap pertama juga perlu diperhatikan.
5. **Tambahkan informasi waktu jika tersedia.** Jumlah flow per tujuan dalam selang waktu tertentu mungkin membantu membedakan scan dan flood.
6. **[Pembaruan] Terjemahkan FPR menjadi jumlah alarm.** Data B berisi sekitar 196.000 record Benign dalam sekitar 8 jam, atau kira-kira 24.500 per jam. FPR 0,128% berarti sekitar 31 alarm palsu per jam, sedangkan FPR 0,002% kurang dari 1 per jam. Hitung ulang per flow pada hasil akhir.

### 10.4 Kemungkinan hasil akhir

| Kemungkinan hasil | Kesimpulan yang tepat |
|---|---|
| S1 dan S2 sejalan dengan B pada metrik yang dapat dibandingkan | Kesimpulan tidak terlalu bergantung pada cara menangani salinan |
| S1 atau S2 berbeda jauh | Cara menangani label sangat memengaruhi kesimpulan; data resmi harus diperiksa |
| F4 tetap baik di P3 dan P4 | Model tidak terlalu bergantung pada fitur yang dicurigai membawa ciri testbed |
| F4 turun jauh | Model membutuhkan setidaknya sebagian informasi dari kelompok fitur tersebut; penyebabnya perlu diperiksa |
| Hasil pada beberapa *seed* atau *fold* sangat bervariasi | Perbedaan antarmodel belum cukup kuat untuk disimpulkan |

Hasil yang tidak sesuai hipotesis tetap dilaporkan.

---

## 11. Keterbatasan

| Aspek | Keterbatasan | Cara menanganinya |
|---|---|---|
| **Label** | **[Pembaruan]** Asal grup A sudah terbukti dari data resmi. Penyebab teknis kenapa capture BS1 berisi trafik BS2 belum diketahui | Pakai data A, B, S1, dan S2; sebutkan mekanismenya sebagai keterbatasan |
| **Pembersihan** | Pencarian salinan membandingkan kedua segmen beserta labelnya, termasuk data tes | Tetapkan aturan sebelum pelatihan, laporkan dengan jelas, dan uji cara lain |
| **Segmen** | **[Pembaruan]** Sudah terbukti segmen 1 = BS1 dan segmen 2 = BS2 | Pakai istilah "BS1/BS2" di laporan |
| **Sampel efektif** [Pembaruan] | ICMP Flood hanya 1 flow per BS; 57% Benign per BS dari satu aliran | Laporkan per flow; laporkan ICMP Flood terpisah |
| **Desain dataset** [Pembaruan] | Server target tidak pernah menerima trafik Benign | Uji fitur sisi sumber dan tujuan (E10); sebutkan sebagai keterbatasan |
| **Generalisasi** | Kedua segmen memakai testbed, target, dan tool yang sama | Jangan menyimpulkan hasilnya berlaku untuk jaringan operator |
| **Jumlah lokasi** | Hanya ada dua segmen | Jangan memperkirakan performa untuk semua base station |
| **Serangan** | Hanya DoS dan *port scan* | Jangan mengklaim mendeteksi semua serangan 5G |
| **Waktu data** | Data diambil pada dua hari di tahun 2022 | Sebutkan kemungkinan perubahan pola trafik |
| **Informasi waktu** | `Combined.csv` tidak punya *timestamp*. **[Pembaruan]** `fields_preserved` punya `StartTime`, tetapi hanya menit dan detik | Urutan waktu di dalam sesi bisa diuji (E11); jam tidak tersedia |
| **Duplikasi** | Baris dengan pola sama belum tentu salinan; flood bisa menghasilkan flow serupa | Laporkan versi B dan C |
| **Uji awal** | Satu *seed*, tanpa *tuning* dan data validasi, dengan preprocessing sederhana | Ulangi semua eksperimen sesuai Bagian 8 |
| **Literatur** | Belum semua sumber dibaca lengkap | Selesaikan daftar di Bagian 15.3 sebelum mengklaim kebaruan |

---

## 12. Rencana pengerjaan

### 12.1 Tahapan

| Tahap | Pekerjaan | Hasil | Status |
|:---:|---|---|:---:|
| 1 | Konfirmasi topik dan dataset ke dosen; catat pilihan di Excel | Topik disetujui | ⬜ |
| 2 | Verifikasi file, eksplorasi data, dan audit awal | Dokumen ini dan folder `uji_awal_5gnidd/` | ✅ |
| 3 | Baca sumber utama dan cek kembali celah penelitian | Tabel penelitian terkait | 🔄 |
| 4 | Cari `BTS_X.csv`, CSV per sesi, atau PCAP resmi | Bukti label dan base station | ✅ **[Pembaruan]** CSV per sesi dan `fields_preserved` diunduh dari Etsin dan diaudit; PCAP tidak diperlukan |
| 5 | Buat *pipeline* akhir | Notebook yang bisa dijalankan ulang | ⬜ |
| 6 | Jalankan E1-E9 dengan pengulangan dan *tuning* | Tabel dan grafik akhir | ⬜ |
| 7 | Analisis kesalahan, SHAP, dan uji sensitivitas | Pembahasan | ⬜ |
| 8 | Tulis dan periksa laporan | Laporan UAS | ⬜ |

### 12.2 Isi notebook

1. Pengaturan, versi library, dan pengecekan SHA-256
2. Pemeriksaan data
3. Audit `Seq`, `Offset`, salinan, dan duplikat
4. Pembuatan versi A, B, C, S1, dan S2
5. Preprocessing dan pembagian data
6. Eksperimen E1-E9
7. Analisis kesalahan dan SHAP
8. Penyimpanan tabel, grafik, dan konfigurasi

`matplotlib` dan `shap` belum tersedia di Python yang diperiksa. Keduanya perlu dipasang jika eksperimen dijalankan di komputer ini.

### 12.3 Tabel dan grafik untuk laporan

| Hasil | Isi |
|---|---|
| **Grafik 1** | Distribusi sembilan kelas |
| **Grafik 2** | Alur pengambilan data dan alur penelitian |
| **Grafik 3** | Susunan 20 blok dan letak salinan UDP |
| **Grafik 4** | Performa dengan dan tanpa `Seq`/`Offset` di data A dan B |
| **Grafik 5** | Hasil antarsegmen dua arah |
| **Grafik 6** | Pengaruh TTL pada SYN Flood dan UDP Scan |
| **Grafik 7** | Confusion matrix antarsegmen |
| **Grafik 8** | Perbandingan jumlah fitur, macro-F1, FPR, dan waktu prediksi |
| **Tabel utama** | Data, fitur, pembagian, macro-F1, FPR, detection rate, dan recall tiap kelas |

### 12.4 Struktur laporan

Mengikuti susunan `UAS_Kelompok 4.pdf`:

| Bagian | Sumber dari dokumen ini |
|---|---|
| **Abstract** | Ditulis terakhir berdasarkan **hasil akhir** |
| **1. Introduction** | Bagian 2 dan 3 |
| **2. Related Works** | Bagian 4 setelah semua sumber dibaca |
| **3. Methods** | Bagian 5, 6, dan 8; aturan audit dari Bagian 7 |
| **4. Results** | Hasil audit Bagian 7 dan eksperimen akhir; **jangan langsung menyalin uji awal di Bagian 9** |
| **5. Discussion** | Bagian 10 dan 11 yang disesuaikan dengan hasil akhir |
| **6. Conclusion** | Jawaban atas RQ1-RQ5 |
| **References** | Bagian 15 setelah metadatanya diperiksa |

Hindari masalah yang ditemukan di laporan contoh: sisa teks dari penelitian lain, model yang tidak dipakai tetapi masih disebut, dan selisih besar antara validasi dan tes yang tidak dibahas.

### 12.5 Daftar periksa sebelum laporan dikumpulkan

- [ ] Dosen menyetujui topik, dataset, dan penggunaan Kaggle.
- [ ] Dataset belum dipakai kelompok lain menurut Excel terbaru, termasuk kelompok D.
- [x] SHA-256 dan tanggal akses dicantumkan. **[Pembaruan]** Termasuk file resmi Etsin.
- [ ] Tidak ada label, tool, atau indeks yang menjadi fitur.
- [ ] Preprocessing, pemilihan fitur, dan *tuning* tidak memakai data tes.
- [ ] Hasil data asli dan data bersih sama-sama ditampilkan.
- [ ] Alasan pembersihan dan uji sensitivitas dijelaskan.
- [x] Istilah "segmen" hanya diganti dengan "base station" jika sudah terbukti. **[Pembaruan]** Sudah terbukti.
- [ ] **[Pembaruan]** Angka uji awal yang tidak tereproduksi (SYN Flood 2 → 1, 46 fitur) sudah diulang di lingkungan asli.
- [ ] **[Pembaruan]** Hasil per flow (P2-flow) dan catatan ICMP Flood 2 flow dicantumkan.
- [ ] Recall tiap serangan dan FPR ditampilkan.
- [ ] Rata-rata, standar deviasi, dan jumlah pengulangan dicantumkan.
- [ ] Tidak ada klaim "pertama" tanpa pencarian pustaka yang cukup.
- [ ] Setiap angka dapat ditelusuri ke notebook atau log.
- [ ] Semua sumber sudah dibaca sebelum dikutip.

---

## 13. Kemungkinan pertanyaan dosen

**1. Kenapa memilih 5G? Apakah 5G tidak aman?**
> 5G punya perlindungan yang lebih baik daripada generasi sebelumnya. Namun, perangkat yang sudah terhubung masih bisa dipakai untuk DoS atau *port scan*, sehingga trafiknya tetap perlu dipantau. Kami meneliti keandalan IDS untuk trafik yang melewati jaringan uji 5G.

**2. Apakah serangan ini khusus 5G?**
> Tidak. DoS dan *port scan* juga terjadi di jaringan lain. Konteks 5G berasal dari jaringan uji, perangkat yang terhubung lewat 5G, dan target di MEC.

**3. Apa masalah utama penelitian ini?**
> Skor model di 5G-NIDD bisa sangat tinggi, tetapi sebagian dapat berasal dari penanda posisi data. Dataset ini juga punya data hampir identik dengan label berbeda. Kami mengukur dampaknya, lalu menguji model di segmen lain.

**4. Kenapa `Seq` dan `Offset` disebut kebocoran?**
> Manual Argus menjelaskan `Seq` sebagai nomor urut Argus dan `Offset` sebagai posisi byte rekaman. Dalam uji awal, gabungan keduanya menghasilkan akurasi 97,99% tanpa fitur perilaku trafik. Kami memakai istilah kebocoran karena penanda pencatatan ini dapat membantu menebak label, bukan karena kami menganggapnya sengaja dibuat.

**5. Bukankah `Seq` dan `Offset` sudah dibahas penelitian lain?**
> Ya, sehingga kami tidak mengklaim sebagai yang pertama. Abraheem dkk. membahas klasifikasi biner dengan pembagian acak. Kami berencana menggabungkan evaluasi 9 kelas dan biner, konsistensi label, uji antarsegmen dua arah, pola baru, dan pengaruh TTL.

**6. Kenapa yakin 281.529 baris itu bermasalah?**
> Kami memeriksanya di data resmi yang menyimpan IP, port, IP-ID, dan waktu. Ke-281.529 baris Benign di BS1 identik dengan UDP Flood BS2 pada waktu, port sumber acak, dan IP-ID. IP sumbernya juga sama dengan penyerang BS2 (`10.155.15.7`). Artinya, paket yang sama terekam di kedua base station. Di BS1, paket itu diberi label Benign karena IP-nya bukan penyerang BS1.

**7. Kenapa data Benign yang dibuang, bukan UDP Flood?**
> Data resmi menunjukkan bahwa kelompok Benign itu adalah paket serangan dari penyerang BS2 yang ikut terekam di BS1. Dengan membuangnya, satu salinan flow tetap dipertahankan dengan label yang benar. Tanpa langkah ini, paket yang sama juga akan muncul di data latih dan tes saat model diuji antar-base-station. Kami tetap menguji dua perlakuan lain: mengubah labelnya menjadi UDP Flood, dan membuang kedua kelompok.

**8. Apakah ini berarti memilih data supaya skornya bagus?**
> Tidak. Aturan ditentukan dari kecocokan data, bukan kesalahan model, dan berlaku sama untuk semua model. Hasil data asli dan dua cara penanganan lainnya juga akan dilaporkan.

**9. Kenapa akurasi data asli tanpa `Seq` dan `Offset` sekitar 76%?**
> Sekitar 52% baris punya pola 46 fitur yang muncul dengan lebih dari satu label. Dengan prediksi yang konsisten untuk pola yang sama, akurasi maksimum pada file ini sekitar 76,85%.

**10. Kalau skor data bersih sangat tinggi, apakah model siap dipakai?**
> Belum. Kedua segmen masih berasal dari testbed, target, dan tool yang sama. Model perlu diuji di jaringan, waktu, dan serangan yang berbeda.

**11. Apakah segmen 1 dan 2 pasti merupakan BS1 dan BS2?**
> Ya. Kami mencocokkannya dengan file resmi per serangan untuk setiap base station. Jumlah baris dan jumlah Benign di 20 file itu sama persis dengan 20 blok di `Combined.csv`.

**12. Kenapa TTL bisa menjadi masalah?**
> TTL membantu membedakan UDP Scan dari UDP Flood di dataset ini. Namun, pada satu uji biner antarsegmen, 2.871 SYN Flood dengan TTL 64 atau 255 lolos. Tanpa TTL dan hop, tidak ada SYN Flood yang lolos, tetapi FPR naik dari 0,002% menjadi 0,128%. Pada klasifikasi 9 kelas, recall UDP Scan juga turun menjadi sekitar 2%.

**13. Kenapa tidak memakai deep learning?**
> Masalah utamanya adalah kualitas data dan cara evaluasi. Model pohon merupakan pembanding yang kuat untuk data tabel. Model lain, termasuk deep learning, tidak bisa melewati batas dari fitur identik yang labelnya bertentangan.

**14. Kenapa tidak memakai SMOTE?**
> SMOTE membuat data sintetis dan bisa menghasilkan kombinasi fitur jaringan yang tidak realistis. Kami mulai dengan membandingkan model tanpa bobot dan dengan bobot kelas. SMOTE hanya bisa menjadi eksperimen tambahan di data latih.

**15. Apakah data Kaggle bisa dipercaya?**
> SHA-256 file Kaggle kami sama persis dengan `Combined.csv` yang kami unduh langsung dari repositori resmi (Etsin, University of Oulu). Isinya identik, tetapi hash tidak membuktikan bahwa semua labelnya benar. Karena itu, kami juga mengaudit labelnya.

**17. [Pembaruan] Kenapa hasil acak tidak cukup, padahal datanya sudah dibersihkan?**
> Argus memecah satu flow panjang menjadi banyak baris. Pada pembagian acak, 88% baris tes berasal dari flow yang juga ada di data latih. Karena itu, kami menambahkan pembagian per flow dan uji antar-base-station.

**16. Apa manfaat penelitian ini bagi pengelola jaringan?**
> Penelitian ini menunjukkan bahwa akurasi saja tidak cukup untuk memilih IDS. Pengelola juga perlu melihat alarm palsu, serangan yang lolos, dan performa model di bagian jaringan lain.

---

## 14. Glosarium

| Istilah | Arti |
|---|---|
| **5-tuple** | IP sumber, IP tujuan, port sumber, port tujuan, dan protokol |
| **Argus** | Alat untuk mengubah data paket menjadi ringkasan flow |
| **Base station** | Perangkat yang menghubungkan perangkat pengguna dengan jaringan seluler |
| **Benign** | Trafik yang diberi label normal |
| **Confusion matrix** | Tabel jumlah prediksi yang benar dan salah untuk setiap kelas |
| **Deduplikasi** | Penghapusan baris berulang berdasarkan aturan tertentu |
| **DoS** | Serangan untuk mengganggu ketersediaan layanan |
| **Detection rate** | Persentase serangan yang dikenali sebagai serangan apa pun |
| **Flow** | Ringkasan komunikasi jaringan |
| **FPR** | Persentase Benign yang dikira serangan |
| **GTP-U** | Protokol untuk membawa data pengguna di jaringan seluler |
| **IDS** | Sistem yang mendeteksi dan melaporkan aktivitas mencurigakan |
| **Kebocoran data** | Informasi yang seharusnya tidak tersedia memengaruhi pelatihan atau evaluasi model |
| **Macro-F1** | Rata-rata F1 dari semua kelas dengan bobot yang sama |
| **MEC** | Komputasi di dekat pengguna atau tepi jaringan |
| **NSA** | Arsitektur awal 5G yang masih menggunakan dukungan jaringan 4G |
| **PCAP** | File yang berisi hasil rekaman paket |
| **Pola fitur** | Kombinasi nilai dari semua fitur yang dibandingkan |
| **Recall** | Persentase data suatu kelas yang berhasil dikenali |
| **Record `Status`** | Record Argus yang ditulis berkala selama flow masih aktif; satu flow bisa punya banyak record |
| **Segmen** | Dua bagian `Combined.csv` yang dipisahkan ketika indeks kembali ke nol. Sudah terbukti sama dengan BS1 dan BS2 |
| **SHA-256** | Kode untuk memeriksa apakah isi file sama |
| **SHAP** | Metode untuk menjelaskan pengaruh fitur terhadap prediksi model |
| **Testbed** | Lingkungan yang dibuat untuk pengujian |
| **TTL** | Nilai di paket IP yang berkurang saat paket melewati router |

---

## 15. Referensi

### 15.1 Referensi utama

1. Samarakoon, S., dkk. (2022). *5G-NIDD: A Comprehensive Network Intrusion Detection Dataset Generated over 5G Wireless Network*. arXiv:2212.01298. https://doi.org/10.48550/arXiv.2212.01298
2. Siriwardhana, Y., Samarakoon, S., Porambage, P., Liyanage, M., Chang, S.-Y., Kim, J., Kim, J., & Ylianttila, M. (2025). Descriptor: 5G Wireless Network Intrusion Detection Dataset (5G-NIDD). *IEEE Data Descriptions, 2*, 358-369. https://doi.org/10.1109/IEEEDATA.2025.3592888
3. Abraheem, A. S. A., Arhoumah, A. S. R., Fokla, H. S. A., & Basheer, M. M. A. (2026). Feature-Selected Machine Learning for 5G Intrusion Detection: Leakage-Aware Evaluation and Sensitivity to Sequence Metadata in 5G-NIDD. *Wadi Alshatti University Journal of Pure and Applied Sciences, 4*(2). https://doi.org/10.63318/waujpasv4i2_14
4. trungdatrung. (2026). *5G_IDS_Project* [Repositori GitHub; belum ditemukan publikasi *peer review*]. https://github.com/trungdatrung/5G_IDS_Project
5. Uccello, F., & Nadjm-Tehrani, S. (2026). *Feature Attribution in 5G Intrusion Detection: A Statistical vs. Logic-Based Comparison* (v2). arXiv:2509.10206. https://arxiv.org/abs/2509.10206
6. Sommer, R., & Paxson, V. (2010). Outside the Closed World: On Using Machine Learning for Network Intrusion Detection. *2010 IEEE Symposium on Security and Privacy*, 305-316. https://doi.org/10.1109/SP.2010.25
7. Engelen, G., Rimmer, V., & Joosen, W. (2021; tahun perlu dicek kembali). Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study. Salinan yang ditemukan saat pencarian: https://lirias.kuleuven.be/retrieve/713070 (cek kembali kecocokan dokumennya)
8. Arp, D., Quiring, E., dkk. (2022). Dos and Don'ts of Machine Learning in Computer Security. *31st USENIX Security Symposium*, 3971-3988. https://www.usenix.org/conference/usenixsecurity22/presentation/arp
9. Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns, 4*(9), 100804. https://doi.org/10.1016/j.patter.2023.100804
10. Flood, R., Engelen, G., Aspinall, D., & Desmet, L. (2024). Bad Design Smells in Benchmark NIDS Datasets. *2024 IEEE European Symposium on Security and Privacy*. https://ieeexplore.ieee.org/document/10629000
11. OpenArgus. *ra(1): Argus client manual*. https://github.com/openargus/clients/blob/master/man/man1/ra.1 (diakses 30 November 2026)
12. 3GPP. *TS 33.501: Security architecture and procedures for 5G System*. Versi dan bagian yang sesuai belum diperiksa.

Artikel [2] adalah publikasi resmi tentang dataset. Halaman dataset juga meminta artikel tersebut dikutip. Nama penulis, halaman, dan DOI-nya diambil dari daftar pustaka [3], jadi **perlu dicek di IEEE Xplore**.

### 15.2 Dataset

- 5G-NIDD, IEEE DataPort. https://doi.org/10.21227/xtep-hv36
- 5G-NIDD, Etsin (Fairdata, University of Oulu), CC BY 4.0. https://doi.org/10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361 (diunduh 1 Desember 2026)
- Salinan yang di-download: https://www.kaggle.com/datasets/humera11/5g-nidd-dataset (diakses 30 November 2026)

### 15.3 Sumber yang masih perlu dibaca

Rincian berikut berasal dari daftar pustaka [3] atau hasil pencarian dan belum dicek langsung:

- Bouke, M., & Abdullah, A. (2024). An Empirical Assessment of ML Models for 5G Network Intrusion Detection: A Data Leakage-Free Approach. https://doi.org/10.1016/j.prime.2024.100590
- Patnaik, P., dkk. (2026). TinyML Driven Intrusion Detection for 5G Network Slices with Leakage-Free Validation. https://doi.org/10.62762/NGCST.2026.664893
- Lassoued, N., Filali, I., & Ejbali, R. (2026). Supervised Machine Learning-Based Intrusion Detection for 5G Networks: Evaluation on the 5G-NIDD Dataset. https://doi.org/10.3390/computers15060362
- *Bidirectional Cross-Dataset Generalization and Label-Efficient Adaptation for 5G Network Intrusion Detection*. https://www.researchgate.net/publication/415323776_Bidirectional_Cross-Dataset_Generalization_and_Label-Efficient_Adaptation_for_5G_Network_Intrusion_Detection
- Baca secara lengkap [1]-[5], terutama bagian hasil, keterbatasan, dan kode pembersihan pada [4].

---

## 16. Lampiran: cara mengulang uji awal

### 16.1 File pendukung

| File | Isi |
|---|---|
| [01_eda.py](uji_awal_5gnidd/01_eda.py) | Pemeriksaan dasar kelas, nilai kosong, dan duplikat |
| [02_cek_label.py](uji_awal_5gnidd/02_cek_label.py) | Pemeriksaan segmen, blok, dan label yang bertentangan |
| [03_audit_salinan.py](uji_awal_5gnidd/03_audit_salinan.py) | Pencocokan salinan baris demi baris dan batas akurasi |
| [04_eksperimen.py](uji_awal_5gnidd/04_eksperimen.py) | Uji kebocoran, pembersihan, antarsegmen, dan pemilihan fitur |
| [05_diagnosis.py](uji_awal_5gnidd/05_diagnosis.py) | Analisis kesalahan SYN Flood dan UDP Scan |
| [06_diagnosis_tambahan.py](uji_awal_5gnidd/06_diagnosis_tambahan.py) | Pemeriksaan TTL, blok, dan versi library |
| `uji_awal_5gnidd/baris_salinan_benign.csv` | Posisi 281.529 baris Benign di kelompok A, dimulai dari 0 |
| `uji_awal_5gnidd/log_*.txt` | Hasil setiap skrip |

Distribusi protokol dan persentase nilai kosong per protokol dihitung saat pemeriksaan sebelumnya. Persentase baris tes yang polanya juga ada di data latih (73,15%) berasal dari uji awal sebelumnya. **Ketiganya belum termasuk dalam enam skrip di atas dan harus dihitung ulang di notebook akhir.**

### 16.2 Perintah

Jalankan dari folder UAS. Beberapa skrip membutuhkan waktu beberapa menit.

Cek kesamaan file:

```powershell
Get-FileHash -Algorithm SHA256 "data\topik2_5gnidd\Combined.csv"
```

Pemeriksaan dasar:

```powershell
python -X utf8 "uji_awal_5gnidd\01_eda.py" "data\topik2_5gnidd\Combined.csv"
```

Pemeriksaan label:

```powershell
python -X utf8 "uji_awal_5gnidd\02_cek_label.py" "data\topik2_5gnidd\Combined.csv"
```

Audit salinan. Hasilnya disimpan ke file baru supaya daftar yang dipakai uji awal tidak tertimpa:

```powershell
python -X utf8 "uji_awal_5gnidd\03_audit_salinan.py" "data\topik2_5gnidd\Combined.csv" "uji_awal_5gnidd\baris_salinan_ulang.csv"
```

Eksperimen utama:

```powershell
python -X utf8 "uji_awal_5gnidd\04_eksperimen.py" "data\topik2_5gnidd\Combined.csv" "uji_awal_5gnidd\baris_salinan_benign.csv"
```

Diagnosis kesalahan:

```powershell
python -X utf8 "uji_awal_5gnidd\05_diagnosis.py" "data\topik2_5gnidd\Combined.csv" "uji_awal_5gnidd\baris_salinan_benign.csv"
```

Diagnosis tambahan:

```powershell
python -X utf8 "uji_awal_5gnidd\06_diagnosis_tambahan.py" "data\topik2_5gnidd\Combined.csv" "uji_awal_5gnidd\baris_salinan_benign.csv"
```

Waktu latih dan prediksi dapat berbeda setiap kali skrip dijalankan. Skor model juga bisa sedikit berbeda jika versi library atau perangkat kerasnya berubah.

> **Catatan metode:** skrip 03 awalnya memilih kelompok A sebagai baris Benign yang pola fiturnya juga dimiliki serangan. Hasilnya lalu dicocokkan dengan UDP Flood segmen 2 sesuai urutan. Di notebook akhir, aturan penghapusan sebaiknya langsung memakai **pencocokan berurutan antara blok 5 dan 15**, supaya alasannya lebih jelas dan mudah diperiksa. **[Pembaruan]** Dengan `fields_preserved`, aturan yang paling sederhana adalah `Label = Benign` dan `DstAddr = 10.41.150.68` di BS1.

### 16.3 [Pembaruan] Audit data resmi

Skrip dan log audit data resmi ada di [`audit_resmi_5gnidd/`](audit_resmi_5gnidd/). Cara menjalankannya dijelaskan di [Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md, Bagian 9](Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md#9-lampiran-cara-mengulang). Folder `uji_awal_5gnidd/` dan `data/topik2_5gnidd/` tidak ada di folder UAS ini. `Combined.csv` resmi di `data/5gnidd_resmi/extract/` identik dengan file Kaggle, jadi bisa dipakai untuk menjalankan skrip uji awal.
