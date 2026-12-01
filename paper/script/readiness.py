"""Mesin vonis NIDD Gate (docs/prototype/02_TRD.md §5) diterapkan pada hasil Kaggle.

Dipakai subbab NIDD Gate di paper (gambar fig_readiness dan angka di teks). Aturan dan ambang sama persis
dengan TRD supaya paper dan prototype tidak berbeda. Jalankan `python readiness.py` untuk self-check.
"""
import results as RS

CLASSES = ["HTTPFlood", "SYNFlood", "SYNScan", "SlowrateDoS", "TCPConnectScan", "UDPFlood", "UDPScan"]  # tanpa ICMP
TTL_FREE = {"F3"}                     # satu-satunya kelompok fitur tanpa sTtl, dTtl, sHops, dHops
LEAKY = {"F1"}                        # memuat Seq/Offset
# Flow Benign unik per jam di BS uji, data B (TRD §4, dihitung dari garis waktu 4,38 jam per BS)
FLOWS_PER_HOUR = {1: 1832, 2: 1134}
BUDGET = 10                           # alarm palsu per jam yang sanggup ditangani NOC (default TRD)


def _band(x, ok, warn):
    if x is None:
        return "na"
    return "pass" if x <= ok else "warn" if x <= warn else "fail"


def assess(model, feat, data, train_bs, target="9c", budget=BUDGET):
    cross_scen = "P3a" if train_bs == 1 else "P3b"
    test_bs = 2 if train_bs == 1 else 1
    cfg = (data, feat, cross_scen, model, target)
    cm = RS.mean(*cfg, "macro_f1")
    if cm is None:
        return None
    lab = RS.mean(data, feat, "P1", model, target, "macro_f1")
    flow = RS.mean(*cfg, "flow_macro_f1")
    det = {c: RS.mean(*cfg, f"det_{c}") for c in CLASSES}
    det = {c: v for c, v in det.items() if v is not None}
    gates = {
        "G1": "fail" if feat in LEAKY else "pass",
        "G2": "fail" if data == "A" else "pass",
        "G3": _band(None if flow is None else cm - flow, 0.03, 0.10),
        "G4": _band(None if lab is None else lab - cm, 0.02, 0.08),
        "G5": "pass" if feat in TTL_FREE else ("warn" if min(det.values()) >= 0.90 else "fail"),
    }
    ffpr = RS.mean(*cfg, "flow_fpr")
    alarms = None if (data != "B" or ffpr is None) else ffpr * FLOWS_PER_HOUR[test_bs]
    worst = min(det, key=det.get)
    if ("fail" in gates.values() or det[worst] < 0.50 or (alarms or 0) > 10 * budget):
        verdict = "not_ready"
    elif "warn" in gates.values() or det[worst] < 0.90 or (alarms or 0) > budget:
        verdict = "validate"
    else:
        verdict = "ready"
    caught = sum(det.values()) / len(det) * 10
    return dict(model=model, feat=feat, data=data, train=train_bs, test=test_bs, target=target, lab=lab, cross=cm,
                flow=flow, gates=gates, worst=worst, worst_det=det[worst], alarms=alarms, caught=caught,
                verdict=verdict)


# Konfigurasi yang ditampilkan di paper (semua punya bukti P3a dan P3b)
SHOWN = [("xgb", "F1", "A"), ("xgb", "F2", "A"), ("dt", "F2", "B"), ("rf", "F2", "B"), ("xgb", "F2", "B"),
         ("xgb", "F1", "B"), ("xgb", "F3", "B"), ("xgb", "Fsrc", "B")]


def table():
    return [a for m, f, d in SHOWN for tb in (1, 2) if (a := assess(m, f, d, tb)) is not None]


if __name__ == "__main__":
    a = assess("xgb", "F2", "B", 2)   # contoh wajib TRD §5.2
    assert a["gates"]["G3"] == "warn" and abs((a["cross"] - a["flow"]) - 0.0664) < 5e-4, a
    assert a["gates"]["G4"] == "fail" and abs((a["lab"] - a["cross"]) - 0.0941) < 5e-4, a
    assert a["gates"]["G5"] == "fail" and a["verdict"] == "not_ready", a
    for r in table():
        print(f"{r['model']:>4} {r['feat']:>4} {r['data']} BS{r['train']}->BS{r['test']}  "
              f"{' '.join(r['gates'].values()):<24} worst {r['worst']:<14} {r['worst_det']:.4f}  "
              f"alarm/jam {r['alarms'] if r['alarms'] is None else round(r['alarms'], 1)}  "
              f"caught {r['caught']:.1f}/10  -> {r['verdict']}")
