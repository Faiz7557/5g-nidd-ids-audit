# Laporan Reviewer 2 (Domain: IDS 5G, dataset IDS, NetFlow/Argus)

Naskah: "Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset" (paper_v1.txt, 33 hlm isi + 3 hlm pustaka).
Catatan: semua koreksi pustaka di bawah berstatus "perlu dicek", bukan koreksi pasti. Rujukan tambahan yang saya sebut adalah kandidat yang saya ingat dan harus diverifikasi (penulis, tahun, venue) sebelum dikutip.

## 1. Ringkasan dan penilaian keseluruhan

Paper mengaudit 5G-NIDD dari berkas resmi Etsin (hash diverifikasi) dan menunjukkan lima hal: (a) Seq+Offset saja memberi akurasi 98,12% (9 kelas); (b) 281.529 record Benign BS1 adalah salinan paket UDP Flood BS2, sehingga batas akurasi 46 fitur pada data asli hanya 76,85%; (c) pembagian acak per baris menyisakan 88,26% baris tes yang berbagi flow 5-tuple dengan data latih; (d) uji lintas base station menurunkan macro-F1 XGBoost dari 0,9964 ke 0,9023, membalik peringkat model, dan fitur TTL/hop meloloskan SYN Flood; (e) FPR dapat diterjemahkan ke alarm palsu per jam.

Penilaian: ini kerja audit yang jujur dan rinci. Bukti salinan (IP-ID, port sumber, urutan) meyakinkan, batas akurasi lewat label bertentangan adalah alat yang bersih dan dapat ditiru, dan paper konsisten melaporkan hasil yang tidak mendukung dugaan awalnya (sidik jari server, pengaruh flow bersama yang kecil). Kelemahan utamanya ada pada tiga hal. Klaim "generalisasi antar-lokasi" terkonfaundasi dengan sesi dan perangkat penyerang. Unit "flow 5-tuple" terlalu halus untuk mewakili kebocoran tingkat sesi. Tinjauan pustaka dan landasan konsep 5G/FCAPS masih tipis dibanding panjang bagian hasil. Dua rujukan pembanding utama (Abraheem 2026, Lassoued 2026) berasal dari venue yang perlu diperiksa keberadaan dan isinya.

Rekomendasi: **Major Revision** (nada positif; perbaikan sebagian besar berupa pembingkaian ulang, pembatasan klaim, penambahan pustaka, dan pemadatan, bukan eksperimen baru).

## 2. Kekuatan

1. Audit dari berkas mentah resmi (BTS1_BTS2_fields_preserved.csv, 113 kolom) dengan hash SHA-256 dan pencocokan 20 blok ke 20 CSV per serangan. Ini jauh lebih kuat daripada audit atas Combined.csv saja.
2. Bukti salinan bertingkat (urutan IP-ID, port sumber, kecocokan 46 fitur) dan rekonstruksi aturan pelabelan berbasis IP (10.155.15.7 vs 10.155.15.4). Penulis tidak memaksakan penjelasan mekanisme capture dan menyatakan "belum dapat dipastikan tanpa PCAP". Ini sikap yang tepat.
3. Persamaan batas akurasi (2.1) sederhana, dapat direplikasi pada dataset lain, dan menjelaskan secara kuantitatif mengapa 76,53% (XGBoost) tepat di bawah 76,85%.
4. Desain versi data A/B/C/S1/S2 membuat kesimpulan diuji terhadap cara menangani salinan (H7).
5. Temuan yang tidak nyaman dilaporkan apa adanya: efek flow bersama pada skor per baris kecil (H5 "sebagian"), hipotesis sidik jari server tidak didukung, S2 arah BS2→BS1 dinyatakan tidak sebanding.
6. Analisis TTL dua arah (merugikan SYN Flood, membantu UDP Scan) beserta usulan detektor dua tahap adalah pelajaran operasional yang konkret, dan batasannya (belum diuji sebagai satu pipeline) dinyatakan.
7. Reproduksibilitas: 243 run, assertion kunci audit di notebook, hasil per run tersimpan, sumber angka dipisahkan dari uji awal.
8. Pelaporan metrik operasional (FPR, DR, recall per kelas, alarm/jam) dan kerangka lima lapis yang mudah dipahami pembaca non-ML.

## 3. Kelemahan

### CRITICAL

**C1. "Base station" terkonfaundasi dengan sesi, tanggal, dan perangkat penyerang; klaim generalisasi lokasi berlebihan.**
Lokasi: 3.1, 3.2.4, 4.1.2, 4.4, 5.3, 5.7 butir 1, Abstrak, Kesimpulan.
Paper sendiri mencatat satu blok = satu sesi serangan = satu IP sumber (4.1.1, 4.1.2), rekaman dibuat pada dua hari (26 dan 29 Agustus 2022), dan tiap kelas serangan per BS hanyalah satu sesi dari satu Raspberry Pi. Uji BS1→BS2 dan BS2→BS1 karena itu pada praktiknya menguji "latih pada satu sesi per kelas, uji pada sesi lain dari kelas yang sama", dengan perbedaan IP penyerang, hari, mungkin konfigurasi modem/CPE, dan titik capture. Server target, tool, core, dan pipeline pemrosesan (TraceWrangler+Argus) sama. Perbedaan TTL 64 vs 63 pada SYN Flood (4.1.5) sangat mungkin berasal dari perbedaan satu hop (mis. modem dalam mode router vs bridge, atau titik capture), yaitu perbedaan konfigurasi, bukan sifat "base station". Konsekuensinya:
- Frasa "lokasi baru", "generalisasi antar-base-station", dan kesimpulan "model terbaik di lokasi baru" harus diganti menjadi "generalisasi antar-sesi/antar-perangkat penyerang pada testbed yang sama" atau dibingkai ulang sebagai pergeseran distribusi (distribution shift) dengan penyebab tak terpisahkan.
- Temuan SYN Flood (13,43% recall; 2.871 lolos) bersandar pada satu sesi hping3; sebutkan ini sebagai keterbatasan utama, bukan keterbatasan nomor 1 yang berbunyi "dua lokasi saja".
- Simpangan baku 3 seed pada P3 (banyak sel "± 0,0000") hanya mengukur variasi pelatihan (diakui di 3.2.7), jadi tidak ada ketidakpastian pada sisi uji. Peringkat DT > RF > XGBoost pada BS2→BS1 (0,9683 / 0,9586 / 0,9023) bersandar pada satu set tes yang selisihnya hampir seluruhnya berasal dari satu kelas. Perbaikan konkret tanpa eksperimen baru: bila prediksi per run tersimpan, hitung bootstrap atas flow/sesi (atau tunjukkan selisih tanpa SYN Flood); bila tidak, lunakkan bahasa ("tampak", "dalam konfigurasi ini").
- Kalimat kausal di 5.3 ("model yang paling kuat menyesuaikan diri justru paling banyak menyerap ciri lokasi") belum diuji; tuning per skenario juga dapat membedakan DT dan XGBoost. Ubah menjadi hipotesis.

**C2. Unit "flow 5-tuple" tidak menangkap kebocoran tingkat sesi, sehingga kesimpulan RQ3/H5 ("pengaruh kecil") bisa artefak pilihan unit.**
Lokasi: 3.2.4, 4.1.4, 4.3, 5.2, Kesimpulan RQ3.
Audit sendiri menemukan struktur yang lebih kasar dari flow: 20 blok sesi, tiap blok satu serangan dan satu tool. Pada serangan flood hping3 dan port scan nmap, 5-tuple berubah terus (port sumber acak/berurutan; tiap probe membuka flow baru, "<1% berbagi flow" pada scan), sehingga pengelompokan per 5-tuple menaruh potongan sesi yang sama di fold berbeda. Itu persis alasan P2-flow memberi skor hampir sama dengan acak. Jadi kesimpulan "88,26% flow bersama tidak banyak menaikkan skor" menunjukkan bahwa model mengenali sesi seragam, bukan bahwa unit evaluasi tidak penting. Unit yang paling bermakna menurut temuan paper sendiri adalah sesi/blok (leave-one-session-out), yang hanya didekati secara kasar oleh P3. Perbaikan: (a) definisikan ulang tesis RQ3 sebagai "5-tuple adalah unit yang terlalu halus; kebocoran bersifat tingkat-sesi"; (b) jelaskan bahwa group-by-5-tuple untuk UDP flood acak-port memecah satu serangan menjadi ribuan "flow"; (c) cantumkan jumlah grup efektif per kelas (sesi) di Gambar 4.5 di samping flow; (d) bila ada prediksi tersimpan, laporkan ringkasan per blok; bila tidak, nyatakan sebagai keterbatasan.

**C3. Rujukan pembanding utama dan basis klaim kebaruan perlu diverifikasi (jangan dianggap benar sebelum dicek).**
Lokasi: Tabel 2.1, 1 (paragraf akhir), 4.1.3, 5.4, daftar pustaka.
Klaim novelti paper bertumpu pada Abraheem dkk. (2026; Wadi Alshatti University Journal of Pure and Applied Sciences, 4(2), DOI prefix 10.63318) sebagai bukti akurasi ~71% tanpa Seq/Offset, dan pada repositori GitHub trungdatrung (2026) sebagai bukti salinan 281.529. Keduanya bukan sumber yang mapan: jurnal lokal yang perlu dicek keberadaan, indeksasi, penulis, dan angka 71,18%/71,16%; repositori GitHub tanpa peer review. Selain itu, argumen "angka 76,85% menjelaskan mengapa Abraheem memperoleh ~71%" berlebihan: mereka memakai fitur Top-10 (bukan 46 fitur) dengan target biner, dan angka 71% di bawah 76,85%; batas 76,85% adalah batas untuk 46 fitur pada Combined.csv utuh, sehingga untuk Top-10 batasnya bisa lebih rendah atau sama. Kalimat harus diubah menjadi "konsisten dengan" dan sebaiknya dihitung ulang batas akurasi untuk subset Top-10 yang sama bila daftar fiturnya diketahui, atau dinyatakan tidak dapat dibandingkan langsung. Juga periksa apakah klaim pada Tabel 2.1 bahwa "Seq dan Offset masuk peringkat atas seleksi ANOVA" benar-benar ada di Samarakoon dkk. 2022a (halaman/tabel). Untuk repositori GitHub, kutip commit hash dan tanggal akses agar dapat diverifikasi; klaim "sejalan" harus mencantumkan angka mana yang cocok.

### MAJOR

**M1. Tinjauan pustaka terlalu sempit untuk klaim "baru pertama".**
Lokasi: Bab II, Gambar 2.1.
Bab II hanya 8 baris tabel dengan 4 studi 5G-NIDD. Gambar 2.1 mengakui penilaiannya "hanya berdasarkan bagian publikasi yang diperiksa", sehingga klaim celah tidak sistematis. Perbaikan: tulis protokol pencarian singkat (basis data, kata kunci "5G-NIDD", periode, jumlah kandidat, kriteria) lalu tabel studi yang dicakup; kalau jumlahnya banyak, ringkas per kategori. Rujukan kunci yang tampak hilang (kandidat; verifikasi dahulu):
- Audit dan kritik dataset IDS: Tavallaee dkk. 2009 (analisis KDD CUP 99, duplikasi record dan NSL-KDD; sangat relevan untuk Data C dan dedup); Kenyon dkk. 2020 (Computers & Security, "Are public intrusion datasets fit for purpose"); Liu dkk. 2022 (error prevalence di CIC-IDS-2017/CSE-CIC-IDS-2018); Rosay dkk. 2022 (analisis CIC-IDS2017); Catillo dkk. (transferabilitas model lintas dataset publik, CICIDS2017); sumber dataset asli CICIDS2017 (Sharafaldin dkk. 2018) dan UNSW-NB15 (Moustafa & Slay 2015).
- NetFlow/flow benchmark dan generalisasi lintas dataset: Sarhan dkk. (dataset NF-*, "standard feature set" untuk NIDS) dan Layeghy & Portmann (generalisabilitas IDS berbasis ML). Bagian ini paling dekat dengan klaim "model terbaik di satu lokasi belum tentu di lokasi lain".
- Konstruksi flow dan timeout: Hofstede dkk. 2014 (Flow monitoring explained, IEEE Comm. Surveys), RFC 7011 (IPFIX) dan RFC 3954 (NetFlow v9) untuk konsep active/inactive timeout yang menjelaskan mengapa satu flow menjadi banyak record. Pustaka Engelen dkk. 2021 sudah mengangkat masalah konstruksi flow, tetapi penjelasan Argus Start/Status di 2.1.2 hanya bersandar pada man page.
- Kebocoran preprocessing IDS: Bouke & Abdullah juga punya karya tentang pattern leakage pada IDS (Expert Systems with Applications, 2023; cek) yang lebih langsung relevan daripada artikel 2024 yang dikutip sebagai satu-satunya pembanding "bebas kebocoran".
- Label noise: Frénay & Verleysen 2014 sebagai rujukan survei, di samping Northcutt 2021.
- Evaluasi temporal/realistis: Pendlebury dkk. (TESSERACT, 2019), untuk argumen pemisahan sesi/waktu.
- Dataset dan studi 5G lain (untuk menempatkan 5G-NIDD): dataset 5G lain seperti yang berbasis core open-source (Open5GS/free5GC + UERANSIM, mis. 5GAD-2022), dataset kontrol-bidang/PFCP, dan karya deteksi anomali kontrol 5G (mis. 5G-Spector/MobiWatch). Saya tidak yakin identitas persisnya; penulis harus mencari dan memverifikasi. Alasannya: Bagian 5.7 butir 6 mengakui 5G-NIDD tidak memuat serangan pada pensinyalan atau core, jadi pembaca perlu tahu bahwa bagian itu tertutup oleh dataset lain.
- Studi lain pada 5G-NIDD (federated learning, explainable, deep learning, dsb.): daftar singkat mereka menunjukkan bahwa mayoritas memakai pembagian acak dan fitur lengkap, sehingga klaim "studi sesudahnya umumnya melaporkan angka mirip" (1) ada dasarnya. Saat ini kalimat itu tanpa kutipan.
- Survei IDS/ML 5G dan keamanan 5G (cari satu-dua survei terkini) agar Bab I tidak hanya mengutip press.

**M2. Konsep 5G dan posisi vantage point kurang tepat/lengkap.**
Lokasi: 1 (paragraf 3), 2.1.1, 3.1, 4.1.2, 5.7.
- NSA opsi 3a: penjelasan "radio 5G ditopang inti 4G" benar secara garis besar tetapi tidak menyebut bahwa pada opsi 3a bidang kendali berjangkar pada eNB (master node) dan bidang pengguna gNB langsung ke S-GW (S1-U), tanpa 5GC (tidak ada UPF/AMF/SBA). Konsekuensinya: 3GPP TS 33.501 (keamanan sistem 5G, 5GC) yang dikutip di Bab I tidak berlaku langsung pada inti EPC; untuk NSA relevan TS 33.401 (keamanan EPS) dan TS 33.501 hanya untuk sisi 5G NR/SA. Perlu pengecekan apakah klaim 5GTN opsi 3a tepat dan dari bagian mana Samarakoon dkk. mengutipnya; tambahkan rujukan 3GPP untuk NSA (mis. TS 37.340 atau TS 38.300) dan tulis versi/rilis 3GPP (kini hanya "t.t.").
- GTP-U: paper menyebut lapisan GTP-U dibuang oleh TraceWrangler tetapi tidak membahas dampaknya: setelah dekapsulasi yang terlihat adalah paket IP bagian dalam, sehingga TTL/hop yang dipakai sebagai fitur adalah TTL paket UE (bukan TTL transport), dan tidak ada atribut khas 5G (TEID, QFI, IMSI) yang tersisa. Akibatnya "fitur 5G" di 5G-NIDD pada dasarnya fitur IP generik; jelaskan ini secara terbuka dan batasi klaim "IDS 5G" menjadi "IDS untuk trafik yang melintasi jaringan 5G" (yang sebenarnya sudah dikatakan 2.1.1, tetapi Judul dan Abstrak masih menyiratkan 5G-spesifik). Tambahkan rujukan GTP-U (3GPP TS 29.281).
- Posisi titik capture: tidak jelas di mana pcap diambil (sisi BS, backhaul, atau sisi core/MEC). Ini kunci untuk mekanisme salinan (4.1.2), dan untuk TTL (C1). Tulis kemungkinan secara eksplisit sebagai hipotesis (capture di titik agregasi/mirror port bersama yang melihat sebagian trafik BS lain, perbedaan mode router/bridge modem, dsb.), jelaskan apa yang akan dibuktikan atau dibantah oleh PCAP, dan cek penjelasan pembuat dataset.
- MEC: "server target di MEC" perlu rujukan (ETSI GS MEC 003) dan penegasan bahwa itu satu server Ubuntu di jaringan uji, bukan platform MEC produksi. Kalimat di Bab I bahwa 5G-NIDD "direkam di jaringan uji 5G yang benar-benar beroperasi" dan "acuan utama IDS 5G" berlebihan: ini testbed dua pico cell dengan dua Raspberry Pi penyerang. Gunakan "testbed 5G nyata" dan hapus "acuan utama" atau dukung dengan hitungan sitasi.

**M3. Penjelasan Argus (record Start/Status) kurang presisi, dan beberapa kolom perlu diaudit sebagai penanda struktur.**
Lokasi: 2.1.2, 3.2.1, 4.1.4, Tabel 3.2.
- Paper hanya menyebut Start, Status, Shutdown. Setahu saya field Cause di Argus memiliki nilai lain (mis. penutupan/Close, timeout) dan record Status dipancarkan menurut interval status (-S) yang bergantung konfigurasi Argus; periksa daftar nilai Cause yang sesungguhnya pada data dan sebutkan konfigurasi Argus (interval status, idle timeout) yang dipakai 5G-NIDD. Tanpa ini, angka "54,9% record Status" tidak dapat ditafsirkan atau dibandingkan.
- Periksa apakah statistik record Status pada Argus bersifat inkremental (hanya interval itu) atau kumulatif. Ini menentukan apakah record dari satu flow adalah pengamatan independen atau potongan yang saling bergantung, dan relevan untuk suara terbanyak per flow (3.1) dan untuk argumen "record dari flow yang tidak pernah dilihat tetap mudah dikenali".
- Cause sendiri adalah atribut pembukuan penulisan record (Start/Status/Shutdown) yang dimasukkan sebagai fitur di F2. Audit apakah Cause berkorelasi dengan label (mis. Shutdown hanya muncul pada akhir capture), sebab ini kandidat shortcut yang sama jenisnya dengan Seq/Offset. Juga RunTime, Rank, IdleTime di berkas mentah.
- Seq dan Offset pada keluaran `ra` adalah nomor urut record dan offset byte di berkas; ini artefak berkas, bukan fitur trafik dalam arti apa pun. Pembingkaian E1 ("kebocoran") sebaiknya menyatakan terus terang bahwa menjadikannya fitur adalah kesalahan prosedur pembuat dataset, sehingga hasil 98,12% bersifat konfirmatori. Nilai tambah E1 adalah kuantifikasinya, bukan penemuannya. Kurangi porsi E1 di abstrak.
- Di 4.1.4: "57% record Benign berasal dari satu aliran UDP bertujuan server MEC... satu paket 74 byte tanpa port." UDP selalu punya port; protokol tanpa port biasanya ICMP/ESP/protokol lain, atau paket terfragmentasi. Verifikasi protokol sesungguhnya dan jelaskan, karena ini 57% Benign dan dipakai di Tabel 5.2.
- Di 4.1.2: hping3 secara default menaikkan port sumber berurutan (tanpa opsi acak), sehingga istilah "port sumber acak (65.508 nilai berbeda)" perlu dicek terhadap opsi hping3 yang dipakai; bukti yang kuat tetap IP-ID dan urutan. Juga "StartTime hanya menit dan detik" (5.7 butir 7) berarti kecocokan "waktu sama" adalah bukti lemah (resolusi 1 detik); bukti sesungguhnya adalah IP-ID dan port. Sesuaikan penekanan di 4.1.2 dan abstrak ("waktu, port acak, dan IP-ID sama").

**M4. Kontribusi vs penelitian terdahulu belum diposisikan dengan tepat, dan ada klaim keumuman berlebihan.**
Lokasi: 1 (kontribusi), 5.2, 5.4, Gambar 5.2.
- "Kerangka audit lima lapis ... dapat diajukan pada dataset IDS apa pun" bergantung pada satu dataset dan satu testbed. Ubah menjadi "diusulkan, divalidasi pada satu dataset".
- Kontribusi 1 ("tanpa bergantung pada sumber yang belum peer review") bertentangan dengan penggunaan repositori GitHub sebagai pembanding di Tabel 2.1 dan 5.4. Nyatakan bahwa temuan salinan independen dari GitHub dan hasil Anda bertemu pada angka yang sama (itu sendiri bukti kuat) dan kutip dengan hati-hati.
- Pembeda terhadap Abraheem dkk. dan trungdatrung perlu diuraikan dalam satu tabel: apa yang sudah mereka lakukan (ablasi Seq/Offset, deteksi salinan, arah BS1→BS2), apa yang ditambahkan di sini (rekonstruksi aturan label, batas akurasi, BS2→BS1, TTL, unit evaluasi). Dari tulisan sekarang, kontribusi yang paling orisinal adalah: batas akurasi berbasis label bertentangan, rekonstruksi aturan label, arah BS2→BS1 dan temuan TTL. Susun kontribusi mengikuti urutan itu.
- Paper menolak SMOTE, deduplikasi di 3.2.2, dan sebagainya tanpa kutipan; dedup record dan overlap data latih-uji pada IDS adalah masalah klasik (Tavallaee 2009), jadi kaitkan.

**M5. Pernyataan operasional (alarm per jam) dan keterkaitan dengan Manajemen Jaringan masih dangkal.**
Lokasi: 2.1.8, Persamaan (2.8), 5.5, Tabel 5.2, Gambar 5.3.
- Laju 24.526 Benign/jam adalah laju testbed delapan jam; trafik operator nyata jauh lebih tinggi, sehingga "23 alarm palsu per jam" tidak dapat dibawa ke operasi. Tampilkan sebagai ilustrasi dengan parameter laju yang dapat diubah (sudah disarankan Gambar 5.3), dan hapus kesan bahwa angka 23 dan 13 per jam "di bawah ambang kelelahan".
- "Pada tingkat itu analis biasanya mulai mengabaikan alarm (Axelsson, 2000)": Axelsson membahas base-rate fallacy, bukan ambang 245 alarm/jam. Hapus atau cari sumber ambang (laporan SOC/alarm fatigue) atau ganti dengan kalimat tanpa angka ambang.
- Alarm dihitung per record sementara usulan sistem menggabungkan prediksi per flow sebelum alarm. Hitung alarm per flow (atau dengan dedup waktu) agar konsisten, atau nyatakan angka per record sebagai batas atas.
- FCAPS: ITU-T M.3400 hanya dikutip sekali (2.1.1 dan Tabel 5.2). Pemetaan "Accounting" (satu aliran UDP mendominasi 57% Benign → profil trafik) lemah: accounting dalam FCAPS berkaitan dengan pengukuran penggunaan sumber daya/penagihan. Pindahkan ke Configuration atau Performance atau hapus baris itu. Untuk Fault, tautkan ke pelaporan alarm (ITU-T X.733) dan korelasi alarm; untuk Performance, tautkan ke KPI/SLA. Jelaskan peran data flow (NetFlow/IPFIX/Argus) sebagai sumber data manajemen jaringan dan di mana IDS ditempatkan dalam arsitektur manajemen (NMS/SOC), karena mata kuliah dinilai pada sisi ini. Satu paragraf dengan satu gambar posisi IDS (di N6/SGi atau sisi MEC) cukup.
- Gambar 1.1 dan statistik pasar (Ericsson, Cloudflare, BSSN, Bisnis.com) tidak mendukung argumen ilmiah; ringkas menjadi dua kalimat.

**M6. Ketidakkonsistenan internal yang menurunkan kepercayaan pembaca.**
- Bab I: "keempat sumber semu" sementara Gambar 1.2 memuat lima kemungkinan sumber.
- 3.2.1 menyebut pencocokan "44 fitur" sedangkan 4.1.2 menyebut "46 fitur" (281.528 dari 281.529 identik). Pastikan satu definisi.
- Label eksperimen melompat (E1, E3, E4, E5, E10, E8; tidak ada E2, E6, E7, E9) dan urutan penyajian E10 sebelum E8. Penomoran sisa rencana; ubah menjadi E1-E6 berurutan.
- Angka SYN Flood banyak versi (11,2%, 71,1%, 13,43%, 41,14%, 40,09%, 99,96%). Pembaca sulit tahu mana biner, 9 kelas, uji awal atau final. Hapus angka uji awal (4.1.5, 4.1.6, Gambar 4.6, 4.7) dari bagian hasil utama karena sudah digantikan E5/E10, atau pindahkan ke lampiran dengan label jelas. Ini juga sesuai larangan memakai angka yang tidak tereproduksi di bagian utama.
- Tabel 4.2: FPR "5,10 ± 11,32" (B, pola, DT) dan "42,46 ± 29,11" (A, pola, XGB) berasal dari beberapa fold; tambahkan satu kalimat penjelasan fold mana, dan pastikan tidak ada fold B yang menerima sisa grup A.
- Abstrak menulis "Fitur TTL membuat hanya 40,09% SYN Flood BS1 terdeteksi" (biner), sedangkan Tabel 4.3/4.5 menunjukkan recall 13,43% (9 kelas). Tuliskan eksplisit "model biner".

**M7. Daftar pustaka: entri yang perlu dicek (tanpa menebak koreksi).**
- Abraheem dkk. (2026): venue, penulis, volume/nomor, DOI, dan angka 71,18%/71,16% (lihat C3).
- Lassoued dkk. (2026), Computers 15(6), 362: cek penulis, nomor artikel, dan apakah benar "seluruh skenario serangan 5G-NIDD" serta pembagian per record.
- Uccello & Nadjm-Tehrani: arXiv 2509.10206v2 diberi tahun 2026 padahal ID arXiv menunjukkan September 2025; cek tahun dan apakah sudah terbit di venue (jika ya, kutip versi terbit), dan klaim "tiga dataset 5G".
- Siriwardhana dkk. (2025), IEEE Data Descriptions 2, 358-369: cek keberadaan, nama jurnal, halaman, dan hubungan dengan versi arXiv 2022 (urutan penulis berbeda). Di Tabel 2.1 keduanya diperlakukan sebagai satu studi; jelaskan versi mana dipakai untuk angka 99,95%/99,48%.
- Bouke & Abdullah (2024), e-Prime 8, 100590: cek judul, volume, nomor artikel, dan klaim "13 model".
- Flood dkk. (2024): URL IEEE Xplore tanpa DOI; cek apakah ini EuroS&P 2024 (utama atau workshop), dan tambahkan DOI. Apruzzese dkk. (2023): cek halaman 592-614. Lanvin dkk. (2023): cek halaman 18-33 pada LNCS.
- Cloudflare (2026) dan Ericsson (2025), Bisnis.com (2026), Infobank (2026): periksa angka (47,1 juta serangan, 2,8 miliar langganan 5G pada Q3 2025, cakupan 6,33% permukiman, "5 miliar anomali" vs judul "5,2 miliar") terhadap sumber utama; untuk Indonesia, utamakan laporan Komdigi/BSSN dibanding media.
- ITU-T M.3400 (2000): cek edisi/ tahun terbaru. 3GPP TS 33.501: tambahkan versi dan relevansi (lihat M2).
- trungdatrung (2026): tambahkan commit hash, tanggal akses, dan lisensi.
- OpenArgus ra(1): untuk definisi 46 fitur di Tabel 3.2, tambahkan rujukan dokumentasi Argus yang lebih lengkap (argus.conf, dokumentasi field), karena definisi fitur adalah dasar seluruh hasil.
- Penulisan: "Dalam" (APA bahasa Indonesia) konsisten; 3rd Generation Partnership Project diurutkan alfabetis di bawah "3" (di akhir) padahal APA mengurutkan di bawah "Third..." atau singkatan; seragamkan.

### MINOR

1. Keterbatasan tambahan: kelas Benign tidak representatif (dibuat di lab, 57% dari satu aliran); sebutkan dampaknya ke FPR yang sangat rendah (0,01%); FPR ini mudah dicapai pada Benign yang seragam.
2. Hasil per kelas Slowrate DoS vs HTTP Flood (921-1.207 salah) dijelaskan "keduanya menyasar server web"; tambahkan satu kalimat yang mengaitkan dengan tool (Slowloris/Torshammer vs Goldeneye).
3. Persamaan (3.1) dan ukuran flow: jelaskan perlakuan flow dengan satu record (port scan), karena suara terbanyak tidak bermakna di sana.
4. Pada 4.4, "Sebanyak 62,39% baris tes arah ini memiliki pola yang tidak pernah dilihat" lalu simpulan "sungguh menguji generalisasi": pola baru 46 fitur belum tentu berarti perilaku baru (mis. bergeser satu hop TTL). Sesuaikan.
5. Pernyataan "TTL ... membuang TTL/hop menaikkan deteksi ... tanpa alarm palsu tambahan": TTL berkaitan dengan sidik jari OS (awal 64/128/255) dan jarak hop; paper sebaiknya menjelaskan ini sebagai alasan mekanistik (OS Linux 64, perangkat jaringan 255) alih-alih semata pola statistik, dan menyatakan bahwa sHops/dHops turunan TTL (redundan).
6. Tabel 3.5 dan konfigurasi lingkungan komputasi (3.2.9) terlalu rinci untuk badan utama; versi pustaka lokal vs Kaggle yang berbeda cukup satu kalimat.
7. Gambar 2.1 (matriks celah) dan Gambar 1.2/5.2 memiliki isi yang tumpang tindih; satukan.
8. Judul memakai bahasa Inggris sementara isi Indonesia; pastikan konsistensi istilah (mis. "base station" vs "BS", "record" vs "baris", "pola" vs "pattern").
9. Kata-kata kuat seperti "terbukti", "tidak mungkin kebetulan", "sungguh menguji" di 4.1.2 dan 4.4: pertahankan hanya di tempat yang memang dibuktikan (salinan), turunkan di tempat lain.
10. Persamaan (2.1) menyatakan batas atas model apa pun hanya dengan fitur yang sama; sebutkan asumsi bahwa model dapat melihat seluruh 46 fitur persis (tanpa diskretisasi), dan bahwa batas berlaku pada label yang ada, bukan label sebenarnya.

## 4. Pemadatan: inti ≤20 halaman vs lampiran

Naskah sekarang ±33 halaman isi + 3 pustaka. Pilihan saya, menurut kekuatan bukti dan bobot bagi argumen utama:

**Pertahankan di inti (target ±20 hlm):**
- Abstrak (dipendekkan), Bab I (potong statistik pasar, Gambar 1.1; pertahankan RQ dan kontribusi yang diurutkan ulang).
- Bab II: tabel pustaka yang diperluas (M1) dan satu paragraf konsep 5G (NSA 3a, GTP-U, MEC) dan Argus Start/Status; Persamaan (2.1) dan (2.8); Gambar 2.2.
- Bab III: Gambar 3.1 (topologi) dan 3.2 (alur data) digabung bila mungkin, Tabel 3.1, definisi versi data, kelompok fitur ringkas, skema split (Gambar 3.6), tuning dalam dua kalimat.
- Bab IV (inti): Gambar 4.1 (20 blok), 4.2 (bukti salinan), 4.3 (batas akurasi); E1 (Tabel 4.1 ringkas); E3 (Tabel 4.2 hanya data A dan B dengan XGB dan DT); E4 (Tabel 4.3 hanya data B, dan data A hanya baris XGB sebagai ilustrasi), Gambar 4.11 (peringkat model); E5 (Tabel 4.4 diringkas) dan Gambar 4.15/4.16 satu saja.
- Bab V: 5.1 (anatomi skor, Gambar 5.1), 5.3 (peringkat model), 5.5 (FCAPS + alarm, setelah diperbaiki), 5.7 (keterbatasan, dengan konfaundasi C1), Bab VI.

**Pindah ke lampiran:**
- Persamaan (2.2)-(2.7) dan penjelasan model pohon (2.1.5), metrik umum (2.1.7).
- Tabel 3.2 (46 fitur), 3.3 (hash), 3.4 (kelompok fitur), 3.5 (hyperparameter), 3.6 (matriks eksperimen), 3.2.9 (lingkungan).
- 4.1.4 sebagian (Gambar 4.4 dan 4.5), 4.1.5/4.1.6 uji awal (Gambar 4.6 dan 4.7), E10 (Tabel 4.5, Gambar 4.17; satu kalimat hasil di inti), E8 (Tabel 4.6, Gambar 4.18), Gambar 4.8, 4.9, 4.12-4.14.
- Gambar 5.2 (kerangka lima lapis) dan 5.4-5.6 cukup satu pilihan di inti; sisanya lampiran. Tabel 5.1 (status hipotesis) dipindah ke lampiran dengan ringkasan satu paragraf di inti.

Tiga hal yang justru perlu ditambah di inti walau ruang terbatas: tabel pembeda terhadap Abraheem dan trungdatrung (M4), paragraf vantage point/GTP-U (M2), paragraf posisi IDS dalam FCAPS/NMS (M5).

## 5. Rekomendasi

**Major Revision.** Temuan audit (salinan lintas BS, batas akurasi, TTL/SYN Flood) layak dipertahankan dan merupakan nilai utama. Syarat sebelum finalisasi: (1) membingkai ulang "lokasi" menjadi sesi/perangkat penyerang (C1) dan memperbaiki uraian unit evaluasi (C2); (2) memverifikasi rujukan pembanding dan melunakkan klaim "menjelaskan Abraheem" (C3); (3) memperluas tinjauan pustaka dan landasan 5G/Argus/FCAPS (M1-M3, M5); (4) membersihkan ketidakkonsistenan angka dan label eksperimen (M6) serta daftar pustaka (M7). Tidak ada eksperimen baru yang wajib, kecuali bila prediksi tersimpan memungkinkan bootstrap atau ringkasan per blok secara murah.
