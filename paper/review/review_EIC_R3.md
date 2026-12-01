# Simulasi Peer Review: "Beyond 99% Accuracy" (5G-NIDD), draft v1 (36 hlm render)

Dua kursi ditulis terpisah. Kursi A tidak memakai sudut pandang operator, kursi B tidak menilai format UAS. Bukti: seluruh teks naskah dan 20 halaman PNG yang memuat gambar (hlm 2, 3, 4, 5, 8, 10, 12, 14, 15, 16, 17, 20, 21, 22, 24, 25, 28, 30, 31, 32). Gambar yang tidak saya lihat langsung: 3.3, 3.5, 4.7, 4.8, 4.13, 4.17, 4.18 (dinilai dari teks dan keterangannya). Tidak ada file yang diubah.

---
# BAGIAN A. Journal-Fit Reviewer (kecocokan UAS Manajemen Jaringan S1, gaya jurnal)

## A.1 Kekuatan
1. **Pertanyaan yang tajam dan jujur.** "Apa yang sebenarnya diukur angka 99%?" adalah premis yang mudah dipahami dosen dan membawa cerita utuh: Seq/Offset, label, unit evaluasi, lokasi, TTL.
2. **Temuan konkret dan dapat diperiksa.** 281.529 salinan (waktu, port acak, IP-ID sama), batas akurasi 76,85%, 98,12% dari dua kolom, rank terbalik (DT 0,9683 > RF 0,9586 > XGB 0,9023). Angka-angka ini mudah diingat dan layak dijadikan inti paper.
3. **Struktur sesuai contoh** (abstrak terstruktur, I-VI, referensi). Nada hati-hati: ICMP Flood diberi catatan, H5 dinyatakan "sebagian", mekanisme salinan dinyatakan belum diketahui.
4. **Reproduksibilitas di atas rata-rata S1:** SHA-256, 243 run, assertion di notebook, 3 seed/5 fold.
5. **Visual berkualitas konsisten.** Gambar 4.1, 4.2, 4.5, 4.11, 4.16, dan 5.2 menyampaikan argumen tanpa perlu membaca tabel.

## A.2 Kelemahan

### CRITICAL
- **A-C1. Panjang dan kepadatan (hlm 1-36, ~33 hlm isi).** Target inti ≤20 halaman. Bab IV (14 hlm) berisi 6 tabel angka dan 18 gambar. Tabel 4.1, 4.2, 4.3, 4.5, dan 4.6 mengulang isi Gambar 4.8, 4.9, 4.10, 4.17, dan 4.18. Perbaikan: lihat Bagian C.
- **A-C2. Angka uji pendahuluan (pilot) bercampur dengan angka final sebagai bukti (4.1.5 dan 4.1.6, Gambar 4.6 dan 4.7).** Recall SYN Flood BS2→BS1 muncul sebagai 11,2% (pilot), 13,43% (final), 41,14%, 40,09% (biner), 70,89% atau 71,1% tanpa TTL, dan 99,96% (biner). Pembaca tidak bisa tahu mana yang dipegang. Gambar 4.6 (pilot) juga hampir duplikat Gambar 4.16 (final, seed 0). Aturan repo juga melarang angka uji awal yang tidak tereproduksi. Perbaikan: hapus 4.6 dan 4.7 dan paragraf pilotnya. Pakai 4.16 sebagai satu-satunya ilustrasi. Tambahkan satu tabel mini "SYN Flood BS2→BS1" dengan 4 baris (model 9 kelas dan biner, dengan dan tanpa TTL/hop), kolom: terdeteksi sebagai serangan apa pun, dikenali tepat. Abstrak harus menyebut model, target, dan arah.

### MAJOR
- **A-M1. Pembuka kurang kuat (hlm 1-2).** Intro dibuka dengan statistik pasar (Gambar 1.1) yang tidak berkaitan dengan temuan (langganan 5G global, DDoS Cloudflare global, luas permukiman 5G). Perbaikan: buka dengan kejutan ("dua kolom pembukuan saja menghasilkan akurasi 98,12%, lebih tinggi dari 46 fitur perilaku"). Statistik pasar dijadikan 2 kalimat konteks, Gambar 1.1 dihapus atau dipindah ke lampiran.
- **A-M2. Abstrak terlalu padat dan bahasanya campur (hlm 1).** Bagian Results berisi ~12 angka, ~290 kata. Kalimat "TTL membuat hanya 40,09% SYN Flood BS1 terdeteksi" tidak menyebut model biner dan arah BS2→BS1. Istilah macro-F1, FPR, DR, 5-tuple, Seq/Offset belum dijelaskan. Perbaikan: ≤230 kata, 4 angka kunci (98,12%; 76,85%; 0,9964→0,9023; 40,09%→99,96% dengan label biner BS2→BS1), jelaskan istilah di kalimat pertama kemunculan. Tentukan bahasa abstrak sesuai contoh kakak tingkat (judul dan label English, isi Indonesia bisa dipertahankan jika contohnya begitu).
- **A-M3. Hipotesis H1-H7 disusun setelah pilot (hlm 10-13, 29).** Bab I menulis "kajian awal kami menemukan keempat sumber semu", lalu hasilnya "didukung" 6 dari 7. Ini terbaca sebagai konfirmasi sirkular (HARKing). Perbaikan: ganti istilah "hipotesis" dengan "pertanyaan uji" atau jelaskan satu kalimat bahwa H disusun dari audit pendahuluan dan eksperimen berfungsi sebagai konfirmasi terkontrol. Pindahkan Tabel 5.1 ke lampiran.
- **A-M4. Penomoran E1, E3, E4, E5, E10, E8 (Tabel 3.6).** E2, E6, E7, E9 tidak ada. Pembaca mengira ada eksperimen hilang. Perbaikan: renumber E1-E6 dan sinkronkan dengan H.
- **A-M5. Inkonsistensi rasio pembagian acak.** 3.2.4 menyebut P1 85:15, tetapi 4.1.4 dan Gambar 4.4 menyebut "pembagian acak 70:30" untuk angka 88,26%. Perbaikan: pastikan angka itu berasal dari pembagian yang mana, sebutkan keduanya bila 70:30 dipakai khusus untuk uji flow bersama.
- **A-M6. Kebaruan perlu diposisikan lebih tegas.** Naskah sendiri mengakui Abraheem dkk. (2026) dan repo trungdatrung (2026) sudah menyentuh Seq/Offset dan salinan. Klaim "bukti tanpa bergantung sumber yang belum peer review" lemah sebagai kontribusi. Sumbangan yang benar-benar baru: arah BS2→BS1 dan rank terbalik, mekanisme TTL dua arah (deteksi vs penamaan), batas akurasi per versi data, ukuran sampel efektif. Tulis 4 kontribusi itu dan buang frasa peer review dari daftar kontribusi.
- **A-M7. Related Works tipis dan matriks celah (Gambar 2.1) terbaca self-serving.** Baris "Penelitian ini" centang semua, baris lain "-", dua studi di Tabel 2.1 (Bouke, Lassoued) tidak ada di matriks, baris Uccello kosong semua. Disclaimer di keterangan bagus tetapi tidak mengubah kesan. Perbaikan: hapus Gambar 2.1 dari inti (atau lampirkan dengan semua studi). Gantikan dengan satu kalimat celah. Kalimat "studi sesudahnya umumnya melaporkan angka mirip" perlu 2-3 sitasi.
- **A-M8. Dasar Teori (hlm 4-7, ±3,3 hlm) terlalu panjang untuk S1 yang paper-nya sudah padat.** Persamaan Gini (2.2), regularisasi XGBoost (2.3), presisi/recall (2.4), dan MCC (2.7) tidak dipakai langsung. Perbaikan: pertahankan 2.1 (batas akurasi), 2.5 macro-F1, 2.6 DR dan FPR, 2.8 alarm/jam, dan Gambar 2.2. Sisanya satu paragraf atau lampiran. Target teori 1,4 hlm.
- **A-M9. Klaim "peringkat model terbalik" bertumpu pada satu kelas dan satu arah (4.4, 5.3).** Selisih hampir seluruhnya dari SYN Flood. Anggaran tuning tidak setara (DT grid penuh 9, RF 4, XGB 8 dari 36). simpangan baku 3 seed pada data uji tetap bukan ketidakpastian generalisasi. Frasa "model yang paling kuat justru paling banyak menyerap ciri lokasi" (5.3) adalah dugaan, bukan hasil. Perbaikan: tulis sebagai "pada uji ini", sebutkan ketidaksetaraan tuning di 5.3 (bukan hanya 5.7), ubah kalimat sebab menjadi "dugaan".
- **A-M10. Gambar 5.1 membingungkan.** Satu sumbu mencampur akurasi dan macro-F1 serta model berbeda (DT di langkah 1, XGBoost sesudahnya). Titik akhir akurasi 98,7% justru terlihat "baik" dan menutupi penurunan macro-F1 (90,2%). Perbaikan: satu metrik (macro-F1) dan satu model (XGBoost), atau garis akurasi dipertahankan dengan anotasi "akurasi menyembunyikan penurunan ini". Itu poin pedagogis terbaik paper.

### MINOR
- **A-m1.** "keempat sumber semu" (hlm 2) vs "lima kemungkinan" (Gambar 1.2): jelaskan 4 semu + 1 yang diharapkan.
- **A-m2.** 4.2: "sedikit di atas angka uji awal (97,99%)" hapus. Itu angka pilot.
- **A-m3.** Seq/Offset dipakai dari Intro tetapi baru dijelaskan di 4.2. Beri definisi satu kalimat di Intro.
- **A-m4.** Subbab 3.2.9: versi paket audit lokal (scikit-learn 1.7.1, XGBoost 3.0.5) dan Kaggle (1.6.1, 3.4.1) berbeda. Pindah ke lampiran dan tambahkan catatan "angka kunci diverifikasi sama".
- **A-m5.** Tabel 3.3 hash tersebar dua baris. Pindah ke lampiran.
- **A-m6.** 3.2.1 menyebut "44 fitur" untuk pencocokan salinan, sementara fitur utama 46. Jelaskan 2 fitur yang dikeluarkan.
- **A-m7.** Tabel 4.3: kolom Macro-F1 P4 identik antara data A dan B pada BS2→BS1 (0,9362; 0,9319; 0,8874). Beri satu kalimat bahwa P4 sama karena pola barunya sama.
- **A-m8.** 5.4 (komparasi) mengulang isi 4.3 dan 4.1.3. Gabungkan ke 5.1 dan potong separuh.
- **A-m9.** Judul 22 kata. Usulan: "Di Balik Akurasi 99%: Audit Forensik Label, Unit Evaluasi, dan Fitur Jalan Pintas pada 5G-NIDD". Bila judul English dipertahankan: "Beyond 99% Accuracy: A Forensic Audit of the 5G-NIDD Intrusion Detection Dataset".
- **A-m10.** Beberapa kutipan lama (Breiman 1984, McHugh 2000) bukan masalah, tetapi tidak perlu bila teori dipangkas.

## A.3 Orisinalitas, signifikansi, keterbacaan
- Orisinalitas: sedang-tinggi untuk S1. Audit dataset publik dengan bukti tingkat paket dan uji dua arah jarang ada di tugas UAS.
- Signifikansi: tinggi untuk komunitas IDS 5G. Pesannya (jangan percaya 99%) sudah dikenal di literatur, tetapi bukti spesifik 5G-NIDD baru.
- Keterbacaan: baik per kalimat, tetapi jargon belum dijelaskan sebelum dipakai (macro-F1, FPR, DR, 5-tuple, P1-P4, F0-F3, A/B/C/S1/S2). Satu kotak "peta kode" (data, fitur, pembagian) di awal Bab III akan menolong dosen yang membaca cepat.
- Alur cerita: kuat di inti (audit lalu eksperimen lalu implikasi). Lemah di tiga titik: pembuka (A-M1), Bab IV yang berbentuk daftar hasil E-nomor, dan Bab V yang punya terlalu banyak sintesis (Gambar 5.1, 5.2, Tabel 5.1 menyampaikan hal yang sama).

## A.4 Rekomendasi kursi A: **Major Revision (editorial/struktural)**
Substansi ilmiah layak diterima. Syarat: selesaikan A-C1 dan A-C2, tegaskan kebaruan (A-M6), perbaiki abstrak dan pembuka (A-M1, A-M2). Tidak perlu eksperimen baru.

---
# BAGIAN B. Reviewer 3: Perspektif Operator / NOC / Manajemen Keamanan

## B.1 Kekuatan
1. **Pertanyaan yang tepat bagi operator:** apa yang terjadi bila model dipindah ke lokasi baru. Rekomendasi "uji lintas BS dua arah" dan "recall per jenis serangan" nyata dan murah dijalankan.
2. **Penerjemahan FPR menjadi alarm palsu per jam** (Gambar 5.3, 2.1.8, Axelsson) adalah jembatan paling berguna bagi pembaca non-ML.
3. **Temuan TTL punya implikasi desain** (detektor biner tanpa TTL lalu pemberi nama jenis) yang masuk akal secara operasional dan jujur diberi label "belum diuji sebagai satu pipeline".
4. **Etika dan lisensi tertangani dasar:** CC BY 4.0, data resmi, hash terverifikasi, mekanisme salinan tidak dikarang.
5. **Gambar 5.4 (matriks keandalan) dan Gambar 4.16** adalah gambar yang akan dipahami analis keamanan.

## B.2 Kelemahan

### CRITICAL
- **B-C1. Unit generalisasi "lokasi/BS" belum tentu lokasi.** Perbedaan TTL 63 vs 64 antar-BS (4.1.5) lebih mungkin berasal dari jalur capture, jumlah hop, perangkat penyerang, atau konfigurasi uji daripada "base station baru" dalam arti radio. Bukti sebenarnya: setiap kelas serangan hanya diwakili satu sesi per BS (Fig. 4.1, 20 blok; satu IP sumber per sesi). Kesimpulan "model dipindahkan ke BS lain harus divalidasi ulang" tetap aman, tetapi kalimat seperti "hasilnya mengukur generalisasi lokasi" (4.4) dan saran kebijakan di abstrak/kesimpulan terlalu kuat. Perbaikan: ganti "lokasi" menjadi "titik capture/sesi" di klaim; tulis eksplisit "n efektif = 2 sesi per kelas"; turunkan rekomendasi menjadi "praktik yang disarankan, belum terbukti pada jaringan operator".
- **B-C2. Sumbu "keragaman bukti" Gambar 5.4 menyesatkan.** Jumlah flow 5-tuple (SYN Flood 7.556 flow) dipakai sebagai keragaman, padahal serangan flood memakai port sumber acak sehingga hampir setiap paket menjadi flow baru, sementara sesi independennya tetap 1 per BS. Akibatnya SYN Flood tampak "banyak bukti" dan tujuh kelas dicap "andal", padahal masing-masing hanya diuji pada satu sesi per arah. Perbaikan: gunakan "jumlah sesi serangan independen (2 per kelas)" atau tambahkan catatan, ubah label kuadran "andal" menjadi "tidak gagal pada uji ini", dan tambahkan peringatan sampel di keterangan.

### MAJOR
- **B-M1. Alarm palsu per jam (5.5, Gambar 5.3, kesimpulan "23 alarm palsu per jam") tidak dapat dipakai operator apa adanya.** Alasan: (a) laju 24.526 record Benign/jam adalah 196.208 Benign data B dibagi "sekitar 8 jam" gabungan dua BS, bukan laju BS1 yang menjadi data uji BS2→BS1 (125.430 Benign); (b) satuannya record, sementara analis menangani flow atau insiden, dan satu aliran UDP 74-byte mendominasi 57% Benign (4.1.4); (c) benign testbed laboratorium bukan lalu lintas pengguna operator; (d) 0,09% x 24.526 ≈ 22 dan 0,05% x 24.526 ≈ 12, bukan 23 dan 13, kecuali dipakai FPR tak dibulatkan (tulis); (e) "ambang kelelahan alarm" dikaitkan dengan Axelsson (2000), yang membahas base-rate fallacy, bukan angka ambang. Zona ≥100/jam di Gambar 5.3 tampak dibuat penulis. Perbaikan: hitung ulang alarm per flow dan per BS dari log yang ada (tanpa eksperimen baru), tulis denominator, beri label "ilustrasi perhitungan, bukan ramalan operasi", dan jelaskan sumber ambang atau hapus.
- **B-M2. Tempat pemasangan IDS tidak dijelaskan.** Data adalah record Argus dari capture di BS dengan GTP-U yang dibuang (3.1). Operator nyata tidak mengambil flow di BS secara rutin. Titik wajar adalah UPF/N6 atau MEC. Kalimat "sebelum memasang IDS di base station baru" (Intro, kesimpulan) perlu diterjemahkan menjadi titik pemasangan, kebutuhan dekapsulasi GTP-U, dan siapa pemiliknya (operator vs penyedia MEC). Perbaikan: satu diagram arsitektur NSA 3a dengan titik capture dan titik pemasangan IDS yang diusulkan.
- **B-M3. Latensi deteksi dan kebutuhan flow lengkap tidak diukur.** Metrik per flow memakai suara terbanyak setelah flow selesai (Persamaan 3.1), dan desain dua tahap menutup dengan "agregasi per flow sebelum alarm". Operator perlu "berapa detik sampai alarm" dan "apa yang dilakukan bila record belum lengkap". Perbaikan: tulis sebagai keterbatasan dan syarat desain. Jangan menyebut desain itu sebagai "untuk operasi" tanpa mengakui jeda ini.
- **B-M4. Desain dua tahap (Gambar 5.5) tidak menutup celah.** Tahap 2 memakai TTL, padahal justru TTL yang membuat 59-87% SYN Flood diberi label Benign. Bila tahap 1 menandai serangan lalu tahap 2 menyebutnya "Benign", apa yang tampil di layar analis? Perbaikan: aturan eksplisit "alarm tetap menyala, jenis = tidak diketahui" dan satu kalimat bahwa pipeline belum diuji (sudah ada) beserta kriteria lulus yang diusulkan.
- **B-M5. Fitur yang dikendalikan penyerang tidak dibahas sebagai ancaman.** TTL, port sumber, IP-ID dapat dipalsukan. Hasil E10 (Fsrc 0,9065 setara F2) menunjukkan model bersandar pada sisi yang dikendalikan penyerang. Karena naskah juga menjelaskan secara terbuka bagaimana TTL 64 membuat SYN Flood lolos, pembaca dapat membalikkannya menjadi teknik evasi. Perbaikan: tambah paragraf model ancaman 3-4 kalimat di 5.5/5.7: apa yang dikontrol penyerang, mengapa membuang TTL membantu, dan bahwa uji ini bukan uji adversarial.
- **B-M6. Rekomendasi kebijakan nyaris tidak ada padahal intro membahas BSSN/Komdigi.** Statistik BSSN dan target 5G Komdigi dipakai sebagai pembuka lalu tidak kembali. Perbaikan: 4-5 kalimat di 5.5/5.6 yang bisa dieksekusi pihak tertentu, mis. (i) pengadaan atau audit IDS meminta laporan recall per jenis serangan, uji per flow, dan uji lintas lokasi; (ii) operator menyimpan sampel trafik normal per lokasi; (iii) pembuat dataset menerbitkan errata dan menyertakan trafik normal menuju server target. Rujukan regulasi spesifik (nama peraturan, pasal) sengaja tidak saya tuliskan karena belum saya verifikasi: periksa sendiri sebelum dikutip.
- **B-M7. Etika dataset: pelaporan cacat ke pemilik data.** Naskah mengumumkan cacat label di dataset berlisensi terbuka milik University of Oulu. Cantumkan bahwa penulis telah/akan menghubungi pembuat dataset (atau catatan sengaja belum). Tambah juga satu kalimat privasi: Benign berasal dari "perangkat pengguna biasa" dan hanya IP privat testbed yang dicetak; jelaskan bahwa kolom IP/port hanya dipakai untuk audit.
- **B-M8. FCAPS dipakai terlalu longgar (Tabel 5.2).** "Accounting: satu aliran UDP mendominasi 57% Benign, buat profil trafik normal per lokasi" adalah temuan kualitas data, bukan akuntansi penggunaan. "Fault: flood dan scan mengganggu layanan MEC" tidak diukur (tidak ada ukuran ketersediaan layanan). Perbaikan: tulis hanya tiga fungsi yang ada buktinya (Security, Performance, Configuration), dua sisanya sebagai catatan, atau sebutkan secara eksplisit bahwa itu usulan.

### MINOR
- **B-m1.** Aliran UDP 74 byte tanpa port yang mendominasi Benign tidak dijelaskan (keepalive? GTP echo?). Operator akan menanyakannya. Cantumkan dugaan, beri label "belum teridentifikasi".
- **B-m2.** Tidak ada biaya salah (miss vs alarm) dan prioritas. Satu kalimat: "satu SYN Flood lolos lebih mahal daripada N alarm palsu" perlu asumsi biaya yang dinyatakan, atau hapus.
- **B-m3.** Hasil waktu latih/prediksi (5.3) tanpa catatan perangkat per model (XGBoost dengan GPU, lainnya CPU) dan apakah per batch. Satu klausa.
- **B-m4.** Istilah "base station" dipakai untuk dua capture point. Konsisten gunakan "BS1/BS2 (titik capture)".

## B.3 Peluang visual untuk pembaca non-ML
1. **Analogi ujian** untuk pembagian acak vs per flow: "soal ujian dan kunci jawaban berasal dari bab yang sama" (menggantikan Gambar 2.2 atau melengkapinya).
2. **Tangga skor satu model** (pengganti Gambar 5.1): 98,1 lalu 76,5 lalu 99,7 lalu 97,x lalu 90,2 dengan satu metrik dan label tindakan di tiap anak tangga.
3. **Ikon 100 serangan ("dari 100 SYN Flood, 87 lolos")** untuk BS2→BS1 dengan dan tanpa TTL. Pembaca awam langsung menangkap tanpa istilah recall. Bisa memakai angka 13,43% dan 70,89% dari Gambar 4.16.
4. **Layar analis NOC simulasi** (tangkapan layar prototipe): feed alarm dengan dua kolom "dengan TTL" dan "tanpa TTL", satu serangan terlewat ditandai merah.
5. **Diagram arsitektur NSA** dengan titik capture BS1/BS2, UPF/N6, MEC, dan titik pemasangan IDS (B-M2).
6. **Pohon keputusan "boleh dipasang?"** menggantikan Gambar 5.6 yang hanya enam kotak bernomor: setiap kotak punya kriteria lulus/gagal.

## B.4 Rekomendasi kursi B: **Major Revision (pembingkaian klaim operasional, bukan eksperimen baru)**
Temuan layak. Syarat: tetapkan batas generalisasi (B-C1, B-C2), perbaiki dasar angka alarm per jam (B-M1), jelaskan tempat pemasangan IDS (B-M2), dan tambahkan model ancaman serta saran kebijakan yang dapat dieksekusi (B-M5, B-M6).

---
# BAGIAN C. Rencana pemadatan: inti ≤20 hlm (isi ~17 + referensi ~3)

| Bagian | Sekarang | Target | Isi inti |
|---|---|---|---|
| Judul + abstrak | 0,8 | 0,8 | abstrak ≤230 kata |
| I. Introduction | 2,3 | 1,6 | pembuka temuan; Gambar 1.2 (kerangka lima sumber) dipertahankan; RQ; kontribusi |
| II. Related Works | 1,5 | 1,2 | Tabel 2.1 (6-7 baris); hapus Gambar 2.1 |
| 2.1 Dasar Teori | 3,2 | 1,4 | Gambar 2.2; Persamaan 2.1, 2.5, 2.6, 2.8 |
| III. Methods | 6,3 | 3,0 | Gambar 3.1; Tabel 3.1 (gabung info Gambar 3.3); Gambar 3.6; teks versi data A/B/C/S1/S2; Tabel 3.4 (6 kelompok); matriks eksperimen ringkas |
| IV. Result | 14 | 5,8 | lihat bawah |
| V. Discussion | 6 | 2,8 | anatomi skor + Gambar 5.2; model terbaik 0,4 hlm; implikasi FCAPS 3 baris; Gambar 5.4 (diperbaiki); Gambar 5.5; subbab implementasi (0,8 hlm); keterbatasan |
| VI. Conclusion | 0,7 | 0,5 | jawab RQ1-RQ5 per kalimat |
| Referensi | 2,7 | ~2,7 | hanya yang dikutip di inti, sisanya ikut lampiran |
| **Total** | 36 | **~20** | |

**Inti Bab IV (5,8 hlm, 6 gambar + 2 tabel kecil):**
- 4.1 Audit: Gambar 4.1, Gambar 4.2 (a, b), Gambar 4.5, satu kalimat batas 76,85% (Gambar 4.3 menjadi kalimat), 88,26% flow bersama dalam teks (Gambar 4.4 ke lampiran).
- 4.2 E1: tiga angka (Seq+Offset 98,12%; Seq 62,57%; Offset 39,25%) dalam teks. Tabel 4.1 dan Gambar 4.8 ke lampiran.
- 4.3 E3: Gambar 4.9 versi data A dan B saja (C ke lampiran), tanpa Tabel 4.2.
- 4.4 E4: tabel mini 8 baris (B, DT/RF/XGB dua arah + mayoritas), Gambar 4.11 (a, b). Tabel 4.3 penuh, Gambar 4.10, 4.12, 4.14 ke lampiran.
- 4.5 E5: tabel mini "SYN Flood BS2→BS1" 4 kondisi (pengganti Gambar 4.6, 4.15), Gambar 4.16.
- 4.6 E10 dan 4.7 E8: masing-masing 3-4 kalimat, tanpa tabel; Tabel 4.5, 4.6 dan Gambar 4.17, 4.18 ke lampiran.

**Pindah ke lampiran:** Gambar 1.1, 2.1, 3.2, 3.3, 3.4, 3.5, 4.3, 4.4, 4.6/4.7 (hapus), 4.8, 4.10, 4.12, 4.13, 4.14 (opsional inti), 4.15, 4.17, 4.18, 5.1 (atau diganti), 5.6; Tabel 3.2, 3.3, 3.5, 4.1, 4.2, 4.3 (penuh), 4.4 (penuh), 4.5, 4.6, 5.1; subbab 3.2.9; Persamaan 2.2, 2.3, 2.4, 2.7.

**Hapus:** Gambar 4.6 dan 4.7 beserta paragraf pilot di 4.1.5/4.1.6, kalimat "97,99%" di 4.2.

---
# BAGIAN D. Penilaian gambar

**Paling kuat**
1. **Gambar 4.2 (a, b)**: bukti salinan dan mekanisme pelabelan dalam satu halaman. Tanpa istilah ML.
2. **Gambar 4.11 (a, b)**: slope chart rank terbalik dan bar SYN Flood. Pesan inti naskah.
3. **Gambar 4.1**: 20 blok, bar bergaris merah untuk grup A. Mudah dipahami.
4. **Gambar 4.5**: record vs flow (skala log). Menunjukkan "ICMP Flood = 2 flow" seketika.
5. **Gambar 4.16**: Sankey nasib 4.792 SYN Flood. Visual terbaik untuk pembaca NOC, tetapi caption perlu menyebut "9 kelas, seed 0" di judul gambar, bukan di catatan kecil.
6. **Gambar 5.2**: kerangka audit lima lapis. Sintesis terbaik, jadikan satu-satunya gambar sintesis Bab V.

**Cukup baik, perlu perbaikan**
- **Gambar 5.4**: konsep bagus, sumbu "flow unik" menyesatkan (B-C2). Label "andal" perlu diubah.
- **Gambar 4.9**: terlalu padat untuk non-ML (3 versi x 3 pembagian x dua model + hollow marker). Kurangi ke data A dan B.
- **Gambar 4.14 (heatmap)** dan **4.12 (dumbbell)**: jelas, tetapi sekunder.
- **Gambar 3.1**: topologi jelas; tambah titik pemasangan IDS (B-M2).
- **Gambar 4.10**: heatmap dua panel menduplikasi Tabel 4.3.

**Paling lemah**
1. **Gambar 1.1**: kartu statistik dekoratif, empat angka dari sumber berbeda, tidak mendukung argumen.
2. **Gambar 2.1**: matriks celah yang menilai diri sendiri (A-M7).
3. **Gambar 4.6 / 4.7**: pilot, duplikat 4.16, memuat angka berbeda (11,2% vs 13,43%).
4. **Gambar 5.1**: campuran metrik dan model, akhirnya menutupi penurunan (A-M10).
5. **Gambar 5.3**: garis lurus di sumbu log-log hanya konversi perkalian. Zona warna tanpa sumber. Cukup tabel 3 baris atau dua penanda.
6. **Gambar 5.6**: enam kotak bernomor tanpa kriteria. **Gambar 3.2** dan **3.4** hanya mengulang teks. **Gambar 4.15**: batang 1,00 berulang, sudah ada Tabel 4.4.
7. **Gambar 3.6**: simbol identitas flow terlalu abstrak, perlu satu contoh berlabel.

---
# BAGIAN E. Subbab usulan implementasi (prototipe "NIDD Gate") agar tidak terkesan iklan

Sumber: `docs/prototype/01_PRD.md`. Penempatan: **5.6 "Dari protokol ke alat bantu: usulan pemeriksa kesiapan"**, sebelum Keterbatasan, ≤1 hlm dan 1 gambar.

**Aturan penulisan**
1. **Tempatkan sebagai jawaban RQ5 dan operasionalisasi protokol Gambar 5.6, bukan produk.** Pembukanya masalah ("analis tidak membaca 36 halaman"), bukan nama alat. Nama "NIDD Gate" disebut sekali dalam kalimat ("prototipe yang dalam repositori diberi nama NIDD Gate"). Hindari tagline.
2. **Satu tabel pemetaan:** langkah protokol (verifikasi berkas, audit label, buang penanda, bagi per flow, uji lintas lokasi, lapor per kelas) lawan "pemeriksaan yang dijalankan" lawan "yang tampil di layar". Tabel ini yang membuktikan alat bukan sekadar tampilan.
3. **Hanya fitur yang menjawab argumen paper:** layar Kesiapan (vonis, alasan, recall per jenis serangan, alarm per jam berlabel "estimasi"), alur "Ilusi 99%" (sama dengan Gambar 5.1), dan Data Trust (8 temuan audit). Cek data unggahan boleh disebut satu kalimat. **Keluarkan dari paper:** asisten AI, PWA, dwibahasa, tur terpandu, triase, sign-off, Replay, Hugging Face/OpenAI. Taruh di README atau lampiran daftar fitur.
4. **Kriteria vonis wajib eksplisit** (aturan, ambang, data asalnya). Tanpa aturan, "Siap/Validasi dulu/Tidak siap" adalah opini yang berbaju algoritma. Tulis sebagai heuristik usulan dengan ambang yang bisa diubah operator. Ambang turunkan dari Gambar 5.4 (mis. recall kelas mana pun lintas BS <50%) dan tandai "belum dikalibrasi dengan operator". Pertimbangkan mengganti label "Siap" menjadi "Tidak ada gate yang gagal pada data ini" supaya tidak terbaca sertifikasi.
5. **Ketertelusuran sebagai argumen ilmiah:** satu kalimat bahwa semua angka di layar berasal dari `results.jsonl` dan log audit, dan ada tes otomatis yang mencocokkan angka kunci. Itu mengubah nada dari promosi menjadi reproduksibilitas.
6. **Pernyataan evaluasi jujur:** belum diuji dengan operator. Tes "5 detik" dan jalur demo 3 menit di PRD hanya boleh dilaporkan bila benar-benar dijalankan (tulis N dan metodenya). Kalau tidak, tulis "belum dievaluasi dengan pengguna". Alarm per jam berlabel estimasi dari laju dataset.
7. **Hindari superlatif dan klaim kebaruan keras.** Gunakan "sepengetahuan kami, pada penelusuran 1 Desember 2026 belum ditemukan dashboard serupa berbasis 5G-NIDD", bukan "pertama".
8. **Batasi visual:** satu tangkapan layar beranotasi (Kesiapan), caption "Rancangan layar prototipe, data 5G-NIDD". Tangkapan lain di lampiran. Tanpa mockup mengilap atau gambar perangkat.
9. **Sebut larangan klaim dari PRD §8 di dalam paper:** bukan IDS produksi, tidak memblokir trafik, tidak menggeneralisasi ke jaringan lain, ICMP Flood dengan catatan.
10. **URL dan commit di lampiran atau catatan kaki,** bukan di badan argumen. Pastikan data tidak ikut ke repo (aturan CLAUDE.md).

**Kerangka 4 paragraf:** (1) kebutuhan: pengelola tidak dapat memeriksa 6 langkah manual; (2) rancangan: satu layar, vonis dengan alasan, bukti terhubung; (3) tabel pemetaan protokol; (4) batas: heuristik, satu dataset, belum diuji pengguna.

---
# BAGIAN F. Daftar cek konsistensi angka (untuk penulis, tanpa eksperimen baru)
1. SYN Flood BS2→BS1: 11,2 / 13,43 / 41,14 / 40,09 / 70,89 / 71,1 / 99,96 dan 2.866 vs 2.856 vs 2.871 vs 2.820. Satu tabel, satu istilah (terdeteksi vs dikenali).
2. Pembagian acak 85:15 (3.2.4) vs 70:30 (4.1.4, Gambar 4.4).
3. Alarm/jam: 22 vs 23 dan 12 vs 13 (FPR dibulatkan); denominator 8 jam dua BS vs data uji BS1.
4. "Lima versi data" dan "enam kelompok" vs ringkasan lain: konsisten. "keempat sumber semu" vs Gambar 1.2 "lima kemungkinan": jelaskan.
5. Penomoran E dan H (Tabel 3.6, 5.1).
6. Python 3.13.16 di 3.2.9: periksa kebenaran nomor versi di notebook.
