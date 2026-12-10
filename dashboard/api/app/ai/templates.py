"""Jawaban templat (tanpa LLM), dirangkai hanya dari fakta. Dipakai tanpa key, saat cap, error, atau guard gagal."""
from ..i18n import num

_NONE = {"id": "Tidak ada di data.", "en": "Not in the data."}
_LEAD = {
    "illusion": {"id": "Tangga Ilusi menunjukkan bagaimana skor tinggi menyusut langkah demi langkah.",
                 "en": "The Illusion ladder shows how a high score shrinks step by step."},
    "trust": {"id": "Halaman Kepercayaan merangkum temuan audit, protokol enam langkah, dan keterbatasan.",
              "en": "The Trust page summarises the audit findings, the six-step protocol, and the limitations."},
    "evidence": {"id": "Ringkasan run ini dan tiga kelas dengan deteksi terendah.",
                 "en": "Summary of this run and its three lowest-detection classes."},
    "model": {"id": "Ringkasan model dan kelemahannya.", "en": "Model summary and its weaknesses."},
    "replay": {"id": "Ringkasan model untuk replay.", "en": "Model summary for replay."},
    "check": {"id": "Ringkasan cek data.", "en": "Data check summary."},
}


def _f(x, lang):
    return num(x, 4, lang) if isinstance(x, float) else str(x)


def answer(page: str, facts: dict, lang: str) -> str:
    if "error" in facts:
        return _NONE[lang]
    if page == "readiness":
        worst = min(facts["class"].items(), key=lambda kv: kv[1]["det"], default=None)
        tail = "" if worst is None else {
            "id": f" Kelas terlemah: {worst[0]}, deteksi {_f(worst[1]['det'], lang)}.",
            "en": f" Weakest class: {worst[0]}, detection {_f(worst[1]['det'], lang)}."}[lang]
        return facts["headline"] + tail
    if page == "illusion":
        notes = " ".join(s["note"] for s in facts["step"].values() if s["note"])
        return f"{_LEAD[page][lang]} {notes}"
    if page == "trust":
        titles = "; ".join(f["title"] for f in facts["finding"].values())
        return f"{_LEAD[page][lang]} {titles}."
    if page == "evidence":
        r = facts["run"]
        lo = ", ".join(f"{k} {_f(v['det'], lang)}" for k, v in facts["class"].items())
        return f"{_LEAD[page][lang]} Macro-F1 {_f(r['macro_f1'], lang)}. {lo}."
    if page == "check":
        return f"{_LEAD[page][lang]} " + ", ".join(f"{k}: {v}" for k, v in facts["check"].items() if v is not None)
    cm = ", ".join(f"{k} {_f(v, lang)}" for k, v in facts.get("cross_metrics", {}).items())
    return f"{_LEAD[page][lang]} {cm}. " + " ".join(facts.get("weakness", []))
