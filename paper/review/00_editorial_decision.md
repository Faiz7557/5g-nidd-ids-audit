# Simulasi peer review: keputusan editorial dan tindak lanjut (1 Des 2026)

Panel lima kursi (skill `academic-paper-reviewer`, versi ringkas): Journal-Fit, Reviewer 1 Metodologi, Reviewer 2 Domain,
Reviewer 3 Perspektif (operator/NOC), dan Devil's Advocate. Tiap kursi dijalankan sebagai subagent berkonteks segar tanpa
melihat laporan kursi lain. Checker sprint-contract dan provenance skill tidak dijalankan, jadi status kalibrasinya
`NOT_CALIBRATED`. Laporan lengkap: `review_DA.md`, `review_R1_method.md`, `review_R2_domain.md`, `review_EIC_R3.md`.
Naskah yang direview: versi 36 halaman sebelum restrukturisasi.

## Keputusan: Major Revision (konsensus 4 laporan)

Substansi audit (salinan grup A, batas 76,85%, temuan TTL) dinilai kuat oleh semua kursi. Masalahnya ada pada pembingkaian
klaim, unit evaluasi, dan pelaporan operasional. Semua perbaikan bisa dilakukan tanpa run Kaggle baru.

## Butir CRITICAL dan cara penanganannya

| Sumber | Butir | Keputusan | Tindakan di naskah v2 |
|---|---|---|---|
| DA C1 | "99% mengukur cara data dibagi" tidak didukung (data B tetap ~0,99 di hampir semua skema) | Diterima | Tesis dirumuskan ulang: penanda posisi menutupi konflik label; setelah dibersihkan, rata-rata tinggi menyembunyikan kegagalan satu kelas (Abstrak, 5.1, VI) |
| DA C2, R1 C2 | Klaim "buang TTL menurunkan FPR" berbalik per flow (0,025% → 0,511%) | Diterima, diverifikasi dari results.jsonl | 4.5, abstrak, Tabel D.4 (kolom FPR flow), scorecard, alarm per flow per BS |
| R1 C1, R2 C2 | P2-flow tidak memisahkan sesi; flow 5-tuple lebih halus dari sesi | Diterima | Hierarki unit di 3.2.2, H5 "Sebagian", rekomendasi "pisahkan sesi", protokol langkah 4 diubah |
| R2 C1, R3 B-C1 | "Lokasi/BS" terkonfaundasi dengan sesi, hari, perangkat penyerang, titik capture, hop | Diterima | 3.2.2 dan keterbatasan 1; klaim peringkat model diturunkan jadi hipotesis (5.3) |
| R2 C3 | "76,85% menjelaskan 71% Abraheem" berlebihan (Top-10, biner) | Diterima | Diganti "konsisten dengan" (5.1, 5.4) |
| EIC A-C1 | Naskah 33 halaman, tabel mengulang gambar | Diterima | Inti ≤ 20 halaman, tabel/gambar rinci ke Lampiran A-E |
| EIC A-C2, DA M5 | Angka uji pendahuluan bercampur dengan run final | Diterima | Uji pendahuluan ke Lampiran C, H4/H6 ditandai eksploratif |
| R3 B-C2 | Sumbu "flow unik" di matriks keandalan menyesatkan | Diterima | Label sumbu dan kuadran diubah, caption memberi catatan, gambar ke Lampiran E |

## Butir MAJOR yang ditangani

- R1 M1: klaim "data tes tidak pernah dipakai tuning" dikoreksi (cache seed 0/fold 0), pembanding bersih dilaporkan (3.2.3).
- R1 M2, DA M1: urutan DT vs RF dilaporkan per seed; tabel biaya operasional (Tabel 4.1) menampilkan alarm/jam, recall SYN Flood per flow, dan record lolos per model per arah, termasuk UDP Flood yang lolos pada RF.
- R1 M3: metrik per flow dilaporkan di E4/E5/E10 (mis. macro-F1 per flow XGBoost BS2→BS1 0,8359, recall SYN Flood per flow 3,37%).
- R1 M5: artefak penempatan fold ICMP (S1: recall 99,6% dan 99,8%) dijelaskan di 4.3.
- R1 M6: H6 diturunkan menjadi "Sebagian"; Fsrc membawa sidik jari penyerang.
- DA M3: efek TTL dinyatakan khas XGBoost (DT/RF tetap mendeteksi SYN Flood).
- DA M4: E1 kini melaporkan macro-F1 (0,8597 < 0,9228).
- DA M8: "label diperbaiki" diganti "salinan dibuang"; tafsiran alternatif (pelabelan per titik capture sebagai keputusan desain) ditambahkan di 4.1.
- R2/R3 alarm: alarm palsu dihitung per flow per BS uji (1.832 flow/jam di BS1, 1.134 di BS2); ambang 1 dan 100 alarm/jam diberi label ilustratif dan tidak lagi dikaitkan ke Axelsson.
- R2 M2: penjelasan NSA 3a, GTP-U, dan TTL paket dalam terowongan (2.1.1); penempatan IDS di sisi MEC (5.5).
- R2 M6: 44 vs 46 fitur dijelaskan (3.2.1); 70:30 vs 85:15 dijelaskan (Lampiran C); kode E2/E6/E7/E9 dijelaskan (3.2.3).
- R3: evasion lewat TTL/port, saran pelaporan ke pembuat dataset (5.5); subbab NIDD Gate ditulis sebagai operasionalisasi protokol, tanpa fitur sampingan, ambang disebut heuristik, belum diuji pengguna (5.6).
- R2 M1 (sebagian): Tavallaee dkk. (2009) dan Layeghy & Portmann (2023) ditambahkan setelah metadata dicek lewat web.

## Belum ditangani (sengaja, perlu keputusan tim)

- Rujukan tambahan lain dari R2 M1 (Kenyon 2020, Catillo, Sarhan, Hofstede, RFC 7011, TESSERACT, dataset 5G lain) belum diverifikasi, jadi belum dimasukkan.
- R2 M2: rujukan 3GPP TS 33.401/37.340 belum ditambahkan; TS 33.501 tetap dipakai untuk konteks keamanan 5G umum.
- R1 M5: macro-F1 gabungan out-of-fold (~0,882 menurut reviewer) hanya dibahas kualitatif.
- R3: rekomendasi kebijakan BSSN/Komdigi tidak ditambahkan karena rujukannya belum diverifikasi.
- DA "so what": rilis daftar indeks grup A sebagai artefak terbuka belum dibuat.
- EIC: abstrak masih sekitar 260 kata (target reviewer ≤ 230).
