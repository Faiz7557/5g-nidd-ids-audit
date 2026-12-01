"""Satu-satunya sumber isi paper. build.py membaca BLOCKS dan merender DOCX (lalu PDF).

Markup di dalam teks:
  *miring*   **tebal**   [[placeholder kuning]]   ~subskrip~
  {fig:nama} {tab:nama} {eq:nama}  -> diganti nomor otomatis (mis. "Gambar 4.2", "Gambar C.1" di lampiran)
Nilai hasil Kaggle diambil lewat V()/T(); selama results.jsonl belum ada, hasilnya placeholder kuning.

Struktur v2 (setelah simulasi peer review): bab I-VI = inti (target <= 20 halaman), lalu ("refs",) = VII. References,
lalu Lampiran A-E. Objek di lampiran tetap dirujuk dari inti, nomornya otomatis berhuruf.
"""
import audit_data as AD
import readiness as RD
import results as RS

BLOCKS = []


# ------------------------------------------------------------------ penulis blok
def H1(t): BLOCKS.append(("h1", t))
def H2(t): BLOCKS.append(("h2", t))
def H3(t): BLOCKS.append(("h3", t))
def P(t, indent=True): BLOCKS.append(("p", t, indent))
def FIG(name, caption, width=6.3): BLOCKS.append(("fig", name, caption, width))
def EQ(name, width=None): BLOCKS.append(("eq", name, width))
def OL(items): BLOCKS.append(("ol", items))
def TAB(name, caption, header, rows, widths, note=None, size=9.5, align=None):
    BLOCKS.append(("tab", name, caption, header, rows, widths, note, size, align))
def REFS(): BLOCKS.append(("refs",))
def PAGEBREAK(): BLOCKS.append(("pagebreak",))


# ------------------------------------------------------------------ nilai Kaggle
def PH(label):
    return f"[[{label}]]"


def V(cfg, metric, kind="pct", label="menunggu Kaggle"):
    """Rata-rata satu metrik untuk konfigurasi (data, fitur, skenario, model, target)."""
    r = RS.get(*cfg, metric)
    if r is None:
        return PH(label)
    if kind == "n1":
        return RS.num(r[0], 1)
    return RS.pct(r[0]) if kind == "pct" else RS.f4(r[0])


def V3(cfg, metric):
    """Proporsi kecil dengan 3 desimal persen (FPR per flow)."""
    v = RS.mean(*cfg, metric)
    return PH("nilai") if v is None else RS.pct(v, 3)


def T(cfg, metric, kind="f4"):
    """Sel tabel: 'rata-rata ± sd' atau placeholder."""
    r = RS.get(*cfg, metric)
    if r is None:
        return PH("…")
    m, s, _ = r
    if kind == "pct":
        return f"{RS.num(m * 100, 2)} ± {RS.num(s * 100, 2)}"
    return f"{RS.f4(m)} ± {RS.f4(s)}"


def DELTA(a, b, metric, label="naik/turun berapa"):
    """'turun 5,21 poin persentase' / 'naik ...' dari konfigurasi a ke b."""
    ra, rb = RS.mean(*a, metric), RS.mean(*b, metric)
    if ra is None or rb is None:
        return PH(label)
    d = (rb - ra) * 100
    if abs(d) < 0.05:
        return "praktis tidak berubah"
    return f"{'naik' if d > 0 else 'turun'} {RS.num(abs(d), 2)} poin persentase"


def n(x):
    return RS.num(x)


def C(d, f, s, m="xgb", t="9c"):
    return (d, f, s, m, t)


def ALARMF(cfg):
    """Alarm palsu per jam per flow: FPR per flow x flow Benign per jam di BS uji (Persamaan alarm)."""
    v = RS.mean(*cfg, "flow_fpr")
    if v is None:
        return PH("alarm/jam")
    a = v * RD.FLOWS_PER_HOUR[2 if cfg[2] == "P3a" else 1]
    return "< 1" if a < 1 else RS.num(a, 1)


def MISSED(cfg):
    """Rata-rata jumlah record serangan (semua kelas serangan) yang diprediksi Benign."""
    if not RS.AVAILABLE:
        return PH("lolos")
    d, f, s, m, t = cfg
    R = RS.R[(RS.R.data == d) & (RS.R.feat == f) & (RS.R.scen == s) & (RS.R.model == m) & (RS.R.target == t)]
    tot = sum((1 - R[f"det_{c}"].fillna(1)) * R[f"n_{c}"].fillna(0) for c in RS.CLASSES if c != "Benign")
    return n(round(float(tot.mean())))


def SEEDS(cfg, metric="macro_f1", fmt=RS.f4, sep="; "):
    """Nilai per seed/fold (urut rep), mis. '0,9478; 0,9577; 0,9701'."""
    if not RS.AVAILABLE:
        return PH("per seed")
    d, f, s, m, t = cfg
    R = RS.R[(RS.R.data == d) & (RS.R.feat == f) & (RS.R.scen == s) & (RS.R.model == m) & (RS.R.target == t)]
    return sep.join(fmt(x) for x in R.sort_values("rep")[metric].dropna())


A_P1, B_P1 = C("A", "F2", "P1"), C("B", "F2", "P1")
B_FLOW = C("B", "F2", "P2flow")
B_P3A, B_P3B, A_P3A, A_P3B = C("B", "F2", "P3a"), C("B", "F2", "P3b"), C("A", "F2", "P3a"), C("A", "F2", "P3b")
E1_9, E1_BIN = C("A", "F0", "P1", "dt", "9c"), C("A", "F0", "P1", "dt", "bin")
BIN_F2_P3B, BIN_F3_P3B = C("B", "F2", "P3b", t="bin"), C("B", "F3", "P3b", t="bin")
DT_P1, DT_P3A, DT_P3B = C("B", "F2", "P1", "dt"), C("B", "F2", "P3a", "dt"), C("B", "F2", "P3b", "dt")
RF_P3A, RF_P3B = C("B", "F2", "P3a", "rf"), C("B", "F2", "P3b", "rf")
F3_P3A, F3_P3B = C("B", "F3", "P3a"), C("B", "F3", "P3b")
S1_FLOW = C("S1", "F2", "P2flow")
READY = RD.table() if RS.AVAILABLE else []
N_READY = sum(r["verdict"] == "ready" for r in READY)
N_VAL = sum(r["verdict"] == "validate" for r in READY)
N_NOT = sum(r["verdict"] == "not_ready" for r in READY)
DEF = RD.assess("xgb", "F2", "B", 2) if RS.AVAILABLE else None


def DPP(a, b, metric="macro_f1"):
    """Selisih mutlak dua konfigurasi dalam poin persentase."""
    ra, rb = RS.mean(*a, metric), RS.mean(*b, metric)
    return PH("selisih") if ra is None or rb is None else RS.num(abs(ra - rb) * 100, 2)


def CEIL_SHARE(cfg):
    """Akurasi sebuah konfigurasi data A sebagai persentase dari batas 76,85%."""
    v = RS.mean(*cfg, "acc")
    return PH("% batas") if v is None else RS.num(v / (AD.CEILING[("A", "9 kelas")][0] / 100) * 100, 1) + "%"


def RUN(cfg, metric):
    """Nilai metrik non-proporsi (detik, mikrodetik) dengan satu desimal."""
    v = RS.mean(*cfg, metric)
    return PH("nilai") if v is None else RS.num(v, 1)


# ================================================================== JUDUL & ABSTRAK
TITLE = ("Beyond 99% Accuracy: A Forensic Audit of Label Integrity, Evaluation Units, and Shortcut Features "
         "in 5G Intrusion Detection Using the 5G-NIDD Dataset")
AUTHORS = [("Arya Putra Permana", "164231106"), ("Bunga Amanda Aurora", "164231098"),
           ("Faiz Iqbal I'tishom", "164231059"), ("Muhammad Firdaus", "164241030"),
           ("Ryan Zufar Ahmadi", "164231096")]
AFFILIATION = ("Program Studi Teknologi Sains Data, Fakultas Teknologi Maju dan Multidisiplin, "
               "Universitas Airlangga, Indonesia")

ABSTRACT = [
    ("Background", "Model *machine learning* untuk deteksi intrusi pada dataset 5G-NIDD rutin dilaporkan mencapai "
     "akurasi di atas 99%. Angka itu baru bermakna jika model mengenali perilaku serangan, bukan penanda posisi "
     "record, label yang bertentangan, atau ciri khas titik perekaman."),
    ("Objective", "Penelitian ini mengaudit integritas label dan struktur record 5G-NIDD dari berkas resmi, lalu mengukur "
     "perubahan skor ketika sumber skor semu tersebut diputus satu per satu."),
    ("Methods", "Audit forensik dilakukan pada berkas resmi Etsin yang masih menyimpan IP, port, IP-ID, dan waktu, lalu "
     "dilanjutkan dengan 243 run Decision Tree, Random Forest, dan XGBoost pada lima versi data, enam kelompok fitur, dan enam skema "
     "pembagian, termasuk per flow dan lintas base station (BS). Metrik dilaporkan per record dan per flow."),
    ("Results", "Sebanyak 281.529 record Benign di BS1 terbukti salinan tingkat paket dari UDP Flood BS2, sehingga "
     "akurasi maksimum data asli tanpa Seq/Offset hanya 76,85%; dua kolom Seq dan Offset saja memberi akurasi "
     f"{V(E1_9, 'acc')}. Setelah salinan dibuang, macro-F1 XGBoost mencapai {V(B_P1, 'macro_f1', 'f4')} pada pembagian "
     f"acak, tetapi turun ke {V(B_P3B, 'macro_f1', 'f4')} ketika dilatih di BS2 dan diuji di BS1, dengan recall SYN Flood "
     f"per flow hanya {V(B_P3B, 'flow_rec_SYNFlood')}. Penyebabnya adalah fitur TTL: tanpa TTL/hop, deteksi SYN Flood "
     f"model biner naik dari {V(BIN_F2_P3B, 'det_SYNFlood')} ke {V(BIN_F3_P3B, 'det_SYNFlood')}, dengan alarm "
     f"palsu per flow sekitar {ALARMF(BIN_F3_P3B)} per jam. Aturan vonis NIDD Gate yang diterapkan pada {len(READY)} "
     f"konfigurasi lintas BS tidak memberi satu pun status Siap."),
    ("Conclusion", "Skor 99% pada 5G-NIDD bertumpu pada penanda posisi yang menutupi konflik label. Setelah data "
     "dibersihkan, rata-rata yang tetap tinggi dapat menyembunyikan satu jenis serangan yang hampir seluruhnya lolos "
     "di base station lain. Evaluasi untuk operasi jaringan perlu memisahkan sesi, menguji lintas BS dalam dua "
     "arah, serta melaporkan recall per serangan dan alarm palsu per jam."),
]
KEYWORDS = ("5G-NIDD, intrusion detection system, data leakage, label noise, shortcut learning, evaluasi per flow, "
            "generalisasi antar-base-station, manajemen jaringan")
GRAPHICAL_ABSTRACT = ("fig_abstract", "Lima lapis sumber skor pada 5G-NIDD sampai vonis kesiapan pemasangan.")

# ================================================================== I. INTRODUCTION
H1("I. Introduction")
P("Dua kolom pembukuan berkas, tanpa satu pun fitur perilaku trafik, sudah cukup untuk menebak jenis serangan "
  f"pada 5G-NIDD dengan akurasi {V(E1_9, 'acc')}. Hasil ini menjadi titik awal penelitian. Dataset 5G-NIDD dari "
  "University of Oulu adalah acuan IDS 5G yang direkam di jaringan uji 5G (Samarakoon dkk., 2022a; Siriwardhana "
  "dkk., 2025), dan paper aslinya melaporkan akurasi 99,95% (biner) serta 99,48% (multikelas) dengan Random "
  "Forest. Pertanyaannya, apa yang sebenarnya diukur oleh angka setinggi itu?")
P("Pertanyaan ini penting bagi pengelola jaringan. Jumlah langganan 5G dunia mendekati 2,8 miliar pada kuartal III "
  "2025 (Ericsson, 2025), Cloudflare (2026) memitigasi 47,1 juta serangan DDoS sepanjang 2025, dan BSSN memantau "
  "lebih dari 5 miliar anomali trafik di Indonesia (Infobank, 2026); ringkasannya ada pada {fig:fig_context}. "
  "Autentikasi dan enkripsi 5G (3rd Generation Partnership Project, t.t.; Ahmad dkk., 2018) tidak menjawab "
  "apakah perangkat sah yang sudah terhubung sedang dipakai untuk menyerang. *Intrusion Detection System* (IDS) "
  "berbasis *flow* mengisi celah itu dengan membaca ringkasan perilaku komunikasi tanpa membuka isi paket, dan "
  "angka evaluasinya menjadi dasar keputusan pemasangan.")
P("Literatur keamanan berbasis ML sudah lama memperingatkan bahwa skor tinggi pada dataset IDS sering lahir dari "
  "kebocoran data, label yang keliru, sampel ganda, atau korelasi semu dengan lingkungan perekaman (Sommer & "
  "Paxson, 2010; Tavallaee dkk., 2009; Arp dkk., 2022; Kapoor & Narayanan, 2023). Pada CICIDS2017, perbaikan label "
  "dan konstruksi flow saja sudah mengubah performa deteksi secara nyata (Engelen dkk., 2021; Lanvin dkk., 2023), "
  "dan model yang dilatih pada satu dataset sering gagal di dataset lain (Layeghy & Portmann, 2023). "
  "{fig:fig_illusion} memetakan lima kemungkinan sumber skor 99% yang diuji pada 5G-NIDD.")
FIG("fig_illusion", "Lima kemungkinan sumber skor uji 99% dan eksperimen yang mengujinya. Hanya kotak pertama yang "
    "diharapkan dari sebuah IDS", width=5.6)
P("Abraheem dkk. (2026) menunjukkan bahwa akurasi biner turun ke sekitar 71% ketika Seq dan Offset dibuang, tetapi "
  "belum menjelaskan sebabnya. Penelitian ini mengajukan lima pertanyaan.")
OL(["**RQ1 (kebocoran posisi).** Seberapa jauh Seq dan Offset saja dapat menebak label?",
    "**RQ2 (integritas label).** Bagaimana salinan berlabel bertentangan dibuktikan dari data mentah, dan berapa "
    "batas akurasi yang ditimbulkannya?",
    "**RQ3 (unit evaluasi).** Seberapa besar skor berubah jika data dibagi per baris, per pola fitur, per flow, "
    "atau per sesi?",
    "**RQ4 (generalisasi lintas BS).** Seberapa baik model dari satu base station bekerja di base station lain, dan "
    "fitur apa yang menentukan kegagalannya?",
    "**RQ5 (implikasi operasional).** Bagaimana hasil-hasil tersebut diterjemahkan ke alarm palsu, serangan lolos, "
    "dan keputusan pemasangan?"])
P("Kontribusinya ada empat. Pertama, batas akurasi 76,85% dan aturan pelabelan per base station yang direkonstruksi "
  "dari bukti tingkat paket pada berkas resmi. Kedua, uji dua arah antar-base-station yang memperlihatkan bahwa "
  "fitur TTL meloloskan hampir seluruh SYN Flood pada satu arah, dan bahwa peringkat model ikut berubah. Ketiga, "
  "pemisahan pengaruh kebocoran, label, unit evaluasi, dan lokasi dalam satu matriks eksperimen. Keempat, protokol "
  "evaluasi yang dioperasionalkan sebagai aturan vonis pada prototipe NIDD Gate.")

# ================================================================== II. RELATED WORKS
H1("II. Related Works")
P("Penelitian IDS pada 5G-NIDD sejauh ini lebih banyak membandingkan algoritma daripada memeriksa datanya. "
  "{tab:tab_related} merangkum studi terdekat beserta landasan metodologinya. Pemetaan aspek evaluasi yang sudah "
  "dan belum tersentuh ada pada {fig:fig_gap}.")
TAB("tab_related", "Penelitian terdahulu yang relevan",
    ["Peneliti & Tahun", "Metode & Hasil Utama", "Relevansi dengan Penelitian Ini"],
    [["Samarakoon dkk. (2022a); Siriwardhana dkk. (2025)", "Membangun 5G-NIDD di 5GTN Oulu. Pembagian acak 70:30; "
      "RF 99,95% (biner) dan 99,48% (multikelas). Seq dan Offset masuk peringkat atas seleksi ANOVA.",
      "Sumber data dan angka acuan. Pembagian acak per baris menjadi titik awal yang diuji ulang."],
     ["Bouke & Abdullah (2024)", "Membandingkan 13 model ML pada 5G-NIDD dengan rancangan yang dinyatakan bebas "
      "kebocoran.", "Kebocoran preprocessing dicegah, tetapi label dan struktur record belum diperiksa."],
     ["Abraheem dkk. (2026)", "Biner, pembagian acak, fitur Top-10. Tanpa Seq/Offset, akurasi turun ke 71,18% "
      "(XGBoost) dan 71,16% (RF).", "Pembanding RQ1. Penyebab penurunan dan uji multikelas belum dibahas."],
     ["Lassoued dkk. (2026)", "Evaluasi model supervised pada seluruh skenario serangan 5G-NIDD.",
      "Evaluasi menyeluruh yang tetap membagi data per record."],
     ["Uccello & Nadjm-Tehrani (2026)", "Membandingkan SHAP dan VoTE-XAI untuk alarm XGBoost pada tiga dataset 5G.",
      "Penjelasan fitur hanya bermakna bila fitur yang dijelaskan bukan penanda posisi."],
     ["trungdatrung (2026)", "Repositori GitHub (tanpa *peer review*): 281.529 salinan UDP Flood berlabel Benign "
      "dan uji BS1 ke BS2.", "Temuan sejalan; di sini dibuktikan ulang dari kolom mentah dan ditambah arah BS2 ke BS1."],
     ["Tavallaee dkk. (2009); Engelen dkk. (2021); Lanvin dkk. (2023)", "Audit KDD'99 dan CICIDS2017: record ganda, "
      "label, dan flow yang salah mengubah performa deteksi.", "Preseden metodologis untuk audit dataset IDS."],
     ["Arp dkk. (2022); Kapoor & Narayanan (2023)", "Katalog kesalahan ML: kebocoran data, label tidak akurat, "
      "korelasi semu.", "Kerangka untuk mengelompokkan temuan."],
     ["Sommer & Paxson (2010); Apruzzese dkk. (2023); Layeghy & Portmann (2023)", "Jarak antara skor laboratorium, "
      "pemakaian di lapangan, dan generalisasi lintas dataset.", "Dasar uji lintas base station dan metrik "
      "operasional."]],
    [1.55, 2.6, 2.35], size=8.5)

H2("2.1 Dasar Teori")
H3("2.1.1 IDS pada Jaringan 5G NSA")
P("5G-NIDD direkam pada arsitektur *Non-Standalone* (NSA) opsi 3a: radio 5G berjangkar pada eNB LTE dan inti "
  "jaringan 4G, dengan server target di *Multi-access Edge Computing* (MEC). Trafik pengguna dibungkus GTP-U "
  "antara base station dan inti, lalu lapisan itu dibuang sebelum record dibentuk. Karena itu, fitur yang tersisa "
  "adalah fitur IP dan transport biasa, dan TTL yang terbaca adalah TTL paket di dalam terowongan. Serangan yang direkam "
  "adalah DoS dan *port scan* yang melintasi jaringan 5G, bukan serangan terhadap protokol 5G. Dalam kerangka FCAPS, "
  "IDS termasuk manajemen keamanan sekaligus manajemen gangguan (International Telecommunication Union, 2000).")
H3("2.1.2 Flow dan Record Argus")
P("Argus mengubah paket menjadi record *flow* dengan atribut seperti durasi, jumlah paket dan byte per arah, TTL, "
  "status TCP, dan laju (OpenArgus, t.t.). Argus menulis record Start ketika flow dimulai, lalu record Status "
  "berkala selama flow aktif, sehingga satu flow panjang muncul sebagai banyak baris. Pembagian acak dapat menaruh "
  "potongan flow yang sama di data latih dan tes ({fig:fig_argus}). Satu sesi serangan juga dapat terdiri dari "
  "ribuan flow, misalnya ketika serangan *flood* memakai port sumber acak, sehingga unit yang paling independen adalah sesi.")
FIG("fig_argus", "Satu flow menghasilkan beberapa record Argus. Pembagian acak menyebar record itu ke data latih dan "
    "tes, sedangkan pembagian per flow menjaga semuanya di satu sisi", width=5.4)
H3("2.1.3 Kebocoran Data dan *Shortcut Learning*")
P("Kebocoran data terjadi ketika informasi yang tidak tersedia saat model dipakai ikut memengaruhi pelatihan atau "
  "evaluasi (Kaufman dkk., 2012). *Shortcut learning* adalah sisi lain dari masalah yang sama: model menemukan "
  "aturan sederhana yang berhasil pada data uji standar, lalu gagal ketika kondisi bergeser (Geirhos dkk., 2020). "
  "Flood dkk. (2024) menyebut gejala ini *design smell* pada dataset NIDS. {fig:fig_shortcut} memperlihatkan bentuk "
  "konkretnya pada 5G-NIDD: di BS2, nilai sTtl 64 hanya muncul pada trafik normal, sehingga aturan \"sTtl 64 berarti "
  "normal\" benar di data latih tetapi meloloskan serangan di BS1.")
FIG("fig_shortcut", "Ilustrasi *shortcut learning* pada 5G-NIDD. Aturan TTL yang konsisten di BS2 (kiri) adalah ciri "
    "titik perekaman, dan di BS1 (kanan) aturan itu meloloskan SYN Flood. Satu kotak kecil mewakili sekitar 40 record",
    width=6.3)
H3("2.1.4 Label Bertentangan dan Batas Akurasi")
P("Jika pola fitur yang sama muncul dengan label berbeda, tidak ada model yang dapat menebak semuanya dengan benar. "
  "Batas atas akurasinya dihitung dengan {eq:eq_ceiling}, dengan *N* jumlah baris dan *n*~p,c~ jumlah baris berpola "
  "*p* dan berkelas *c*. Batas ini berlaku untuk model apa pun, termasuk model yang lebih dalam. Label yang salah "
  "juga dapat mengacaukan peringkat model pada *benchmark* (Northcutt dkk., 2021).")
EQ("eq_ceiling")
H3("2.1.5 Model, Skema Evaluasi, dan Metrik")
P("Decision Tree membagi ruang fitur secara rekursif (Breiman dkk., 1984), Random Forest merata-ratakan banyak pohon "
  "bootstrap (Breiman, 2001), dan XGBoost membangun pohon berurutan dengan fungsi rugi beregularisasi (Chen & "
  "Guestrin, 2016); ketiganya masih pembanding terkuat untuk data tabular (Grinsztajn dkk., 2022). Rumus ketidakmurnian "
  "Gini dan fungsi rugi XGBoost ada di {eq:eq_gini} dan {eq:eq_xgb}. *Group k-fold* memastikan satu kelompok hanya "
  "berada di satu *fold*, dan uji lintas domain mendekati situasi model dipindah ke lokasi lain (Sommer & Paxson, "
  "2010; Apruzzese dkk., 2023). Kritik McHugh (2000) dan survei Ring dkk. (2019) menunjukkan bahwa cara dataset "
  "dibuat ikut menentukan seberapa jauh evaluasi IDS dapat dipercaya.")
P("Karena kelas sangat timpang, metrik utama adalah macro-F1 ({eq:eq_f1}; precision dan recall pada "
  "{eq:eq_prec_rec}), yang memberi bobot sama untuk setiap kelas. Dari sisi operasi, FPR dan *detection rate* (DR) "
  "pada {eq:eq_fpr_dr} lebih penting. SYN Flood yang dikira SYN Scan menurunkan recall, tetapi tetap terdeteksi. "
  "MCC ({eq:eq_mcc}) dipakai sebagai pelengkap (Chicco & Jurman, 2020). Axelsson (2000) menunjukkan bahwa karena "
  "trafik normal jauh lebih banyak daripada serangan, FPR yang tampak kecil tetap bisa menghasilkan banyak alarm "
  "palsu. Penelitian ini karena itu menerjemahkan FPR per flow menjadi alarm palsu per jam di base station uji "
  "({eq:eq_alarm}).")
EQ("eq_f1")
EQ("eq_fpr_dr")
EQ("eq_alarm")

# ================================================================== III. METHODS
H1("III. Methods")
H2("3.1 Material")
P("Data penelitian adalah 5G-NIDD yang direkam di 5G Test Network (5GTN), University of Oulu, pada 26 dan 29 "
  "Agustus 2022 (Samarakoon dkk., 2022a). Dua penyerang Raspberry Pi 4 terhubung lewat modem 5G ke dua base station "
  "Nokia Flexi Zone Indoor Pico (BS1 dan BS2), dan semua serangan menuju satu server di MEC ({fig:fig_testbed}). "
  "Trafik Benign (HTTP, HTTPS, SSH, SFTP) berasal dari perangkat pengguna biasa. Penelitian ini memakai berkas resmi "
  "BTS1_BTS2_fields_preserved.csv dari Etsin (Samarakoon dkk., 2022b) yang barisnya identik 1:1 dengan Combined.csv "
  "(1.215.890 baris) dan menyimpan 61 kolom mentah tambahan seperti IP, port, StartTime, dan IP-ID. Kolom tambahan "
  "itu hanya dipakai untuk audit dan pengelompokan, tidak pernah sebagai fitur. SHA-256 kedua berkas cocok dengan "
  "metadata repositori ({tab:tab_sha}).")
FIG("fig_testbed", "Topologi pengambilan data 5G-NIDD dan jalur terbentuknya grup A (direkonstruksi dari Samarakoon "
    "dkk., 2022a, dan hasil audit)", width=4.8)
P("Data berisi sembilan kelas, yaitu Benign dan delapan serangan dari Hping3, Goldeneye, Slowloris, Torshammer, dan "
  "Nmap ({tab:tab_attacks}, {fig:fig_classdist}); Benign 414 kali lebih banyak daripada ICMP Flood. Setelah indeks, "
  "label, Seq, dan Offset dikeluarkan tersisa 46 fitur Argus ({tab:tab_features}). Alur pembentukan berkas dari PCAP "
  "ada pada {fig:fig_datapipe}.")
H2("3.2 Methodology")
P("Alur penelitian ditunjukkan pada {fig:fig_flowchart}. Tiga langkah pertama memastikan data dapat dipercaya, dua "
  "langkah berikutnya menyusun desain eksperimen, langkah 6 sampai 8 melatih model, dan dua langkah terakhir "
  "mengevaluasi serta menafsirkan hasil.")
FIG("fig_flowchart", "Flowchart penelitian", width=3.3)
H3("3.2.1 Audit Forensik")
P("Audit dikerjakan dengan lima skrip terpisah yang lognya disimpan. Nomor indeks yang kembali ke nol menandai "
  "pergantian base station, dan Offset yang turun menandai pergantian blok sesi. Pasangan record UDP Flood BS1 dan "
  "BS2 dicari secara berurutan pada 44 fitur (Cause dan State dikecualikan), lalu dibandingkan pada 46 fitur dan "
  "kolom mentah (waktu, IP, port, IP-ID). Batas akurasi dihitung dengan {eq:eq_ceiling}, struktur record (Start, "
  "Status, Shutdown) dan jumlah flow 5-tuple diukur per kelas, lalu sebaran TTL diperiksa.")
H3("3.2.2 Versi Data, Fitur, dan Skema Pembagian")
P("Lima versi data disusun sebelum pelatihan ({fig:fig_versions}). Versi B, data utama, membuang tepat 281.529 "
  "record Benign BS1 yang tujuannya server target; aturannya ditetapkan dari kecocokan paket, bukan dari kesalahan "
  "model. Versi C menghapus duplikat pola, sedangkan S1 (grup A diberi label UDP Flood) dan S2 (grup A beserta "
  "pasangannya dibuang) adalah uji sensitivitas. Enam kelompok fitur dipakai ({tab:tab_featsets}): F2 (46 fitur) "
  "sebagai utama, F0 (Seq+Offset), F1 (F2 + Seq/Offset), F3 (F2 tanpa sTtl, dTtl, sHops, dHops), serta Fsrc dan "
  "Fdst untuk fitur arah sumber dan tujuan.")
P("Enam skema pembagian dipakai ({fig:fig_splits}). P1 adalah pembagian acak terstratifikasi 85:15. P2-pola dan "
  "P2-flow memakai StratifiedGroupKFold lima *fold* dengan kelompok pola 46 fitur atau flow 5-tuple. P3a melatih di "
  "BS1 dan menguji di BS2, P3b sebaliknya, dan P4 adalah bagian data tes P3 yang polanya tidak pernah muncul di data "
  "latih. Unit-unit ini membentuk hierarki baris, pola, flow, sesi, dan base station. Setiap kelas serangan hanya "
  "punya satu sesi per base station (kecuali Slowrate DoS yang punya dua sesi, Slowloris dan Torshammer), sehingga hanya P3 yang memisahkan "
  "sesi. P3 sekaligus memisahkan hari rekam, perangkat penyerang, dan titik perekaman, sehingga istilah \"lintas "
  "BS\" dalam paper ini mencakup semua perbedaan tersebut.")
FIG("fig_splits", "Enam skema pembagian data. Warna menunjukkan data latih atau tes, simbol menunjukkan identitas flow",
    width=5.2)
H3("3.2.3 Model, Tuning, dan Matriks Eksperimen")
P("Empat model dilatih: tebakan mayoritas, Decision Tree, Random Forest, dan XGBoost (Pedregosa dkk., 2011; Chen & "
  "Guestrin, 2016), dengan ruang *hyperparameter* pada {tab:tab_grid}. Fitur kategori di-*encode* *one-hot*, nilai "
  "kosong diisi -1 dengan kolom penanda, dan SMOTE tidak dipakai. *Tuning* memilih setelan dengan macro-F1 pada "
  "satu pembagian StratifiedGroupKFold per flow di atas sampel data latih (maksimal 150.000 baris). Setelan itu "
  "dipilih pada *seed* 0 atau *fold* 0 lalu dipakai ulang, sehingga pada *seed* dan *fold* lain sebagian baris tes "
  "mungkin pernah masuk sampel *tuning*. P3 tidak terdampak, dan pembanding yang bersih memberi hasil yang sama "
  f"(macro-F1 XGBoost data B: P1 *seed* 0 bernilai {SEEDS(B_P1).split('; ')[0]}, P2-flow *fold* 0 bernilai "
  f"{SEEDS(B_FLOW).split('; ')[0]}).")
P("Enam eksperimen inti dijalankan ({tab:tab_matrix}). Kodenya mengikuti rancangan awal sepuluh eksperimen; E2, E6, "
  "E7, dan E9 berada di luar eksperimen inti. P1 dan P3 diulang dengan tiga *seed* dan P2 memakai lima *fold*. Pada "
  "P3 data tesnya tetap, sehingga simpangan baku hanya mencerminkan variasi pelatihan. Hipotesis H4 dan H6 disusun "
  "setelah analisis pendahuluan pada data yang sama ({fig:fig_synttl}, {fig:fig_srcdst}), sehingga keduanya bersifat "
  "eksploratif.")
P("Selain metrik per baris, prediksi digabung per flow dengan suara terbanyak ({eq:eq_flowvote}), lalu macro-F1, "
  "FPR, dan recall dihitung pada tingkat flow karena cara ini lebih dekat dengan cara analis melihat alarm. Laju "
  "flow Benign per jam dihitung per base station dari garis waktu sesi yang direkonstruksi (Lampiran B). Run final "
  "memakai Kaggle dengan GPU Tesla T4; 243 run selesai dalam 2,39 jam tanpa run yang dilewati, dan angka kunci "
  "audit diperiksa dengan *assertion* di notebook.")
TAB("tab_matrix", "Matriks eksperimen dan hipotesis",
    ["Kode", "Pertanyaan", "Data", "Fitur", "Pembagian", "Hipotesis"],
    [["E1", "RQ1", "A", "F0", "P1", "H1: Seq/Offset saja menebak sebagian besar label"],
     ["E3", "RQ2, RQ3", "A, B, C", "F2", "P1, P2-pola, P2-flow", "H2: label bertentangan membatasi skor; "
      "H5: pembagian acak menaikkan skor lewat flow bersama"],
     ["E4", "RQ1, RQ4", "A, B", "F1, F2", "P3a, P3b, P4", "H3: performa turun antar-BS dan bergantung arah"],
     ["E5", "RQ4", "B", "F2, F3", "P3a, P3b", "H4: TTL membantu UDP Scan tetapi meloloskan SYN Flood"],
     ["E10", "RQ4", "B", "F2, Fsrc, Fdst", "P1, P3a, P3b", "H6: model tidak bertumpu pada sidik jari server target"],
     ["E8", "RQ2", "S1, S2", "F2", "P1, P2-flow, P3a, P3b", "H7: kesimpulan tidak bergantung cara menangani salinan"]],
    [0.45, 0.75, 0.6, 0.85, 1.25, 2.6], size=8.5, align=["c", "c", "c", "c", "l", "l"])

# ================================================================== IV. RESULT
H1("IV. Result")
H2("4.1 Hasil Audit Data")
P("Nomor indeks kembali ke nol tepat satu kali dan Offset turun tepat 19 kali, sehingga data terbagi menjadi dua "
  "segmen dan 20 blok. Jumlah baris dan jumlah Benign setiap blok sama persis dengan 20 berkas CSV per serangan resmi, jadi "
  "segmen pertama terbukti BS1 dan segmen kedua BS2 ({fig:fig_blocks}). Setiap blok hanya berisi satu jenis serangan "
  "dan satu alat, sehingga posisi record di dalam berkas sudah membawa informasi label. Blok 5 (UDP Flood BS1) "
  "mencolok: isinya 291.906 Benign, padahal blok sejenis di BS2 hanya 4.668.")
P("Pencocokan berurutan menemukan 281.529 pasangan antara Benign blok 5 dan seluruh UDP Flood blok 15, dan 281.528 "
  "di antaranya identik pada 46 fitur. Kolom mentah memberi bukti yang lebih kuat ({fig:fig_copy}a): StartTime, IP, "
  "port sumber (65.508 nilai berbeda), dan IP-ID sama 100% secara berurutan. Paket yang sama terekam di kedua base "
  "station, dan yang berbeda hanya kolom pembukuan. IP sumber grup A adalah penyerang BS2 (10.155.15.7), sedangkan "
  "penyerang BS1 memakai 10.155.15.4. Aturan pelabelannya dapat direkonstruksi: flow diberi label serangan bila "
  "sumbernya IP penyerang base station tersebut dan tujuannya server target ({fig:fig_copy}b). Pelabelan per titik "
  "perekaman ini bisa jadi keputusan desain pembuat dataset, tetapi akibatnya paket yang sama berlabel berlawanan.")
P("Akibatnya, 632.382 record (52,01%) data asli memiliki pola 46 fitur yang juga muncul dengan label lain, dan "
  "model apa pun yang hanya memakai 46 fitur tidak dapat melampaui akurasi 76,85% ({fig:fig_ceiling}). Setelah grup "
  "A dibuang, batasnya naik menjadi 99,9996% (9 kelas). Struktur record juga menyesatkan sebagai ukuran sampel: "
  "54,9% record data B adalah record Status, 88,26% baris tes pembagian acak 70:30 berbagi flow dengan data latih "
  "({fig:fig_flowshare}), dan ICMP Flood hanya terdiri dari dua flow ({fig:fig_effective}). Sebaliknya, satu sesi "
  "SYN Flood atau UDP Flood terpecah menjadi ribuan flow karena port sumbernya berganti-ganti. Sebaran TTL SYN Flood "
  "juga berbeda: di BS1, 2.866 record ber-sTtl 64 dan 5 ber-sTtl 255, sedangkan di BS2 seluruhnya ber-sTtl 63 dan "
  "semua record BS2 ber-sTtl 64 atau 255 berlabel Benign.")
FIG("fig_blocks", "Susunan 20 blok sesi pada Combined.csv. Blok 5 memuat 281.529 record Benign yang ternyata salinan "
    "UDP Flood BS2 (grup A)", width=5.3)
FIG("fig_copy", "Bukti salinan grup A: (a) kesamaan kolom secara berurutan; (b) mekanisme yang membuat paket "
    "serangan diberi label Benign di BS1", width=5.6)

H2("4.2 E1: Kebocoran Penanda Posisi")
P("Decision Tree yang hanya diberi Seq dan Offset mencapai akurasi "
  f"{V(E1_9, 'acc')} untuk 9 kelas dan {V(E1_BIN, 'acc')} untuk biner, sekitar 21 poin persentase di atas batas 76,85% yang "
  "dapat dicapai 46 fitur trafik ({tab:tab_e1}, {fig:fig_e1}). Pasangan kedua kolom praktis menunjuk blok sesi, "
  f"dan satu blok sama dengan satu jenis serangan; Seq saja memberi {V(C('A', 'Seq', 'P1', 'dt'), 'acc')} dan "
  f"Offset saja {V(C('A', 'Offset', 'P1', 'dt'), 'acc')}. Keunggulan ini terbatas pada akurasi. Macro-F1-nya "
  f"{V(E1_9, 'macro_f1', 'f4')}, lebih rendah daripada XGBoost dengan 46 fitur pada data yang sama "
  f"({V(A_P1, 'macro_f1', 'f4')}), dan recall ICMP Flood hanya {V(E1_9, 'rec_ICMPFlood')}. Penanda posisi paling "
  "kuat untuk kelas yang memenuhi satu blok sendiri, termasuk record grup A yang fiturnya identik dengan UDP Flood "
  "tetapi letaknya di blok berbeda.")

H2("4.3 E3: Unit Evaluasi")
P(f"Pada data asli, XGBoost dengan 46 fitur dan pembagian acak memperoleh akurasi {V(A_P1, 'acc')}, sudah "
  f"{CEIL_SHARE(A_P1)} dari batas teoretis, dengan FPR {V(A_P1, 'fpr')} yang berasal dari grup A. Pada data B, "
  f"akurasi, macro-F1, dan FPR menjadi {V(B_P1, 'acc')}, {V(B_P1, 'macro_f1', 'f4')}, dan {V(B_P1, 'fpr')} "
  "({fig:fig_e3}; rincian pada {tab:tab_e3}). Membuang 23% baris yang labelnya bertentangan menghapus hampir seluruh "
  "kesalahan.")
FIG("fig_e3", "Macro-F1 9 kelas menurut versi data dan unit evaluasi (46 fitur). Belah ketupat kosong: XGBoost "
    "tanpa ICMP Flood; angka di kanan: XGBoost dengan dan tanpa ICMP Flood", width=5.2)
P(f"Pembagian per flow hampir tidak mengubah skor. Macro-F1 XGBoost data B turun ke {V(B_FLOW, 'macro_f1', 'f4')} "
  f"karena satu *fold*: kedua flow ICMP Flood jatuh di *fold* tes yang sama sehingga recall-nya 0%. Tanpa ICMP, "
  f"macro-F1 hanya bergeser dari {V(B_P1, 'macro_f1_noICMP', 'f4')} ke {V(B_FLOW, 'macro_f1_noICMP', 'f4')}. Pada "
  "versi S1, kedua flow ICMP jatuh di *fold* berbeda dan recall-nya "
  f"{SEEDS(S1_FLOW, 'rec_ICMPFlood', lambda x: RS.pct(x, 1), ' dan ')}, jadi angka 0% adalah artefak penempatan "
  "*fold*. Karena macro-F1 per *fold* dirata-rata atas kelas yang "
  "ada di *fold* itu, kelas yang hanya punya dua flow perlu selalu dilaporkan terpisah. Temuan utamanya adalah "
  "unit: flow 5-tuple lebih halus daripada sesi, sehingga P2-flow masih menaruh potongan sesi yang sama di data latih "
  "dan tes. Kebocoran tingkat sesi baru terlihat pada uji antar-BS.")

H2("4.4 E4: Uji Antar-Base-Station")
P(f"Pada data asli, label grup A merusak uji antar-BS dari dua arah: FPR XGBoost BS2→BS1 {V(A_P3B, 'fpr')}, sama "
  f"dengan porsi grup A di Benign BS1, dan recall UDP Flood BS1→BS2 {V(A_P3A, 'rec_UDPFlood')}. Pada data B, "
  f"macro-F1 XGBoost {V(B_P3A, 'macro_f1', 'f4')} untuk BS1→BS2 dan {V(B_P3B, 'macro_f1', 'f4')} untuk BS2→BS1. "
  f"Per flow, angka arah BS2→BS1 menjadi {V(B_P3B, 'flow_macro_f1', 'f4')} dan recall SYN Flood per flow hanya "
  f"{V(B_P3B, 'flow_rec_SYNFlood')}. DR per record {V(B_P3B, 'det_rate')} menutupi hal ini karena SYN Flood hanya "
  f"sebagian kecil record serangan. Sebanyak {V(B_P3B, 'p4_frac')} baris tes arah ini berpola baru (P4), sehingga "
  "uji ini sungguh menguji generalisasi.")
P("Peringkat model ikut berubah ({fig:fig_rankflip}, {tab:tab_ops}). Pada BS1→BS2, Random Forest "
  f"({V(RF_P3A, 'macro_f1', 'f4')}) dan XGBoost ({V(B_P3A, 'macro_f1', 'f4')}) unggul atas Decision Tree "
  f"({V(DT_P3A, 'macro_f1', 'f4')}). Pada BS2→BS1, XGBoost terendah pada ketiga *seed*, sedangkan urutan Decision "
  f"Tree ({SEEDS(DT_P3B)}) dan Random Forest ({SEEDS(RF_P3B)}) bergantung *seed*. Selisih XGBoost hampir seluruhnya "
  f"berasal dari SYN Flood: Decision Tree dan Random Forest masih mendeteksi {V(DT_P3B, 'det_SYNFlood')} dan "
  f"{V(RF_P3B, 'det_SYNFlood')}, XGBoost hanya {V(B_P3B, 'det_SYNFlood')}. Tidak ada model yang unggul di semua "
  "sisi. Decision Tree arah BS1→BS2 menghasilkan alarm palsu per flow sekitar "
  f"{ALARMF(DT_P3A)} per jam, dan Random Forest arah BS2→BS1 meloloskan sebagian UDP Flood pada dua dari tiga "
  "*seed*.")
TAB("tab_ops", "Biaya operasional uji antar-BS (data B, 46 fitur, 9 kelas, rata-rata 3 seed). Alarm palsu per jam "
    "= FPR per flow × flow Benign per jam di BS uji",
    ["Model", "Arah", "Macro-F1 baris", "Macro-F1 flow", "Recall SYN Flood flow (%)", "FPR flow (%)",
     "Alarm palsu/jam", "Record serangan lolos"],
    [[{"dt": "DT", "rf": "RF", "xgb": "XGB"}[m], {"P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s],
      V(("B", "F2", s, m, "9c"), "macro_f1", "f4"), V(("B", "F2", s, m, "9c"), "flow_macro_f1", "f4"),
      RS.num(RS.mean("B", "F2", s, m, "9c", "flow_rec_SYNFlood") * 100, 1),
      RS.num(RS.mean("B", "F2", s, m, "9c", "flow_fpr") * 100, 3),
      ALARMF(("B", "F2", s, m, "9c")), MISSED(("B", "F2", s, m, "9c"))]
     for s in ("P3a", "P3b") for m in ("dt", "rf", "xgb")] if RS.AVAILABLE else [["…"] * 8],
    [0.5, 0.8, 0.75, 0.75, 0.95, 0.7, 0.75, 0.9], size=8, align=["l", "l", "c", "c", "c", "c", "c", "c"])
FIG("fig_rankflip", "Peringkat model pada dua arah uji antar-BS (data B, 46 fitur, 9 kelas): (a) macro-F1 dan "
    "peringkatnya; (b) SYN Flood BS1 yang terdeteksi dan yang dikenali dengan benar pada arah BS2→BS1", width=6.0)
P("Peta recall per kelas ({fig:fig_recall_heat}) memperlihatkan bahwa kegagalan terpusat pada SYN Flood arah BS2→BS1 "
  "dan ICMP Flood per flow. Dari 4.792 SYN Flood BS1, XGBoost 9 kelas *seed* 0 memprediksi 2.820 sebagai Benign, "
  "1.328 sebagai TCP Connect Scan, dan hanya 644 dengan benar ({fig:fig_cm}). Menambahkan Seq dan Offset (F1) justru "
  f"menurunkan macro-F1 XGBoost BS2→BS1 ({DELTA(B_P3B, C('B', 'F1', 'P3b'), 'macro_f1')}; {{fig:fig_seqoffset}}), "
  "karena posisi record memiliki arti lain di base station lain.")
FIG("fig_recall_heat", "Recall per kelas XGBoost 9 kelas (data B, 46 fitur) pada empat skema pembagian. Kotak merah: "
    "recall di bawah 50%", width=3.7)

H2("4.5 E5: Pengaruh TTL dan Hop")
P(f"Pada XGBoost biner arah BS2→BS1, SYN Flood yang terdeteksi naik dari {V(BIN_F2_P3B, 'det_SYNFlood')} dengan "
  f"46 fitur menjadi {V(BIN_F3_P3B, 'det_SYNFlood')} tanpa TTL dan hop, dan macro-F1 per flow naik dari "
  f"{V(BIN_F2_P3B, 'flow_macro_f1', 'f4')} ke {V(BIN_F3_P3B, 'flow_macro_f1', 'f4')} ({{tab:tab_e5}}, "
  f"{{fig:fig_e5}}). Efek pada alarm palsu bergantung unit. FPR per record turun dari {V(BIN_F2_P3B, 'fpr')} ke "
  f"{V(BIN_F3_P3B, 'fpr')}, tetapi FPR per flow naik dari {V3(BIN_F2_P3B, 'flow_fpr')} ke "
  f"{V3(BIN_F3_P3B, 'flow_fpr')}, setara dengan kenaikan dari kurang dari satu menjadi sekitar {ALARMF(BIN_F3_P3B)} alarm "
  "palsu per jam di BS1. Membuang TTL menukar 2.871 SYN Flood yang lolos dengan beberapa alarm palsu tambahan per "
  "jam. {fig:fig_synflow} memperlihatkan nasib tiap kelompok record: dengan TTL, hampir seluruh 2.866 record RST "
  "ber-TTL 64 menjadi Benign; tanpa TTL, 2.856 di antaranya dikenali sebagai SYN Flood.")
FIG("fig_synflow", "Nasib 4.792 SYN Flood BS1 per kelompok State dan sTtl, dengan dan tanpa fitur TTL/hop "
    "(XGBoost 9 kelas, latih BS2, uji BS1, seed 0). Lebar pita sebanding dengan jumlah record", width=5.7)
P("Efek ini khas XGBoost. Decision Tree dan Random Forest dengan TTL tetap mendeteksi "
  f"{V(DT_P3B, 'det_SYNFlood')} dan {V(RF_P3B, 'det_SYNFlood')} SYN Flood BS1. TTL juga punya manfaat: tanpa TTL, "
  f"recall UDP Scan XGBoost 9 kelas arah BS1→BS2 {DELTA(C('B', 'F2', 'P3a'), F3_P3A, 'rec_UDPScan')} (dari "
  f"{V(C('B', 'F2', 'P3a'), 'rec_UDPScan')} ke {V(F3_P3A, 'rec_UDPScan')}), karena 97,35% pola UDP Scan menjadi sama "
  "dengan UDP Flood. H4 didukung untuk XGBoost: TTL meloloskan SYN Flood pada tahap deteksi, tetapi dibutuhkan untuk "
  "menamai UDP Scan.")

H2("4.6 E10 dan E8: Sisi Fitur dan Sensitivitas Label")
P(f"Model dengan 14 fitur sisi sumber (Fsrc) memperoleh macro-F1 {V(C('B', 'Fsrc', 'P3b'), 'macro_f1', 'f4')} pada "
  f"arah BS2→BS1, setara dengan F2, sedangkan model sisi tujuan (Fdst) gagal dengan FPR {V(C('B', 'Fdst', 'P3b'), 'fpr')} "
  "({tab:tab_e10}, {fig:fig_e10}). Banyak flow Benign dan serangan sama-sama tidak mendapat respons dari tujuan. "
  "Hasil ini belum membuktikan bahwa F2 tidak memakai fitur tujuan, dan Fsrc sendiri membawa sidik jari host "
  f"penyerang (sTtl, SrcWin): FPR per flow Fsrc arah BS1→BS2 {V3(C('B', 'Fsrc', 'P3a'), 'flow_fpr')}, jauh di atas "
  f"F2 ({V3(B_P3A, 'flow_fpr')}). H6 karena itu hanya didukung sebagian. Pada E8, macro-F1 XGBoost S1 "
  f"({V(C('S1', 'F2', 'P1'), 'macro_f1', 'f4')} acak, {V(C('S1', 'F2', 'P3b'), 'macro_f1', 'f4')} BS2→BS1) hampir sama "
  "dengan data B ({tab:tab_e8}, {fig:fig_e8}). Satu-satunya yang menyimpang adalah S2 arah BS2→BS1 "
  f"({V(C('S2', 'F2', 'P3b'), 'macro_f1', 'f4')}), karena S2 membuang seluruh UDP Flood BS2. H7 didukung.")

# ================================================================== V. DISCUSSION
H1("V. Discussion")
H2("5.1 Anatomi Skor yang Menyesatkan")
P("Skor 99% pada 5G-NIDD tidak runtuh menjadi angka rendah setelah datanya dibersihkan. Lapis pertama adalah penanda "
  "posisi: Seq dan Offset membedakan record yang fiturnya identik tetapi labelnya berlawanan karena letaknya di blok "
  "berbeda. Begitu kedua kolom dibuang, konflik label muncul sebagai batas 76,85%; penurunan yang dilaporkan "
  "Abraheem dkk. (2026) konsisten dengan batas ini, walaupun mereka memakai fitur Top-10 dan target biner. Setelah "
  "salinan dibuang, skor kembali mendekati sempurna pada pembagian acak, per pola, dan per flow. Lapis terakhir baru "
  "terlihat ketika sesi benar-benar dipisah oleh uji antar-BS: rata-rata tetap di atas 0,90, tetapi satu jenis "
  "serangan hampir seluruhnya lolos. Abstrak grafis dan {fig:fig_journey} merangkum urutan ini. Yang perlu "
  "diwaspadai adalah kegagalan yang tertutup oleh rata-rata tersebut.")
H2("5.2 Status Hipotesis")
P("{fig:fig_scorecard} menyusun temuan menjadi kerangka audit lima lapis, dan {tab:tab_hyp} merinci status ketujuh "
  "hipotesis. H1, H2, H3, dan H7 didukung, sedangkan H4 didukung untuk XGBoost. H5 didukung sebagian, karena flow "
  "5-tuple lebih halus daripada sesi. H6 juga didukung sebagian, karena kegagalan Fdst sendirian tidak menyingkirkan "
  "jalan pintas sisi sumber. H4 dan H6 bersifat eksploratif.")
H2("5.3 Model Terbaik Bergantung pada Cara Uji")
P("Pada pembagian acak, Decision Tree dan XGBoost hanya berselisih "
  f"{DPP(DT_P1, B_P1)} poin persentase, sedangkan pada uji BS2→BS1 selisihnya {DPP(DT_P3B, B_P3B)} poin persentase dan "
  f"urutannya berbalik. Untuk XGBoost sendiri, perbedaan pembagian acak dan BS2→BS1 mencapai {DPP(B_P1, B_P3B)} poin persentase, "
  "jauh lebih besar daripada selisih antar-model pada satu skema. Satu penjelasan yang masuk akal adalah bahwa "
  "model yang paling kuat menyesuaikan diri dengan data latih menerapkan aturan sTtl secara paling konsisten, tetapi "
  "dengan dua base station dan satu kelas yang menentukan, ini masih hipotesis. Memilih model berdasarkan uji "
  "lintas BS juga membutuhkan lebih dari dua lokasi, sebab dengan dua lokasi uji itu sendiri menjadi data seleksi. "
  f"Dari sisi biaya, Decision Tree dilatih dalam {RUN(DT_P3B, 'fit_s')} detik dan memprediksi "
  f"{RUN(DT_P3B, 'pred_us_per_row')} mikrodetik per record, dibandingkan {RUN(RF_P3B, 'fit_s')} detik untuk Random "
  f"Forest dan {RUN(B_P3B, 'fit_s')} detik untuk XGBoost dengan GPU.")
FIG("fig_scorecard", "Kerangka audit lima lapis untuk skor IDS, beserta pertanyaan, eksperimen, bukti final, dan "
    "statusnya", width=5.6)
H2("5.4 Komparasi dengan Penelitian Terdahulu")
P("Paper asli melaporkan 99,95% (biner) dan 99,48% (multikelas) dengan pembagian acak dan fitur yang mencakup Seq "
  f"dan Offset (Samarakoon dkk., 2022a). Hasil E1 menunjukkan dua fitur ini saja memberi akurasi {V(E1_9, 'acc')}, "
  "sehingga angka tersebut belum dapat dibaca sebagai kemampuan mendeteksi perilaku serangan. Pada data asli tanpa "
  f"Seq/Offset, XGBoost 46 fitur berhenti di {V(A_P1, 'acc')}, konsisten dengan angka Abraheem dkk. (2026). "
  "Repositori trungdatrung (2026) melaporkan jumlah salinan yang sama dan menguji arah BS1→BS2; penelitian ini "
  "membuktikan ulang salinan dari kolom mentah dan menambahkan arah BS2→BS1, arah yang memperlihatkan kelemahan "
  "TTL. Bouke dan Abdullah (2024) mencegah kebocoran preprocessing, tetapi kebocoran lewat sesi bersama hanya "
  "tercegah pada tahap pembagian data. Pola ini sejalan dengan audit KDD'99 dan CICIDS2017 (Tavallaee dkk., 2009; "
  "Engelen dkk., 2021): dataset IDS perlu diaudit sebelum algoritmanya dibandingkan.")
H2("5.5 Implikasi untuk Manajemen Jaringan")
P("Dalam kerangka FCAPS ({tab:tab_fcaps}), *detection rate* rata-rata tidak cukup bagi manajemen keamanan, karena "
  "satu jenis serangan bisa lolos hampir seluruhnya sementara DR per record tetap di atas 99%. Bagi manajemen "
  "kinerja, FPR perlu diterjemahkan menjadi alarm palsu per jam pada unit yang dilihat analis ({fig:fig_alarms}). "
  "Bagi manajemen konfigurasi, model yang dipindah ke base station lain sebaiknya diperlakukan sebagai model baru. "
  "Ada beberapa catatan tambahan. TTL dan port dapat diatur oleh penyerang, sehingga fitur yang meloloskan SYN Flood pada "
  "data ini juga merupakan celah *evasion*. Penempatan IDS pun perlu jelas: pada 5G-NIDD, IDS membaca trafik setelah "
  "terowongan GTP-U dilepas, di sisi server MEC. Temuan salinan grup A juga layak dilaporkan ke pembuat dataset agar "
  "pengguna lain tidak mengulang kesalahan yang sama.")
FIG("fig_twostage", "Usulan IDS dua tahap, dengan bukti terukur untuk setiap tahap (belum diuji sebagai satu pipeline)")
P("Temuan TTL mengarah pada desain dua tahap ({fig:fig_twostage}). Tahap pertama adalah detektor biner tanpa TTL "
  "dan hop, sehingga SYN Flood dengan TTL tidak biasa tidak lolos. Tahap kedua menamai jenis serangan dengan fitur "
  "lengkap, karena TTL membantu memisahkan UDP Scan dari UDP Flood, lalu prediksi digabung per flow sebelum menjadi "
  "alarm. Kedua tahap baru diuji terpisah, dan pipeline gabungannya menjadi langkah lanjutan. Matriks keandalan per "
  "kelas ada pada {fig:fig_reliability}.")
H2("5.6 Implementasi: NIDD Gate")
P("Protokol enam langkah ({fig:fig_checklist}) dioperasionalkan sebagai prototipe NIDD Gate, sebuah gerbang "
  "evaluasi sebelum IDS dipasang di base station lain. NIDD Gate bukan IDS produksi dan tidak memblokir trafik. Ia "
  "membaca hasil 243 run yang sudah dihitung, lalu menerapkan lima *gate* audit dan aturan vonis pada konfigurasi "
  "yang dipilih ({fig:fig_niddgate}). G1 dan G2 memeriksa fitur dan versi data, G3 membandingkan skor per baris "
  "dengan per flow, G4 membandingkan skor lab dengan skor di base station baru, dan G5 memeriksa deteksi per kelas "
  "bila TTL dipakai. Ambang *gate* (misalnya selisih skor 0,02 dan 0,08, atau deteksi kelas 0,50 dan 0,90) adalah "
  "heuristik yang belum dikalibrasi dengan pengguna.")
P(f"Diterapkan pada {len(READY)} konfigurasi lintas BS, aturan ini memberi {N_READY} vonis Siap, {N_VAL} Validasi "
  f"dulu, dan {N_NOT} Tidak siap ({{tab:tab_readiness}}). Konfigurasi bawaan (XGBoost, 46 fitur, latih BS2) gagal di "
  f"G4 dan G5 walaupun {RS.num(DEF['caught'], 1) if DEF else PH('x')} dari 10 serangan rata-rata tertangkap. "
  "Konfigurasi tanpa TTL/hop lolos G5 tetapi tetap perlu validasi lokal. Rancangan layar utamanya ada pada "
  "{fig:fig_niddgate_ui}. Prototipe ini belum diuji dengan pengguna, sehingga nilai praktisnya masih perlu dibuktikan.")
FIG("fig_niddgate", "NIDD Gate: (a) lima gate audit dan aturan vonis; (b) arsitektur prototipe. Semua angka "
    "penelitian dipra-hitung dari hasil Kaggle; aplikasi tidak melatih ulang eksperimen", width=5.4)
GSYM = {"pass": "√", "warn": "!", "fail": "×", "na": "–"}
MODEL_NAME = {"dt": "Decision Tree", "rf": "Random Forest", "xgb": "XGBoost"}
FEAT_NAME = {"F1": "48 (+Seq/Offset)", "F2": "46", "F3": "42 (tanpa TTL/hop)", "Fsrc": "14 (sisi sumber)"}
TAB("tab_readiness", "Vonis NIDD Gate untuk 16 konfigurasi lintas base station",
    ["Model", "Fitur", "Data", "Arah", "G1", "G2", "G3", "G4", "G5", "Deteksi terendah", "Alarm per jam", "Vonis"],
    [[MODEL_NAME[r["model"]] if i % 2 == 0 else "", FEAT_NAME[r["feat"]] if i % 2 == 0 else "",
      r["data"] if i % 2 == 0 else "", f"BS{r['train']}→BS{r['test']}"] +
     [GSYM[r["gates"][g]] for g in ("G1", "G2", "G3", "G4", "G5")] +
     [f"{RS.PRETTY[r['worst']]} {RS.pct(r['worst_det'], 1)}",
      "-" if r["alarms"] is None else ("< 1" if r["alarms"] < 1 else RS.num(r["alarms"], 1)),
      {"ready": "Siap", "validate": "Validasi dulu", "not_ready": "**Tidak siap**"}[r["verdict"]]]
     for i, r in enumerate(READY)] if READY else [["…"] * 12],
    [0.85, 0.95, 0.35, 0.65, 0.25, 0.25, 0.25, 0.25, 0.25, 1.25, 0.5, 0.7], size=8,
    align=["l", "l", "c", "c", "c", "c", "c", "c", "c", "l", "c", "l"],
    note="√ lolos, ! waspada, × gagal, – tidak dapat dinilai (tidak ada run pembagian acak). Alarm palsu per jam = FPR "
         "per flow × flow Benign per jam di BS uji, hanya untuk data B. Versi visual tabel ini ada pada {fig:fig_readiness}.")
H2("5.7 Keterbatasan")
OL(["**Dua base station saja.** Base station dalam data ini sekaligus berarti hari rekam, perangkat penyerang, sesi, "
    "dan titik perekaman yang berbeda. Setiap kelas serangan hanya diwakili satu sesi per BS, sehingga hasil lintas BS "
    "belum dapat digeneralisasi ke jaringan operator dan simpangan baku antar-*seed* bukan ketidakpastian lintas lokasi.",
    "**Mekanisme salinan dan TTL.** Penyebab teknis rekaman BS1 berisi trafik BS2, dan selisih TTL 63 dan 64, belum "
    "dapat dipastikan tanpa PCAP atau keterangan pembuat dataset.",
    "**Sampel efektif kecil.** ICMP Flood hanya dua flow dan 57% Benign tiap BS berasal dari satu aliran UDP.",
    "**Penyederhanaan tuning.** Setelan dipilih sekali pada *seed* 0 atau *fold* 0, Random Forest dibatasi 100 pohon, "
    "dan XGBoost memakai 8 dari 36 kombinasi.",
    "**Latensi dan jenis serangan.** Suara terbanyak per flow baru tersedia setelah flow berakhir, dan data hanya "
    "berisi DoS dan *port scan*, tanpa serangan terhadap pensinyalan atau inti 5G."])

# ================================================================== VI. CONCLUSION
H1("VI. Conclusion")
P(f"Untuk RQ1, Seq dan Offset saja memberi akurasi {V(E1_9, 'acc')} pada 9 kelas karena satu blok berkas sama "
  "dengan satu sesi serangan. Untuk RQ2, 281.529 record Benign di BS1 terbukti salinan tingkat paket dari UDP Flood BS2 "
  "yang lahir dari pelabelan per titik perekaman, dan salinan itu menurunkan batas akurasi data asli menjadi 76,85%. "
  "Untuk RQ3, pembagian per flow hampir tidak mengubah skor karena flow 5-tuple lebih halus daripada sesi; "
  "kebocoran sesi baru terlihat pada uji antar-BS, dan ICMP Flood ternyata hanya diwakili dua flow. Untuk RQ4, "
  f"macro-F1 XGBoost turun dari {V(B_P1, 'macro_f1', 'f4')} ke {V(B_P3B, 'macro_f1', 'f4')} (per flow "
  f"{V(B_P3B, 'flow_macro_f1', 'f4')}) ketika model dari BS2 diuji di BS1, peringkat model berubah, dan membuang "
  f"TTL/hop menaikkan deteksi SYN Flood XGBoost biner dari {V(BIN_F2_P3B, 'det_SYNFlood')} ke "
  f"{V(BIN_F3_P3B, 'det_SYNFlood')} dengan imbalan beberapa alarm palsu per jam. Untuk RQ5, DR per record di atas "
  f"99% dapat menyembunyikan ribuan SYN Flood yang lolos, dan dari {len(READY)} konfigurasi lintas BS tidak satu pun "
  "lolos aturan vonis NIDD Gate tanpa validasi lokal.")
P("Rekomendasinya adalah membuang penanda posisi, mengaudit label lintas titik perekaman, memisahkan sesi saat "
  "evaluasi, menguji lintas base station dalam dua arah, serta melaporkan recall setiap serangan dan alarm palsu per "
  "flow per jam. Penelitian lanjutan dapat mengekstraksi ulang fitur dari PCAP untuk menjelaskan mekanisme salinan "
  "dan TTL, menguji desain dua tahap sebagai satu pipeline, menambah lokasi uji, dan mengevaluasi NIDD Gate dengan "
  "pengelola jaringan.")

# ================================================================== VII. REFERENCES
REFS()

# ================================================================== LAMPIRAN
H1("Lampiran A. Konteks dan Landasan Teori Tambahan")
P("{fig:fig_context} merangkum konteks pertumbuhan 5G dan volume ancaman yang disebut di Bab I. {fig:fig_gap} "
  "memetakan aspek evaluasi pada penelitian terdahulu. Penilaiannya hanya berdasarkan bagian publikasi yang "
  "diperiksa, sehingga tanda \"tidak terlihat\" bukan bukti bahwa aspek itu tidak dikerjakan.")
P("Komdigi menargetkan jangkauan 5G naik dari 6,33% menjadi 8,5% luas permukiman pada 2026 (Bisnis.com, 2026). "
  "Rumus pendukung Bab II adalah ketidakmurnian Gini ({eq:eq_gini}), fungsi rugi XGBoost dengan *T* jumlah daun dan "
  "*w* bobot daun ({eq:eq_xgb}), precision dan recall ({eq:eq_prec_rec}), serta MCC ({eq:eq_mcc}).")
FIG("fig_context", "Pertumbuhan 5G dan volume ancaman (Ericsson, 2025; Cloudflare, 2026; Infobank, 2026; "
    "Bisnis.com, 2026)", width=4.8)
EQ("eq_gini")
EQ("eq_xgb")
EQ("eq_prec_rec")
EQ("eq_mcc")
FIG("fig_gap", "Matriks celah penelitian")

H1("Lampiran B. Detail Data dan Desain Eksperimen")
P("{fig:fig_datapipe} memperlihatkan pembentukan berkas resmi. Lapisan GTP-U dibuang dengan TraceWrangler, Argus "
  "membentuk record flow, lalu record diberi label dan digabung menjadi Combined.csv (1.215.890 × 52). "
  "{tab:tab_attacks} merinci kelas, alat, dan jumlah record, dan {tab:tab_features} merinci 46 fitur.")
FIG("fig_datapipe", "Alur pembentukan berkas resmi 5G-NIDD dari PCAP sampai Combined.csv")
TAB("tab_sha", "Verifikasi berkas resmi (diunduh 30 November sampai 1 Desember 2026; lisensi CC BY 4.0)",
    ["Berkas", "Ukuran", "SHA-256"],
    [["Combined.csv", "1.215.890 × 52", AD.SHA["Combined.csv"]],
     ["BTS1_BTS2_fields_preserved.csv", "1.215.890 × 113", AD.SHA["BTS1_BTS2_fields_preserved.csv"]]],
    [2.1, 1.1, 3.3], size=8)
TAB("tab_attacks", "Kelas trafik, alat, dan cara kerja serangan pada 5G-NIDD",
    ["Kelas", "Alat", "Cara kerja singkat", "Record"],
    [["Benign", "-", "HTTP, HTTPS, SSH, SFTP dari perangkat pengguna", n(AD.CLASS_ROWS["Benign"])],
     ["UDP Flood", "Hping3", "Membanjiri target dengan paket UDP", n(AD.CLASS_ROWS["UDP Flood"])],
     ["HTTP Flood", "Goldeneye", "Membanjiri server web dengan permintaan HTTP", n(AD.CLASS_ROWS["HTTP Flood"])],
     ["Slowrate DoS", "Slowloris, Torshammer", "Menahan koneksi dengan pengiriman sangat lambat",
      n(AD.CLASS_ROWS["Slowrate DoS"])],
     ["TCP Connect Scan", "Nmap", "Mencari port terbuka dengan koneksi TCP penuh",
      n(AD.CLASS_ROWS["TCP Connect Scan"])],
     ["SYN Scan", "Nmap", "Mencari port terbuka dengan paket SYN", n(AD.CLASS_ROWS["SYN Scan"])],
     ["UDP Scan", "Nmap", "Memeriksa port dengan paket UDP", n(AD.CLASS_ROWS["UDP Scan"])],
     ["SYN Flood", "Hping3", "Membuka banyak koneksi TCP tanpa menyelesaikannya", n(AD.CLASS_ROWS["SYN Flood"])],
     ["ICMP Flood", "Hping3", "Membanjiri target dengan ICMP echo", n(AD.CLASS_ROWS["ICMP Flood"])]],
    [1.3, 1.3, 3.0, 0.9], align=["l", "l", "l", "r"])
FIG("fig_classdist", "Distribusi sembilan kelas pada data asli (1.215.890 record)", width=5.6)
TAB("tab_features", "Kelompok 46 fitur Argus yang dipakai (diringkas dari OpenArgus, t.t.)",
    ["Kelompok", "Kolom", "Arti"],
    [["Durasi", "Dur, RunTime, Mean, Sum, Min, Max", "Durasi record dan statistik durasi gabungan"],
     ["Protokol & status", "Proto, State, Cause", "Protokol, status transaksi, penyebab record ditulis"],
     ["TOS & DSCP", "sTos, dTos, sDSb, dDSb", "Byte TOS dan kelas layanan per arah"],
     ["TTL & hop", "sTtl, dTtl, sHops, dHops", "TTL dan perkiraan hop per arah"],
     ["Paket & byte", "TotPkts, SrcPkts, DstPkts, TotBytes, SrcBytes, DstBytes, sMeanPktSz, dMeanPktSz",
      "Volume dan ukuran paket rata-rata per arah"],
     ["Laju", "Load, SrcLoad, DstLoad, Rate, SrcRate, DstRate", "Bit dan paket per detik"],
     ["Kehilangan", "Loss, SrcLoss, DstLoss, pLoss, SrcGap, DstGap", "Paket hilang atau dikirim ulang"],
     ["TCP", "SrcWin, DstWin, SrcTCPBase, DstTCPBase, TcpRtt, SynAck, AckDat",
      "Window, nomor urut dasar, dan waktu jabat tangan"],
     ["VLAN", "sVid, dVid", "ID VLAN per arah"],
     ["Dikeluarkan", "Seq, Offset (serta IP, port, IP-ID, Rank, IdleTime di berkas mentah)",
      "Penanda pembukuan record atau hampir setara label"]],
    [1.2, 2.6, 2.7], size=9)
P("Hash Combined.csv resmi sama persis dengan salinan Kaggle yang banyak dipakai dan dengan hash yang dicantumkan "
  "Abraheem dkk. (2026). Kesamaan hash hanya membuktikan isi berkasnya sama; kebenaran labelnya tetap harus diaudit. "
  "Aturan kelima versi data ada pada {fig:fig_versions}, kelompok fitur pada {tab:tab_featsets}, dan ruang "
  "*hyperparameter* pada {tab:tab_grid}.")
TAB("tab_featsets", "Kelompok fitur",
    ["Kode", "Isi", "Jumlah", "Tujuan"],
    [["F0", "Seq + Offset (juga Seq saja, Offset saja)", "2", "Mengukur kebocoran posisi (E1)"],
     ["F1", "Semua atribut Argus", "48", "Efek Seq/Offset pada uji antar-BS (E4)"],
     ["F2", "F1 tanpa Seq dan Offset", "46", "Kelompok fitur utama"],
     ["F3", "F2 tanpa sTtl, dTtl, sHops, dHops", "42", "Efek TTL dan hop (E5)"],
     ["Fsrc", "Proto dan fitur arah sumber (berawalan s atau Src)", "14", "Informasi dari penyerang (E10)"],
     ["Fdst", "Fitur arah tujuan (berawalan d atau Dst, serta SynAck)", "14", "Sidik jari server target (E10)"]],
    [0.6, 2.9, 0.7, 2.3], align=["c", "l", "c", "l"])
FIG("fig_versions", "Lima versi data dan aturan pembentukannya", width=5.8)
P("Agregasi per flow memakai suara terbanyak ({eq:eq_flowvote}). Laju alarm memakai jumlah flow Benign unik di "
  "base station uji dibagi durasi rekaman base station itu. StartTime pada berkas resmi hanya menyimpan menit dan "
  "detik, sehingga garis waktu tiap blok direkonstruksi dengan menambah satu jam setiap kali waktu mundur lebih dari "
  "30 menit, lalu blok-blok disambung berurutan. Hasilnya 4,38 jam per base station, sehingga data B memiliki "
  "sekitar 1.832 flow Benign per jam di BS1 (8.022 flow) dan 1.134 di BS2 (4.969 flow).")
EQ("eq_flowvote")
TAB("tab_grid", "Ruang pencarian *hyperparameter*",
    ["Model", "Hyperparameter", "Strategi"],
    [["Decision Tree", "max_depth {10, 20, tanpa batas}; min_samples_leaf {1, 5, 20}", "Grid penuh (9)"],
     ["Random Forest", "n_estimators 100; max_depth {20, tanpa batas}; min_samples_leaf {1, 5}", "Grid penuh (4)"],
     ["XGBoost", "n_estimators {100, 300}; max_depth {4, 6, 8}; learning_rate {0,05; 0,1; 0,2}; subsample {0,8; "
      "1,0}; tree_method hist", "Random search 8 dari 36"],
     ["Mayoritas", "-", "Selalu memilih kelas terbanyak"]],
    [1.3, 3.8, 1.4], size=9)
P("Audit lokal dijalankan di Windows 11 dengan Python 3.13.7, pandas 2.3.2, NumPy 2.2.6, scikit-learn 1.7.1, dan "
  "XGBoost 3.0.5. Run final memakai Kaggle Notebook dengan GPU NVIDIA Tesla T4 dan 4 vCPU (Python 3.13.16, pandas "
  "2.3.3, NumPy 2.1.3, scikit-learn 1.6.1, XGBoost 3.4.1). Sebanyak 243 run unik (127 XGBoost, 81 Decision Tree, 24 "
  "Random Forest, dan 11 tebakan mayoritas) selesai dalam 2,39 jam. Notebook memeriksa SHA-256, mencocokkan angka "
  "kunci audit dengan *assertion*, dan menyimpan setiap run ke results.jsonl.")

H1("Lampiran C. Audit Tambahan dan Analisis Pendahuluan")
P("{fig:fig_ceiling} memperlihatkan batas akurasi sebelum dan sesudah grup A dibuang; setelah dibuang hanya 9 record "
  "yang masih bertentangan (4 SYN Scan, 3 TCP Connect Scan, 2 UDP Scan). {fig:fig_flowshare} memperlihatkan porsi "
  "baris tes pembagian acak 70:30 yang flow-nya juga ada di data latih. Proporsinya 92,6% sampai 100% untuk kelas "
  "*flood* dan Benign, tetapi kurang dari 1% untuk *port scan* karena setiap probe membuka flow baru. Rasio 70:30 ini "
  "mengikuti paper asli dan hanya dipakai untuk audit; eksperimen P1 memakai 85:15.")
FIG("fig_ceiling", "Akurasi maksimum yang dapat dicapai dengan 46 fitur sebelum dan sesudah grup A dibuang", width=4.6)
FIG("fig_flowshare", "Porsi baris tes pembagian acak 70:30 yang flow-nya juga ada di data latih, per kelas", width=4.6)
P("{fig:fig_effective} membandingkan jumlah record dengan jumlah flow 5-tuple. ICMP Flood memiliki 1.155 record "
  "tetapi hanya dua flow, sedangkan 57% Benign di tiap base station berasal dari satu aliran UDP ke server MEC (71.075 "
  "record di BS1 dan 40.547 di BS2). Jumlah flow tidak sama dengan jumlah sesi: SYN Flood dan UDP Flood hanya satu "
  "sesi per BS walaupun flow-nya ribuan.")
P("Dua analisis berikut adalah uji pendahuluan (XGBoost satu *seed*, tanpa *tuning*) yang menjadi dasar hipotesis "
  "H4 dan H6. Angkanya berbeda sedikit dari run final dan tidak dipakai di bab inti. {fig:fig_synttl} memperlihatkan "
  "prediksi untuk 4.792 SYN Flood BS1 dengan dan tanpa TTL/hop. {fig:fig_srcdst} membandingkan fitur sisi sumber dan "
  "sisi tujuan; flow TCP menuju server target selalu ber-dTtl 59 (222.247 flow) atau kosong (41.506).")
FIG("fig_effective", "Jumlah record dibandingkan jumlah flow 5-tuple unik per kelas pada data B (skala logaritmik)",
    width=4.5)
FIG("fig_synttl", "Uji pendahuluan: prediksi untuk 4.792 SYN Flood BS1 oleh XGBoost 9 kelas yang dilatih di BS2, "
    "dengan dan tanpa fitur TTL/hop (data B, satu seed, tanpa tuning)", width=5.4)
FIG("fig_srcdst", "Uji pendahuluan fitur sisi sumber vs sisi tujuan (XGBoost 9 kelas, data B, satu seed, tanpa "
    "tuning)", width=5.2)

H1("Lampiran D. Tabel dan Gambar Hasil Lengkap")
P("Lampiran ini memuat hasil lengkap keenam eksperimen sebagai rata-rata ± simpangan baku (P1 dan P3 tiga *seed*, "
  "P2 lima *fold*): E1 ({tab:tab_e1}, {fig:fig_e1}), E3 ({tab:tab_e3}), E4 ({tab:tab_e4}, {fig:fig_e4}, "
  "{fig:fig_cm}, {fig:fig_seqoffset}), E5 ({tab:tab_e5}, {fig:fig_e5}), E8 ({tab:tab_e8}, {fig:fig_e8}), dan E10 "
  "({tab:tab_e10}, {fig:fig_e10}). Pada P3 data tesnya tetap, sehingga simpangan baku hanya mencerminkan variasi "
  "pelatihan.")
TAB("tab_e1", "Hasil E1: Decision Tree pada data A, pembagian acak (rata-rata ± sd, 3 seed)",
    ["Fitur", "Target", "Akurasi", "Macro-F1", "FPR (%)"],
    [[lab, tl, T(("A", f, "P1", "dt", tg), "acc"), T(("A", f, "P1", "dt", tg), "macro_f1"),
      T(("A", f, "P1", "dt", tg), "fpr", "pct")]
     for f, lab in (("Seq", "Seq saja"), ("Offset", "Offset saja"), ("F0", "Seq + Offset"))
     for tg, tl in (("9c", "9 kelas"), ("bin", "biner"))],
    [1.4, 1.0, 1.4, 1.4, 1.3], align=["l", "l", "c", "c", "c"])
FIG("fig_e1", "Akurasi dan macro-F1 model yang hanya memakai penanda posisi")
TAB("tab_e3", "Hasil E3: 46 fitur, target 9 kelas (rata-rata ± sd; P1 3 seed, P2 5 fold)",
    ["Data", "Pembagian", "Model", "Macro-F1", "Macro-F1 tanpa ICMP", "FPR (%)", "Macro-F1 per flow"],
    [[d, {"P1": "Acak", "P2pola": "Per pola", "P2flow": "Per flow"}[s], {"dt": "DT", "xgb": "XGB"}[m],
      T((d, "F2", s, m, "9c"), "macro_f1"), T((d, "F2", s, m, "9c"), "macro_f1_noICMP"),
      T((d, "F2", s, m, "9c"), "fpr", "pct"), T((d, "F2", s, m, "9c"), "flow_macro_f1")]
     for d in "ABC" for s in ("P1", "P2pola", "P2flow") for m in ("dt", "xgb")],
    [0.45, 0.75, 0.5, 1.2, 1.2, 1.15, 1.25], size=8, align=["c", "l", "c", "c", "c", "c", "c"],
    note=f"Pada data A, FPR XGBoost P2-pola sangat bervariasi ({T(C('A', 'F2', 'P2pola'), 'fpr', 'pct')}%), "
         "tergantung fold mana yang menerima grup A.")
TAB("tab_e4", "Hasil E4: target 9 kelas, rata-rata ± sd 3 seed (P4 = baris tes dengan pola baru)",
    ["Data", "Arah", "Fitur", "Model", "Macro-F1", "Macro-F1 flow", "FPR (%)", "DR (%)", "Macro-F1 P4"],
    [[d, {"P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s], f,
      {"majority": "Mayoritas", "dt": "DT", "rf": "RF", "xgb": "XGB"}[m],
      T((d, f, s, m, "9c"), "macro_f1"), T((d, f, s, m, "9c"), "flow_macro_f1"), T((d, f, s, m, "9c"), "fpr", "pct"),
      T((d, f, s, m, "9c"), "det_rate", "pct"), T((d, f, s, m, "9c"), "p4_macro_f1")]
     for d in "AB" for s in ("P3a", "P3b")
     for f, m in (("F2", "majority"), ("F2", "dt"), ("F2", "rf"), ("F2", "xgb"), ("F1", "xgb"))],
    [0.4, 0.7, 0.4, 0.75, 0.9, 0.9, 0.85, 0.85, 0.85], size=7, align=["c", "l", "c", "l", "c", "c", "c", "c", "c"])
FIG("fig_e4", "Uji antar-base-station dua arah: (a) macro-F1 dan (b) FPR Benign untuk tebakan mayoritas, tiga model "
    "dengan 46 fitur, dan XGBoost dengan Seq/Offset (rata-rata 3 seed)", width=4.6)
TAB("tab_e5", "Hasil E5: XGBoost, data B (rata-rata ± sd, 3 seed)",
    ["Target", "Arah", "Fitur", "Macro-F1", "FPR (%)", "FPR flow (%)", "SYN Flood terdeteksi (%)",
     "Recall UDP Scan (%)"],
    [[{"9c": "9 kelas", "bin": "Biner"}[tg], {"P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s], f,
      T(("B", f, s, "xgb", tg), "macro_f1"), T(("B", f, s, "xgb", tg), "fpr", "pct"),
      T(("B", f, s, "xgb", tg), "flow_fpr", "pct"), T(("B", f, s, "xgb", tg), "det_SYNFlood", "pct"),
      T(("B", f, s, "xgb", tg), "rec_UDPScan", "pct") if tg == "9c" else "-"]
     for tg in ("bin", "9c") for s in ("P3a", "P3b") for f in ("F2", "F3")],
    [0.6, 0.75, 0.45, 1.0, 0.95, 0.95, 0.95, 0.85], size=7.5, align=["l", "l", "c", "c", "c", "c", "c", "c"])
TAB("tab_e8", "Hasil E8: macro-F1 XGBoost 9 kelas, 46 fitur (rata-rata ± sd)",
    ["Pembagian", "B (utama)", "S1 (relabel)", "S2 (ketat)"],
    [[{"P1": "Acak", "P2flow": "Per flow", "P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s]] +
     [T((d, "F2", s, "xgb", "9c"), "macro_f1") for d in ("B", "S1", "S2")]
     for s in ("P1", "P2flow", "P3a", "P3b")],
    [1.3, 1.7, 1.7, 1.7], align=["l", "c", "c", "c"])

FIG("fig_e8", "Macro-F1 pada tiga cara menangani salinan grup A", width=4.7)
FIG("fig_cm", "Matriks konfusi XGBoost 9 kelas, data B, 46 fitur, seed 0. Kotak merah: SYN Flood BS1 yang lolos "
    "sebagai Benign")
TAB("tab_e10", "Hasil E10: XGBoost 9 kelas, data B (rata-rata ± sd, 3 seed)",
    ["Fitur", "Pembagian", "Macro-F1", "FPR (%)", "FPR flow (%)", "Recall SYN Flood (%)"],
    [[f, {"P1": "Acak", "P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s], T(("B", f, s, "xgb", "9c"), "macro_f1"),
      T(("B", f, s, "xgb", "9c"), "fpr", "pct"), T(("B", f, s, "xgb", "9c"), "flow_fpr", "pct"),
      T(("B", f, s, "xgb", "9c"), "rec_SYNFlood", "pct")]
     for f in ("F2", "Fsrc", "Fdst") for s in ("P1", "P3a", "P3b")],
    [0.7, 0.95, 1.25, 1.2, 1.2, 1.2], size=8.5, align=["l", "l", "c", "c", "c", "c"])
FIG("fig_seqoffset", "Pengaruh menambahkan Seq dan Offset (48 fitur) dibandingkan 46 fitur pada uji antar-BS "
    "(data B, 9 kelas, rata-rata 3 seed)", width=5.5)
FIG("fig_e5", "Dua efek TTL: deteksi SYN Flood (model biner) dan recall UDP Scan (model 9 kelas)", width=5.6)
FIG("fig_e10", "Macro-F1 dan FPR untuk fitur sisi sumber dan sisi tujuan", width=5.6)

H1("Lampiran E. Bahan Diskusi Tambahan")
P("{fig:fig_journey} memperlihatkan perjalanan skor dari data asli sampai uji lintas base station. Gambar ini "
  "menggabungkan akurasi dan macro-F1 dari model yang berbeda, sehingga hanya dipakai sebagai ilustrasi urutan "
  "lapis, bukan perbandingan langsung. {tab:tab_hyp} merinci status hipotesis, dan {tab:tab_fcaps} memetakan temuan "
  "ke fungsi FCAPS.")
FIG("fig_journey", "Perjalanan skor dari data asli dengan penanda posisi sampai uji lintas base station", width=5.3)
TAB("tab_hyp", "Status hipotesis penelitian",
    ["Kode", "Hipotesis", "Bukti", "Status"],
    [["H1", "Seq/Offset saja dapat menebak sebagian besar label",
      f"E1: akurasi 9 kelas {V(E1_9, 'acc')}; macro-F1 {V(E1_9, 'macro_f1', 'f4')}", "Didukung (akurasi)"],
     ["H2", "Label bertentangan membatasi skor tanpa Seq/Offset",
      f"Audit: batas 76,85%; E3: akurasi XGBoost data A {V(A_P1, 'acc')}, data B {V(B_P1, 'acc')}", "Didukung"],
     ["H3", "Performa turun antar-BS dan bergantung arah",
      f"E4: macro-F1 XGBoost {V(B_P1, 'macro_f1', 'f4')} (acak), {V(B_P3A, 'macro_f1', 'f4')} dan "
      f"{V(B_P3B, 'macro_f1', 'f4')} (antar-BS); per flow {V(B_P3B, 'flow_macro_f1', 'f4')}", "Didukung"],
     ["H4", "TTL meloloskan SYN Flood tetapi membantu UDP Scan",
      f"E5: SYN Flood terdeteksi {V(BIN_F2_P3B, 'det_SYNFlood')} → {V(BIN_F3_P3B, 'det_SYNFlood')}; recall UDP Scan "
      f"{V(C('B', 'F2', 'P3a'), 'rec_UDPScan')} → {V(F3_P3A, 'rec_UDPScan')}; DT/RF tidak terdampak",
      "Didukung untuk XGBoost (eksploratif)"],
     ["H5", "Pembagian acak menaikkan skor lewat flow bersama",
      f"E3: tanpa ICMP {V(B_P1, 'macro_f1_noICMP', 'f4')} → {V(B_FLOW, 'macro_f1_noICMP', 'f4')}; flow lebih halus "
      "dari sesi", "Sebagian"],
     ["H6", "Model tidak bertumpu pada sidik jari server target",
      f"E10: Fsrc {V(C('B', 'Fsrc', 'P3b'), 'macro_f1', 'f4')} vs F2 {V(B_P3B, 'macro_f1', 'f4')}; FPR Fdst "
      f"{V(C('B', 'Fdst', 'P3b'), 'fpr')}; Fsrc membawa sidik jari penyerang", "Sebagian (eksploratif)"],
     ["H7", "Kesimpulan tidak bergantung cara menangani salinan",
      "E8: B, S1, dan S2 sejalan; S2 arah BS2→BS1 tidak sebanding karena UDP Flood BS2 terbuang", "Didukung"]],
    [0.45, 2.0, 2.85, 1.2], size=8.5, align=["c", "l", "l", "l"])
P("{fig:fig_alarms} menerjemahkan FPR per flow menjadi alarm palsu per jam pada laju 1.832 flow Benign per jam di "
  "BS1. Batas 1 dan 100 alarm per jam pada gambar hanya ilustrasi; kapasitas nyata bergantung pada tim NOC. "
  "{fig:fig_reliability} merangkum risiko per kelas: sumbu mendatar adalah jumlah flow unik, yang bukan jumlah sesi, "
  "sehingga posisi kanan tidak berarti bukti yang beragam.")
FIG("fig_alarms", "Terjemahan FPR per flow menjadi alarm palsu per jam pada laju flow Benign BS1 data B", width=5.6)
TAB("tab_fcaps", "Implikasi temuan pada fungsi manajemen jaringan (FCAPS)",
    ["Fungsi", "Temuan terkait", "Tindakan yang disarankan"],
    [["Fault", "Flood dan scan mengganggu layanan MEC", "Hubungkan alarm IDS dengan pemantauan ketersediaan layanan"],
     ["Configuration", "TTL dan respons server berbeda antar-BS", "Validasi lokal setiap kali model dipasang di BS baru"],
     ["Accounting", "Satu aliran UDP mendominasi 57% Benign", "Buat profil trafik normal per lokasi sebelum pelatihan"],
     ["Performance", "FPR kecil tetap menghasilkan alarm", "Laporkan alarm palsu per flow per jam, bukan hanya FPR"],
     ["Security", "2.871 SYN Flood lolos pada detektor biner BS2→BS1", "Laporkan recall setiap jenis serangan"]],
    [1.1, 2.7, 2.7], size=9)
P("{fig:fig_checklist} adalah protokol enam langkah yang menjadi dasar NIDD Gate, dan {fig:fig_niddgate_ui} adalah "
  "rancangan layar Kesiapan yang diisi angka nyata konfigurasi bawaan. Rancangan ini bukan tangkapan layar aplikasi "
  "jadi.")
FIG("fig_checklist", "Protokol enam langkah untuk evaluasi IDS berbasis flow", width=6.3)
FIG("fig_reliability", "Matriks keandalan deteksi per kelas: jumlah flow unik terhadap kegagalan terburuk lintas base "
    "station (XGBoost 9 kelas, data B, 46 fitur). Jumlah flow bukan jumlah sesi", width=6.3)
P("{fig:fig_readiness} menyajikan isi {tab:tab_readiness} dalam bentuk visual dengan simbol status yang sama "
  "seperti prototipe, dan {fig:fig_niddgate_ui} memperlihatkan bagaimana satu baris tabel itu tampil bagi pengelola "
  "jaringan pada layar Kesiapan.")
FIG("fig_readiness", "Versi visual vonis NIDD Gate untuk 16 konfigurasi lintas base station. Alarm palsu per jam "
    "dihitung per flow di BS uji", width=6.0)
FIG("fig_niddgate_ui", "Rancangan layar Kesiapan NIDD Gate untuk konfigurasi XGBoost, 46 fitur, latih BS2 dan uji "
    "BS1 (angka dari hasil Kaggle)", width=6.0)
