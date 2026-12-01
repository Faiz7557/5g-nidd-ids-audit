"""Angka hasil audit data resmi 5G-NIDD yang SUDAH final (bukan hasil Kaggle).

Setiap angka bisa ditelusuri ke log di ../../audit_resmi_5gnidd/log/ atau ke
Audit_Data_Resmi_dan_Pengembangan_Ide_5G-NIDD.md. Jangan mengubah angka di sini
tanpa menjalankan ulang skrip audit.
"""

# 01_audit_combined.txt
N_ROWS = 1_215_890
CLASS_ROWS = {  # Attack Type -> jumlah baris (data A)
    "Benign": 477_737, "UDP Flood": 457_340, "HTTP Flood": 140_812, "Slowrate DoS": 73_124,
    "TCP Connect Scan": 20_052, "SYN Scan": 20_043, "UDP Scan": 15_906, "SYN Flood": 9_721,
    "ICMP Flood": 1_155,
}
CLASS_TOOL = {
    "Benign": "-", "UDP Flood": "Hping3", "HTTP Flood": "Goldeneye", "Slowrate DoS": "Slowloris, Torshammer",
    "TCP Connect Scan": "Nmap", "SYN Scan": "Nmap", "UDP Scan": "Nmap", "SYN Flood": "Hping3",
    "ICMP Flood": "Hping3",
}
BIN = {"Malicious": 738_153, "Benign": 477_737}

# 20 blok: (bs, sesi, baris, benign). Blok 1-10 = BS1, 11-20 = BS2.
BLOCKS = [
    (1, "SYN Scan", 11_450, 1_431), (1, "TCP Connect Scan", 11_645, 1_623), (1, "UDP Scan", 10_043, 2_156),
    (1, "ICMP Flood", 18_279, 17_666), (1, "UDP Flood", 467_717, 291_906), (1, "SYN Flood", 44_636, 39_844),
    (1, "HTTP Flood", 93_803, 17_682), (1, "Slowloris", 31_015, 24_808), (1, "Torshammer", 38_120, 8_235),
    (1, "SSH (Benign)", 1_608, 1_608),
    (2, "SYN Scan", 11_526, 1_502), (2, "TCP Connect Scan", 11_653, 1_623), (2, "UDP Scan", 10_305, 2_286),
    (2, "ICMP Flood", 14_452, 13_910), (2, "UDP Flood", 286_197, 4_668), (2, "SYN Flood", 14_108, 9_179),
    (2, "HTTP Flood", 93_650, 28_959), (2, "Slowloris", 12_656, 5_609), (2, "Torshammer", 31_669, 1_684),
    (2, "SSH (Benign)", 1_358, 1_358),
]
GROUP_A = 281_529          # Benign BS1 = salinan UDP Flood BS2
GROUP_A_IDENTICAL_46 = 281_528
GROUP_A_ROW_RANGE = (232_349, 517_474)

CEILING = {  # (versi, target) -> (akurasi maksimum %, baris bertentangan)
    ("A", "biner"): (76.8458, 632_382), ("A", "9 kelas"): (76.8455, 632_391),
    ("B", "biner"): (100.0, 0), ("B", "9 kelas"): (99.9996, 9),
}
REDUNDANT = {"A": (807_235, 1_215_890), "B": (559_414, 934_361)}
VERSIONS = {"A": 1_215_890, "B": 934_361, "C": 374_947, "S1": 1_215_890, "S2": 652_832}

# 03_audit_csv_mentah.txt: kesamaan berurutan grup A vs UDP Flood BS2 (%)
COPY_EQUALITY = [
    ("StartTime / LastTime", 100.0), ("SrcAddr / DstAddr", 100.0), ("Sport (65.508 nilai)", 100.0),
    ("Dport", 100.0), ("sIpId / dIpId", 100.0), ("44 fitur trafik lain", 100.0),
    ("Cause / State", 99.9996), ("Rank", 0.0), ("Seq / Offset", 0.0), ("IdleTime", 0.0),
]
TARGET_IP = "10.41.150.68"

# 05_struktur_flow_dan_ttl.txt (data B)
CAUSE = {"Status": 513_198, "Start": 420_461, "Shutdown": 702}
FLOW_SHARE_TOTAL = 88.26
FLOW_SHARE = {"ICMP Flood": 100.0, "HTTP Flood": 98.5, "Slowrate DoS": 97.4, "Benign": 95.3, "UDP Flood": 92.6,
              "SYN Flood": 30.7, "SYN Scan": 0.4, "UDP Scan": 0.2, "TCP Connect Scan": 0.1}
# kelas -> (baris BS1, flow BS1, baris BS2, flow BS2, porsi flow terbesar BS1, BS2)
EFFECTIVE = {
    "Benign": (125_430, 8_022, 70_778, 4_969, 0.567, 0.573),
    "HTTP Flood": (76_121, 13_892, 64_691, 13_575, 0.0, 0.0),
    "ICMP Flood": (613, 1, 542, 1, 1.0, 1.0),
    "SYN Flood": (4_792, 2_632, 4_929, 4_924, 0.001, 0.0),
    "SYN Scan": (10_019, 9_995, 10_024, 10_000, 0.0, 0.0),
    "Slowrate DoS": (36_092, 9_879, 37_032, 10_205, 0.0, 0.0),
    "TCP Connect Scan": (10_022, 10_018, 10_030, 10_026, 0.0, 0.0),
    "UDP Flood": (175_811, 65_305, 281_529, 65_508, 0.0, 0.0),
    "UDP Scan": (7_887, 7_877, 8_019, 8_008, 0.001, 0.0),
}
BENIGN_TOP_FLOW = {1: 71_075, 2: 40_547}

# SYN Flood BS1 diuji dengan model XGBoost 9 kelas dilatih di BS2 (data B, 3 seed identik)
# (State, sTtl, jumlah, prediksi 46 fitur, prediksi 42 fitur)
SYN_TTL = [
    ("REQ", 63, 1_385, {"TCP Connect Scan": 1_385}, {"SYN Scan": 1_321, "TCP Connect Scan": 55, "UDP Scan": 6, "Benign": 3}),
    ("RST", 63, 536, {"SYN Flood": 536}, {"SYN Flood": 536}),
    ("RST", 64, 2_866, {"Benign": 2_866}, {"SYN Flood": 2_866}),
    ("RST", 255, 5, {"Benign": 5}, {"SYN Flood": 5}),
]
SYN_RECALL = {"46 fitur (F2)": 11.2, "42 fitur tanpa TTL/hop (F3)": 71.1}
BS2_BENIGN_TTL_64_255 = 15_529

# 04_pilot_sumber_vs_tujuan.txt (uji pendahuluan: XGBoost 9 kelas, data B, 1 seed, tanpa tuning)
PILOT_SRC_DST = {  # fitur -> {skenario: (akurasi %, macro-F1, FPR %, detection %)}
    "46 fitur (F2)": {"Acak": (99.71, 0.9961, 0.0000, 99.9991), "BS1→BS2": (99.64, 0.9944, 0.0593, 100.0),
                      "BS2→BS1": (98.69, 0.8986, 0.0056, 99.0490)},
    "Sisi tujuan (14)": {"Acak": (79.74, 0.6334, 74.62, 100.0), "BS1→BS2": (85.07, 0.6523, 73.63, 100.0),
                         "BS2→BS1": (73.85, 0.6109, 75.48, 100.0)},
    "Sisi sumber (14)": {"Acak": (99.49, 0.9937, 0.0187, 99.9991), "BS1→BS2": (99.41, 0.9906, 0.0777, 99.9885),
                         "BS2→BS1": (98.45, 0.9045, 0.0167, 99.0945)},
}
DTTL_TCP = {"ke target": {"59": 222_247, "kosong": 41_506},
            "bukan ke target": {"kosong": 6_951, "117": 1_828, "64": 1_473, "63": 1_311}}

# Konteks operasional: 196.208 record Benign data B dalam sekitar 8 jam perekaman
BENIGN_B = 196_208
CAPTURE_HOURS = 8
BENIGN_PER_HOUR = BENIGN_B / CAPTURE_HOURS

SHA = {
    "Combined.csv": "fa36f80859585f474504ca69eb951a079b35145537976c86b00aae3aab46ee59",
    "BTS1_BTS2_fields_preserved.csv": "37287d5188006135d9575687439e47148c5b7adb1a139bd7cd37acc11cec1b9d",
}

if __name__ == "__main__":
    assert sum(CLASS_ROWS.values()) == N_ROWS
    assert sum(b[2] for b in BLOCKS) == N_ROWS
    assert sum(b[3] for b in BLOCKS) == CLASS_ROWS["Benign"]
    assert N_ROWS - GROUP_A == VERSIONS["B"]
    assert sum(CAUSE.values()) == VERSIONS["B"]
    assert sum(v[0] + v[2] for v in EFFECTIVE.values()) == VERSIONS["B"]
    assert sum(v[0] + v[2] for k, v in EFFECTIVE.items() if k == "Benign") == BENIGN_B
    assert sum(s[2] for s in SYN_TTL) == EFFECTIVE["SYN Flood"][0]
    print("audit_data OK")
