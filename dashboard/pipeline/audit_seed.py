"""Isi classes, feature_sets, data_versions, audit_findings, pitfalls, protocol_steps, datasheet (05 §2.3 sampai §2.5).
Angka dari audit.json dan run_summary; teks mengikuti 01 §8 dan 04 §6 (tanpa em dash)."""
import json
import sqlite3

from . import paths
from .load import CLASSES, FEATS

LOG = "audit_resmi_5gnidd/log/"
KG = "paper/script/kaggle_results/"

# (label_id, label_en, family, insufficient, note_id, note_en)
_CLS = {
    "Benign": ("Normal", "Benign", "benign", 0, None, None),
    "HTTPFlood": ("HTTP Flood", "HTTP Flood", "dos", 0, None, None),
    "ICMPFlood": ("ICMP Flood", "ICMP Flood", "dos", 1,
                  "Hanya dua flow, satu per BS. Skor kelas ini tidak bisa dipercaya.",
                  "Only two flows, one per BS. Scores for this class are not reliable."),
    "SYNFlood": ("SYN Flood", "SYN Flood", "dos", 0,
                 "Pada XGBoost, kelas ini rentan jalan pintas TTL.",
                 "With XGBoost, this class is prone to a TTL shortcut."),
    "SYNScan": ("SYN Scan", "SYN Scan", "scan", 0, None, None),
    "SlowrateDoS": ("Slow-rate DoS", "Slow-rate DoS", "dos", 0, "Slowloris dan Torshammer.", "Slowloris and Torshammer."),
    "TCPConnectScan": ("TCP Connect Scan", "TCP Connect Scan", "scan", 0, None, None),
    "UDPFlood": ("UDP Flood", "UDP Flood", "dos", 0, None, None),
    "UDPScan": ("UDP Scan", "UDP Scan", "scan", 0, None, None),
}

_FEAT = {
    "F0": ("Hanya penanda posisi (Seq, Offset)", "Position markers only (Seq, Offset)"),
    "Seq": ("Hanya Seq", "Seq only"),
    "Offset": ("Hanya Offset", "Offset only"),
    "F1": ("46 fitur Argus + penanda posisi", "46 Argus features + position markers"),
    "F2": ("46 fitur Argus", "46 Argus features"),
    "F3": ("42 fitur, tanpa TTL dan hop", "42 features, without TTL and hops"),
    "Fsrc": ("14 fitur sisi sumber", "14 source-side features"),
    "Fdst": ("14 fitur sisi tujuan", "14 destination-side features"),
}

# id: (label_id, label_en, note_id, note_en)
_VER = {
    "A": ("Data asli", "Original data", "Semua baris resmi, termasuk 281.529 salinan Benign di BS1.",
          "All official rows, including the 281,529 Benign copies in BS1."),
    "B": ("Salinan dibuang", "Copies removed", "Data utama. Grup A (salinan UDP Flood BS2 di BS1) dibuang; label lain tidak diubah.",
          "Main data. Group A (copies of BS2 UDP Flood inside BS1) is removed; no other label is changed."),
    "C": ("Pola duplikat dibuang", "Duplicate patterns removed", "Data B tanpa baris berpola fitur identik.",
          "Data B without rows that share an identical feature pattern."),
    "S1": ("Uji sensitivitas S1", "Sensitivity test S1", "Grup A diberi label UDP Flood.", "Group A labelled as UDP Flood."),
    "S2": ("Uji sensitivitas S2", "Sensitivity test S2", "Grup A beserta pasangannya dibuang.",
           "Group A and its counterpart are removed."),
}

# (id, title, found, breaks, did, metric_label, metric_unit, gate, source)  tiap teks = (id, en)
_FIND = [
    ("F1", ("Penanda posisi membocorkan label", "Position markers leak the label"),
     ("Seq dan Offset menunjukkan blok berkas, dan satu blok berisi satu jenis serangan.",
      "Seq and Offset show the file block, and each block holds one attack type."),
     ("Skor 99% terlihat bagus, padahal model hanya membaca posisi baris. Konflik label ikut tertutup.",
      "A 99% score looks good, yet the model only reads row position. Label conflicts stay hidden."),
     ("Seq dan Offset dibuang dari semua fitur utama.", "Seq and Offset are removed from every main feature set."),
     ("Akurasi pohon keputusan, hanya Seq dan Offset", "Decision tree accuracy, Seq and Offset only"), "pct", "G1",
     KG + "summary_E1.csv"),
    ("F2", ("281.529 record Benign di BS1 adalah salinan serangan BS2", "281,529 Benign records in BS1 are copies of BS2 attacks"),
     ("Waktu mulai, IP, port sumber, dan IP-ID sama, urut 100%. Bisa jadi pelabelan per titik perekaman memang keputusan desain pembuat dataset.",
      "Start time, IP, source port, and IP-ID match, in order, for 100%. Labelling per capture point may also be a design choice by the dataset authors."),
     ("Akurasi data asli dibatasi 76,85%. Model yang tepat justru kena konflik label.",
      "Accuracy on the original data is capped at 76.85%. A correct model is penalised by the label conflict."),
     ("Salinan dibuang (data B). Label lain tidak diubah.", "Copies removed (data B). No other label is changed."),
     ("Record salinan di BS1", "Copied records in BS1"), "rows", "G2", LOG + "02_cek_segmen_dan_salinan.txt"),
    ("F3", ("Label ditentukan dari IP, bukan dari isi trafik", "The label follows the IP, not the traffic content"),
     ("Label serangan sama dengan flow dari IP penyerang tiap BS ke 10.41.150.68.",
      "An attack label equals a flow from that BS's attacker IP to 10.41.150.68."),
     ("Model bisa belajar alamat, bukan perilaku serangan.", "A model can learn addresses, not attack behaviour."),
     ("IP dan port dikeluarkan dari fitur.", "IPs and ports are excluded from the features."),
     ("Record grup A yang semuanya menuju server target", "Group A records, all to the target server"), "rows", "G2",
     LOG + "05_struktur_flow_dan_ttl.txt §1"),
    ("F4", ("Server target tidak pernah menerima trafik normal", "The target server never receives normal traffic"),
     ("Setelah salinan dibuang, tidak ada trafik Benign menuju server target.",
      "Once copies are removed, no Benign traffic goes to the target server."),
     ("Fitur sisi tujuan saja sudah memisahkan serangan, tetapi alarm palsu melonjak. Fitur sisi sumber pun membawa sidik jari penyerang (H6 sebagian).",
      "Destination-side features alone separate attacks, but false alarms explode. Source-side features also carry attacker fingerprints (H6 partial)."),
     ("Pilot sumber lawan tujuan dijalankan dan dilaporkan sebagai temuan eksploratif.",
      "A source versus destination pilot was run and reported as exploratory."),
     ("Alarm palsu per flow, hanya fitur sisi tujuan, BS2 ke BS1", "False alarms per flow, destination-side features only, BS2 to BS1"),
     "pct", "G4", LOG + "04_pilot_sumber_vs_tujuan.txt"),
    ("F5", ("Satu flow dipecah menjadi banyak baris", "One flow is split into many rows"),
     ("513.198 record berstatus Status. Flow yang sama muncul di data latih dan data tes.",
      "513,198 records have cause Status. The same flow appears in both train and test data."),
     ("Uji acak menilai terlalu tinggi, karena baris tes sudah pernah dilihat model.",
      "A random test overstates the score, since the model already saw the test rows."),
     ("Metrik dilaporkan per flow. Flow 5-tuple masih lebih halus daripada sesi, jadi sesi baru terpisah pada uji antar-BS.",
      "Metrics are reported per flow. A 5-tuple flow is finer than a session, so sessions separate only in the cross-BS test."),
     ("Baris tes acak yang flow-nya ada di data latih", "Random test rows whose flow is in the training data"), "pct", "G3",
     LOG + "05_struktur_flow_dan_ttl.txt §2"),
    ("F6", ("Sampel efektif jauh lebih kecil dari jumlah baris", "Effective sample is far smaller than the row count"),
     ("ICMP Flood hanya dua flow, satu per BS. Sekitar 57% Benign tiap BS berasal dari satu aliran UDP.",
      "ICMP Flood has only two flows, one per BS. About 57% of Benign in each BS comes from one UDP stream."),
     ("Skor ICMP Flood terlihat sempurna tetapi tidak berarti.", "ICMP Flood scores look perfect but mean little."),
     ("Kelas ICMP Flood selalu diberi catatan.", "The ICMP Flood class always carries a note."),
     ("Flow ICMP Flood di seluruh data", "ICMP Flood flows in the whole data"), "flows", "G3",
     LOG + "05_struktur_flow_dan_ttl.txt §2"),
    ("F7", ("Banyak pola fitur yang identik", "Many feature patterns are identical"),
     ("Data B punya 934.361 baris. Setelah duplikat pola dibuang (data C), tinggal 374.947.",
      "Data B has 934,361 rows. After duplicate patterns are removed (data C), 374,947 remain."),
     ("Baris yang sama bisa jatuh di data latih dan data tes sekaligus.", "The same row can land in both train and test data."),
     ("Data C dipakai sebagai uji sensitivitas.", "Data C is used as a sensitivity test."),
     ("Baris data C setelah duplikat pola dibuang", "Data C rows after duplicate patterns are removed"), "rows", "G3",
     KG + "audit.json"),
    ("F8", ("TTL menjadi jalan pintas SYN Flood pada XGBoost", "TTL becomes a SYN Flood shortcut for XGBoost"),
     ("Di BS2 nilai sTtl 64 hanya muncul pada trafik normal. DT dan RF dengan TTL tetap menangkap SYN Flood, dan TTL membantu memisahkan UDP Scan.",
      "In BS2, sTtl 64 appears only in normal traffic. DT and RF with TTL still catch SYN Flood, and TTL helps separate UDP Scan."),
     ("Membuang TTL/hop menaikkan deteksi SYN Flood, tetapi alarm palsu per flow juga naik, dari 0,025% menjadi 0,511%.",
      "Dropping TTL/hops raises SYN Flood detection, but false alarms per flow also rise, from 0.025% to 0.511%."),
     ("Kedua sisi ditampilkan: serangan tertangkap lebih banyak, alarm palsu bertambah.",
      "Both sides are shown: more attacks caught, more false alarms."),
     ("Deteksi SYN Flood XGBoost biner BS2 ke BS1, dengan TTL", "XGBoost binary SYN Flood detection, BS2 to BS1, with TTL"),
     "pct", "G5", KG + "summary_E5.csv"),
]

_PIT = [
    ("P1", "Sampling bias", "Bias sampel", None, "limitation",
     "Dua BS, satu testbed, satu sesi per kelas per BS, ICMP Flood hanya dua flow.",
     "Two BS, one testbed, one session per class per BS, ICMP Flood has only two flows."),
    ("P2", "Label inaccuracy", "Label tidak akurat", "G2", "addressed",
     "Data B membuang salinan grup A.", "Data B removes the group A copies."),
    ("P3", "Data snooping", "Data snooping", "G1", "partial",
     "Seq dan Offset dibuang, uji antar-BS. Tuning dipilih sekali pada seed 0 dan fold 0 lalu dipakai ulang.",
     "Seq and Offset are removed, with a cross-BS test. Tuning was chosen once on seed 0 and fold 0, then reused."),
    ("P4", "Spurious correlations", "Korelasi palsu", "G5", "partial",
     "E5 (TTL, eksploratif, khas XGBoost) dan E10 (sumber lawan tujuan, H6 sebagian).",
     "E5 (TTL, exploratory, specific to XGBoost) and E10 (source versus destination, H6 partial)."),
    ("P5", "Inappropriate performance measures", "Ukuran kinerja kurang tepat", None, "addressed",
     "Alarm palsu per flow per jam, deteksi per jenis, dan metrik per flow.",
     "False alarms per flow per hour, detection per attack type, and per-flow metrics."),
    ("P6", "Lab-only evaluation", "Evaluasi hanya di lab", "G4", "partial",
     "Uji antar-BS dua arah. Belum jaringan operasional, dan NIDD Gate belum diuji pengguna.",
     "Two-way cross-BS test. Not yet an operational network, and NIDD Gate has not been user-tested."),
]

_STEP = [
    (1, ("Verifikasi berkas", "Verify the file"),
     ("Cocokkan SHA-256 dengan repositori resmi. Dilakukan pipeline offline.", "Match the SHA-256 with the official repository. Done by the offline pipeline."), []),
    (2, ("Audit label", "Audit the labels"),
     ("Cek paket yang sama di lebih dari satu titik perekaman.", "Check for the same packets at more than one capture point."), ["G2", "U4"]),
    (3, ("Buang penanda", "Remove markers"),
     ("Buang Seq, Offset, Rank, IdleTime, IP, dan port.", "Remove Seq, Offset, Rank, IdleTime, IPs, and ports."), ["G1", "U2"]),
    (4, ("Bagi per sesi", "Split by session"),
     ("Flow 5-tuple saja belum cukup, karena flow lebih halus daripada sesi.", "A 5-tuple flow alone is not enough, since a flow is finer than a session."), ["G3", "U6"]),
    (5, ("Uji lintas BS, dua arah", "Test across BS, both ways"),
     ("Latih di satu BS, uji di BS lain, lalu balik arah.", "Train on one BS, test on the other, then swap."), ["G4"]),
    (6, ("Laporkan per kelas", "Report per class"),
     ("Recall tiap serangan, alarm palsu, dan alarm palsu per jam. Ini juga dasar KPI Kesiapan.",
      "Recall for each attack, false alarms, and false alarms per hour. This also feeds the Readiness KPIs."), ["G5", "U7"]),
]

_SHEET = [
    ("motivation", "Menilai apakah skor tinggi pada 5G-NIDD layak dipercaya sebelum model dipakai di jaringan nyata.",
     "Judge whether high scores on 5G-NIDD can be trusted before a model is used on a real network."),
    ("composition", "20 blok perekaman dari dua base station (BS1 dan BS2), 1.215.890 baris, sembilan kelas.",
     "20 capture blocks from two base stations (BS1 and BS2), 1,215,890 rows, nine classes."),
    ("collection", "Testbed 5G dengan dua BS, trafik serangan menuju satu server target di MEC. Sumber: DOI 10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361, CC BY 4.0.",
     "A 5G testbed with two BS, attack traffic aimed at one target server in the MEC. Source: DOI 10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361, CC BY 4.0."),
    ("preprocessing", "Seq, Offset, IP, dan port dibuang. Data B membuang 281.529 salinan. Data C membuang pola fitur duplikat.",
     "Seq, Offset, IPs, and ports are removed. Data B removes 281,529 copies. Data C removes duplicate feature patterns."),
    ("uses", "Mengaudit kesiapan model IDS lintas BS. Bukan untuk menyimpulkan perilaku semua jaringan 5G.",
     "Auditing cross-BS readiness of IDS models. Not for drawing conclusions about all 5G networks."),
    ("distribution", "Data mentah tidak dibagikan di repositori ini. Prototipe memakai hasil agregat dan sampel termasking.",
     "Raw data is not shared in this repository. The prototype uses aggregated results and masked samples."),
    ("limitations",
     "1. Dua base station saja. BS lain sekaligus berarti sesi, hari rekam, perangkat penyerang, dan titik perekaman yang berbeda, jadi hasil belum berlaku untuk jaringan operator.\n"
     "2. Mekanisme salinan dan selisih TTL 63 dan 64 belum dapat dipastikan tanpa PCAP atau keterangan pembuat dataset.\n"
     "3. Sampel efektif kecil: ICMP Flood hanya dua flow, dan 57% Benign tiap BS berasal dari satu aliran UDP.\n"
     "4. Tuning disederhanakan: dipilih sekali pada seed 0, Random Forest 100 pohon, XGBoost 8 dari 36 kombinasi.\n"
     "5. Suara terbanyak per flow baru tersedia setelah flow berakhir, dan data hanya berisi DoS dan port scan, tanpa serangan ke pensinyalan atau inti 5G.",
     "1. Two base stations only. A different BS also means a different session, recording day, attacker device, and capture point, so results do not yet apply to operator networks.\n"
     "2. The copy mechanism and the TTL 63 versus 64 gap cannot be confirmed without the PCAP or the dataset authors' notes.\n"
     "3. Small effective sample: ICMP Flood has only two flows, and 57% of Benign in each BS comes from one UDP stream.\n"
     "4. Simplified tuning: chosen once on seed 0, Random Forest limited to 100 trees, XGBoost 8 of 36 combinations.\n"
     "5. The per-flow majority vote is available only after a flow ends, and the data holds only DoS and port scans, with no attacks on signalling or the 5G core."),
]


def _one(con, sql, *a):
    r = con.execute(sql, a).fetchone()
    assert r is not None and r[0] is not None, (sql, a)
    return r


def seed(con: sqlite3.Connection) -> None:
    audit = json.loads((paths.KAGGLE / "audit.json").read_text(encoding="utf8"))

    for i, n in enumerate(CLASSES):
        con.execute("INSERT INTO classes VALUES (?,?,?,?,?,?,?,?)", (i, n, *_CLS[n]))

    for n, feats in FEATS.items():
        con.execute("INSERT INTO feature_sets VALUES (?,?,?,?,?,?,?)",
                    (n, json.dumps(feats), *_FEAT[n], int(bool({"Seq", "Offset"} & set(feats))),
                     int(bool({"sTtl", "dTtl", "sHops", "dHops"} & set(feats))), int(n in ("F1", "F2", "F3", "Fsrc", "Fdst"))))

    for n, (li, le, ni, ne) in _VER.items():
        ceil = audit["ceiling_A_9c"] if n == "A" else audit["ceiling_B_9c"] if n == "B" else None
        con.execute("INSERT INTO data_versions VALUES (?,?,?,?,?,?,?)", (n, audit[f"n_{n}"], li, le, ni, ne, ceil))

    # angka metrik: tetap dari audit.json atau hasil run yang sudah diimpor
    k1, k4, k8 = "A|F0|P1|0|dt|9c", "B|Fdst|P3b|0|xgb|9c", "B|F2|P3b|0|xgb|bin"
    val = {
        "F1": (round(_one(con, "select acc from run_summary where rep0_key=?", k1)[0] * 100, 2), k1),
        "F2": (audit["grupA"], None),
        "F3": (audit["grupA"], None),
        "F4": (round(_one(con, "select fpr from run_summary where rep0_key=?", k4)[0] * 100, 2), k4),
        "F5": (88.26, None),
        "F6": (2, None),
        "F7": (audit["n_C"], None),
        "F8": (round(_one(con, "select c.det from run_summary s join run_summary_class c using(config_key) "
                                 "where s.rep0_key=? and c.cls='SYNFlood'", k8)[0] * 100, 2), k8),
    }
    for i, (fid, ti, fo, br, di, ml, unit, gate, src) in enumerate(_FIND, 1):
        v, rk = val[fid]
        con.execute("INSERT INTO audit_findings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (fid, i, ti[0], ti[1], fo[0], fo[1], br[0], br[1], di[0], di[1], ml[0], ml[1], v, unit, gate, rk, src))
        assert (paths.REPO / src.split(" ")[0]).exists(), src

    for pid, ne, ni, gate, st, noi, noe in _PIT:
        con.execute("INSERT INTO pitfalls VALUES (?,?,?,?,?,?,?,?)",
                    (pid, ne, ni, "Arp et al., USENIX Security 2022", gate, st, noi, noe))

    for n, ti, bo, enf in _STEP:
        con.execute("INSERT INTO protocol_steps VALUES (?,?,?,?,?,?)", (n, ti[0], ti[1], bo[0], bo[1], json.dumps(enf)))

    for i, (sec, bi, be) in enumerate(_SHEET, 1):
        con.execute("INSERT INTO datasheet VALUES (?,?,?,?)", (sec, i, bi, be))
    con.commit()
