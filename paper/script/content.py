"""Satu-satunya sumber isi paper. build.py membaca BLOCKS dan merender DOCX (lalu PDF).

Markup di dalam teks:
  *miring*   **tebal**   [[placeholder kuning]]   ~subskrip~
  {fig:nama} {tab:nama} {eq:nama}  -> diganti nomor otomatis (mis. "Gambar 4.2")
Nilai hasil Kaggle diambil lewat V()/T(); selama results.jsonl belum ada, hasilnya placeholder kuning.
"""
import audit_data as AD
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


def ALARM(cfg):
    """FPR sebuah konfigurasi diterjemahkan ke alarm palsu per jam (laju Benign data B)."""
    v = RS.mean(*cfg, "fpr")
    return PH("alarm/jam") if v is None else RS.num(v * AD.BENIGN_PER_HOUR, 0)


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


KAGGLE_NOTE = ("" if RS.AVAILABLE else
               "[[Catatan penyusun: subbab 4.2 sampai 4.7 menunggu hasil notebook Kaggle. Angka, tabel, dan gambar "
               "bertanda kuning terisi otomatis setelah results.jsonl ditaruh di script/kaggle_results/ dan build.py "
               "dijalankan ulang. Kalimat interpretasi bertanda kuning perlu ditulis ulang sesuai angka final.]]")
if RS.TRIAL:
    KAGGLE_NOTE = "[[UJI COBA: angka berasal dari run SMOKE, bukan hasil final.]]"

A_P1, B_P1 = C("A", "F2", "P1"), C("B", "F2", "P1")
B_FLOW = C("B", "F2", "P2flow")
B_P3A, B_P3B, A_P3A, A_P3B = C("B", "F2", "P3a"), C("B", "F2", "P3b"), C("A", "F2", "P3a"), C("A", "F2", "P3b")
E1_9, E1_BIN = C("A", "F0", "P1", "dt", "9c"), C("A", "F0", "P1", "dt", "bin")
BIN_F2_P3B, BIN_F3_P3B = C("B", "F2", "P3b", t="bin"), C("B", "F3", "P3b", t="bin")
DT_P1, DT_P3A, DT_P3B = C("B", "F2", "P1", "dt"), C("B", "F2", "P3a", "dt"), C("B", "F2", "P3b", "dt")
RF_P3A, RF_P3B = C("B", "F2", "P3a", "rf"), C("B", "F2", "P3b", "rf")
F3_P3A, F3_P3B = C("B", "F3", "P3a"), C("B", "F3", "P3b")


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
     "akurasi di atas 99%. Angka setinggi itu baru bermakna jika model memang mengenali perilaku serangan, bukan "
     "memanfaatkan penanda posisi record, label yang bertentangan, potongan flow yang sama di data latih dan tes, "
     "atau ciri khas lokasi perekaman."),
    ("Objective", "Penelitian ini mengaudit integritas label dan struktur record 5G-NIDD dari berkas resmi, lalu "
     "mengukur seberapa besar skor model berubah ketika sumber-sumber skor semu tersebut diputus satu per satu."),
    ("Methods", "Audit forensik dilakukan pada berkas resmi Etsin (SHA-256 terverifikasi) yang masih menyimpan IP, "
     "port, IP-ID, dan waktu. Lima versi data (asli, tanpa salinan, deduplikasi, dan dua uji sensitivitas label), "
     "enam kelompok fitur, dan enam skema pembagian (acak, per pola, per flow 5-tuple, BS1→BS2, BS2→BS1, dan pola "
     "baru) dipakai untuk melatih Decision Tree, Random Forest, dan XGBoost dengan *tuning* berbasis macro-F1 dan "
     "validasi per flow. Evaluasi melaporkan macro-F1, FPR, *detection rate*, recall per kelas, dan metrik per flow."),
    ("Results", "Sebanyak 281.529 record Benign di BS1 terbukti identik pada tingkat paket dengan UDP Flood BS2 "
     "(waktu, port acak, dan IP-ID sama), sehingga akurasi maksimum data asli tanpa Seq/Offset hanya 76,85%. Dari 243 "
     f"run eksperimen, Seq+Offset saja memberi akurasi {V(E1_9, 'acc')}, sedangkan XGBoost dengan 46 fitur tertahan "
     f"di {V(A_P1, 'acc')}. Setelah label diperbaiki, macro-F1 XGBoost mencapai {V(B_P1, 'macro_f1', 'f4')} pada "
     f"pembagian acak, tetapi turun ke {V(B_P3B, 'macro_f1', 'f4')} ketika dilatih di BS2 dan diuji di BS1; pada uji "
     f"ini Decision Tree ({V(DT_P3B, 'macro_f1', 'f4')}) justru unggul. Fitur TTL membuat hanya "
     f"{V(BIN_F2_P3B, 'det_SYNFlood')} SYN Flood BS1 terdeteksi, dan membuang TTL/hop menaikkannya menjadi "
     f"{V(BIN_F3_P3B, 'det_SYNFlood')} dengan FPR yang lebih rendah. ICMP Flood hanya terdiri dari dua flow, dan "
     "recall-nya 0% ketika flow itu tidak pernah dilatih."),
    ("Conclusion", "Skor 99% pada 5G-NIDD sebagian besar mengukur cara data dibagi, bukan kemampuan mendeteksi, dan "
     "model terbaik pada pembagian acak belum tentu terbaik di lokasi baru. "
     "Evaluasi yang layak untuk operasi jaringan harus membagi data per flow, menguji lintas base station, dan "
     "melaporkan recall tiap serangan beserta alarm palsu per jam."),
]
KEYWORDS = ("5G-NIDD, intrusion detection system, data leakage, label noise, shortcut learning, evaluasi per flow, "
            "generalisasi antar-base-station, XGBoost, manajemen jaringan")

# ================================================================== I. INTRODUCTION
H1("I. Introduction")
P("Jaringan 5G tumbuh cepat. Ericsson (2025) mencatat langganan 5G di dunia mendekati 2,8 miliar pada kuartal III "
  "2025. Di Indonesia, sinyal 5G baru menjangkau 6,33% luas permukiman pada 2025 dan ditargetkan 8,5% pada 2026 "
  "(Bisnis.com, 2026). Volume serangan naik pada periode yang sama: Cloudflare (2026) memitigasi 47,1 juta serangan "
  "DDoS sepanjang 2025, lebih dari dua kali lipat tahun sebelumnya, dan BSSN memantau lebih dari 5 miliar anomali "
  "trafik di Indonesia (Infobank, 2026). {fig:fig_context} merangkum keempat angka itu. Operator yang baru membangun "
  "jaringan 5G akan langsung berhadapan dengan trafik serangan dalam jumlah besar.")
P("Arsitektur keamanan 5G memang lebih kuat daripada generasi sebelumnya, misalnya dalam perlindungan identitas "
  "pelanggan dan integritas pensinyalan (3rd Generation Partnership Project, t.t.; Ahmad dkk., 2018). Autentikasi dan "
  "enkripsi tetap tidak menjawab pertanyaan operasional yang paling sederhana: apakah perangkat sah yang sudah "
  "terhubung sedang dipakai untuk menyerang? Ponsel atau modul IoT yang terinfeksi bisa mengirim *flood* atau *port "
  "scan* ke server di tepi jaringan. Untuk itulah *Intrusion Detection System* (IDS) berbasis *flow* dibutuhkan. IDS "
  "jenis ini membaca ringkasan perilaku komunikasi tanpa membuka isi paket.")
FIG("fig_context", "Konteks penelitian: pertumbuhan 5G dan volume ancaman (diolah dari Ericsson, 2025; Cloudflare, "
    "2026; Infobank, 2026; Bisnis.com, 2026)")
P("Dataset 5G-NIDD dari University of Oulu menjadi acuan utama IDS 5G karena direkam di jaringan uji 5G yang benar-"
  "benar beroperasi (Samarakoon dkk., 2022a; Siriwardhana dkk., 2025). Paper aslinya melaporkan akurasi 99,95% "
  "untuk klasifikasi biner dan 99,48% untuk multikelas dengan Random Forest, dan studi sesudahnya umumnya melaporkan "
  "angka yang mirip. Penelitian ini berangkat dari pertanyaan yang jarang diajukan: apa yang sebenarnya diukur oleh "
  "angka 99% tersebut?")
P("Literatur keamanan berbasis ML sudah lama memperingatkan bahwa skor tinggi pada dataset IDS sering lahir dari "
  "kebocoran data, label yang keliru, atau korelasi semu dengan lingkungan perekaman (Sommer & Paxson, 2010; Arp "
  "dkk., 2022; Kapoor & Narayanan, 2023). Pada CICIDS2017, perbaikan label dan konstruksi flow saja sudah mengubah "
  "performa deteksi secara nyata (Engelen dkk., 2021; Lanvin dkk., 2023). Model yang belajar dari jalan pintas, alih-"
  "alih konsep yang dimaksud, dikenal sebagai *shortcut learning* (Geirhos dkk., 2020). {fig:fig_illusion} memetakan "
  "lima kemungkinan sumber skor 99% yang diuji pada 5G-NIDD.")
P("Kajian awal kami menemukan keempat sumber semu itu di 5G-NIDD. Kolom pembukuan Argus (Seq dan Offset) membawa "
  "informasi posisi blok sesi. Sebanyak 281.529 record Benign di base station pertama ternyata salinan paket UDP Flood "
  "dari base station kedua. Satu flow panjang terpecah menjadi banyak record, dan nilai TTL berbeda antar-base-station. "
  "Abraheem dkk. (2026) sudah menunjukkan bahwa akurasi biner turun ke sekitar 71% ketika Seq dan Offset dibuang, "
  "tetapi belum menjelaskan mengapa penurunannya sedalam itu. Penelitian ini mengisi bagian yang belum terjawab "
  "tersebut dan menguji model dengan cara yang lebih dekat ke pemasangan di lapangan.")
FIG("fig_illusion", "Lima kemungkinan sumber skor uji 99% dan eksperimen yang mengujinya. Hanya kotak pertama yang "
    "diharapkan dari sebuah IDS", width=6.0)
P("Pertanyaan penelitian yang diajukan adalah sebagai berikut.")
OL(["**RQ1 (kebocoran posisi).** Seberapa jauh Seq dan Offset saja dapat menebak label?",
    "**RQ2 (integritas label).** Bagaimana salinan berlabel bertentangan dibuktikan dari data mentah, dan berapa "
    "batas akurasi yang ditimbulkannya?",
    "**RQ3 (unit evaluasi).** Seberapa besar skor berubah jika data dibagi per baris, per pola fitur, atau per flow?",
    "**RQ4 (generalisasi lokasi).** Seberapa baik model dari satu base station bekerja di base station lain, dan "
    "fitur apa (TTL, sisi tujuan) yang menentukan kegagalannya?",
    "**RQ5 (implikasi operasional).** Bagaimana hasil-hasil tersebut diterjemahkan ke alarm palsu dan serangan "
    "lolos yang dihadapi pengelola jaringan?"])
P("Penelitian ini menyumbang empat hal. Pertama, bukti tingkat paket dari berkas resmi tentang asal salinan dan aturan "
  "pelabelan 5G-NIDD, tanpa bergantung pada sumber yang belum melalui *peer review*. Kedua, kuantifikasi struktur "
  "record Argus dan ukuran sampel efektif per kelas. Ketiga, matriks eksperimen yang memisahkan pengaruh kebocoran, "
  "label, unit evaluasi, dan lokasi dengan pengulangan *seed* atau *fold*, sekaligus memperlihatkan bahwa peringkat "
  "model ikut berubah ketika lokasi uji berganti. Keempat, protokol evaluasi yang dapat "
  "dipakai pengelola jaringan sebelum memasang IDS di base station baru.")

# ================================================================== II. RELATED WORKS
H1("II. Related Works")
P("Penelitian IDS pada 5G-NIDD sejauh ini lebih banyak membandingkan algoritma daripada memeriksa datanya. "
  "{tab:tab_related} merangkum studi yang paling dekat dengan penelitian ini beserta landasan metodologinya, dan "
  "{fig:fig_gap} memetakan aspek evaluasi yang sudah dan belum tersentuh.")
TAB("tab_related", "Penelitian terdahulu yang relevan",
    ["Peneliti & Tahun", "Metode & Hasil Utama", "Relevansi dengan Penelitian Ini"],
    [["Samarakoon dkk. (2022a); Siriwardhana dkk. (2025)", "Membangun 5G-NIDD di 5GTN Oulu. Pembagian acak 70:30; "
      "RF 99,95% (biner) dan 99,48% (multikelas). Seq dan Offset masuk peringkat atas seleksi ANOVA.",
      "Sumber data dan angka acuan. Pembagian acak per baris menjadi titik awal yang diuji ulang."],
     ["Bouke & Abdullah (2024)", "Membandingkan 13 model ML pada 5G-NIDD dengan rancangan yang dinyatakan bebas "
      "kebocoran.", "Sudah memperhatikan kebocoran, tetapi belum memeriksa label dan struktur record."],
     ["Abraheem dkk. (2026)", "Biner, pembagian acak. Tanpa Seq/Offset, akurasi Top-10 turun ke 71,18% (XGBoost) "
      "dan 71,16% (RF).", "Pembanding langsung RQ1. Penyebab penurunan dan uji multikelas belum dibahas."],
     ["Lassoued dkk. (2026)", "Evaluasi model supervised pada seluruh skenario serangan 5G-NIDD.",
      "Contoh evaluasi menyeluruh yang tetap membagi data per record."],
     ["Uccello & Nadjm-Tehrani (2026)", "Membandingkan SHAP dan VoTE-XAI untuk alarm XGBoost pada tiga dataset 5G.",
      "Penjelasan fitur hanya bermakna bila fitur yang dijelaskan bukan penanda posisi."],
     ["trungdatrung (2026)", "Repositori GitHub: melaporkan 281.529 salinan UDP Flood berlabel Benign dan uji BS1 "
      "ke BS2.", "Temuan sejalan; di sini dibuktikan ulang secara mandiri dari data resmi."],
     ["Engelen dkk. (2021); Lanvin dkk. (2023)", "Audit CICIDS2017: label dan flow yang salah mengubah performa "
      "deteksi secara nyata.", "Preseden metodologis untuk audit dataset IDS."],
     ["Arp dkk. (2022); Kapoor & Narayanan (2023)", "Katalog kesalahan ML: kebocoran data, label tidak akurat, "
      "korelasi semu.", "Kerangka untuk mengelompokkan temuan."],
     ["Sommer & Paxson (2010); Apruzzese dkk. (2023)", "Jarak antara skor laboratorium dan pemakaian IDS di lapangan.",
      "Dasar uji lintas base station dan metrik operasional."]],
    [1.55, 2.6, 2.35], size=9)
FIG("fig_gap", "Matriks celah penelitian. Penilaian hanya berdasarkan bagian publikasi yang diperiksa; tanda "
    "\"tidak terlihat\" bukan bukti bahwa aspek itu tidak dikerjakan")

H2("2.1 Dasar Teori")
P("Subbab ini menjelaskan konsep yang dipakai untuk membaca hasil: posisi IDS dalam keamanan 5G, cara Argus membentuk "
  "record, jenis kebocoran yang relevan, model berbasis pohon, dan metrik evaluasi.")
H3("2.1.1 IDS dalam Jaringan 5G")
P("5G-NIDD direkam pada arsitektur *Non-Standalone* (NSA) opsi 3a, yaitu radio 5G yang masih ditopang inti jaringan "
  "4G, dengan server target di *Multi-access Edge Computing* (MEC). Serangan yang direkam adalah DoS dan *port scan* "
  "yang melewati jaringan 5G, bukan serangan terhadap protokol 5G. Istilah yang tepat karena itu adalah IDS untuk "
  "trafik yang melintasi jaringan 5G. Dalam kerangka FCAPS, IDS termasuk fungsi manajemen keamanan sekaligus "
  "manajemen gangguan (International Telecommunication Union, 2000).")
H3("2.1.2 Flow dan Record Argus")
P("Argus mengubah paket menjadi record *flow*, yaitu ringkasan komunikasi antar-*endpoint* dengan atribut seperti "
  "durasi, jumlah paket dan byte per arah, TTL, status TCP, dan laju (OpenArgus, t.t.). Ada satu detail yang sering "
  "terlewat. Argus menulis record Start ketika flow dimulai, lalu record Status secara berkala selama flow masih aktif, "
  "sehingga satu flow panjang muncul sebagai banyak baris. Jika baris-baris itu dibagi acak, potongan flow yang sama "
  "bisa berada di data latih dan data tes sekaligus ({fig:fig_argus}).")
FIG("fig_argus", "Satu flow menghasilkan beberapa record Argus. Pembagian acak menyebar record itu ke data latih dan "
    "tes, sedangkan pembagian per flow menjaga semuanya di satu sisi")
H3("2.1.3 Kebocoran Data dan Shortcut Learning")
P("Kebocoran data terjadi ketika informasi yang tidak tersedia saat model dipakai ikut memengaruhi pelatihan atau "
  "evaluasi (Kaufman dkk., 2012). Pada dataset IDS bentuknya bisa berupa penanda urutan berkas, sampel yang sama di "
  "data latih dan tes, atau artefak lingkungan uji. *Shortcut learning* adalah sisi lain dari masalah yang sama: model "
  "menemukan aturan sederhana yang berhasil pada data uji standar, lalu gagal ketika kondisi bergeser (Geirhos dkk., "
  "2020). Flood dkk. (2024) menyebut gejala ini *design smell* pada dataset NIDS, misalnya trafik normal yang kurang "
  "beragam dan label yang ditentukan dari alamat IP.")
H3("2.1.4 Label Bertentangan dan Batas Akurasi")
P("Jika pola fitur yang sama muncul dengan label berbeda, model yang hanya melihat fitur itu tidak mungkin menebak "
  "semuanya dengan benar. Batas atas akurasinya dihitung dengan {eq:eq_ceiling}, dengan *N* jumlah baris dan "
  "*n*~p,c~ jumlah baris berpola *p* dan berkelas *c*. Label yang salah juga diketahui dapat mengacaukan peringkat "
  "model pada *benchmark* (Northcutt dkk., 2021).")
EQ("eq_ceiling")
H3("2.1.5 Model Berbasis Pohon")
P("Decision Tree membagi ruang fitur secara rekursif dengan memilih pemisah yang paling menurunkan ketidakmurnian "
  "Gini pada {eq:eq_gini} (Breiman dkk., 1984). Random Forest merata-ratakan banyak pohon yang dilatih pada sampel "
  "bootstrap dan subset fitur acak sehingga variansnya lebih kecil (Breiman, 2001). XGBoost membangun pohon secara "
  "berurutan untuk meminimalkan fungsi rugi beregularisasi pada {eq:eq_xgb}, dengan *T* jumlah daun dan *w* bobot daun "
  "(Chen & Guestrin, 2016). Ketiganya dipilih karena model pohon masih menjadi pembanding terkuat untuk data tabular "
  "(Grinsztajn dkk., 2022). Model yang lebih dalam pun tidak akan menolong di sini, karena batas pada {eq:eq_ceiling} "
  "berlaku untuk model apa saja.")
EQ("eq_gini")
EQ("eq_xgb")
H3("2.1.6 Unit dan Skema Evaluasi")
P("Pembagian acak per baris mengasumsikan setiap baris independen, dan asumsi ini runtuh bila banyak baris berasal "
  "dari flow yang sama. *Group k-fold* memastikan satu kelompok (pola atau flow) hanya berada di satu *fold*. Uji lintas "
  "domain, di sini lintas base station, mendekati situasi ketika model dilatih di satu lokasi lalu dipasang di lokasi "
  "lain. Sommer dan Paxson (2010) serta Apruzzese dkk. (2023) menilai evaluasi semacam ini paling dekat dengan nilai "
  "praktis sebuah IDS. Kritik McHugh (2000) terhadap evaluasi DARPA 1998/1999 dan survei Ring dkk. (2019) juga "
  "menunjukkan bahwa cara dataset dibuat ikut menentukan seberapa jauh hasil evaluasi IDS dapat dipercaya.")
H3("2.1.7 Metrik Evaluasi")
P("Kelas yang sangat timpang membuat akurasi tidak layak menjadi metrik utama. Precision dan recall per kelas dihitung "
  "dengan {eq:eq_prec_rec}, lalu digabung menjadi macro-F1 pada {eq:eq_f1} yang memberi bobot sama untuk setiap kelas. "
  "Dari sisi operasi ada dua angka yang lebih penting: FPR, yaitu bagian Benign yang dianggap serangan, dan *detection "
  "rate* (DR), yaitu bagian serangan yang dikenali sebagai serangan apa pun ({eq:eq_fpr_dr}). SYN Flood yang dikira "
  "SYN Scan menurunkan recall SYN Flood, tetapi tetap terhitung terdeteksi. MCC pada {eq:eq_mcc} dipakai sebagai "
  "pelengkap untuk data tidak seimbang (Chicco & Jurman, 2020).")
EQ("eq_prec_rec")
EQ("eq_f1")
EQ("eq_fpr_dr")
EQ("eq_mcc")
H3("2.1.8 Base Rate dan Kelelahan Alarm")
P("Axelsson (2000) menunjukkan bahwa karena trafik normal jauh lebih banyak daripada serangan, FPR yang tampak kecil "
  "tetap bisa menghasilkan alarm palsu dalam jumlah yang membuat analis kewalahan. Penelitian ini menerjemahkan FPR "
  "menjadi alarm palsu per jam dengan {eq:eq_alarm}, memakai 196.208 record Benign data bersih yang terekam dalam "
  "sekitar 8 jam.")
EQ("eq_alarm")

# ================================================================== III. METHODS
H1("III. Methods")
P("Bab ini terdiri dari dua bagian. Subbab 3.1 menjelaskan data, mulai dari testbed sampai verifikasi berkas, dan "
  "subbab 3.2 menjelaskan alur audit serta rancangan eksperimen.")
H2("3.1 Material")
P("Data penelitian adalah 5G-NIDD yang direkam di 5G Test Network (5GTN), University of Oulu, Finlandia, pada 26 dan "
  "29 Agustus 2022 selama sekitar 8 jam (Samarakoon dkk., 2022a). Topologinya ditunjukkan pada {fig:fig_testbed}. Dua "
  "penyerang Raspberry Pi 4 terhubung lewat modem 5G Huawei ke dua base station Nokia Flexi Zone Indoor Pico, yang "
  "disebut BS1 dan BS2. Semua serangan menuju satu server Ubuntu di MEC, sedangkan trafik Benign (HTTP, HTTPS, SSH, "
  "SFTP) berasal dari perangkat pengguna biasa. Trafik direkam di kedua base station.")
FIG("fig_testbed", "Topologi pengambilan data 5G-NIDD dan jalur terbentuknya grup A (direkonstruksi dari Samarakoon "
    "dkk., 2022a, dan hasil audit)", width=5.8)
P("Rekaman PCAP diolah seperti pada {fig:fig_datapipe}. Lapisan GTP-U dibuang dengan TraceWrangler, Argus membentuk "
  "record flow, lalu record diberi label dan digabung menjadi Combined.csv berukuran 1.215.890 baris × 52 kolom. "
  "Penelitian ini memakai berkas resmi BTS1_BTS2_fields_preserved.csv yang barisnya identik 1:1 dengan Combined.csv "
  "dan memiliki 61 kolom mentah tambahan seperti IP, port, StartTime, dan IP-ID. Kolom tambahan itu hanya dipakai untuk "
  "audit dan pengelompokan flow, tidak pernah sebagai fitur.")
FIG("fig_datapipe", "Alur pembentukan berkas resmi 5G-NIDD dari PCAP sampai Combined.csv")
P("Data berisi sembilan kelas, yaitu Benign dan delapan serangan dari tiga *tool* ({tab:tab_attacks}). Distribusinya "
  "sangat timpang ({fig:fig_classdist}); Benign 414 kali lebih banyak daripada ICMP Flood. Dari 52 kolom, satu adalah "
  "indeks, tiga adalah label, dan 48 adalah atribut Argus. Setelah Seq dan Offset dikeluarkan tersisa 46 fitur, yang "
  "pengelompokannya ada pada {tab:tab_features}.")
TAB("tab_attacks", "Kelas trafik, tool, dan cara kerja serangan pada 5G-NIDD",
    ["Kelas", "Tool", "Cara kerja singkat", "Record"],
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
H3("3.1.1 Verifikasi Berkas")
P("Paket resmi diunduh dari Etsin (Samarakoon dkk., 2022b; lisensi CC BY 4.0) pada 30 November sampai 1 Desember "
  "2026, dan setiap berkas dicocokkan dengan SHA-256 dari metadata repositori ({tab:tab_sha}). Hash Combined.csv resmi "
  "sama persis dengan salinan Kaggle yang banyak dipakai dan dengan hash yang dicantumkan Abraheem dkk. (2026). "
  "Kesamaan hash hanya membuktikan bahwa isi berkasnya sama. Kebenaran labelnya tetap harus diaudit.")
TAB("tab_sha", "Verifikasi berkas resmi",
    ["Berkas", "Ukuran", "SHA-256"],
    [["Combined.csv", "1.215.890 × 52", AD.SHA["Combined.csv"]],
     ["BTS1_BTS2_fields_preserved.csv", "1.215.890 × 113", AD.SHA["BTS1_BTS2_fields_preserved.csv"]]],
    [2.1, 1.1, 3.3], size=8)

H2("3.2 Methodology")
P("Alur penelitian ditunjukkan pada {fig:fig_flowchart}. Tiga langkah pertama memastikan data dapat dipercaya, dua "
  "langkah berikutnya menyusun desain eksperimen, langkah 6 sampai 8 melatih model, dan dua langkah terakhir "
  "mengevaluasi serta menafsirkan hasil.")
FIG("fig_flowchart", "Flowchart penelitian", width=4.6)
H3("3.2.1 Audit Forensik")
P("Audit dikerjakan dengan lima skrip terpisah yang lognya disimpan. Langkah pertama menelusuri struktur berkas. "
  "Nomor indeks yang kembali ke nol menandai pergantian base station, dan Offset yang turun menandai pergantian blok "
  "sesi; jumlah baris dan Benign tiap blok lalu dicocokkan dengan 20 berkas CSV per serangan. Langkah kedua mencari "
  "pasangan record yang identik pada 44 fitur secara berurutan antara blok UDP Flood BS1 dan BS2, kemudian "
  "membandingkan kolom mentahnya (waktu, IP, port, IP-ID). Langkah ketiga menghitung batas akurasi {eq:eq_ceiling}. "
  "Langkah keempat mengukur struktur record (Start, Status, Shutdown) dan jumlah flow 5-tuple unik per kelas. Langkah "
  "terakhir memeriksa sebaran TTL dan respons server target.")
H3("3.2.2 Versi Data")
P("Lima versi data disusun sebelum pelatihan dan berlaku sama untuk semua model ({fig:fig_versions}). Versi B adalah "
  "data utama. Di versi ini hanya record Benign BS1 yang tujuannya server target 10.41.150.68 yang dibuang, tepat "
  "281.529 baris, dan aturannya ditetapkan dari kecocokan paket, bukan dari kesalahan model. Versi C menghapus record "
  "yang pola 46 fitur dan labelnya berulang. S1 dan S2 adalah uji sensitivitas. S1 mempertahankan grup A tetapi "
  "memberinya label UDP Flood, yang benar secara semantik dari sudut pandang BS1, sedangkan S2 membuang grup A beserta "
  "pasangannya.")
FIG("fig_versions", "Lima versi data dan aturan pembentukannya", width=5.8)
H3("3.2.3 Kelompok Fitur")
P("Enam kelompok fitur dipakai untuk mengisolasi sumber informasi tertentu ({tab:tab_featsets}). Kelompok utamanya "
  "F2 (46 fitur). F0 mengukur kebocoran secara langsung, F3 mengukur ketergantungan pada TTL dan hop, sedangkan Fsrc "
  "dan Fdst memisahkan informasi dari arah sumber dan arah tujuan.")
TAB("tab_featsets", "Kelompok fitur",
    ["Kode", "Isi", "Jumlah", "Tujuan"],
    [["F0", "Seq + Offset (juga Seq saja, Offset saja)", "2", "Mengukur kebocoran posisi (E1)"],
     ["F1", "Semua atribut Argus", "48", "Efek Seq/Offset pada uji antar-BS (E4)"],
     ["F2", "F1 tanpa Seq dan Offset", "46", "Kelompok fitur utama"],
     ["F3", "F2 tanpa sTtl, dTtl, sHops, dHops", "42", "Efek TTL dan hop (E5)"],
     ["Fsrc", "Proto dan fitur arah sumber (berawalan s atau Src)", "14", "Informasi dari penyerang (E10)"],
     ["Fdst", "Fitur arah tujuan (berawalan d atau Dst, serta SynAck)", "14", "Sidik jari server target (E10)"]],
    [0.6, 2.9, 0.7, 2.3], align=["c", "l", "c", "l"])
H3("3.2.4 Skema Pembagian Data")
P("Enam skema pembagian dipakai ({fig:fig_splits}). P1 adalah pembagian acak terstratifikasi 85:15 yang lazim dipakai "
  "penelitian lain. P2-pola dan P2-flow memakai StratifiedGroupKFold lima *fold* dengan kelompok berupa pola 46 fitur "
  "atau flow 5-tuple (IP sumber, IP tujuan, port sumber, port tujuan, protokol). P3a melatih di BS1 dan menguji di "
  "seluruh BS2, sedangkan P3b sebaliknya. P4 adalah bagian data tes P3 yang pola 46 fiturnya tidak pernah muncul di "
  "data latih. ICMP Flood hanya punya satu flow per base station sehingga tidak dapat dievaluasi dengan P2-flow; "
  "macro-F1 karena itu dilaporkan dengan dan tanpa ICMP Flood.")
FIG("fig_splits", "Enam skema pembagian data. Warna menunjukkan data latih atau tes, simbol menunjukkan identitas flow", width=5.6)
H3("3.2.5 Preprocessing")
P("Semua parameter preprocessing dipelajari dari data latih saja. Fitur kategori (Proto, State, Cause, sDSb, dDSb) "
  "di-*encode* dengan *one-hot*, dan kategori baru di data tes diabaikan. Nilai numerik kosong diisi -1 dan diberi "
  "kolom penanda kosong, sebab kekosongan itu sendiri informatif, misalnya ketika tujuan tidak merespons. SMOTE tidak "
  "dipakai karena dapat menciptakan kombinasi fitur jaringan yang tidak realistis dan tidak menambah keragaman flow.")
H3("3.2.6 Model dan Tuning")
P("Empat model dilatih: tebakan mayoritas sebagai batas bawah, Decision Tree, Random Forest, dan XGBoost "
  "(Pedregosa dkk., 2011; Chen & Guestrin, 2016). Ruang pencarian *hyperparameter* ada pada {tab:tab_grid}. *Tuning* "
  "memakai sampel data latih sampai 150.000 baris yang divalidasi dengan satu pembagian StratifiedGroupKFold per flow, "
  "dengan kriteria macro-F1. Setelan terbaik dipilih terpisah untuk setiap kombinasi model, versi data, skenario, "
  "target, dan kelompok fitur, lalu dipakai ulang untuk semua *seed* atau *fold*. Data tes tidak pernah dipakai untuk "
  "memilih setelan.")
TAB("tab_grid", "Ruang pencarian hyperparameter",
    ["Model", "Hyperparameter", "Strategi"],
    [["Decision Tree", "max_depth {10, 20, tanpa batas}; min_samples_leaf {1, 5, 20}", "Grid penuh (9)"],
     ["Random Forest", "n_estimators 100; max_depth {20, tanpa batas}; min_samples_leaf {1, 5}", "Grid penuh (4)"],
     ["XGBoost", "n_estimators {100, 300}; max_depth {4, 6, 8}; learning_rate {0,05; 0,1; 0,2}; subsample {0,8; "
      "1,0}; tree_method hist", "Random search 8 dari 36"],
     ["Mayoritas", "-", "Selalu memilih kelas terbanyak"]],
    [1.3, 3.8, 1.4], size=9)
H3("3.2.7 Matriks Eksperimen")
P("Enam eksperimen inti dijalankan ({tab:tab_matrix}). Run yang identik antar-eksperimen hanya dijalankan sekali lalu "
  "dipakai bersama. P1 dan P3 diulang dengan tiga *seed* (0, 1, 2), sedangkan P2 memakai lima *fold*. Pada P3 data "
  "tesnya tetap, sehingga simpangan baku hanya mencerminkan variasi pelatihan, bukan variasi antar-base-station.")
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
H3("3.2.8 Metrik per Flow dan Protokol Statistik")
P("Selain metrik per baris, prediksi digabung per flow dengan suara terbanyak ({eq:eq_flowvote}), lalu macro-F1, FPR, "
  "dan DR dihitung pada tingkat flow karena cara ini lebih dekat dengan cara analis melihat alarm. Hasil dilaporkan "
  "sebagai rata-rata ± simpangan baku. Uji McNemar per baris tidak dipakai karena baris dari flow yang sama tidak "
  "independen.")
EQ("eq_flowvote")
H3("3.2.9 Lingkungan Komputasi")
P("Audit dijalankan di Windows 11 dengan Python 3.13.7, pandas 2.3.2, NumPy 2.2.6, scikit-learn 1.7.1, dan XGBoost "
  "3.0.5. Eksperimen inti dijalankan di Kaggle Notebook dengan akselerator GPU untuk XGBoost (tree_method hist, device "
  "cuda) dan batas waktu 10,5 jam. Notebook memeriksa SHA-256 berkas, mencocokkan angka kunci audit dengan "
  "*assertion*, dan menyimpan setiap run ke results.jsonl sehingga bisa dilanjutkan bila terputus. Run final "
  "memakai GPU NVIDIA Tesla T4 dan 4 vCPU dengan Python 3.13.16, pandas 2.3.3, NumPy 2.1.3, scikit-learn 1.6.1, dan "
  "XGBoost 3.4.1. Sebanyak 243 run unik (127 XGBoost, 81 Decision Tree, 24 Random Forest, dan 11 tebakan mayoritas) "
  "selesai dalam 2,39 jam tanpa satu pun run yang dilewati, dan angka kunci audit di notebook (jumlah grup A, 20 blok, "
  "batas akurasi) sama dengan hasil audit lokal.")

# ================================================================== IV. RESULT
H1("IV. Result")
P("Hasil disajikan dalam dua bagian. Subbab 4.1 memuat temuan audit data yang menjadi dasar desain eksperimen, dan "
  "subbab 4.2 sampai 4.7 memuat hasil keenam eksperimen.")
H2("4.1 Hasil Audit Data")
H3("4.1.1 Dua Puluh Blok Sesi")
P("Nomor indeks kembali ke nol tepat satu kali dan Offset turun tepat 19 kali, sehingga data terbagi menjadi dua "
  "segmen dan 20 blok. Jumlah baris dan jumlah Benign setiap blok sama persis dengan 20 berkas CSV per serangan resmi, "
  "jadi segmen pertama terbukti BS1 dan segmen kedua BS2. {fig:fig_blocks} memperlihatkan susunannya. Setiap blok "
  "hanya berisi satu jenis serangan dan satu tool, ditambah satu sesi SSH berisi Benign di setiap base station. Blok "
  "5 (UDP Flood BS1) mencolok: isinya 291.906 Benign, padahal blok sejenis di BS2 hanya berisi 4.668.")
FIG("fig_blocks", "Susunan 20 blok sesi pada Combined.csv. Blok 5 memuat 281.529 record Benign yang ternyata salinan "
    "UDP Flood BS2 (grup A)", width=5.6)
P("Satu blok sama dengan satu sesi serangan, sehingga posisi record di dalam berkas sudah membawa informasi tentang "
  "labelnya. Itulah alasan Seq dan Offset, yang mencatat urutan dan posisi byte record, diperlakukan sebagai penanda "
  "posisi dan tidak dipakai sebagai fitur.")
H3("4.1.2 Salinan Lintas Base Station")
P("Pencocokan berurutan menemukan 281.529 pasangan antara record Benign di blok 5 dan seluruh UDP Flood di blok 15, "
  "dan 281.528 di antaranya identik pada semua 46 fitur. Kolom mentah memberi bukti yang lebih kuat "
  "({fig:fig_copy}a): StartTime, LastTime, IP, port sumber acak (65.508 nilai berbeda), dan IP-ID sama 100% secara "
  "berurutan. Kesamaan waktu, port acak, dan IP-ID pada ratusan ribu baris tidak mungkin kebetulan. Paket yang sama "
  "persis terekam di kedua base station, dan yang berbeda hanya kolom pembukuan (Rank, Seq, Offset, IdleTime).")
FIG("fig_copy", "Bukti salinan grup A: (a) kesamaan kolom secara berurutan; (b) mekanisme yang membuat paket "
    "serangan diberi label Benign di BS1", width=6.0)
P("IP sumber grup A adalah 10.155.15.7, yaitu penyerang UDP Flood BS2, sedangkan penyerang BS1 memakai 10.155.15.4. "
  "Dari sini aturan pelabelan dataset dapat direkonstruksi: sebuah flow diberi label serangan bila sumbernya IP "
  "penyerang base station tersebut dan tujuannya server target ({fig:fig_copy}b). Flood BS2 yang terekam di BS1 "
  "berasal dari IP yang bukan penyerang BS1, sehingga diberi label Benign. Duplikasinya satu arah. Flood BS1 tidak "
  "muncul di data BS2, dan di luar grup A tidak ada satu pun flow Benign yang menuju server target. Audit juga "
  "menemukan bahwa setiap sesi serangan hanya memakai satu IP sumber, sehingga opsi *--rand-source* yang disebut paper "
  "asli tidak terlihat pada data. Mekanisme teknis mengapa capture BS1 berisi trafik BS2 belum dapat dipastikan tanpa "
  "PCAP.")
H3("4.1.3 Batas Akurasi")
P("Pada data asli, 632.382 record (52,01%) memiliki pola 46 fitur yang juga muncul dengan label lain, dan semuanya "
  "record UDP. Akibatnya, model apa pun yang hanya memakai 46 fitur tidak dapat melampaui akurasi 76,85%, baik untuk "
  "target biner maupun 9 kelas ({fig:fig_ceiling}). Setelah grup A dibuang, batasnya naik menjadi 100% untuk biner dan "
  "99,9996% untuk 9 kelas, dengan hanya 9 record yang masih bertentangan (4 SYN Scan, 3 TCP Connect Scan, 2 UDP Scan). "
  "Angka 76,85% ini menjelaskan mengapa Abraheem dkk. (2026) memperoleh akurasi sekitar 71% setelah Seq dan Offset "
  "dibuang. Model mereka tertahan oleh batas yang berasal dari label, bukan dari fitur.")
FIG("fig_ceiling", "Akurasi maksimum yang dapat dicapai dengan 46 fitur sebelum dan sesudah grup A dibuang", width=5.6)
H3("4.1.4 Struktur Record dan Sampel Efektif")
P("Data B terdiri dari 513.198 record Status (54,9%), 420.461 record Start, dan 702 record Shutdown. Pada pembagian "
  "acak 70:30, 88,26% baris tes berbagi flow 5-tuple dengan data latih ({fig:fig_flowshare}). Untuk kelas flood dan "
  "Benign proporsinya 92,6% sampai 100%, sedangkan untuk ketiga jenis *port scan* kurang dari 1% karena setiap probe "
  "membuka flow baru.")
FIG("fig_flowshare", "Porsi baris tes pembagian acak yang flow-nya juga ada di data latih, per kelas", width=5.6)
P("Jumlah baris juga menyesatkan sebagai ukuran sampel ({fig:fig_effective}). ICMP Flood memiliki 1.155 record, "
  "tetapi hanya dua flow, yaitu satu sesi ping per base station. Recall ICMP Flood pada pembagian acak karena itu "
  "hanya mengukur kemampuan mengenali potongan lain dari sesi yang sama. Benign pun kurang beragam dibanding kesan "
  "yang diberikan jumlah barisnya: 57% record Benign di setiap base station berasal dari satu aliran UDP bertujuan "
  "server MEC (71.075 record di BS1 dan 40.547 di BS2), berupa satu paket 74 byte tanpa port.")
FIG("fig_effective", "Jumlah record dibandingkan jumlah flow 5-tuple unik per kelas pada data B (skala logaritmik)", width=5.6)
H3("4.1.5 TTL dan SYN Flood")
P("Sebaran TTL SYN Flood berbeda antar-base-station. Di BS1, 2.866 record SYN Flood ber-sTtl 64 dan 5 record "
  "ber-sTtl 255, sedangkan di BS2 seluruh 4.929 record ber-sTtl 63. Sebaliknya, seluruh 15.529 record BS2 dengan sTtl "
  "64 atau 255 berlabel Benign. Semua SYN Flood BS1, termasuk yang ber-TTL 64 dan 255, berasal dari satu IP penyerang "
  "menuju server target, jadi labelnya benar. Uji pendahuluan XGBoost 9 kelas yang dilatih di BS2 dan diuji di BS1 "
  "memperlihatkan akibatnya ({fig:fig_synttl}). Dengan 46 fitur, 2.871 SYN Flood lolos sebagai Benign dan recall SYN "
  "Flood hanya 11,2%. Tanpa TTL dan hop, tidak ada SYN Flood ber-TTL 64/255 yang lolos dan recall naik menjadi 71,1%. "
  "Sisa kesalahannya adalah 1.385 SYN Flood berstatus REQ yang dikira *port scan*, salah jenis tetapi tetap terdeteksi. "
  "Ketiga *seed* memberi hasil yang identik.")
FIG("fig_synttl", "Prediksi untuk 4.792 SYN Flood BS1 oleh XGBoost 9 kelas yang dilatih di BS2, dengan dan tanpa "
    "fitur TTL/hop (uji pendahuluan, data B)", width=6.0)
P("TTL juga punya manfaat. Tanpa empat fitur TTL dan hop, 97,35% record UDP Scan memiliki pola yang sama dengan UDP "
  "Flood, dan batas akurasi 9 kelas pada data bersih turun menjadi 98,339%. Efek TTL dengan demikian bergantung pada "
  "kelas dan arah pengujian, dan eksperimen E5 mengujinya secara formal.")
H3("4.1.6 Sidik Jari Server Target")
P("Server target tidak pernah menerima Benign selain grup A, sehingga fitur arah tujuan berpotensi menjadi sidik "
  "jari server. Contohnya, flow TCP menuju target selalu memiliki dTtl 59 (222.247 flow) atau kosong (41.506), "
  "sedangkan flow TCP lain memiliki dTtl 117, 64, 63, atau kosong. Uji pendahuluan pada {fig:fig_srcdst} justru "
  "menunjukkan bahwa model dengan 14 fitur sisi tujuan saja gagal: sekitar 74% Benign dikira serangan, karena banyak "
  "flow Benign dan serangan sama-sama tidak mendapat respons dari tujuan. Model dengan 14 fitur sisi sumber hampir "
  "menyamai 46 fitur. Dugaan \"jalan pintas server target\" tidak didukung pada uji awal ini, dan eksperimen E10 "
  "mengulanginya dengan *tuning* serta tiga *seed*.")
FIG("fig_srcdst", "Uji pendahuluan fitur sisi sumber vs sisi tujuan (XGBoost 9 kelas, data B, satu seed, tanpa "
    "tuning)", width=5.8)

H2("4.2 E1: Kebocoran Penanda Posisi")
if KAGGLE_NOTE:
    P(KAGGLE_NOTE, indent=False)
P("Decision Tree yang hanya diberi Seq dan Offset, tanpa satu pun fitur perilaku trafik, mencapai akurasi "
  f"{V(E1_9, 'acc')} dan macro-F1 {V(E1_9, 'macro_f1', 'f4')} untuk 9 kelas, serta akurasi {V(E1_BIN, 'acc')} "
  "untuk target biner ({tab:tab_e1}, {fig:fig_e1}). Akurasi 9 kelas itu sekitar 21 poin persentase di atas batas "
  "76,85% yang dapat dicapai 46 fitur trafik pada data yang sama, dan sedikit di atas angka uji awal (97,99%). Dua "
  "kolom pembukuan dengan demikian membawa informasi label yang tidak dimiliki seluruh fitur perilaku. Informasi itu "
  f"baru muncul ketika keduanya digabung. Seq saja hanya memberi akurasi {V(C('A', 'Seq', 'P1', 'dt'), 'acc')} dan "
  f"Offset saja {V(C('A', 'Offset', 'P1', 'dt'), 'acc')}. Seq mencatat urutan record di dalam blok, sedangkan Offset "
  "mencatat posisi byte record di berkas, sehingga pasangan keduanya praktis menunjuk blok sesi tempat record "
  "berada. Satu blok sama dengan satu jenis serangan.")
P(f"Bagian yang gagal juga informatif. Recall ICMP Flood hanya {V(E1_9, 'rec_ICMPFlood')} dan FPR "
  f"{V(E1_9, 'fpr')}. ICMP Flood adalah kelas terkecil, sedangkan Benign ada di semua blok karena setiap sesi "
  "serangan juga merekam trafik pengguna. Penanda posisi karena itu paling kuat untuk kelas serangan yang memenuhi "
  "satu blok sendiri, dan paling lemah untuk kelas yang bercampur dengan kelas lain.")
TAB("tab_e1", "Hasil E1: Decision Tree pada data A, pembagian acak (rata-rata ± sd, 3 seed)",
    ["Fitur", "Target", "Akurasi", "Macro-F1", "FPR (%)"],
    [[lab, tl, T(("A", f, "P1", "dt", tg), "acc"), T(("A", f, "P1", "dt", tg), "macro_f1"),
      T(("A", f, "P1", "dt", tg), "fpr", "pct")]
     for f, lab in (("Seq", "Seq saja"), ("Offset", "Offset saja"), ("F0", "Seq + Offset"))
     for tg, tl in (("9c", "9 kelas"), ("bin", "biner"))],
    [1.4, 1.0, 1.4, 1.4, 1.3], align=["l", "l", "c", "c", "c"])
FIG("fig_e1", "Akurasi dan macro-F1 model yang hanya memakai penanda posisi")

H2("4.3 E3: Unit Evaluasi")
P(f"Pada data asli, XGBoost dengan 46 fitur dan pembagian acak memperoleh akurasi {V(A_P1, 'acc')}, macro-F1 "
  f"{V(A_P1, 'macro_f1', 'f4')}, dan FPR {V(A_P1, 'fpr')}. Akurasi itu sudah {CEIL_SHARE(A_P1)} dari batas "
  "teoretis 76,85%, sehingga model tidak mungkin diperbaiki lagi tanpa memperbaiki labelnya. FPR yang tinggi "
  "berasal dari grup A. Paket yang berlabel Benign di BS1 dan UDP Flood di BS2 memiliki fitur yang sama, sehingga "
  f"model harus mengorbankan salah satunya. Pada data B, ketiga angka itu menjadi {V(B_P1, 'acc')}, "
  f"{V(B_P1, 'macro_f1', 'f4')}, dan {V(B_P1, 'fpr')} ({{tab:tab_e3}}, {{fig:fig_e3}}). Membuang 23% baris yang "
  "labelnya bertentangan menghapus hampir seluruh kesalahan.")
P("Pergantian unit evaluasi dari baris ke flow memberi hasil yang lebih bernuansa daripada dugaan awal. Pada data B, "
  f"macro-F1 XGBoost {DELTA(B_P1, B_FLOW, 'macro_f1')} menjadi {V(B_FLOW, 'macro_f1', 'f4')} dengan simpangan baku "
  "besar, tetapi hampir seluruh penurunan itu berasal dari satu *fold*. ICMP Flood hanya terdiri dari dua flow, dan "
  "StratifiedGroupKFold menempatkan keduanya di *fold* tes yang sama. Model pada *fold* itu tidak pernah melihat ICMP "
  "Flood saat latih, sehingga recall kelas ini 0%. Tanpa ICMP Flood, macro-F1 hanya bergeser dari "
  f"{V(B_P1, 'macro_f1_noICMP', 'f4')} ke {V(B_FLOW, 'macro_f1_noICMP', 'f4')}. Record dari flow yang tidak pernah "
  "dilihat ternyata tetap mudah dikenali, karena record dalam satu sesi *flood* atau *scan* sangat seragam. Jadi "
  "88,26% flow bersama tidak banyak menaikkan skor per baris. Yang disembunyikannya adalah fakta bahwa beberapa kelas "
  "hanya diwakili satu atau dua sesi.")
P(f"Data C memberi pola serupa, dengan macro-F1 XGBoost {V(C('C', 'F2', 'P1'), 'macro_f1', 'f4')} pada pembagian "
  f"acak dan {V(C('C', 'F2', 'P2flow'), 'macro_f1', 'f4')} per flow. Skornya sedikit di bawah data B karena recall "
  f"UDP Scan turun ke sekitar {V(C('C', 'F2', 'P1'), 'rec_UDPScan')} setelah deduplikasi. Pembagian per pola "
  "(P2-pola) memberi skor yang hampir sama dengan pembagian acak. Record berpola sama memang terkumpul di satu sisi, "
  "tetapi potongan lain dari flow yang sama dengan pola berbeda masih tersebar. Pada data A, FPR XGBoost antar-*fold* "
  f"P2-pola sangat bervariasi ({T(C('A', 'F2', 'P2pola'), 'fpr', 'pct')}%), tergantung *fold* mana yang menerima "
  "grup A.")
TAB("tab_e3", "Hasil E3: 46 fitur, target 9 kelas (rata-rata ± sd; P1 3 seed, P2 5 fold)",
    ["Data", "Pembagian", "Model", "Macro-F1", "Macro-F1 tanpa ICMP", "FPR (%)", "Macro-F1 per flow"],
    [[d, {"P1": "Acak", "P2pola": "Per pola", "P2flow": "Per flow"}[s], {"dt": "DT", "xgb": "XGB"}[m],
      T((d, "F2", s, m, "9c"), "macro_f1"), T((d, "F2", s, m, "9c"), "macro_f1_noICMP"),
      T((d, "F2", s, m, "9c"), "fpr", "pct"), T((d, "F2", s, m, "9c"), "flow_macro_f1")]
     for d in "ABC" for s in ("P1", "P2pola", "P2flow") for m in ("dt", "xgb")],
    [0.45, 0.75, 0.5, 1.2, 1.2, 1.15, 1.25], size=8, align=["c", "l", "c", "c", "c", "c", "c"])
FIG("fig_e3", "Macro-F1 9 kelas menurut versi data dan unit evaluasi (46 fitur). Belah ketupat kosong: XGBoost "
    "tanpa ICMP Flood; angka di kanan: XGBoost dengan dan tanpa ICMP Flood")

H2("4.4 E4: Uji Antar-Base-Station")
P("Pada data asli, label grup A merusak uji antar-BS dari dua arah. Arah BS2→BS1 menghasilkan FPR XGBoost "
  f"{V(A_P3B, 'fpr')}, sama dengan porsi grup A di antara Benign BS1 (281.529 ÷ 406.959 = 69,18%). Model yang "
  "dilatih dengan benar di BS2 menyebut paket itu UDP Flood, sedangkan label BS1 menghitungnya sebagai alarm palsu. "
  f"Arah sebaliknya lebih buruk: recall UDP Flood BS1→BS2 adalah {V(A_P3A, 'rec_UDPFlood')} untuk ketiga model, "
  "karena di BS1 paket yang sama diajarkan sebagai Benign. Data A karena itu tidak dapat dipakai untuk menilai "
  "generalisasi lokasi.")
P(f"Pada data B, macro-F1 XGBoost adalah {V(B_P3A, 'macro_f1', 'f4')} untuk BS1→BS2 dan "
  f"{V(B_P3B, 'macro_f1', 'f4')} untuk BS2→BS1, dengan DR {V(B_P3A, 'det_rate')} dan {V(B_P3B, 'det_rate')} "
  f"({{tab:tab_e4}}, {{fig:fig_e4}}). Semua model jauh di atas tebakan mayoritas "
  f"({V(C('B', 'F2', 'P3b', 'majority'), 'macro_f1', 'f4')}), dan FPR semua model di bawah 0,5%. Penurunan terpusat "
  f"pada arah BS2→BS1. Sebanyak {V(B_P3B, 'p4_frac')} baris tes arah ini memiliki pola yang tidak pernah dilihat "
  f"model (P4), dan macro-F1 XGBoost pada bagian itu {V(B_P3B, 'p4_macro_f1', 'f4')}. Uji lintas lokasi dengan "
  "demikian sungguh menguji generalisasi, bukan pengenalan ulang pola lama.")
TAB("tab_e4", "Hasil E4: target 9 kelas, rata-rata ± sd 3 seed (P4 = baris tes dengan pola baru)",
    ["Data", "Arah", "Fitur", "Model", "Macro-F1", "FPR (%)", "DR (%)", "Macro-F1 P4"],
    [[d, {"P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s], f,
      {"majority": "Mayoritas", "dt": "DT", "rf": "RF", "xgb": "XGB"}[m],
      T((d, f, s, m, "9c"), "macro_f1"), T((d, f, s, m, "9c"), "fpr", "pct"),
      T((d, f, s, m, "9c"), "det_rate", "pct"), T((d, f, s, m, "9c"), "p4_macro_f1")]
     for d in "AB" for s in ("P3a", "P3b")
     for f, m in (("F2", "majority"), ("F2", "dt"), ("F2", "rf"), ("F2", "xgb"), ("F1", "xgb"))],
    [0.45, 0.8, 0.45, 0.85, 1.05, 1.05, 1.05, 0.95], size=7.5, align=["c", "l", "c", "l", "c", "c", "c", "c"])
FIG("fig_e4", "Uji antar-base-station dua arah: (a) macro-F1 dan (b) FPR Benign untuk tebakan mayoritas, tiga model "
    "dengan 46 fitur, dan XGBoost dengan Seq/Offset (rata-rata 3 seed)")
P("Temuan yang paling tidak terduga adalah peringkat model ({fig:fig_rankflip}). Pada arah BS1→BS2, Random Forest "
  f"({V(RF_P3A, 'macro_f1', 'f4')}) dan XGBoost ({V(B_P3A, 'macro_f1', 'f4')}) unggul atas Decision Tree "
  f"({V(DT_P3A, 'macro_f1', 'f4')}). Pada arah BS2→BS1 urutannya terbalik: Decision Tree "
  f"{V(DT_P3B, 'macro_f1', 'f4')}, Random Forest {V(RF_P3B, 'macro_f1', 'f4')}, dan XGBoost "
  f"{V(B_P3B, 'macro_f1', 'f4')}. Selisih ini hampir seluruhnya berasal dari SYN Flood. Decision Tree dan Random "
  f"Forest masih mendeteksi {V(DT_P3B, 'det_SYNFlood')} dan {V(RF_P3B, 'det_SYNFlood')} SYN Flood BS1 sebagai "
  f"serangan, sedangkan XGBoost hanya {V(B_P3B, 'det_SYNFlood')}.")
FIG("fig_rankflip", "Peringkat model pada dua arah uji antar-BS (data B, 46 fitur, 9 kelas): (a) macro-F1 dan "
    "peringkatnya; (b) SYN Flood BS1 yang terdeteksi dan yang dikenali dengan benar pada arah BS2→BS1")
P("Menambahkan Seq dan Offset (F1) tidak membantu, bahkan merugikan di lokasi baru ({fig:fig_seqoffset}). Pada arah "
  f"BS2→BS1, macro-F1 XGBoost {DELTA(B_P3B, C('B', 'F1', 'P3b'), 'macro_f1')} dan Decision Tree "
  f"{DELTA(DT_P3B, C('B', 'F1', 'P3b', 'dt'), 'macro_f1')}, sedangkan pada arah BS1→BS2 perubahannya di bawah 0,3 "
  "poin persentase. Posisi record memiliki arti lain di base station lain, sehingga aturan yang dipelajari dari "
  "posisi tidak terbawa.")
FIG("fig_seqoffset", "Pengaruh menambahkan Seq dan Offset (48 fitur) dibandingkan 46 fitur pada uji antar-BS "
    "(data B, 9 kelas, rata-rata 3 seed)", width=6.0)
P("Matriks konfusi XGBoost pada data B ({fig:fig_cm}) dan peta recall per kelas ({fig:fig_recall_heat}) "
  f"memperlihatkan kelas yang menanggung penurunan. Recall SYN Flood pada arah BS2→BS1 adalah "
  f"{V(B_P3B, 'rec_SYNFlood')}, dibandingkan {V(B_P1, 'rec_SYNFlood')} pada pembagian acak, sedangkan recall UDP Scan "
  f"tetap {V(B_P3B, 'rec_UDPScan')}. Dari 4.792 SYN Flood BS1, 2.820 diprediksi Benign, 1.328 dikira TCP Connect "
  "Scan, dan hanya 644 dikenali dengan benar (seed 0). Angka ini sejalan dengan audit pada subbab 4.1.5. Di BS2, "
  "sTtl 64 dan 255 hanya dimiliki Benign, sehingga model belajar bahwa nilai itu berarti trafik normal. Kesalahan "
  "lain jauh lebih kecil, misalnya 921 sampai 1.207 Slowrate DoS yang dikira HTTP Flood; kedua jenis serangan ini "
  "sama-sama menyasar server web lewat HTTP. Satu-satunya sel lain yang runtuh di {fig:fig_recall_heat} adalah ICMP "
  "Flood per flow, yang sudah dijelaskan pada subbab 4.3.")
FIG("fig_cm", "Matriks konfusi XGBoost 9 kelas, data B, 46 fitur, seed 0. Kotak merah: SYN Flood BS1 yang lolos "
    "sebagai Benign")
FIG("fig_recall_heat", "Recall per kelas XGBoost 9 kelas (data B, 46 fitur) pada empat skema pembagian. Kotak merah: recall di "
    "bawah 50%", width=4.9)

H2("4.5 E5: Pengaruh TTL dan Hop")
P(f"Pada model biner arah BS2→BS1, porsi SYN Flood yang terdeteksi naik dari {V(BIN_F2_P3B, 'det_SYNFlood')} "
  f"dengan 46 fitur menjadi {V(BIN_F3_P3B, 'det_SYNFlood')} tanpa TTL dan hop, dan FPR ikut turun dari "
  f"{V(BIN_F2_P3B, 'fpr')} menjadi {V(BIN_F3_P3B, 'fpr')} ({{tab:tab_e5}}, {{fig:fig_e5}}). Membuang empat fitur itu "
  "memperbaiki deteksi tanpa menambah alarm palsu. Pada arah BS1→BS2, kedua versi mendeteksi seluruh SYN Flood. "
  "{fig:fig_synflow} memperlihatkan nasib setiap kelompok record. Dengan TTL, hampir seluruh 2.866 record RST "
  "ber-TTL 64 berakhir sebagai Benign. Tanpa TTL, 2.856 di antaranya dikenali sebagai SYN Flood, dan record "
  "berstatus REQ berpindah dari TCP Connect Scan ke SYN Scan, kelas yang perilakunya lebih dekat.")
P(f"Harga yang dibayar terlihat pada model 9 kelas. Recall UDP Scan arah BS1→BS2 "
  f"{DELTA(C('B', 'F2', 'P3a'), F3_P3A, 'rec_UDPScan')} ketika TTL dan hop dibuang, dari "
  f"{V(C('B', 'F2', 'P3a'), 'rec_UDPScan')} menjadi {V(F3_P3A, 'rec_UDPScan')}, dan macro-F1 9 kelas arah BS2→BS1 "
  f"turun dari {V(B_P3B, 'macro_f1', 'f4')} ke {V(F3_P3B, 'macro_f1', 'f4')}. Tanpa TTL, record UDP Scan hampir "
  "tidak dapat dibedakan dari UDP Flood, sesuai temuan audit bahwa 97,35% polanya sama. Hipotesis H4 didukung: TTL "
  "meloloskan SYN Flood pada tahap deteksi, tetapi dibutuhkan untuk menamai UDP Scan.")
TAB("tab_e5", "Hasil E5: XGBoost, data B (rata-rata ± sd, 3 seed)",
    ["Target", "Arah", "Fitur", "Macro-F1", "FPR (%)", "DR (%)", "SYN Flood terdeteksi (%)", "Recall UDP Scan (%)"],
    [[{"9c": "9 kelas", "bin": "Biner"}[tg], {"P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s], f,
      T(("B", f, s, "xgb", tg), "macro_f1"), T(("B", f, s, "xgb", tg), "fpr", "pct"),
      T(("B", f, s, "xgb", tg), "det_rate", "pct"), T(("B", f, s, "xgb", tg), "det_SYNFlood", "pct"),
      T(("B", f, s, "xgb", tg), "rec_UDPScan", "pct") if tg == "9c" else "-"]
     for tg in ("bin", "9c") for s in ("P3a", "P3b") for f in ("F2", "F3")],
    [0.6, 0.75, 0.45, 1.0, 0.95, 0.95, 0.95, 0.85], size=7.5, align=["l", "l", "c", "c", "c", "c", "c", "c"])
FIG("fig_e5", "Dua efek TTL: deteksi SYN Flood (model biner) dan recall UDP Scan (model 9 kelas)")
FIG("fig_synflow", "Nasib 4.792 SYN Flood BS1 per kelompok State dan sTtl, dengan dan tanpa fitur TTL/hop "
    "(XGBoost 9 kelas, latih BS2, uji BS1, seed 0). Lebar pita sebanding dengan jumlah record")

H2("4.6 E10: Sisi Sumber vs Sisi Tujuan")
P(f"Dengan *tuning* dan tiga *seed*, model Fsrc memperoleh macro-F1 {V(C('B', 'Fsrc', 'P3b'), 'macro_f1', 'f4')} "
  f"pada arah BS2→BS1, sedikit di atas F2 ({V(B_P3B, 'macro_f1', 'f4')}), dan "
  f"{V(C('B', 'Fsrc', 'P1'), 'macro_f1', 'f4')} pada pembagian acak. Model Fdst gagal di semua skema, dengan FPR "
  f"{V(C('B', 'Fdst', 'P1'), 'fpr')} pada pembagian acak dan {V(C('B', 'Fdst', 'P3b'), 'fpr')} pada arah BS2→BS1 "
  "({tab:tab_e10}, {fig:fig_e10}). Hasil final ini mengonfirmasi uji pendahuluan. Banyak flow Benign dan serangan "
  "sama-sama tidak mendapat respons dari tujuan, sehingga sisi tujuan tidak cukup untuk memisahkan keduanya. Skor "
  "tinggi tidak terutama berasal dari sidik jari server target, dan H6 didukung. Sisi sumber juga mewarisi kelemahan "
  f"TTL: recall SYN Flood model Fsrc arah BS2→BS1 hanya {V(C('B', 'Fsrc', 'P3b'), 'rec_SYNFlood')}, karena sTtl "
  "termasuk fitur sisi sumber.")
TAB("tab_e10", "Hasil E10: XGBoost 9 kelas, data B (rata-rata ± sd, 3 seed)",
    ["Fitur", "Pembagian", "Macro-F1", "FPR (%)", "DR (%)", "Recall SYN Flood (%)"],
    [[f, {"P1": "Acak", "P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s], T(("B", f, s, "xgb", "9c"), "macro_f1"),
      T(("B", f, s, "xgb", "9c"), "fpr", "pct"), T(("B", f, s, "xgb", "9c"), "det_rate", "pct"),
      T(("B", f, s, "xgb", "9c"), "rec_SYNFlood", "pct")]
     for f in ("F2", "Fsrc", "Fdst") for s in ("P1", "P3a", "P3b")],
    [0.7, 0.95, 1.25, 1.2, 1.2, 1.2], size=8.5, align=["l", "l", "c", "c", "c", "c"])
FIG("fig_e10", "Macro-F1 dan FPR untuk fitur sisi sumber dan sisi tujuan")

H2("4.7 E8: Sensitivitas Label")
P("Ketika grup A dipertahankan tetapi diberi label UDP Flood (S1), macro-F1 XGBoost adalah "
  f"{V(C('S1', 'F2', 'P1'), 'macro_f1', 'f4')} (acak), {V(C('S1', 'F2', 'P2flow'), 'macro_f1', 'f4')} (per flow), "
  f"dan {V(C('S1', 'F2', 'P3b'), 'macro_f1', 'f4')} (BS2→BS1), hampir sama dengan data B ({{tab:tab_e8}}, "
  "{fig:fig_e8}). Selisih pada pembagian per flow kembali berasal dari ICMP Flood. Tanpa kelas itu, macro-F1 per flow "
  f"untuk B, S1, dan S2 adalah {V(B_FLOW, 'macro_f1_noICMP', 'f4')}, "
  f"{V(C('S1', 'F2', 'P2flow'), 'macro_f1_noICMP', 'f4')}, dan {V(C('S2', 'F2', 'P2flow'), 'macro_f1_noICMP', 'f4')}. "
  f"Satu-satunya angka yang menyimpang adalah S2 arah BS2→BS1 ({V(C('S2', 'F2', 'P3b'), 'macro_f1', 'f4')}). "
  "Penyimpangan ini sudah diperkirakan. S2 membuang seluruh UDP Flood BS2, sehingga model yang dilatih di BS2 tidak "
  "pernah melihat UDP Flood dan tidak dapat mengenalinya di BS1. Pada semua metrik yang dapat dibandingkan, "
  "kesimpulan penelitian tidak bergantung pada cara menangani salinan, dan H7 didukung.")
TAB("tab_e8", "Hasil E8: macro-F1 XGBoost 9 kelas, 46 fitur (rata-rata ± sd)",
    ["Pembagian", "B (utama)", "S1 (relabel)", "S2 (ketat)"],
    [[{"P1": "Acak", "P2flow": "Per flow", "P3a": "BS1→BS2", "P3b": "BS2→BS1"}[s]] +
     [T((d, "F2", s, "xgb", "9c"), "macro_f1") for d in ("B", "S1", "S2")]
     for s in ("P1", "P2flow", "P3a", "P3b")],
    [1.3, 1.7, 1.7, 1.7], align=["l", "c", "c", "c"])
FIG("fig_e8", "Macro-F1 pada tiga cara menangani salinan grup A", width=5.2)

# ================================================================== V. DISCUSSION
H1("V. Discussion")
H2("5.1 Anatomi Skor yang Menyesatkan")
P("Bila hasil penelitian ini disusun berurutan, angka 99% pada 5G-NIDD ternyata tersusun dari beberapa lapis "
  "({fig:fig_journey}). Pada data asli, Seq dan Offset membantu model membedakan record yang fiturnya identik tetapi "
  "labelnya berlawanan, karena record-record itu berada di blok yang berbeda. Begitu kedua kolom dibuang, konflik "
  "label langsung muncul sebagai batas 76,85%. Penurunan akurasi yang dilaporkan Abraheem dkk. (2026) dengan demikian "
  "lebih tepat dibaca sebagai terbukanya masalah label yang selama ini tertutup penanda posisi. Setelah label "
  "diperbaiki, skor kembali mendekati sempurna pada pembagian acak, padahal sebagian skor itu masih berasal dari "
  "potongan flow yang sama di data latih dan tes. Lapis terakhir baru terlihat pada uji lintas base station, ketika "
  "perbedaan TTL antar-lokasi membuat satu jenis serangan lolos. "
  f"Dalam angka, dua kolom pembukuan memberi akurasi {V(E1_9, 'acc')}. Tanpa keduanya akurasi jatuh ke "
  f"{V(A_P1, 'acc')}, tepat di bawah batas label. Perbaikan label menaikkannya ke {V(B_P1, 'acc')}, dan uji "
  f"BS2→BS1 menurunkan macro-F1 dari {V(B_P1, 'macro_f1', 'f4')} ke {V(B_P3B, 'macro_f1', 'f4')}. Lapis pertama dan "
  "ketiga mengubah skor tanpa mengubah apa yang dipelajari model. Lapis kedua dan keempat menunjuk perbaikan yang "
  "nyata, yaitu label yang benar dan fitur yang tidak bergantung pada lokasi.")
FIG("fig_journey", "Perjalanan skor dari data asli dengan penanda posisi sampai uji lintas base station. Setiap "
    "perpindahan tahap mengupas satu lapis sumber skor", width=5.3)
P("Temuan ini sejalan dengan pengalaman pada CICIDS2017 (Engelen dkk., 2021; Lanvin dkk., 2023): dataset IDS perlu "
  "diaudit sebelum algoritmanya dibandingkan. Selisih antar-model dalam orde 0,1 poin persentase, yang sering menjadi "
  "klaim utama paper IDS, jauh lebih kecil daripada pengaruh cara data dibagi.")
H2("5.2 Status Hipotesis")
P("{fig:fig_scorecard} menyusun temuan menjadi kerangka audit lima lapis. Setiap lapis berisi satu pertanyaan yang "
  "dapat diajukan pada dataset IDS apa pun, eksperimen yang menjawabnya, dan bukti kuncinya. {tab:tab_hyp} merinci "
  "status ketujuh hipotesis. Enam hipotesis didukung. H5 hanya didukung sebagian, karena pembagian per flow tidak "
  "banyak menurunkan skor per baris, tetapi mengungkap kelas yang hanya diwakili satu atau dua sesi.")
FIG("fig_scorecard", "Kerangka audit lima lapis untuk skor IDS, beserta pertanyaan, eksperimen, bukti final, dan "
    "statusnya", width=5.4)
TAB("tab_hyp", "Status hipotesis penelitian",
    ["Kode", "Hipotesis", "Bukti", "Status"],
    [["H1", "Seq/Offset saja dapat menebak sebagian besar label",
      f"E1: akurasi 9 kelas {V(E1_9, 'acc')} dari dua kolom", "Didukung"],
     ["H2", "Label bertentangan membatasi skor tanpa Seq/Offset",
      f"Audit: batas 76,85%; E3: akurasi XGBoost data A {V(A_P1, 'acc')}, data B {V(B_P1, 'acc')}", "Didukung"],
     ["H3", "Performa turun antar-BS dan bergantung arah",
      f"E4: macro-F1 XGBoost {V(B_P1, 'macro_f1', 'f4')} (acak), {V(B_P3A, 'macro_f1', 'f4')} dan "
      f"{V(B_P3B, 'macro_f1', 'f4')} (antar-BS); peringkat model terbalik", "Didukung"],
     ["H4", "TTL meloloskan SYN Flood tetapi membantu UDP Scan",
      f"E5: SYN Flood terdeteksi {V(BIN_F2_P3B, 'det_SYNFlood')} → {V(BIN_F3_P3B, 'det_SYNFlood')}; recall UDP Scan "
      f"{V(C('B', 'F2', 'P3a'), 'rec_UDPScan')} → {V(F3_P3A, 'rec_UDPScan')}", "Didukung"],
     ["H5", "Pembagian acak menaikkan skor lewat flow bersama",
      f"E3: tanpa ICMP {V(B_P1, 'macro_f1_noICMP', 'f4')} → {V(B_FLOW, 'macro_f1_noICMP', 'f4')}; ICMP Flood hanya "
      "2 flow", "Sebagian"],
     ["H6", "Model tidak bertumpu pada sidik jari server target",
      f"E10: Fsrc {V(C('B', 'Fsrc', 'P3b'), 'macro_f1', 'f4')} vs F2 {V(B_P3B, 'macro_f1', 'f4')}; FPR Fdst "
      f"{V(C('B', 'Fdst', 'P3b'), 'fpr')}", "Didukung"],
     ["H7", "Kesimpulan tidak bergantung cara menangani salinan",
      "E8: B, S1, dan S2 sejalan; S2 arah BS2→BS1 tidak sebanding karena UDP Flood BS2 terbuang", "Didukung"]],
    [0.5, 2.2, 2.75, 1.05], size=8.5, align=["c", "l", "l", "l"])
H2("5.3 Model Terbaik Bergantung pada Cara Uji")
P("Banyak paper IDS menjadikan perbandingan algoritma sebagai kontribusi utama. Hasil E4 menunjukkan bahwa "
  "perbandingan semacam itu rapuh. Pada pembagian acak, Decision Tree dan XGBoost hanya berselisih "
  f"{DPP(DT_P1, B_P1)} poin persentase ({V(DT_P1, 'macro_f1', 'f4')} vs {V(B_P1, 'macro_f1', 'f4')}). Pada uji "
  f"BS2→BS1, selisih keduanya menjadi {DPP(DT_P3B, B_P3B)} poin dan urutannya berbalik ({{fig:fig_rankflip}}). "
  f"Untuk XGBoost sendiri, perbedaan antara pembagian acak dan uji BS2→BS1 mencapai {DPP(B_P1, B_P3B)} poin, jauh "
  "lebih besar daripada selisih antar-model pada satu skema uji. Model yang paling kuat menyesuaikan diri dengan "
  "data latih justru paling banyak menyerap ciri lokasi. Di BS2, sTtl 64 hanya dimiliki Benign, dan XGBoost "
  "menerapkan aturan itu secara konsisten pada SYN Flood BS1. Decision Tree dan Random Forest tetap mendeteksi "
  "hampir semua SYN Flood, sehingga aturan TTL bukan satu-satunya jalur yang mereka pelajari.")
P("Biaya komputasi ikut mendukung model yang sederhana. Pada uji BS2→BS1, Decision Tree dilatih dalam "
  f"{RUN(DT_P3B, 'fit_s')} detik dan memprediksi {RUN(DT_P3B, 'pred_us_per_row')} mikrodetik per record. Random "
  f"Forest membutuhkan {RUN(RF_P3B, 'fit_s')} detik dan {RUN(RF_P3B, 'pred_us_per_row')} mikrodetik, sedangkan "
  f"XGBoost dengan GPU {RUN(B_P3B, 'fit_s')} detik dan {RUN(B_P3B, 'pred_us_per_row')} mikrodetik. Bagi operator, "
  "model yang murah dan stabil lintas lokasi lebih bernilai daripada keunggulan 0,1 poin pada pembagian acak. "
  "Pemilihan model karena itu sebaiknya dilakukan dengan uji lintas lokasi, bukan dengan papan peringkat pembagian "
  "acak.")
H2("5.4 Komparasi dengan Penelitian Terdahulu")
P("Paper asli 5G-NIDD melaporkan 99,95% (biner) dan 99,48% (multikelas) dengan pembagian acak dan fitur yang "
  "mencakup Seq dan Offset (Samarakoon dkk., 2022a). Hasil E1 menunjukkan bahwa dua fitur ini saja sudah memberi "
  f"akurasi {V(E1_9, 'acc')}, sehingga angka tersebut tidak dapat dibaca sebagai kemampuan mendeteksi perilaku "
  "serangan. Abraheem dkk. (2026) sudah membuang kedua kolom, tetapi masih memakai pembagian acak dan target biner; "
  "audit ini melengkapi penjelasannya dengan batas akurasi dan bukti salinan. "
  f"Pada data yang sama, XGBoost 46 fitur kami berhenti di akurasi {V(A_P1, 'acc')}, selaras dengan angka mereka "
  "dan tepat di bawah batas 76,85%. Repositori trungdatrung (2026) "
  "melaporkan jumlah salinan yang sama dan menguji arah BS1→BS2. Penelitian ini membuktikan ulang salinan itu dari "
  "berkas resmi dan menambahkan arah BS2→BS1, arah yang justru memperlihatkan kelemahan TTL. Bouke dan Abdullah (2024) "
  "menekankan rancangan bebas kebocoran, tetapi kebocoran lewat flow bersama tidak tercegah hanya dengan memisahkan "
  "preprocessing dari data tes. Pencegahannya harus dilakukan pada tahap pembagian data.")
H2("5.5 Implikasi untuk Manajemen Jaringan")
P("Dalam kerangka FCAPS, hasil ini menyentuh beberapa fungsi sekaligus ({tab:tab_fcaps}). Bagi manajemen keamanan, "
  "detection rate rata-rata tidak cukup, karena satu jenis serangan bisa lolos hampir seluruhnya sementara rata-rata "
  "tetap di atas 99%. Bagi manajemen kinerja, FPR perlu diterjemahkan menjadi beban kerja analis. Bagi manajemen "
  "konfigurasi, model yang dipindahkan ke base station lain sebaiknya diperlakukan sebagai model baru yang perlu "
  "divalidasi ulang.")
TAB("tab_fcaps", "Implikasi temuan pada fungsi manajemen jaringan (FCAPS)",
    ["Fungsi", "Temuan terkait", "Tindakan yang disarankan"],
    [["Fault", "Flood dan scan mengganggu layanan MEC", "Hubungkan alarm IDS dengan pemantauan ketersediaan layanan"],
     ["Configuration", "TTL dan respons server berbeda antar-BS", "Validasi lokal setiap kali model dipasang di BS baru"],
     ["Accounting", "Satu aliran UDP mendominasi 57% Benign", "Buat profil trafik normal per lokasi sebelum pelatihan"],
     ["Performance", "FPR kecil tetap menghasilkan banyak alarm", "Laporkan alarm palsu per jam, bukan hanya FPR"],
     ["Security", "2.871 SYN Flood lolos pada satu arah uji", "Laporkan recall setiap jenis serangan"]],
    [1.1, 2.7, 2.7], size=9)
P("{fig:fig_alarms} menerjemahkan FPR menjadi alarm palsu per jam pada laju 24.526 record Benign per jam di data B. "
  "FPR 0,1% sudah berarti sekitar 25 alarm palsu setiap jam, dan FPR 1% sekitar 245. Pada tingkat itu analis biasanya "
  "mulai mengabaikan alarm (Axelsson, 2000). "
  f"Pada eksperimen ini, model biner BS2→BS1 dengan 46 fitur memiliki FPR {V(BIN_F2_P3B, 'fpr')}, dan tanpa TTL/hop "
  f"{V(BIN_F3_P3B, 'fpr')}, setara dengan sekitar {ALARM(BIN_F2_P3B)} dan {ALARM(BIN_F3_P3B)} alarm palsu per jam. "
  "Keduanya masih di bawah ambang kelelahan alarm, tetapi bebannya tidak sebanding. Versi dengan TTL membuat alarm "
  "palsu hampir dua kali lebih banyak dan sekaligus meloloskan 2.871 SYN Flood ke dalam trafik normal. Versi tanpa "
  "TTL hanya meloloskan 2. Bagi analis, pilihan empat fitur ini menentukan apakah sebuah serangan pernah muncul di "
  "layar.")
FIG("fig_alarms", "Terjemahan FPR per record menjadi alarm palsu per jam pada laju trafik Benign data B", width=5.6)
P("{fig:fig_reliability} merangkum risiko per jenis serangan dalam matriks dua kali dua. Sumbu mendatar adalah "
  "keragaman bukti, yaitu jumlah flow unik yang mewakili sebuah kelas. Sumbu tegak adalah kegagalan terburuk ketika "
  "model dipindah ke base station lain. Tujuh kelas berada di kuadran andal. SYN Flood adalah satu-satunya kelas yang "
  "rapuh lintas lokasi walaupun diwakili ribuan flow. ICMP Flood tampak andal, tetapi hanya diwakili dua flow, "
  "sehingga recall-nya lebih tepat dibaca sebagai hasil satu pengamatan. Bagi manajemen keamanan, kelas di kuadran "
  "rapuh membutuhkan aturan tambahan atau validasi lokal, sedangkan kelas di kuadran bukti tipis membutuhkan data "
  "baru, bukan model baru.")
FIG("fig_reliability", "Matriks keandalan deteksi per kelas: keragaman bukti (flow unik) terhadap kegagalan terburuk "
    "lintas base station (XGBoost 9 kelas, data B, 46 fitur). Luas lingkaran sebanding dengan jumlah record",
    width=6.0)
P("Temuan TTL mengarah pada desain dua tahap ({fig:fig_twostage}). Tahap pertama adalah detektor biner tanpa TTL dan "
  "hop, sehingga SYN Flood dengan TTL yang tidak biasa tidak lolos. Tahap kedua menamai jenis serangan dengan fitur "
  "lengkap, karena TTL membantu memisahkan UDP Scan dari UDP Flood. Prediksi kemudian digabung per flow sebelum "
  "menjadi alarm. Kedua tahap sudah diuji secara terpisah. Detektor biner tanpa TTL/hop mendeteksi "
  f"{V(BIN_F3_P3B, 'det_SYNFlood')} SYN Flood dengan FPR {V(BIN_F3_P3B, 'fpr')} pada arah BS2→BS1, dan model 9 "
  f"kelas dengan TTL mengenali {V(C('B', 'F2', 'P3a'), 'rec_UDPScan')} UDP Scan pada arah BS1→BS2. Gabungan "
  "keduanya sebagai satu pipeline belum diuji dan menjadi langkah lanjutan.")
FIG("fig_twostage", "Usulan IDS dua tahap untuk operasi jaringan, dengan bukti terukur untuk setiap tahap")
H2("5.6 Rekomendasi bagi Pengguna dan Pembuat Dataset")
P("Enam langkah pada {fig:fig_checklist} dapat dipakai siapa pun yang mengevaluasi IDS pada dataset flow. Untuk "
  "pembuat dataset ada dua catatan tambahan. Pelabelan berbasis IP dan waktu perlu memperhitungkan paket yang terekam "
  "di lebih dari satu titik capture, dan server target sebaiknya juga menerima trafik normal agar fitur sisi tujuan "
  "tidak berubah menjadi penanda label (Flood dkk., 2024).")
FIG("fig_checklist", "Protokol enam langkah untuk evaluasi IDS berbasis flow yang dapat dipercaya")
H2("5.7 Keterbatasan dan Ancaman Validitas")
OL(["**Dua lokasi saja.** Uji antar-BS hanya mencakup dua base station dengan testbed, target, dan tool yang sama, "
    "sehingga hasilnya belum dapat digeneralisasi ke jaringan operator.",
    "**Mekanisme salinan.** Penyebab teknis capture BS1 berisi trafik BS2 belum diketahui tanpa PCAP atau keterangan "
    "pembuat dataset.",
    "**Sampel efektif kecil.** ICMP Flood hanya dua flow dan Benign didominasi satu aliran. Menambah baris dari "
    "dataset yang sama tidak menyelesaikan masalah ini.",
    "**Pembagian kelompok untuk kelas kecil.** Dengan hanya dua flow, ICMP Flood dapat jatuh seluruhnya di satu "
    "*fold* tes, sehingga recall-nya per flow tidak stabil. Laporan per kelas perlu selalu menyertakan jumlah flow.",
    "**Penyederhanaan tuning.** Tuning dilakukan sekali per konfigurasi pada sampel data latih, Random Forest dibatasi "
    "100 pohon, dan XGBoost memakai 8 dari 36 kombinasi.",
    "**Jenis serangan.** Data hanya berisi DoS dan *port scan*, tanpa serangan terhadap pensinyalan atau inti 5G.",
    "**Informasi waktu.** StartTime hanya menyimpan menit dan detik, sehingga uji berbasis urutan waktu antar-sesi "
    "belum dapat dilakukan."])

# ================================================================== VI. CONCLUSION
H1("VI. Conclusion")
P("Angka 99% pada 5G-NIDD lebih banyak menggambarkan cara data dibagi daripada kemampuan model mendeteksi serangan. "
  f"Untuk RQ1, Seq dan Offset saja memberi akurasi {V(E1_9, 'acc')} pada 9 kelas, sekitar 21 poin di atas batas "
  "fitur trafik, karena satu blok berkas sama dengan satu sesi serangan. Untuk RQ2, 281.529 record Benign di BS1 "
  "terbukti pada tingkat paket sebagai salinan UDP Flood BS2. Salinan itu lahir dari aturan pelabelan berbasis IP "
  "penyerang per base station dan menurunkan batas akurasi data asli menjadi 76,85%; XGBoost berhenti di "
  f"{V(A_P1, 'acc')}. Untuk RQ3, 54,9% record adalah record Status Argus dan 88,26% baris tes acak berbagi flow "
  "dengan data latih. Pengaruhnya pada skor per baris ternyata kecil (macro-F1 tanpa ICMP "
  f"{V(B_P1, 'macro_f1_noICMP', 'f4')} → {V(B_FLOW, 'macro_f1_noICMP', 'f4')}), tetapi pembagian per flow "
  "mengungkap bahwa ICMP Flood hanya diwakili dua sesi. Untuk RQ4, macro-F1 XGBoost turun dari "
  f"{V(B_P1, 'macro_f1', 'f4')} ke {V(B_P3B, 'macro_f1', 'f4')} ketika model dari BS2 diuji di BS1, peringkat model "
  f"terbalik, dan membuang TTL/hop menaikkan deteksi SYN Flood dari {V(BIN_F2_P3B, 'det_SYNFlood')} ke "
  f"{V(BIN_F3_P3B, 'det_SYNFlood')}, walaupun TTL tetap dibutuhkan untuk mengenali UDP Scan. Untuk RQ5, FPR model "
  f"biner setara {ALARM(BIN_F2_P3B)} alarm palsu per jam, dan detection rate di atas 99% dapat menyembunyikan ribuan "
  "SYN Flood yang lolos.")
P("Rekomendasi praktisnya adalah membuang penanda posisi, mengaudit label lintas titik capture, membagi data per "
  "flow, menguji lintas base station dalam dua arah, memilih model berdasarkan uji lintas lokasi, serta melaporkan "
  "recall setiap serangan beserta alarm palsu per "
  "jam. Penelitian lanjutan dapat mengekstraksi ulang fitur dari PCAP untuk menjelaskan mekanisme salinan, menguji "
  "desain dua tahap yang diusulkan, dan melakukan uji lintas dataset dengan testbed 5G lain setelah fiturnya "
  "diekstraksi dengan alat yang sama.")
