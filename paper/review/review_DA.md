# Laporan Devil's Advocate Reviewer

Naskah: "Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset" (paper_v1, 36 hlm)
Sumber verifikasi: `paper/script/kaggle_results/` (results.jsonl 243 run, summary_*.csv, headline.json, audit.json, confusions.jsonl, synflood_breakdown.jsonl)

---

## 1. Strongest Counter-Argument

Kesimpulan utama naskah, "skor 99% pada 5G-NIDD sebagian besar mengukur cara data dibagi, bukan kemampuan mendeteksi" (Abstrak, Bab VI), dibantah oleh tabel naskah sendiri. Setelah 23% baris bermasalah (grup A) dibuang, XGBoost dengan 46 fitur perilaku mencapai macro-F1 0,9964 pada pembagian acak, 0,9934 per flow (tanpa ICMP), 0,9942 pada BS1→BS2, dan 0,98 pada subset pola yang belum pernah dilihat (P4). Hampir semua skema pembagian memberi skor ~99%. Naskah sendiri menilai H5 (pembagian acak menaikkan skor) hanya "didukung sebagian". Jadi skor 99% pada data bersih sebagian besar memang nyata. Yang membuat angka di paper asli menyesatkan adalah **konstruksi dataset** (konflik label grup A yang ditutupi Seq/Offset), bukan **cara pembagian**.

Satu-satunya penurunan besar (0,9023, BS2→BS1) berasal dari satu kelas (SYN Flood), satu arah uji, satu sesi serangan per base station, dan satu model. Decision Tree dan Random Forest pada konfigurasi yang sama tetap mendeteksi 100% dan 98,65% SYN Flood. Jadi efek "TTL" sebenarnya interaksi XGBoost×TTL pada n=1 sesi, bukan sifat umum fitur lokasi. Rekomendasi praktisnya juga goyah. Membuang TTL memang menaikkan deteksi SYN Flood, tetapi pada tingkat flow, unit yang naskah sendiri sebut "lebih dekat dengan cara analis melihat alarm", alarm palsu naik 20 kali lipat (2 → 41 flow Benign BS1). Itu kebalikan dari klaim abstrak "dengan FPR yang lebih rendah". Dengan begitu, sumbangan yang bertahan adalah errata dataset yang solid (Seq/Offset, grup A, ICMP dua flow). Klaim tentang unit evaluasi, generalisasi lokasi, peringkat model, dan desain dua tahap dirumuskan jauh lebih kuat daripada yang didukung bukti.

---

## 2. Issue List

### CRITICAL

**C1. Kesimpulan utama tidak sesuai dengan bukti sendiri** (overgeneralization, logika)
- Lokasi: Abstrak "Conclusion" (hlm 1); Bab VI kalimat pertama (hlm 33); 5.1 (hlm 27); 5.3.
- Masalah: Bukti E3/E4/E8 menunjukkan skor ~0,99 pada data B di hampir semua skema (acak 0,9964; per pola 0,9942; per flow tanpa ICMP 0,9934; BS1→BS2 0,9942; Fsrc acak 0,9940). Penurunan besar hanya terjadi pada BS2→BS1×XGBoost. H5 sendiri berstatus "Sebagian". Kalimat "sebagian besar mengukur cara data dibagi" menyalahkan unit pembagian, padahal penyebab dominan di data asli adalah label (76,85%) dan penanda posisi (Seq/Offset).
- Perbaikan: Rumuskan ulang kalimat kesimpulan, misalnya: "Skor 99% pada data asli bergantung pada penanda posisi yang menutupi konflik label. Setelah konflik itu dibuang, fitur perilaku memang mencapai ~99% pada sebagian besar skema, tetapi rapuh untuk kelas tertentu (SYN Flood) ketika lokasi capture berganti, dan beberapa kelas hanya diwakili 1–2 sesi." Samakan Abstrak, 5.1, dan Bab VI dengan kalimat ini.

**C2. Klaim "membuang TTL/hop ... dengan FPR yang lebih rendah" berbalik pada tingkat flow** (cherry-picking unit metrik, rantai sebab-akibat)
- Lokasi: Abstrak (hlm 1); 4.5 paragraf 1 "tanpa menambah alarm palsu" (hlm 24); Tabel 4.4; 5.5 paragraf alarm per jam (hlm 30); Gambar 5.5; Bab VI.
- Masalah: Naskah (3.2.8) menyebut metrik per flow "lebih dekat dengan cara analis melihat alarm", tetapi klaim FPR E5 hanya memakai FPR per baris. results.jsonl, XGBoost biner data B:

  | Arah | Fitur | FPR baris | FPR flow | Flow Benign salah (turunan) |
  |---|---|---|---|---|
  | BS2→BS1 | F2 | 0,094% | 0,025% | 2 dari 8.022 |
  | BS2→BS1 | F3 | 0,051% | 0,511% | 41 dari 8.022 |
  | BS1→BS2 | F2 | 0,010% | 0,081% | 4 dari 4.969 |
  | BS1→BS2 | F3 | 0,034% | 0,302% | 15 dari 4.969 |

  (Penyebut diturunkan dari nilai flow_fpr. 2/8022 = 0,000249314… dan 41/8022 = 0,0051109… cocok sampai digit terakhir.) Per flow, membuang TTL menaikkan alarm palsu 20× di BS1 dan ~4× di BS2. Pada BS1→BS2, FPR per baris pun naik (0,01%→0,03%), tetapi tidak disebut.
- Perbaikan: Tambahkan kolom "FPR per flow" ke Tabel 4.4 (datanya sudah ada di summary_E5.csv). Ganti "tanpa menambah alarm palsu" dengan pernyataan trade-off yang jujur: deteksi SYN Flood naik, alarm palsu per flow naik. Hitung ulang alarm per jam di 5.5 dengan jumlah flow Benign per jam, bukan record. Desain dua tahap (Gambar 5.5) harus mencantumkan biaya ini.

### MAJOR

**M1. Narasi "peringkat model terbalik" dan rekomendasi model sederhana memilih metrik dan arah yang menguntungkan** (cherry-picking)
- Lokasi: 4.4 (hlm 22), 5.3 (hlm 29), Gambar 4.11, Gambar 5.4, Tabel 5.1 H3.
- Masalah:
  (a) Decision Tree "unggul" di BS2→BS1 hanya menurut macro-F1. FPR-nya 9× XGBoost (0,18% vs 0,02%). Di BS1→BS2, FPR DT 0,43%, setara ~105 alarm palsu per jam menurut Persamaan 2.8 naskah sendiri, di atas angka yang naskah sebut memicu kelelahan alarm. Per flow, FPR DT BS1→BS2 adalah 2,19% (sekitar 109 dari 4.969 flow Benign), sedangkan XGBoost 0,12%. Kalimat "model yang murah dan stabil lintas lokasi" tidak berlaku untuk DT di arah ini.
  (b) Random Forest (peringkat 2 di BS2→BS1) meloloskan **29.991** dan **16.378** record UDP Flood pada seed 0 dan 1 (DR 95,10 ± 4,67%). Jumlah ini 6–10× lebih banyak serangan lolos daripada XGBoost (2.820 SYN Flood). Naskah menulis bahwa penurunan "hampir seluruhnya berasal dari SYN Flood" dan bahwa SYN Flood adalah "satu-satunya kelas yang rapuh". Itu hanya benar untuk XGBoost.
- Perbaikan: Tambahkan tabel kecil "serangan lolos per kelas dan alarm palsu (baris & flow) per model per arah". Semua datanya ada di results.jsonl (det_* × n_*, flow_fpr). Ganti "peringkat terbalik" dengan "peringkat bergantung pada metrik, arah, dan seed". Laporkan ketidakstabilan RF. Batasi Gambar 5.4 secara eksplisit ke XGBoost.

**M2. "Generalisasi lokasi" bertumpu pada n = 1 sesi per kelas per BS dan dikacaukan banyak variabel** (overgeneralization, inferensi statistik)
- Lokasi: RQ4; 4.4; 5.3; Abstrak ("model terbaik ... belum tentu terbaik di lokasi baru"); Bab VI.
- Masalah: Tiap kelas serangan di tiap BS berasal dari satu sesi, satu IP penyerang, dan satu run tool (4.1.2). BS1 vs BS2 dengan demikian sekaligus berarti sesi berbeda, perangkat penyerang berbeda, titik capture berbeda, dan mungkin hari berbeda. Simpangan baku ± 0,0000 dari 3 seed pada data tes tetap memberi kesan presisi palsu. Variansi yang relevan adalah antar-sesi, dan itu tidak bisa diukur. SYN Flood BS1 hanya 376 flow dari satu sesi. Keterbatasan #1 menyebut "dua lokasi saja", tetapi Abstrak dan Kesimpulan tidak dibatasi.
- Perbaikan: Sebut uji ini "lintas base station (satu sesi per kelas)" di Abstrak dan Bab VI. Ganti ± sd seed dengan catatan "data tes tetap; sd hanya variasi pelatihan" di caption tabel, bukan hanya di 3.2.7. Laporkan jumlah flow di samping recall per kelas. Turunkan kalimat "model terbaik belum tentu terbaik di lokasi baru" menjadi "pada dua arah uji yang tersedia".

**M3. Efek TTL diatribusikan ke fitur, padahal bergantung pada model** (rantai sebab-akibat)
- Lokasi: Abstrak "Fitur TTL membuat hanya 40,09% SYN Flood BS1 terdeteksi"; 4.5; H4; 5.5 desain dua tahap.
- Masalah: E5 hanya menguji XGBoost. Pada konfigurasi F2 BS2→BS1, DT dan RF yang sama-sama memakai TTL mendeteksi 100% dan 98,65% SYN Flood. TTL bukan penyebab cukup, yang terjadi adalah interaksi XGBoost×TTL. Rekomendasi "detektor biner tanpa TTL" diturunkan dari satu model.
- Perbaikan: Tulis "Pada XGBoost, fitur TTL ...". Tambahkan baris DT/RF F2 ke Tabel 4.4 (det_SYNFlood sudah ada). Di 5.5, nyatakan bahwa membuang TTL adalah salah satu opsi, dengan opsi lain berupa pilihan model atau validasi lokal.

**M4. E1 memakai akurasi, metrik yang naskah sendiri tolak** (cherry-picking metrik)
- Lokasi: 4.2 (hlm 18) "sekitar 21 poin persentase di atas batas 76,85%"; Abstrak; Bab VI RQ1; 5.4.
- Masalah: 2.1.7 menyatakan akurasi tidak layak sebagai metrik utama. Dengan macro-F1, Seq+Offset (0,8597) **lebih rendah** daripada 46 fitur pada data yang sama (XGB 0,9228, DT 0,9254). Keunggulan 21 poin akurasi hampir seluruhnya berasal dari kemampuan Seq/Offset memisahkan grup A, yang menempati satu blok (blok 5). Itu bukan bukti bahwa Seq/Offset "membawa informasi label" secara umum. Klaim 5.4 bahwa angka paper asli "tidak dapat dibaca sebagai kemampuan mendeteksi" juga terlalu kuat, karena data B dengan 46 fitur perilaku mencapai akurasi 99,72%.
- Perbaikan: Sajikan macro-F1 berdampingan dengan akurasi dan jelaskan bahwa keunggulan akurasi Seq/Offset terkonsentrasi pada grup A. Ubah 5.4 menjadi: "angka paper asli memadukan sinyal perilaku yang nyata dengan penanda posisi yang menutupi konflik label pada ~23% baris".

**M5. Uji pendahuluan memakai data tes yang sama untuk membentuk hipotesis (HARKing) dan menghasilkan dua set angka** (bias konfirmasi)
- Lokasi: 4.1.5 (Gambar 4.6), 4.1.6 (Gambar 4.7), 4.2 ("angka uji awal 97,99%"), H4, H6, 5.5.
- Masalah: H4 dan H6 dirumuskan setelah melihat hasil arah BS2→BS1 pada data tes yang sama, lalu "dikonfirmasi" E5/E10 pada data dan arah yang sama. Itu bukan konfirmasi independen. Naskah juga memuat dua set angka untuk eksperimen yang hampir sama: recall SYN Flood 11,2% (prelim) vs 13,43% (final); 2.871 vs 2.820 SYN Flood → Benign (9 kelas); 1.385 REQ "dikira port scan" vs 1.328 (F2) / 1.372 (F3). Pembaca sulit tahu mana yang resmi.
- Perbaikan: Pindahkan uji pendahuluan ke lampiran atau hapus. Nyatakan bahwa H4 dan H6 bersifat eksploratif (post hoc) dan statusnya "konsisten", bukan "didukung secara konfirmatori". Pakai satu sumber angka (kaggle_results) di teks inti. Ini juga menghemat ~2 halaman untuk target ≤20 halaman.

**M6. Terjemahan alarm per jam memakai konstruk yang lemah** (validitas konstruk)
- Lokasi: 2.1.8, 5.5, Gambar 5.3, Tabel 5.2 (Performance), Bab VI RQ5.
- Masalah: (a) Unitnya record Argus, padahal jumlah record bergantung pada interval Status Argus. (b) Laju 24.526 record/jam mencampur dua BS dan didominasi satu aliran UDP (57% Benign). (c) "Di bawah ambang kelelahan alarm" tidak punya ambang yang didefinisikan atau dikutip, dan Axelsson (2000) tidak memberi angka ambang. (d) Lihat C2: per flow, kesimpulannya berbalik.
- Perbaikan: Hitung alarm palsu per flow per jam per BS (flow Benign BS1 = 8.022, BS2 = 4.969, dibagi durasi rekaman masing-masing). Hapus frasa "ambang kelelahan" atau kutip sumber yang memberi angka. Nyatakan bahwa base rate ini khas testbed dan tidak mewakili jaringan operator.

**M7. Penjelasan kausal atas angka 71% Abraheem dkk. dan perbandingan yang tidak setara** (rantai sebab-akibat)
- Lokasi: 4.1.3 akhir (hlm 15), 5.1, 5.4 ("selaras dengan angka mereka").
- Masalah: Batas 76,85% adalah batas atas untuk 46 fitur. Abraheem memakai Top-10 fitur, target biner, akurasi 71%, dan selisih ~6 poin tidak dijelaskan. Naskah membandingkan akurasi XGBoost 9 kelas (76,53%) dengan angka biner mereka. Run biner data A F2 P1 juga tidak ada di results.jsonl, sehingga "selaras" tidak punya pembanding langsung.
- Perbaikan: Ganti "menjelaskan" dengan "konsisten dengan" atau "memberi batas atas bagi". Jika daftar Top-10 mereka diketahui, hitung batas Persamaan 2.1 untuk subset itu dengan skrip audit lokal (ringan, tanpa Kaggle).

**M8. "Label diperbaiki" tidak akurat, dan pembingkaian "label salah" mengabaikan definisi label per titik capture** (logika, terminologi)
- Lokasi: Abstrak ("Setelah label diperbaiki"), 4.3, 5.1, Gambar 5.1.
- Masalah: Versi B **membuang** 281.529 baris, tidak memperbaiki labelnya (perbaikan label adalah S1). Naskah juga menyebut S1 "benar secara semantik dari sudut pandang BS1". Artinya aturan pelabelan "serangan = IP penyerang BS ini" bisa jadi keputusan desain, bukan kesalahan. Dengan aturan itu, tugasnya menjadi "deteksi serangan yang berasal dari sel ini", yang memang tidak bisa diselesaikan oleh fitur tanpa IP. Masalahnya lebih tepat disebut definisi tugas yang tidak konsisten daripada label yang keliru.
- Perbaikan: Ganti "label diperbaiki" dengan "baris berlabel bertentangan dibuang (B) atau dilabel ulang (S1)". Tambahkan satu paragraf di 4.1.2 atau 5.7 tentang tafsiran alternatif ini, dan sebutkan bahwa konfirmasi dari pembuat dataset belum diperoleh.

### MINOR

- **m1.** 4.1.4 (hlm 16) memakai pembagian acak 70:30 untuk angka 88,26%, sedangkan P1 adalah 85:15 (3.2.4). Samakan, atau jelaskan bahwa dengan 85:15 porsinya lebih tinggi.
- **m2.** 3.2.1 menyebut pencocokan pada "44 fitur", sedangkan 4.1.2 menyebut "46 fitur". Pilih satu dan jelaskan.
- **m3.** Tabel 4.3: baris data A dan B arah BS2→BS1 (DT/RF/XGB) memiliki DR dan Macro-F1 P4 yang identik. Ini benar, karena data latih BS2 sama dan grup A tidak masuk P4, tetapi tanpa catatan pembaca akan menyangkanya salah salin. Tambahkan catatan kaki.
- **m4.** 4.1.3: "hanya 9 record yang masih bertentangan", sedangkan ceiling_B_9c = 0,9999957 berarti ~4 record yang pasti salah. Jelaskan bahwa 9 record bertentangan menghasilkan 4 kesalahan minimum.
- **m5.** 4.1.6: "dTtl 59 (222.247 flow)" kemungkinan record, bukan flow. Periksa unitnya.
- **m6.** 5.1: "Lapis pertama dan ketiga mengubah skor tanpa mengubah apa yang dipelajari model" tidak didukung analisis apa pun tentang apa yang dipelajari model (tanpa importance atau SHAP). Hapus atau lunakkan.
- **m7.** H7 bersifat hampir tautologis. S2 BS2→BS1 (0,6207) "dimaafkan" karena tidak sebanding. Tulis "tidak dapat diuji pada arah BS2→BS1" daripada "didukung".
- **m8.** Tabel 5.2: "Accounting: satu aliran UDP mendominasi 57% Benign" tidak terkait fungsi accounting di FCAPS (penagihan/penggunaan sumber daya). Pindahkan ke Performance atau hapus.
- **m9.** Intro hlm 1–2 (Ericsson, Cloudflare, BSSN, Gambar 1.1) tidak terkait argumen audit. Kandidat pemangkasan untuk target ≤20 halaman.
- **m10.** Intro hlm 2 menyebut "lima kemungkinan sumber" (Gambar 1.2), lalu "keempat sumber semu". Jelaskan bahwa satu dari lima adalah sumber sah.
- **m11.** Hash SHA-256 di Tabel 3.3 terpotong ke baris berikutnya. Gunakan font monospasi kecil atau pindahkan ke lampiran.

---

## 3. Penjelasan Alternatif yang Diabaikan

1. **TTL mengukur topologi titik capture, bukan "lokasi" base station.** SYN Flood BS2 seluruhnya ber-sTtl 63 (satu hop sesudah pengirim), sedangkan di BS1 sebagian ber-TTL 64/255, dan Benign BS2 ber-TTL 64/255. Polanya cocok dengan dua titik capture yang berjarak hop berbeda dari penyerang. Penjelasan ini juga cocok dengan temuan bahwa capture BS1 berisi trafik BS2 (grup A). Kedua temuan mungkin bersumber dari satu hal, yaitu topologi mirroring/capture, sehingga uji "lintas BS" lebih tepat disebut uji lintas titik capture.
2. **Record RST ber-TTL 64 mungkin paket RST dari kernel penyerang** (respons terhadap SYN-ACK yang tidak diharapkan, artefak umum hping3), bukan paket SYN flood itu sendiri. Jika begitu, "SYN Flood lolos sebagai Benign" sebagian adalah record arah balik yang ambigu secara semantik.
3. **Keunggulan DT di BS2→BS1 bisa jadi kebetulan pemilihan split** (tie-breaking pada fitur yang setara), bukan karena "model sederhana menyerap lebih sedikit ciri lokasi". DT deterministik, dan tanpa variasi sesi tidak ada cara membedakan keduanya.
4. **Seq/Offset unggul di akurasi terutama karena grup A berada di satu blok.** Penjelasan yang lebih sederhana daripada "membawa informasi label yang tidak dimiliki fitur perilaku" adalah "memisahkan satu blok yang labelnya bertentangan".
5. **Ketidakstabilan RF (UDP Flood lolos 0–30 ribu antar-seed)** menunjukkan bahwa varians pelatihan pada BS2 itu sendiri bisa sebesar efek lokasi. Ini melemahkan atribusi penurunan BS2→BS1 ke "ciri lokasi".
6. **Grup A sebagai definisi tugas, bukan kesalahan label** (lihat M8).

## 4. Perspektif Pemangku Kepentingan yang Hilang

- **Pembuat dataset (Univ. Oulu):** belum ada hak jawab atau konfirmasi mekanisme capture. Satu email ke penulis dataset (atau pernyataan bahwa sudah dihubungi) akan memperkuat klaim "forensik".
- **Analis SOC:** biaya serangan lolos vs alarm palsu tidak simetris. Naskah tidak memberi kerangka pembobotan, sehingga "DT lebih baik" atau "drop TTL lebih baik" tidak bisa diputuskan. Agregasi alarm per flow vs per host vs per sesi juga tidak dibahas.
- **Peneliti yang sudah memakai 5G-NIDD:** naskah tidak menyediakan artefak yang langsung bisa dipakai, misalnya daftar indeks grup A atau CSV pembagian per flow/BS. Rilis daftar indeks akan menjadi kontribusi paling berguna.
- **Operator 5G SA/komersial:** data NSA testbed dengan DoS/scan dari 2 Raspberry Pi. Klaim untuk "pengelola jaringan sebelum memasang IDS di base station baru" perlu dibatasi ke konteks ini.

## 5. Uji "So What?"

- **Untuk pengguna 5G-NIDD: lolos kuat.** Buang Seq/Offset, buang atau label ulang 281.529 baris grup A, perhatikan bahwa ICMP Flood hanya 2 flow. Tiga poin ini konkret, terverifikasi, dan mengubah praktik.
- **Untuk ilmu evaluasi IDS secara umum: lemah.** "Bagi per flow, uji lintas domain, laporkan recall per kelas" sudah ada di Arp dkk. (2022), Apruzzese dkk. (2023), dan Engelen dkk. (2021). Bukti naskah malah menunjukkan bahwa pembagian per flow hampir tidak mengubah skor di dataset ini.
- **Untuk operator: belum lolos.** Desain dua tahap belum diuji sebagai pipeline, dan biaya alarm palsunya per flow naik (C2).
- Rekomendasi: posisikan kontribusi utama sebagai **errata forensik 5G-NIDD plus satu studi kasus kerapuhan lintas capture**, bukan sebagai protokol evaluasi umum.

## 6. Observasi Non-defect (kekuatan nyata)

- Bukti salinan grup A sangat kuat: kesamaan berurutan StartTime, port acak (65.508 nilai), dan IP-ID pada 281.529 baris, ditambah verifikasi SHA-256 berkas resmi. Ini standar forensik yang jarang dalam paper IDS mahasiswa.
- Batas akurasi Persamaan 2.1 (76,85%) adalah alat yang elegan dan cocok dengan audit.json (0,768455).
- Uji sensitivitas S1/S2 dan pelaporan macro-F1 dengan/tanpa ICMP menunjukkan kehati-hatian terhadap artefak sendiri.
- Kejujuran pada H5 ("sebagian") dan pengakuan bahwa pembagian per flow hampir tidak mengubah skor.
- Baseline mayoritas, subset P4 (pola baru), dan tuning yang tidak menyentuh data tes.
- Reprodusibilitas: 243 run dengan results.jsonl. **Semua angka final yang saya periksa (lebih dari 20) cocok dengan berkas hasil.**

---

## 7. Verifikasi Angka

| Klaim naskah | Lokasi | Nilai berkas | Status |
|---|---|---|---|
| Seq+Offset 9 kelas akurasi 98,12%, macro-F1 0,8597 | 4.2, Tab 4.1 | acc 0,9812; mF1 0,8597 ± 0,0035 | Cocok |
| Seq saja 62,57%, Offset saja 39,25% | 4.2 | 0,62574; 0,39252 | Cocok |
| Batas akurasi data A 76,85%; B 99,9996% / biner 100% | 4.1.3 | audit.json 0,768455; 0,9999957; 1,0 | Cocok (lihat m4) |
| XGB A F2 acak: akurasi 76,53%, mF1 0,9228, FPR 59,09% | 4.3 | 0,765345; 0,92277; 0,590949 | Cocok |
| XGB B acak akurasi 99,72%, mF1 0,9964 | 4.3 | 0,997177; 0,996415 | Cocok |
| XGB B per flow 0,9715; tanpa ICMP 0,9934; satu fold ICMP recall 0 | 4.3 | 0,97153; 0,99337; fold 5 mF1 0,8737, rec_ICMP 0,0 | Cocok |
| FPR A BS2→BS1 69,18% | 4.4 | 0,6918 | Cocok |
| XGB B BS2→BS1 0,9023; P4 frac 62,39%, P4 mF1 0,8874 | 4.4 | 0,902304; 0,62388; 0,88741 | Cocok |
| DT 0,9683; RF 0,9586; selisih 6,60 / 9,41 poin | 4.4, 5.3 | 0,968345; 0,958559 | Cocok |
| DT/RF SYN Flood terdeteksi 100% / 98,65%; XGB 41,14% | 4.4 | 1,0; 0,986505; 0,41145 | Cocok |
| 2.820 Benign / 1.328 TCP Connect / 644 benar (seed 0) | 4.4 | synflood_breakdown: 57+2758+5; 1328; 536+108 | Cocok |
| E5 biner SYN terdeteksi 40,09% → 99,96%; FPR 0,09% → 0,05% | 4.5 | 0,400876 → 0,999583; 0,000941 → 0,000510 | Cocok per baris, **berbalik per flow** (C2) |
| UDP Scan 99,83% → 2,44% | 4.5 | 0,998254 → 0,0244 | Cocok |
| Fsrc BS2→BS1 0,9065; Fdst FPR 75,48% / 74,77% | 4.6 | 0,9065; 0,7548; 0,74766 | Cocok |
| S2 BS2→BS1 0,6207 | 4.7 | 0,62067 | Cocok |
| Waktu latih/prediksi DT 6,9 s / 4,1 µs; RF 23,5 / 6,6; XGB 9,2 / 5,9 | 5.3 | 6,90/4,14; 23,49/6,64; 9,17/5,85 | Cocok |
| ~23 dan ~13 alarm/jam | 5.5 | 0,000941 × 24.526 = 23,1; 0,000510 × 24.526 = 12,5 | Cocok (unit per record) |
| n_B = 934.361 = 513.198 + 420.461 + 702 | 4.1.4 | audit.json n_B 934.361 | Cocok |

**Ketidakcocokan internal (bukan dengan berkas):**
- Recall SYN Flood 11,2% (4.1.5, prelim) vs 13,43% (4.4, final).
- 2.871 SYN Flood → Benign (4.1.5, "9 kelas, 46 fitur") vs 2.820 (final 9 kelas F2). Angka 2.871 sama dengan run **F1** (dengan Seq/Offset) dan biner F2 di synflood_breakdown, sehingga label prelim "46 fitur" perlu dicek.
- 1.385 REQ "dikira port scan" (prelim) vs 1.328 (F2 final) / 1.372 (F3 final).
- 70:30 (4.1.4) vs 85:15 (P1); 44 vs 46 fitur (3.2.1 vs 4.1.2).

**Angka penting yang tidak dilaporkan naskah tetapi ada di berkas:** FPR per flow E5 (C2); FPR per flow DT BS1→BS2 2,19% (M1); UDP Flood lolos oleh RF 29.991 / 16.378 / 0 per seed (M1).
