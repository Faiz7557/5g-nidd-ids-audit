"""Teks dua bahasa untuk mesin readiness (02 5.4). Tanpa I/O."""

VERDICT = {
    "ready": {"id": "Siap", "en": "Ready"},
    "validate": {"id": "Perlu validasi", "en": "Needs validation"},
    "not_ready": {"id": "Tidak siap", "en": "Not ready"},
}
CLASS_LABEL = {
    "HTTPFlood": "HTTP Flood", "ICMPFlood": "ICMP Flood", "SYNFlood": "SYN Flood", "SYNScan": "SYN Scan",
    "SlowrateDoS": "Slow-rate DoS", "TCPConnectScan": "TCP Connect Scan", "UDPFlood": "UDP Flood",
    "UDPScan": "UDP Scan",
}


def verdict_label(v: str, lang: str) -> str:
    return VERDICT[v][lang]


def num(x: float, digits: int, lang: str) -> str:
    s = f"{x:,.{digits}f}"
    return s.translate(str.maketrans(",.", ".,")) if lang == "id" else s


def headline(verdict: str, train_bs: int, test_bs: int, caught: float, alarms: float | None,
             reason: dict[str, str]) -> dict[str, str]:
    """Templat 02 5.4. `alarms` None = tidak dihitung (data A). Nilai < 0,5 ditulis "< 1"."""
    out = {}
    for lang in ("id", "en"):
        if alarms is None:
            al = ("alarm palsu tidak dihitung karena label data asli bertentangan" if lang == "id"
                  else "false alarms not computed because the original labels conflict")
        else:
            n = "< 1" if round(alarms) < 1 else str(round(alarms))
            al = f"sekitar {n} alarm palsu per jam" if lang == "id" else f"about {n} false alarms per hour"
        v, x = verdict_label(verdict, lang), num(caught, 1, lang)
        out[lang] = (
            f"{v}. Dilatih di BS{train_bs}, diuji di BS{test_bs}: {x} dari 10 serangan tertangkap, {al}. "
            f"Alasan terkuat: {reason['id'].rstrip('.')}."
            if lang == "id" else
            f"{v}. Trained at BS{train_bs}, tested at BS{test_bs}: catches {x} in 10 attacks, {al}. "
            f"Main reason: {reason['en'].rstrip('.')}."
        )
    return out
