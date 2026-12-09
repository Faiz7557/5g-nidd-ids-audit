# 04 · Design Brief: NIDD Gate

> **Agent-driven.**
>
> | Peran | Model · effort | Hak atas dokumen ini | Bagian yang dibaca |
> |---|---|---|---|
> | Orkestrator | Claude Opus 5.5 · High | Pemilik bahasa status (§2) dan token (§3). Hanya Orkestrator yang boleh menambah warna, status, atau jenis tag baru | §10 sebagai checklist review sebelum freeze |
> | Eksekutor web (`nidd-executor`) | Claude Sonnet 5.5 · Medium | Baca saja; membangun komponen §5 sekali di `web/components/` dan memakainya ulang. Jangan membuat varian lokal per halaman | §2–§5, §7–§9 |
> | Ringan (`nidd-light`) | Claude Haiku 5.5 · High | Baca saja | §6 (copy) dan §9 (a11y) untuk task copy, i18n, dan audit visual |
>
> **Versi 2 (1 Des 2026):** token status dipakai juga oleh gambar NIDD Gate di paper (`fig_niddgate`, `fig_readiness`, `fig_niddgate_ui`), jadi layar dan paper harus terlihat sama. Tambahan: tag `Heuristik` dan `Rujukan`, deteksi per flow di `AttackBar`, aturan copy untuk pembingkaian pasca-review (§6 butir 8–11).

---

## 1. Arah visual

**"Ruang kendali yang jujur."** Tampilan berupa NOC yang tenang dan terang. Status penting terlihat dari jauh, tetapi angka tidak pernah berteriak tanpa konteks. Rujukan: kerapian dashboard caliber-final (tinta untuk kontrol, kartu angka besar) dan gaya grafik paper (palet tervalidasi skill dataviz).

**Template visual seluruh app (v3, 9 Des 2026): Glyph Fan Motion** (MIT, Kedhareswer Naidu). Salinan referensi di [`template/glyph-fan/`](template/glyph-fan/); pemberitahuan lisensi MIT wajib ikut di setiap file yang memakai kodenya. Yang diambil untuk **semua halaman**:
- netral putih/hitam oklch template (§3.1), bukan kertas hangat;
- nav atas 64 px dengan logo kiri, tautan muncul satu per satu, dan tombol *pill* tinta di kanan (03 §2);
- judul besar rapat: Inter 500, `letter-spacing` −0,03 s/d −0,035em (§3.3);
- gerak masuk halaman: tautan nav dan kata judul muncul berurutan (§8).

Yang hanya dipakai di **`/illusion`**: cerita *scroll* enam adegan (kartu berhamburan, kipas, langit dan menyelam, kalimat di latar hitam, catatan tempel), dipetakan ke enam kartu paper (03 §3.2). Gambar template (dibuat dengan ChatGPT, di-host pembuatnya) **tidak dipakai**; diganti aset sendiri di `web/public/story/`.

| Ambil dari caliber-final | Kenapa |
|---|---|
| Netral putih (template), kontrol berwarna tinta, satu warna aksen | Kontras tinggi, tenang, warna status tetap bermakna |
| Judul halaman = pertanyaan, kalimat jawaban dulu, angka kedua, model terakhir | Lolos "tes 5 detik" |
| Status selalu warna + ikon + kata | Buta warna, layar di bawah matahari, cetak hitam-putih |
| Maksimal 4 KPI per halaman, satu angka besar per kartu + satu baris arti | Melawan kesan "terlalu padat" (feedback juri caliber prelim) |
| Tag asal angka (`Estimasi`, `Demo`, `AI` / `Template`) | Kredibilitas |
| Semua angka bisa diklik ke bukti di baliknya | Penilai bisa menelusuri sendiri |

| Buang | Kenapa |
|---|---|
| 3D / WebGL (peta pabrik caliber) | Tidak ada koordinat fisik BS yang nyata; mahal di HP |
| Mode gelap untuk halaman kerja | Light only. Satu tema, kontras teruji, waktu dipakai untuk isi. Pengecualian: adegan 5–6 cerita `/illusion` berlatar hitam (warna sendiri, kontras teks putih ≥ 4,5:1) |
| Gauge melingkar | Bar horizontal dengan pecahan tertulis lebih cepat dibaca |
| Banyak angka kecil per kartu | Satu angka besar per kartu |

## 2. Bahasa status

Ada tiga sumbu yang tidak boleh dicampur warnanya:
- **vonis/gate** (hijau → amber → merah);
- **penipuan skor** (ungu: bocoran dan jalan pintas, artinya "angka menipu", bukan "berbahaya");
- **tidak bisa dinilai** (abu).

| Status | Kode | Token | Ikon (lucide) | Kata (ID / EN) | Dipakai untuk |
|---|---|---|---|---|---|
| Siap | `ready`, `pass` | `--pass` | `circle-check` | Siap / Ready · Lolos / Pass | Vonis, gate, kelas ≥ 0,90 |
| Validasi dulu | `validate`, `warn` | `--warn` | `triangle-alert` | Validasi dulu / Validate first · Waspada / Caution | Vonis, gate, kelas 0,50–0,90 |
| Tidak siap | `not_ready`, `fail` | `--fail` | `octagon-x` | Tidak siap / Not ready · Gagal / Fail | Vonis, gate, kelas < 0,50 |
| Bocoran / jalan pintas | `leak` | `--leak` | `eye-off` | Bocoran / Leak · Jalan pintas / Shortcut | Penanda fitur `Seq`, `Offset`, TTL/hop di daftar fitur dan Data Trust |
| Tidak bisa dinilai | `insufficient`, `na` | `--na` | `circle-dashed` | Tidak cukup data / Not enough data | ICMP Flood, gate N/A |
| Info / estimasi | `info` | `--info` | `info` | Estimasi / Estimate · Heuristik / Heuristic · Rujukan / Reference | Tag angka proyeksi, ambang gate yang belum dikalibrasi, angka dari paper lain (99,48%), label sumber AI |

Simbol cetak di paper (√ lolos, ! waspada, × gagal, – N/A) dipetakan ke ikon `circle-check`, `triangle-alert`, `octagon-x`, `circle-dashed`. Gate N/A di layar memakai kata "Tidak bisa dinilai" dan satu kalimat alasan (mis. "Tidak ada run uji acak untuk model ini").

Kontrol interaktif (tombol utama, tab aktif, link) memakai **tinta** (`--ink`), bukan biru, supaya biru hanya berarti info.

## 3. Token

Didefinisikan sekali di `web/app/globals.css` sebagai CSS variable, lalu dipetakan ke Tailwind 4 lewat `@theme inline` (pola caliber-final).

### 3.1 Warna

| Token | Nilai | Pakai |
|---|---|---|
| `--ground` | `oklch(1 0 0)` (#ffffff) | Latar aplikasi (template `--color-background`) |
| `--panel` | `oklch(1 0 0)` | Kartu, dibedakan dari latar oleh garis `--line`, bukan warna |
| `--panel-2` | `oklch(0.985 0 0)` | Kartu sekunder, input |
| `--rail` | `oklch(0.97 0 0)` | Menu HP dan dropdown nav (tidak ada sidebar lagi) |
| `--line` | `oklch(0.922 0 0)` | Garis tipis (template `--color-border`) |
| `--line-2` | `oklch(0.87 0 0)` | Garis input, pemisah tegas |
| `--ink` | `oklch(0.145 0 0)` | Teks utama, kontrol, tombol *pill* (template `--color-foreground`) |
| `--ink-2` | `oklch(0.371 0 0)` | Teks sekunder |
| `--ink-3` | `oklch(0.556 0 0)` | Label, keterangan (template `--color-muted-foreground`, ≈ 4,7:1 di putih) |
| `--ink-4` | `oklch(0.708 0 0)` | Dekoratif saja, **tidak** untuk teks |
| `--signal` | `#0b7285` | Aksen merek (logo, indikator halaman aktif, fokus ring) |
| `--signal-soft` | `#e3f4f6` | Latar aksen |
| `--pass` / `-soft` / `-ink` | `#2a9a5a` / `#e4f4ea` / `#177340` | Siap / Lolos |
| `--warn` / `-soft` / `-ink` | `#e39a12` / `#fdf3da` / `#855a00` | Validasi dulu / Waspada |
| `--fail` / `-soft` / `-ink` | `#d8402a` / `#fcebe7` / `#a52c1b` | Tidak siap / Gagal |
| `--leak` / `-soft` / `-ink` | `#7c4ddb` / `#f0eafd` / `#5b33b0` | Bocoran, jalan pintas |
| `--na` / `-soft` / `-ink` | `#7d8088` / `#efedea` / `#55565b` | Tidak cukup data, N/A |
| `--info` / `-soft` / `-ink` | `#3b6fd4` / `#e9effc` / `#2650a8` | Estimasi, label AI |

Teks di atas warna status memakai varian `-ink` di latar `-soft`. Warna status penuh hanya untuk ikon, garis tepi 2 px, dan bar.

### 3.2 Palet grafik

Sama dengan figur paper (`paper/script/style.py`), urutan tetap, tidak diputar:

`#257de0` biru · `#f47230` oranye · `#00b894` aqua · `#f2a600` kuning · `#ee7fac` magenta · `#008a17` hijau · `#6a4ce2` violet · `#ec4647` merah

- Seri kategorikal memakai urutan ini: DT = biru, RF = oranye, XGB = aqua; BS1 = biru, BS2 = oranye.
- Ramp sekuensial (confusion matrix, heat): `#cce3fd → #9dc8f7 → #6aabf1 → #338ced → #2370cd → #1757ac → #0e3d7e`.
- Grid `#e7e7e7`, sumbu `#c2c2c2`, konteks/tidak disorot `#b8b8b8`.
- Grafik yang menyampaikan status (mis. bar deteksi per kelas) memakai token status §3.1, bukan palet kategorikal.

### 3.3 Tipografi

| Peran | Font | Ukuran / tebal | Catatan |
|---|---|---|---|
| UI dan teks | **Inter** (`next/font/google`, subset latin), font template | 14 px dasar, line-height 1,5 | |
| Angka, kunci run, IP termasking, nama fitur | **IBM Plex Mono** | | `font-variant-numeric: tabular-nums` |
| Judul halaman (pertanyaan) | Inter 500, `letter-spacing: -0.035em`, line-height 1,08 | `clamp(28px, 4.2vw, 64px)` | Gaya `.gf-h2` template. Kata muncul berurutan (§8) |
| Headline jawaban | Inter 500, `letter-spacing: -0.02em` | 20 px / 18 px, `--ink` | Maks. 2 baris di desktop |
| Angka KPI | Plex Mono 600 | 32 px / 28 px | ≥ 28 px di HP |
| Label KPI, keterangan | Inter 500 | 12,5 px, `--ink-3` | |

Format angka:
- ID: koma desimal dan titik ribuan (`0,9023`, `281.529`). EN: kebalikannya (`0.9023`, `281,529`).
- Satu helper `fmt(n, {digits, lang})` di `web/lib/format.ts` dipakai di semua komponen.
- Persentase dari rasio: maksimal 2 desimal (`98,12%`). Skor F1: 4 desimal, sama dengan paper.

### 3.4 Ruang, bentuk, bayangan

- Skala spasi 4 px: 4, 8, 12, 16, 24, 32, 48.
- Radius: kartu 14 px, kontrol dan tombol *pill* 8 px (template `.gf-pill`), chip 8 px.
- Gutter halaman `clamp(16px, 2.8vw, 40px)` (template `--gut`).
- Bayangan kartu `0 1px 2px rgb(30 26 20 / .06)`; panel melayang/drawer `0 12px 32px rgb(30 26 20 / .12)`.
- Lebar konten maksimal 1200 px. Grid KPI: 4 kolom desktop, 2 kolom tablet, 1 kolom HP.

## 4. Merek

- Nama: **NIDD Gate**, dari konstanta `BRAND` di `web/lib/brand.ts`.
- Logo: gerbang sederhana (dua tiang + palang) dengan tiga garis sinyal di atasnya. SVG inline monokrom `--signal`. Ikon PWA 192/512 px digenerate dari SVG yang sama (latar `--signal`, ikon putih).
- Tagline untuk langkah tur pertama dan meta description: "Akurasi 99% di lab bukan izin pasang di base station lain."

## 5. Komponen inti (dibangun sekali, di `web/components/`)

| Komponen | Props pokok | Aturan |
|---|---|---|
| `StatusChip` | `status`, `label?`, `size` | Ikon + kata selalu tampil. Ukuran `lg` untuk vonis |
| `VerdictBanner` | `verdict`, `headline` | Garis kiri 4 px warna status, chip `lg`, headline 20 px |
| `StatTile` | `label`, `value`, `meaning`, `tag?`, `href?` | Satu angka besar, satu baris arti, opsional tag `Estimasi`/`Demo`. Seluruh kartu adalah link bila `href` ada |
| `GateRow` | `gate`, `status`, `why`, `evidenceHref` | Nama gate, chip, satu kalimat ≤ 20 kata, link "lihat bukti" |
| `AttackBar` | `cls`, `det`, `flowDet?`, `missed`, `status` | Bar 10 segmen ("x dari 10" per record), baris kedua kecil "per flow: y dari 10" bila `flowDet` ada, angka record lolos di kanan, ICMP otomatis `insufficient` |
| `SegmentedControl` | `options[{value,label,disabled,reason}]`, `value`, `onChange` | Opsi nonaktif tetap terlihat dengan tooltip alasan; radiogroup + navigasi panah |
| `ConfusionGrid` | `labels`, `cm`, `highlightRow?` | Grid CSS, warna ramp sekuensial dinormalisasi per baris (kelas sebenarnya), angka mentah di tooltip, sel ≥ 5% dilabeli |
| `AlarmItem` | `row`, `onTriage?` | Waktu (mono), jenis tebakan (chip), IP termasking, 3 tombol triase |
| `FindingCard` | `finding` | Tiga blok: Ditemukan → Yang rusak → Yang kami lakukan, angka kunci besar, link log |
| `LadderStep` | `index`, `title`, `value`, `delta`, `note?`, `chart`, `open`, `tone` | Untuk `/illusion`, 6 kartu. `tone` mengikuti warna kartu abstrak grafis paper: 0 netral, 1 `--leak`, 2 `--fail`, 3–5 palet grafik (biru, oranye, kuning). Satu terbuka pada satu waktu dalam mode presentasi |
| `ShowMath` | `children` | `<details>` tertutup default, judul "Lihat perhitungan" |
| `SourceTag` | `kind: estimate \| demo \| ai \| template \| heuristic \| reference` | Chip kecil `--info` / abu |
| `AskPanel` | `page`, `context` | Drawer kanan 400 px (layar penuh di HP), riwayat sesi, label sumber per jawaban |
| `Tour` | `steps` | Popover dengan panah ke `data-tour`, tombol Lanjut/Kembali/Lewati, fokus terkunci di popover |
| `WakeBanner` | | State "membangunkan server" (03 §4) |
| `Skeleton` | `shape` | Mengikuti bentuk section |
| `Pill` | `href?`, `onClick?`, `variant: ink \| ghost` | Tombol/tautan utama gaya `.gf-pill` template: tinggi 32 px (44 px di HP), radius 8, latar `--ink`, teks putih 12,5 px 600, panah `→` yang bergeser 2 px saat hover |
| `WordReveal` | `as: h1 \| h2`, `text` | Judul halaman: kata muncul berurutan (§8). Teks penuh tetap di DOM untuk pembaca layar (`aria-label`), animasi di span `aria-hidden` |
| `IllusionStory` | `data` (respons `GET /illusion` + ringkasan vonis) | Port komponen template ke `components/story/illusion-story.tsx` (`"use client"`). Semua teks dan angka dari props, tidak ada angka diketik. Aset dari `/story/`. Fallback mode kartu (`LadderStep`) saat `prefers-reduced-motion`, `?mode=cards`, atau tombol "Mode kartu" |

Ikon hanya dari lucide-react. Tidak ada emoji di UI.

## 6. Aturan copy

1. **Kalimat dulu, angka kedua, model terakhir.** Istilah model (macro-F1, FPR, P3b, F2) hanya di `ShowMath` dan halaman Bukti. Pakai glosarium 01 §9.
2. **Kata kerja untuk tindakan**: "Setujui pilot", "Minta validasi lokal", bukan "Submit".
3. **Satu alasan terkuat** di headline; alasan lain di daftar gate.
4. **Kalimat ≤ 20 kata**, kalimat aktif, tanpa em dash (aturan yang sama dengan paper).
5. **Jujur soal batas**: ICMP selalu bercatatan; alarm/jam selalu bertag `Estimasi`; ambang gate bertag `Heuristik`; angka paper lain bertag `Rujukan`; aksi tulis bertag `Demo`.
6. **Dua bahasa setara.** Setiap string lewat `t(en, id)`. Teks ID ditulis sebagai bahasa asli, bukan terjemahan kaku. Istilah yang lazim di NOC Indonesia boleh tetap Inggris (alarm, base station, flow, NOC).
7. **Tidak ada klaim terlarang** (01 §8).
8. **"Per flow", bukan "per sesi".** Flow 5-tuple lebih halus daripada sesi. Kata "sesi" hanya untuk sesi capture (blok), uji antar-BS, dan langkah protokol 4 ("Bagi per sesi").
9. **"Salinan dibuang", bukan "label diperbaiki".** Data B membuang grup A; label lain tidak diubah.
10. **"BS lain", bukan "lokasi geografis".** Bila ruang cukup, tambahkan "(sesi, hari, dan perangkat penyerang juga berbeda)".
11. **TTL selalu dua sisi.** Setiap kalimat tentang membuang TTL menyebut serangan yang tertangkap dan alarm palsu yang bertambah.

Contoh (angka dari konfigurasi bawaan; di UI angka tetap datang dari API):

| Buruk | Baik |
|---|---|
| "XGB F2 P3b macro-F1 0.9023, FPR 0.0002" | "Tidak siap. Dilatih di BS2, diuji di BS1: 9,2 dari 10 serangan tertangkap, sekitar < 1 alarm palsu per jam. Alasan terkuat: skor turun saat pindah BS." |
| "Recall SYNFlood 0.13" | "SYN Flood: 4,1 dari 10 serangan tertangkap, per flow hanya 0,3 dari 10." |
| "Leakage detected" | "Fitur Seq dan Offset membocorkan posisi baris. Model belajar urutan file, bukan serangan." |
| "Buang TTL agar alarm turun" | "Tanpa TTL, SYN Flood tertangkap, tetapi alarm palsu naik menjadi sekitar 9 per jam." |
| "Uji per sesi: 0,9715" | "Uji per flow hampir sama dengan uji acak. Flow lebih kecil dari sesi, jadi sesi masih bisa bocor." |

## 7. Aturan grafik

- Apache ECharts 6. Tanpa animasi masuk lebih dari 300 ms (`animationDuration` ≤ 300); hormati `prefers-reduced-motion` (`animation: false`). `aria.enabled` selalu aktif. Warna diambil dari token §3, bukan palet bawaan ECharts; `backgroundColor: 'transparent'`.
- Setiap grafik punya judul berupa kalimat ("Skor turun saat model pindah lokasi"), bukan "Grafik macro-F1".
- Label langsung pada data lebih diutamakan daripada legend. Legend hanya bila > 3 seri.
- Sumbu skor dimulai dari 0, kecuali grafik "zoom" yang diberi label "sumbu dipotong".
- Tooltip menampilkan angka dengan format bahasa aktif dan kunci run.
- Setiap grafik punya alternatif teks (`aria-label` ringkas + tabel `sr-only`).
- Konfigurasi dengan 3 *seed* menampilkan titik per *seed* di samping rata-rata bila urutan antar-model bisa berubah (mis. DT vs RF BS2→BS1). Jangan menulis peringkat tetap bila titik *seed* bersilangan.
- Grafik trade-off TTL selalu berpasangan: deteksi SYN Flood dan alarm palsu/jam di panel yang sama.

## 8. Gerak

- Transisi vonis berubah: fade + geser 4 px, 180 ms. Angka KPI: hitung naik/turun 300 ms.
- Replay: item feed baru masuk dari atas, 150 ms; tidak ada kedip warna.
- Masuk halaman (semua halaman, sekali per muat): tautan nav muncul satu per satu (fade + geser 6 px, jeda 60 ms, total ≤ 600 ms), lalu kata judul `WordReveal` (jeda 40 ms, total ≤ 500 ms). Isi data tidak menunggu animasi.
- Gerak yang mengikuti *scroll* (input di-*ease* seperti template) **hanya** di cerita `/illusion`. Halaman kerja tidak punya adegan *sticky*.
- `prefers-reduced-motion: reduce` mematikan semua gerak kecuali perubahan nilai; `/illusion` langsung tampil mode kartu.

## 9. Aksesibilitas dan responsif

- Kontras teks ≥ 4,5:1, elemen UI ≥ 3:1. `--ink-4` tidak boleh untuk teks.
- Semua kontrol bisa dipakai keyboard; fokus terlihat (ring 2 px `--signal`, offset 2 px).
- Landmark `header`, `nav`, `main`, `aside` (AI). Satu `h1` per halaman = judul pertanyaan.
- Status tidak pernah warna saja (§2).
- HP: target sentuh ≥ 44 px, bottom nav 64 px, tanpa scroll horizontal di 375 px. Tabel Bukti berubah menjadi kartu.
- `<html lang>` mengikuti toggle bahasa.

## 10. Checklist sebelum freeze (dipakai Orkestrator saat review)

- [ ] Setiap halaman dibuka dengan satu kalimat jawaban.
- [ ] Tidak ada macro-F1, FPR, P3a/P3b, F1/F2/F3 di luar `ShowMath` dan Bukti.
- [ ] Setiap status punya ikon + kata.
- [ ] Maks. 4 KPI per halaman, masing-masing dengan satu baris arti.
- [ ] Setiap angka penelitian bisa diklik ke bukti.
- [ ] Tag `Estimasi`, `Demo`, `AI`/`Template` terpasang di tempatnya.
- [ ] Format angka benar di ID dan EN.
- [ ] Tag `Heuristik` di ambang gate dan `Rujukan` di angka 99,48%.
- [ ] Layar Kesiapan default cocok dengan `paper/script/figures/fig_niddgate_ui.png` (angka, urutan section, warna status).
- [ ] Tidak ada "per sesi" untuk P2-flow, "label diperbaiki", atau peringkat tetap DT/RF (grep di Task 23).
- [ ] **Tes 5 detik** lulus di halaman Kesiapan.
- [ ] 375 px: tanpa scroll horizontal, tombol ≥ 44 px, angka KPI ≥ 28 px.
- [ ] Lighthouse mobile Accessibility ≥ 90.
- [ ] Tidak ada URL aset `kedhar-components.pages.dev`; pemberitahuan MIT ada di file hasil port template.
- [ ] `/illusion` bisa diselesaikan dengan keyboard saja (mode kartu) dan dengan *reduced motion*.
