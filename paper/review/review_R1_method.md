# Laporan Reviewer 1 (Metodologi)

**Naskah:** "Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features in 5G Intrusion Detection Using the 5G-NIDD Dataset" (paper_v1, 36 hlm)
**Fokus kursi:** desain eksperimen, kebocoran data, group k-fold, uji lintas domain, pelaporan statistik, reproduktibilitas
**Bahan yang diperiksa:** teks naskah; `paper/script/kaggle_results/` (summary_E1/E3/E4/E5/E8/E10.csv, results.jsonl 243 baris, confusions.jsonl, synflood_breakdown.jsonl, tuned_params.json, audit.json, headline.json); `notebook/pipeline_eksperimen_inti.py`; log `audit_resmi_5gnidd/log/05_*.txt`. Semua analisis tambahan di bawah dihitung ulang dari file-file itu tanpa run baru.

---

## 1. Ringkasan paper

Naskah ini mengaudit berkas resmi 5G-NIDD (diverifikasi SHA-256) dan menunjukkan tiga hal. Pertama, Seq+Offset adalah penanda posisi yang sendirian memberi akurasi 98,12%. Kedua, 281.529 record Benign BS1 adalah salinan tingkat paket dari UDP Flood BS2, sehingga akurasi 46 fitur pada data asli tidak dapat melewati 76,85%. Ketiga, skor 99% bergantung pada skema pembagian. Penulis menjalankan matriks 243 run (DT, RF, XGBoost, mayoritas) atas 5 versi data, 6 kelompok fitur, dan 6 skema pembagian. Temuan utamanya: macro-F1 XGBoost turun dari 0,9964 (acak) ke 0,9023 (BS2→BS1), peringkat model berubah, dan fitur TTL meloloskan sebagian besar SYN Flood BS1. Hasil ini diterjemahkan ke rekomendasi operasional (alarm palsu per jam, IDS dua tahap, protokol evaluasi enam langkah).

**Penilaian keseluruhan.** Bagian audit data (4.1) adalah kontribusi paling kuat, dan mutunya di atas rata-rata publikasi 5G-NIDD yang saya kenal. Buktinya tingkat paket (waktu, port acak, IP-ID), batas akurasi dihitung eksplisit, dan angka kunci dicek dengan assertion di notebook. Pencocokan angka teks dengan file hasil juga sangat baik: dari sekitar 60 angka yang saya cek, semua angka hasil final cocok. Yang tidak cocok hanya angka uji pendahuluan yang dicampur dengan angka final. Masalah utamanya ada pada **interpretasi desain evaluasi dan pelaporan statistik**. (i) P2-flow tidak memutus ketergantungan tingkat sesi, padahal kesimpulan RQ3 dan rekomendasi "bagi per flow" bertumpu padanya. (ii) Klaim "membuang TTL menurunkan FPR" berbalik arah pada unit flow, yaitu unit alarm yang dipilih penulis sendiri di 3.2.8. (iii) Simpangan baku dari 3 seed dengan data tes tetap disajikan seolah-olah ketidakpastian. (iv) Kalimat "data tes tidak pernah dipakai untuk memilih setelan" tidak benar untuk P1 seed 1–2 dan P2 fold 1–4. Semuanya dapat diperbaiki lewat teks dan analisis ringan dari file yang sudah ada.

**Rekomendasi: Major Revision.**

---

## 2. Kekuatan

1. **Bukti salinan tingkat paket dari berkas resmi.** Kecocokan berurutan 281.529 pasangan pada StartTime/LastTime, port sumber acak (65.508 nilai), dan IP-ID (4.1.2) adalah standar bukti yang tepat untuk audit label. Rekonstruksi aturan pelabelan (IP penyerang per BS → tujuan target) menjelaskan mekanisme konflik, tidak hanya gejalanya.
2. **Batas akurasi (Pers. 2.1) dipakai sebagai alat diagnostik.** XGBoost 76,53% berbanding batas 76,85% (99,6% dari batas) menunjukkan kegagalan model pada data A berasal dari label. `audit.json` (ceiling_A_9c = 0,768455; ceiling_B_9c = 0,9999957) cocok dengan teks.
3. **Versi data ditetapkan sebelum pelatihan dan dari bukti paket**, bukan dari error model (3.2.2). Ada juga dua uji sensitivitas (S1 relabel, S2 buang pasangan). Desain ini menutup kritik "membersihkan data sampai skornya bagus".
4. **Uji lintas BS dua arah.** Arah BS2→BS1, yang tidak diuji repositori pembanding, justru memunculkan kegagalan SYN Flood. Dekomposisinya menurut State×sTtl (`synflood_breakdown.jsonl`) memberi mekanisme yang dapat diverifikasi, bukan sekadar angka agregat.
5. **Pemisahan yang benar antara "terdeteksi" (DR) dan "dinamai benar" (recall)**. Hal ini penting untuk SYN Flood berstatus REQ yang dikira scan.
6. **Infrastruktur reproduktibilitas baik.** Hash SHA-256, assertion angka audit di notebook, `results.jsonl` per run, `tuned_params.json`, preprocessing yang di-fit hanya pada data latih, dan penolakan McNemar per baris dengan alasan yang benar (ketergantungan intra-flow).
7. **Klaim yang sudah diberi pengaman dengan baik.** Fixed-test-set di P3 disebut terang-terangan (3.2.7). Ketergantungan P2-flow pada fold yang memuat ICMP dijelaskan. Kegagalan S2 BS2→BS1 diakui sebagai tidak sebanding. H5 diberi status "sebagian", tidak dipaksakan.

---

## 3. Kelemahan

### CRITICAL

**C1. P2-flow tidak memutus ketergantungan tingkat sesi, sehingga kesimpulan RQ3/H5 dan rekomendasi "bagi data per flow" tidak didukung desainnya**
*Lokasi:* 3.2.4, 4.3 (hlm 19–20), 5.2 (H5), Tabel 5.1, Kesimpulan (hlm 33), Abstrak ("harus membagi data per flow"), Gbr 5.6.

*Masalah.* Unit independen yang sebenarnya di 5G-NIDD adalah **sesi serangan**. Menurut audit 4.1.1, satu blok = satu sesi = satu tool, dan tiap kelas serangan punya tepat dua sesi, satu per BS. Kunci flow di kode (`df['flow']` = hash dari bs, SrcAddr, DstAddr, Sport, Dport, Proto) jauh lebih halus daripada sesi:
- UDP Flood memakai port sumber acak (65.508 nilai), sehingga satu sesi flood terpecah menjadi puluhan ribu "flow" kecil;
- untuk ketiga port scan, setiap probe adalah flow baru (4.1.4 menyebut <1% flow bersama), sehingga P2-flow praktis sama dengan pembagian per baris.

Akibatnya, P2-flow tetap menaruh potongan **sesi yang sama** (penyerang, tool, parameter, dan waktu yang sama) di data latih dan tes. Penulis sendiri menulis "record dalam satu sesi flood atau scan sangat seragam" (hlm 19). Kalimat itu justru menjelaskan mengapa P2-flow tidak menurunkan skor, bukan bukti bahwa flow bersama tidak menaikkan skor. Satu-satunya pembagian yang benar-benar memisahkan sesi adalah P3, dan di sana skor memang turun (0,9023; flow-level 0,8359). Jadi kesimpulan "88,26% flow bersama tidak banyak menaikkan skor per baris" dan "H5 didukung sebagian" diuji dengan unit yang salah. Rekomendasi praktis di abstrak dan Gbr 5.6 ("membagi data per flow") berisiko menyesatkan pembaca: pembagian per flow tidak cukup.

*Perbaikan (teks saja, tanpa run baru).*
1. Tambahkan hierarki unit evaluasi di 2.1.6/3.2.4: baris < pola < flow 5-tuple < **sesi/capture** < lokasi. Nyatakan bahwa di 5G-NIDD satu kelas hanya punya 2 sesi, sehingga pembagian per sesi = pembagian per BS (P3).
2. Ubah kesimpulan H5 menjadi: "Pembagian per flow 5-tuple tidak menurunkan skor karena tidak memisahkan sesi; efek sesi bersama baru terlihat di P3." Ganti status H5 menjadi "tidak teruji pada unit sesi; pada unit flow tidak didukung".
3. Ganti rekomendasi di abstrak, Kesimpulan, dan Gbr 5.6 menjadi "membagi data per sesi/capture (minimal per flow), dan menguji lintas lokasi".
4. Sebutkan di 4.3 bahwa untuk scan, P2-flow hampir identik dengan P1 (karena 1 probe = 1 flow). Itu sebabnya skor P1 dan P2-flow kelas scan nyaris sama.

**C2. Klaim "membuang TTL/hop menurunkan FPR" dan konversi alarm/jam berbalik arah pada unit flow, yaitu unit alarm yang dipilih penulis sendiri**
*Lokasi:* Abstrak ("menaikkannya menjadi 99,96% dengan FPR yang lebih rendah"), 4.5 (hlm 24: "tanpa menambah alarm palsu"), 5.5 (hlm 30), Gbr 5.3, Gbr 5.5 (dasar desain dua tahap), Kesimpulan RQ5.

*Masalah.* Di 3.2.8 penulis menyatakan metrik per flow dipakai "karena cara ini lebih dekat dengan cara analis melihat alarm". Namun semua klaim FPR/alarm di E5 dan 5.5 memakai FPR **per record**. Dari `results.jsonl` (XGBoost biner, data B, BS2→BS1, seed 0; ketiga seed identik):

| Fitur | FPR per record | Record Benign salah | FPR per flow | Flow Benign salah* |
|---|---|---|---|---|
| F2 (dengan TTL) | 0,0941% | ≈118 dari 125.430 | **0,0249%** | **2** |
| F3 (tanpa TTL) | 0,0510% | ≈64 dari 125.430 | **0,5111%** | **41** |

\*Penyebut 8.022 flow Benign BS1 saya simpulkan dari tiga nilai `flow_fpr` (F2-bin 0,000249314, F3-bin 0,005110945, F3-9c 0,004736973), satu-satunya bilangan bulat yang membuat ketiganya pas ke 2, 41, dan 38 flow. Mohon diverifikasi dengan menghitung flow Benign BS1 langsung dari data (bisa lokal).

Per record, membuang TTL memangkas alarm palsu hampir setengah. Per flow, alarm palsu naik **sekitar 20 kali** (2 → 41 flow), dan arah BS1→BS2 menunjukkan pola yang sama (flow FPR 0,08% → 0,30%). Penyebabnya: 118 record salah pada F2 terkumpul di 2 flow Benign panjang, sedangkan 64 record salah pada F3 tersebar di 41 flow. Dengan begitu, kalimat "Versi dengan TTL membuat alarm palsu hampir dua kali lebih banyak" (hlm 30) bergantung sepenuhnya pada unit dan berbalik arah pada unit yang direkomendasikan penulis sendiri.

Konversi alarm/jam (Pers. 2.8, Gbr 5.3) juga mencampur basis:
- 24.526 record Benign/jam = 196.208 record **gabungan dua BS** / 8 jam, padahal tes BS2→BS1 hanya berisi Benign BS1 (125.430 record, 8.022 flow);
- tidak jelas apakah "8 jam" adalah durasi total atau durasi per BS (3.1);
- 57% Benign adalah satu aliran UDP (4.1.4), sehingga laju record mencerminkan satu sumber, bukan beban operator;
- "masih di bawah ambang kelelahan alarm" tidak menyebut ambang kuantitatif beserta sumbernya.

*Perbaikan.*
1. Laporkan FPR per record **dan** per flow (dengan jumlah flow Benign tes, 8.022) di Tabel 4.4. Hapus "dengan FPR yang lebih rendah" dari abstrak, atau ganti dengan pernyataan yang menyebut unitnya dan trade-off-nya.
2. Hitung alarm/jam dari FP flow (atau FP record) **pada tes BS1** dibagi durasi capture BS1. Nyatakan asumsi durasinya, dan tampilkan kedua unit di Gbr 5.3.
3. Hapus "ambang kelelahan" atau beri angka ambang dengan rujukan.
4. Di 5.5/Gbr 5.5, akui bahwa detektor tanpa TTL membayar deteksi SYN Flood dengan lebih banyak flow Benign yang ber-alarm. Desain dua tahap tetap layak, tetapi pertukarannya harus dinyatakan.

### MAJOR

**M1. Pernyataan "Data tes tidak pernah dipakai untuk memilih setelan" tidak benar untuk P1 seed 1–2 dan P2 fold 1–4**
*Lokasi:* 3.2.6 (hlm 12); kode `tune()` (baris 288–316), `split()`/loop utama (baris 443–479), dan header notebook baris 23–25.
*Masalah.* `tune()` di-cache per kunci (model|data|skenario|target|fitur) dan dijalankan sekali pada `tr` dari rep pertama. Pada P1, sampel tuning diambil dari data latih seed 0 (`random_state=0`), lalu setelannya dipakai untuk seed 1 dan 2. Data tes seed 1–2 berbeda dan sebagian besar berada di data latih seed 0. Pada P2, header notebook sendiri menulis "tuning dilakukan sekali pada data latih fold pertama", sehingga data tes fold 1–4 ikut membentuk pemilihan setelan. P3 tidak terdampak karena data latihnya sama untuk semua seed. Dampak numeriknya kemungkinan kecil (grid kasar, model pohon), tetapi klaim di naskah tetap salah secara faktual.
*Perbaikan.* (a) Perbaiki kalimat itu dan sebutkan dengan jelas bahwa setelan untuk P1 seed 1–2 dan P2 fold 1–4 dipilih dengan data yang tumpang tindih dengan data tesnya. Hal ini juga perlu masuk ke 5.7 butir 5. (b) Sebagai uji sensitivitas dari file yang ada, laporkan nilai yang bebas dari masalah ini: XGB data B P1 seed 0 = 0,9960 dan P2-flow fold 0 = 0,9959. Keduanya praktis sama dengan rata-ratanya, sehingga kesimpulan tidak berubah. Sebutkan juga bahwa semua klaim lintas BS (P3) tidak terdampak.

**M2. Simpangan baku dari 3 seed dengan tes tetap dan n = 1 pasangan domain disajikan seolah-olah ketidakpastian; beberapa klaim urutan melampaui buktinya**
*Lokasi:* 3.2.7–3.2.8; Tabel 4.3–4.5 ("± 0,0000"); 4.4 (hlm 22: urutan DT > RF > XGB); 4.6 ("sedikit di atas F2"); 5.3 (hlm 29).
*Masalah.*
- Pada P3, seed hanya mengubah keacakan model. DT praktis deterministik dan XGBoost biner identik di ketiga seed. Karena itu "± 0,0000" bukan presisi; itu tanda bahwa ketidakpastian **tes** tidak diukur. 3.2.7 sudah mengakuinya, tetapi tabel dan teks tetap membaca angka itu sebagai stabil.
- Ketidakpastian yang relevan adalah variasi lintas sesi/lokasi. Di sini n = 1 per arah, dan kegagalan SYN Flood berasal dari **satu sesi** SYN Flood BS1.
- Urutan DT > RF tidak robust. RF per seed = 0,9478 / 0,9577 / 0,9701, sedangkan DT = 0,9676 / 0,9686 / 0,9689. Pada seed 2, RF > DT. Variasi RF berasal dari kebingungan Benign/UDP Flood (DR RF 90,6–99,9%), bukan dari SYN Flood. Yang robust hanyalah "XGB < DT≈RF".
- Fsrc 0,9065 dibanding F2 0,9023 (Δ 0,0042) berasal dari satu set tes tetap tanpa ukuran ketidakpastian tes. Kata "di atas" tidak dapat dipertahankan.
- Kalimat 5.3 "Model yang paling kuat menyesuaikan diri dengan data latih justru paling banyak menyerap ciri lokasi" adalah generalisasi mekanistik dari satu kasus.
- Rekomendasi "pemilihan model sebaiknya dilakukan dengan uji lintas lokasi" mengandung jebakan. Dengan hanya 2 BS, memilih model memakai BS2→BS1 lalu melaporkan angka yang sama juga merupakan kebocoran seleksi. Seleksi yang jujur membutuhkan minimal 3 lokasi (leave-one-site-out untuk seleksi, satu lokasi lain untuk evaluasi).
*Perbaikan.* (a) Untuk P3, ganti "rata-rata ± sd" dengan "nilai (rentang 3 seed pelatihan; tes tetap)", dan cantumkan jumlah sesi dan flow per kelas di samping recall. (b) Bingkai E4/E5 sebagai **studi kasus/bukti keberadaan** ("dapat terjadi"), bukan estimasi efek umum. (c) Ubah urutan menjadi "DT dan RF > XGB; DT vs RF tidak konsisten antar-seed". (d) Hapus "sedikit di atas" untuk Fsrc dan pakai "setara". (e) Lunakkan kalimat mekanistik di 5.3 menjadi hipotesis. (f) Tambahkan catatan soal kebutuhan ≥3 lokasi untuk seleksi model.

**M3. Metrik per flow sudah dihitung untuk semua run, tetapi hanya dilaporkan di E3; padahal metrik ini mengubah beberapa narasi**
*Lokasi:* Abstrak ("Evaluasi melaporkan ... metrik per flow"), 3.2.8, Tabel 4.3–4.5, 4.4.
*Masalah.* `summary_E4/E5/E10.csv` memuat `flow_macro_f1`, `flow_fpr`, dan `flow_det_rate`, tetapi tabel E4/E5/E10 tidak menampilkannya. Nilai-nilai ini mengubah cerita:
- BS2→BS1, XGB: macro-F1 per flow 0,8359 ± 0,0385 (record 0,9023). Recall SYN Flood **per flow hanya 3,4%** (record 13,4%), sedangkan DT 78,5%.
- BS1→BS2: per flow, XGB 0,9422 dan DT 0,9454 (record 0,9942 / 0,9426), sedangkan RF 0,9859. Arah ini tidak "mendekati sempurna" per flow, dan DT di arah ini lemah pada SYN Scan per flow (recall 0,591).
- DR per record didominasi UDP Flood. DR rata-rata per kelas (rata-rata `det_*`) untuk XGB BS2→BS1 adalah 92,64%, dibanding DR per record 99,12%. Angka ini justru menguatkan argumen penulis di 5.5 bahwa "DR rata-rata tidak cukup".
- Kehati-hatian: macro-F1 per flow sangat sensitif terhadap kelas berflow sedikit (ICMP = 1 flow per BS). Satu flow Benign yang diprediksi ICMP sudah menjatuhkan presisi ICMP ke 0,5.
*Perbaikan.* Tambahkan kolom "macro-F1 per flow" dan "FPR per flow" ke Tabel 4.3, 4.4, dan 4.5, serta kolom "DR rata-rata per kelas". Jika ruang terbatas, taruh tabel lengkap di lampiran dan tampilkan baris B saja di naskah inti. Sebutkan juga bahwa macro-F1 per flow tidak stabil untuk kelas ber-1 flow.

**M4. Dua set angka untuk kuantitas yang sama (uji pendahuluan vs final) membuat naskah tidak konsisten**
*Lokasi:* 4.1.5 (hlm 17, Gbr 4.6), 4.1.6 (Gbr 4.7), 4.4–4.5, Tabel 5.2.
*Masalah.* Uji pendahuluan (log `05_struktur_flow_dan_ttl.txt`: XGB tanpa tuning, n_estimators 100, depth 6, lr 0,2) memberi angka yang berbeda dari run final untuk konfigurasi yang sama (B, F2/F3, BS2→BS1, 9 kelas):

| Kuantitas | Teks 4.1.5 (pendahuluan) | Run final (`synflood_breakdown`/summary) |
|---|---|---|
| SYN Flood lolos sebagai Benign, 46 fitur | 2.871 | 2.820 (seed 0) |
| Recall SYN Flood, 46 fitur | 11,2% | 13,43% |
| SYN Flood ber-TTL 64/255 lolos tanpa TTL | "tidak ada" | 2 |
| Recall SYN Flood tanpa TTL | 71,1% | 70,89% |

Angka 2.871 dan 11,19% kebetulan identik dengan run final **F1 (48 fitur, dengan Seq/Offset)**, sehingga pembaca yang mencocokkan dengan `summary_E4.csv` akan mengira labelnya tertukar. Angka 2.871 di Tabel 5.2 dan 5.5 benar untuk model **biner** F2, tetapi teks tidak menyebut bahwa itu biner.
*Perbaikan.* Ganti angka 4.1.5 dan Gbr 4.6 dengan run final (`synflood_breakdown.jsonl` B|F2|P3b dan B|F3|P3b), atau pindahkan uji pendahuluan ke lampiran dengan label tegas "konfigurasi tanpa tuning". Lakukan hal yang sama untuk Gbr 4.7 (E10 final sudah ada). Di Tabel 5.2 dan 5.5, tulis "2.871 SYN Flood lolos (detektor biner, 46 fitur)".

**M5. Agregasi P2 (rata-rata macro-F1 per fold) mencampur himpunan kelas yang berbeda dan menyembunyikan bahwa ICMP gagal 100%**
*Lokasi:* 3.2.4, 4.3 (Tabel 4.2), 4.7; kode `macro_f1()` (`labels=np.unique(yt)`).
*Masalah.* Karena macro-F1 hanya dihitung atas kelas yang ada di tes fold, fold 0–3 dirata-rata atas 8 kelas dan fold 4 atas 9 kelas. Rata-rata 0,9715 ± 0,0547 karena itu bukan "macro-F1 9 kelas". Jika prediksi out-of-fold digabung (direkonstruksi dari `n_*`, `rec_*`, dan `prec_*` per fold di `results.jsonl`), F1 ICMP = 0 di **seluruh** data ICMP dan macro-F1 9 kelas gabungan ≈ **0,882** (XGB; DT ≈ 0,882), sedangkan tanpa ICMP ≈ 0,993. Selain itu, di S1 kedua flow ICMP jatuh di fold berbeda (fold 0 dan 1), dan recall ICMP = 99,6–99,8%. Artinya, ketika satu sesi ICMP dilatih (dari BS lain), sesi lainnya dikenali dengan baik. Jadi hasil "ICMP 0%" adalah artefak penempatan kedua grup di satu fold, bukan sifat "flow tak terlihat" secara umum. Data S1 malah memberi bukti kecil bahwa ICMP tergeneralisasi lintas BS.
*Perbaikan.* Laporkan macro-F1 P2 dari prediksi out-of-fold gabungan (atau setidaknya F1 per kelas gabungan), dengan rentang per fold sebagai pelengkap. Tambahkan satu kalimat tentang hasil ICMP di S1. Sesuaikan juga kalimat abstrak "recall-nya 0% ketika flow itu tidak pernah dilatih" menjadi "...ketika kedua sesinya tidak pernah dilatih".

**M6. H6 diuji terlalu sempit; Fsrc juga merupakan sidik jari (sidik jari host penyerang)**
*Lokasi:* 3.2.3, 4.1.6, 4.6, Tabel 5.1 (H6).
*Masalah.* Kegagalan Fdst saat **berdiri sendiri** tidak membuktikan bahwa model F2 tidak memakai fitur tujuan; ia hanya menunjukkan fitur tujuan tidak cukup. Bukti yang lebih tepat justru Fsrc ≈ F2, yang menunjukkan fitur tujuan **tidak diperlukan**. Fsrc sendiri memuat sTtl, SrcWin, dan SrcTCPBase, yaitu sidik jari stack TCP/IP perangkat penyerang. Shortcut TTL yang menjadi temuan utama E5 adalah sidik jari sisi sumber. Dengan demikian H6 "didukung" hanya untuk server target, sementara shortcut sisi sumber tetap ada. Fsrc juga tidak "hampir menyamai" F2 di semua metrik: FPR Fsrc BS1→BS2 = 0,29% dibanding F2 0,02% (14×), dan FPR per flow 1,6% dibanding 0,12%.
*Perbaikan.* Rumuskan ulang H6 menjadi "skor tidak bergantung pada fitur sisi tujuan". Tambahkan satu paragraf bahwa Fsrc memuat sidik jari host penyerang (TTL awal OS, window), dan hubungkan dengan E5. Laporkan juga trade-off FPR Fsrc.

### MINOR

1. **Rasio split audit ≠ P1** (4.1.4, hlm 16). Angka 88,26% "flow bersama" berasal dari split 70:30 `random_state=42` (skrip audit 05), sedangkan P1 memakai 85:15 seed 0–2. Dengan 85% data latih, porsi flow bersama akan lebih tinggi. Sebutkan asal angkanya atau hitung ulang dengan split P1 (analisis lokal tanpa melatih model).
2. **Perbandingan P1 vs P3 bercampur ukuran data latih** (abstrak, 5.1, 5.3: "turun 9,41 poin"). P3b dilatih dengan 487.574 baris (BS2), P1 dengan 794.206. Tambahkan argumen yang sudah tersedia: P3a, dengan 446.787 baris latih (lebih sedikit), tetap memperoleh 0,9942. Jadi penurunan BS2→BS1 bukan karena ukuran data latih.
3. **"Menjelaskan" angka Abraheem dkk. ~71%** (4.1.3, 5.4). Mereka memakai Top-10 fitur, target biner, dan pipeline yang tidak diketahui. Batas 76,85% untuk 46 fitur hanya menjamin batas ≤76,85% untuk subset fitur. Ganti dengan "konsisten dengan", dan hapus "Model mereka tertahan oleh batas yang berasal dari label" kecuali dapat dibuktikan.
4. **9 record konflik vs 99,9996%** (4.1.3). Batas 0,9999957 × 934.361 berarti ≈4 record yang pasti salah, dari 9 record yang terlibat konflik. Jelaskan perbedaan "terlibat konflik" dan "pasti salah".
5. **F1 (Seq/Offset) tidak merugikan semua model** (hlm 22). RF BS2→BS1 naik tipis (0,9586 → 0,9596). Batasi klaim "merugikan di lokasi baru" pada XGB dan DT.
6. **Klaim biaya komputasi** (5.3). XGB dilatih di GPU sedangkan DT/RF di CPU, jadi waktu latih tidak sebanding. Waktu prediksi per record didominasi preprocessing pandas: tebakan mayoritas saja 3,97 µs/record, dibanding DT 4,07. Hapus paragraf ini atau beri catatan bahwa perbedaan latensi model < 3 µs dan tidak berarti.
7. **Kebaruan P4 berbasis hash eksak** (3.2.4, 4.4). Pola yang berbeda satu nilai Dur dihitung "baru". Kalimat "sungguh menguji generalisasi" terlalu kuat; tambahkan catatan bahwa P4 hanya mengukur ketidaksamaan eksak, bukan jarak.
8. **S2 di P3a**: tes BS2 di S2 tidak memuat UDP Flood sama sekali (seluruh grup B dibuang), sehingga macro-F1 dihitung atas 8 kelas. Sebutkan ini di Tabel 4.6 seperti untuk P3b.
9. **Vote per flow**: label sejati flow = modus label record, dan seri dipecah oleh urutan indeks kelas (`group_mode`). Sebutkan aturan seri di 3.2.8/Pers. 3.1. Sebutkan pula bahwa di P1 "flow" tes hanya potongan flow.
10. **Persamaan tidak terbaca** pada ekstraksi teks (2.1–2.8, 3.1 tampil kosong). Pastikan persamaan di PDF berupa teks/objek persamaan, bukan gambar yang hilang.
11. **"Lima kemungkinan sumber" vs "keempat sumber semu"** (hlm 2–3). Samakan istilahnya: 5 sumber skor, 4 di antaranya semu.
12. **Ketersediaan kode dan data.** Repo publik dengan notebook, log audit, dan `kaggle_results/` sudah ada, tetapi naskah tidak menyebut URL atau commit hash. Tambahkan pernyataan "Data and Code Availability". Perbedaan versi lingkungan audit (sklearn 1.7.1, XGB 3.0.5) dan Kaggle (sklearn 1.6.1, XGB 3.4.1) sebaiknya disertai catatan bahwa angka kunci audit dicek ulang di lingkungan Kaggle (sudah dilakukan; sebutkan juga di lampiran).
13. **Sesi Benign SSH dan dominasi satu aliran UDP**: FPR per record di tes BS1 dibentuk oleh 125.430 record tetapi hanya 8.022 flow, dan sebagian besar record dari satu aliran. Sebutkan ukuran sampel efektif Benign di 4.4/4.5 bersama FPR.

---

## 4. Verifikasi angka (teks vs file hasil)

Saya mencocokkan sekitar 60 angka. Contoh yang **cocok** (dibulatkan seperti di naskah):

| # | Lokasi | Teks | File | Status |
|---|---|---|---|---|
| 1 | Abstrak/4.2 | Seq+Offset akurasi 98,12%, macro-F1 0,8597 | summary_E1: 0,9812 / 0,8597 | cocok |
| 2 | Tabel 4.1 | Offset biner FPR 37,41 ± 3,64 | 0,3741 ± 0,0364 | cocok |
| 3 | 4.1.3 | Batas 76,85% (biner dan 9 kelas); 99,9996% | audit.json 0,768458 / 0,768455 / 0,9999957 | cocok |
| 4 | 4.3 | XGB A: 76,53% / 0,9228 / FPR 59,09% | summary_E3 | cocok |
| 5 | 4.3 | P2-flow B XGB 0,9715; tanpa ICMP 0,9961 → 0,9934 | summary_E3 | cocok |
| 6 | 4.4 | FPR A BS2→BS1 69,18% = 281.529/406.959 | 0,6918; n_Benign BS1 A = 406.959 (CM) | cocok |
| 7 | Tabel 4.3 | Semua 24 baris (macro-F1, FPR, DR, P4) | summary_E4 | cocok |
| 8 | 4.4 | P4 BS2→BS1 = 62,39%, macro-F1 0,8874 | p4_frac 0,6239; p4_macro_f1 0,8874 | cocok |
| 9 | 4.4 | SYN Flood terdeteksi: DT 100%, RF 98,65%, XGB 41,14% | det_SYNFlood | cocok |
| 10 | 4.4 | 2.820 Benign / 1.328 TCP Connect / 644 benar (seed 0) | confusions B\|F2\|P3b | cocok |
| 11 | 4.4 | Slowrate→HTTP 921 sampai 1.207 | CM seed 0: 921 (BS2→BS1), 1.207 (BS1→BS2) | cocok |
| 12 | 4.4 | F1 vs F2: XGB −5,87 pp, DT −3,37 pp | 0,9023−0,8436; 0,9683−0,9346 | cocok |
| 13 | Tabel 4.4 | Semua baris E5 (termasuk 40,09 → 99,96; UDP Scan 99,83 → 2,44) | summary_E5 | cocok |
| 14 | 4.5 | 2.856 RST/TTL64 menjadi SYN Flood tanpa TTL | synflood_breakdown B\|F3\|P3b 9c | cocok |
| 15 | Tabel 4.5 | Semua baris E10 | summary_E10 | cocok |
| 16 | Tabel 4.6 | Semua baris E8 | summary_E8 | cocok |
| 17 | 5.3 | Waktu latih/prediksi DT 6,9 s/4,1 µs; RF 23,5/6,6; XGB 9,2/5,9 | fit_s, pred_us | cocok |
| 18 | 5.5 | 23 dan 13 alarm/jam | 24.526 × 0,000941 = 23,1; × 0,000510 = 12,5 | cocok (basis dipersoalkan, lihat C2) |
| 19 | 3.2.9 | 243 run: 127 XGB, 81 DT, 24 RF, 11 mayoritas | results.jsonl | cocok |
| 20 | 4.1.4 | 513.198 + 420.461 + 702 = 934.361 = n_B | audit.json n_B | cocok |

**Angka yang tidak cocok atau bermasalah:**

| # | Lokasi | Teks | Seharusnya / file | Catatan |
|---|---|---|---|---|
| X1 | 4.1.5, hlm 17 | "Dengan 46 fitur, 2.871 SYN Flood lolos sebagai Benign" (9 kelas) | Final F2 9 kelas: **2.820** | 2.871 = angka pendahuluan; kebetulan sama dengan final F1 dan final biner F2 |
| X2 | 4.1.5 | recall SYN Flood "11,2%" | Final F2: **13,43%** | 11,19% = final **F1** (48 fitur) |
| X3 | 4.1.5 | tanpa TTL "tidak ada SYN Flood ber-TTL 64/255 yang lolos" | Final F3: **2** lolos (sTtl 64) | |
| X4 | 4.1.5 | recall tanpa TTL "71,1%" | Final F3 XGB: **70,89%** | 71,10% = DT F2 (kebetulan) |
| X5 | Abstrak, 4.5 | "FPR yang lebih rendah" / "tanpa menambah alarm palsu" | Benar per record; **per flow 0,025% → 0,511%** | Lihat C2 |
| X6 | 3.2.6 | "Data tes tidak pernah dipakai untuk memilih setelan" | Tidak berlaku untuk P1 seed 1–2, P2 fold 1–4 | Lihat M1 (pernyataan metode, bukan angka) |
| X7 | 4.1.4 | 88,26% dari "pembagian acak 70:30" | P1 = 85:15 | Konsisten dengan skrip audit, tetapi tidak sama dengan P1 (Minor 1) |
| X8 | Tabel 5.2, 5.5 | "2.871 SYN Flood lolos" | Benar untuk **biner** F2; 9 kelas = 2.820 | Sebutkan "biner" |

---

## 5. Analisis ringan yang disarankan (dari file yang sudah ada, tanpa run Kaggle)

1. **Dekomposisi macro-F1 per kelas untuk B, F2, BS2→BS1** (dari prec_/rec_ di results.jsonl). Tanpa SYN Flood, XGB = 0,9853–0,9859 dan DT = 0,9846–0,9861. Angka ini membuktikan kuantitatif klaim "selisih hampir seluruhnya dari SYN Flood" (4.4), yang saat ini hanya disimpulkan. F1 SYN Flood: XGB 0,237, DT 0,831, RF 0,830.
2. **Macro-F1 P2 out-of-fold gabungan** dari n/rec/prec per fold (M5): XGB ≈ 0,882 dengan ICMP (F1 ICMP = 0) dan ≈ 0,993 tanpa ICMP.
3. **FPR dan jumlah alarm per flow** untuk E5 (C2): 2 vs 41 flow Benign BS1 dari 8.022. Verifikasi penyebut secara lokal.
4. **DR rata-rata per kelas** (M3): XGB BS2→BS1 = 92,64% dibanding DR per record 99,12%.
5. **Nilai bebas kebocoran tuning** (M1): P1 seed 0 dan P2 fold 0 saja.
6. **Tabel per-seed/per-fold di lampiran**, sehingga pembaca dapat melihat sendiri bahwa urutan DT/RF berubah antar-seed (M2).
7. **Jumlah flow dan sesi per kelas per BS** di samping setiap recall (dihitung lokal dari berkas resmi tanpa melatih model). Ini cara paling murah untuk mengomunikasikan ukuran sampel efektif sebagai pengganti CI.

---

## 6. Materi yang cocok dipindah ke lampiran (target inti ≤ 20 hlm)

- **Lampiran Data:** Tabel 3.1 (kelas dan tool; inti cukup Gbr 3.3), Tabel 3.2 (kelompok 46 fitur), Tabel 3.3 (hash SHA-256), Gbr 3.2 (alur pembentukan berkas), detail 3.2.9 (lingkungan komputasi).
- **Lampiran Metode:** Tabel 3.5 (ruang hyperparameter) beserta `tuned_params.json` terpilih; definisi Fsrc/Fdst lengkap; catatan tuning (M1).
- **Lampiran Audit:** uji pendahuluan 4.1.5–4.1.6 (Gbr 4.6, 4.7) dengan label "tanpa tuning" bila tetap dipertahankan; dTtl per tujuan (4.1.6); detail 20 blok.
- **Lampiran Hasil:** Tabel 4.2 lengkap (inti cukup data B, ditambah satu baris A acak); baris data A di Tabel 4.3 (inti cukup satu kalimat FPR 69,18% dan recall UDP Flood 0%); Gbr 4.12 (efek Seq/Offset antar-BS); Gbr 4.16 (diagram alur SYN Flood; inti cukup Tabel 4.4); E8 (Tabel 4.6 + Gbr 4.18), cukup satu paragraf di inti; tabel per-seed/per-fold (analisis 6).
- **Dapat dipadatkan:** Gbr 1.1 (statistik konteks), Tabel 2.1 dan Gbr 2.1 (cukup satu tabel ringkas), 2.1.5 (teori model pohon dan Pers. 2.2–2.3), Gbr 5.1/5.2 (pilih satu).
- **Pertahankan di inti:** 4.1.1–4.1.4 (bukti salinan dan batas), Tabel 4.1 (ringkas), Tabel 4.3 (data B, dengan kolom per flow), Tabel 4.4 (dengan FPR per flow), Gbr 4.11, Tabel 5.2 FCAPS (relevan dengan mata kuliah), Gbr 5.3 (setelah diperbaiki), Gbr 5.6 (setelah C1).

---

## 7. Rekomendasi

**Major Revision.** Inti audit data (salinan grup A, batas akurasi, kebocoran Seq/Offset) solid dan dapat direproduksi, dan angka hasil final hampir seluruhnya cocok dengan file. Revisi diperlukan karena dua klaim yang menjadi pesan praktis paper, yaitu "bagi data per flow" (C1) dan "membuang TTL menurunkan FPR/alarm" (C2), tidak didukung oleh desain atau oleh metrik pilihan penulis sendiri. Pernyataan metode tentang tuning juga tidak akurat (M1), dan pelaporan ketidakpastian memberi kesan presisi yang tidak ada (M2). Semua perbaikan dapat dilakukan lewat teks, tabel, dan analisis ringan dari `results.jsonl`/`confusions.jsonl`/`synflood_breakdown.jsonl` tanpa run Kaggle tambahan. Jika C1, C2, M1–M5 ditangani, saya akan menilai naskah ini layak diterima dengan revisi minor.
