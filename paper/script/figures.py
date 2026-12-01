"""Semua gambar paper. Satu fungsi per gambar, keluaran PNG di script/figures/.

Gambar hasil Kaggle membaca results.py. Jika hasil belum ada, fungsi menggambar
placeholder bergaris putus-putus yang menjelaskan isi grafik nantinya.
Jalankan: python figures.py  (atau lewat build.py)
"""
import os
import textwrap

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.ticker import FuncFormatter

import audit_data as AD
import results as RS
from style import (AQUA, AXIS, BLUE, CRIT, DPI, GOOD, GREEN, INK, INK2, NEUTRAL, NEUTRAL_LIGHT, ORANGE, PLANE,
                   RED, SEQ, SERIOUS, VIOLET, WARN, YELLOW)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("PAPER_FIG_DIR", os.path.join(HERE, "figures"))  # env hanya untuk uji coba
os.makedirs(OUT, exist_ok=True)
OVERLAPS = []          # diisi save(); checks.py gagal jika tidak kosong
W = 6.5                # lebar standar gambar (inci) = lebar area teks
PH_FILL = "#fff6d6"    # kuning placeholder, sama dengan highlight di DOCX
SYM = "Segoe UI Symbol"
BLUES = matplotlib.colors.LinearSegmentedColormap.from_list("blues", ["#ffffff"] + SEQ)


# ----------------------------------------------------------------- utilitas
def _overlaps(fig, name):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    items = []
    for t in fig.findobj(matplotlib.text.Text):
        if not t.get_visible() or not t.get_text().strip() or t.get_gid() == "nocheck":
            continue
        bb = t.get_window_extent(r)
        if bb.width < 1 or bb.height < 1:
            continue
        items.append((t.get_text().strip().replace("\n", " ")[:30], bb))
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][1], items[j][1]
            ox = min(a.x1, b.x1) - max(a.x0, b.x0)
            oy = min(a.y1, b.y1) - max(a.y0, b.y0)
            if ox > 2 and oy > 2:
                OVERLAPS.append(f"{name}: '{items[i][0]}' x '{items[j][0]}'")


def save(fig, name):
    _overlaps(fig, name)
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=DPI, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def box(ax, x, y, w, h, text, fc="#ffffff", ec=AXIS, size=8, weight="normal", color=INK, lw=0.9,
        ls="-", r=0.06, wrap=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                ls=ls, zorder=2))
    if wrap:
        text = "\n".join(textwrap.wrap(text, wrap))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, weight=weight, color=color,
            zorder=3, linespacing=1.25)


def arrow(ax, p, q, color=INK2, lw=1.0, ls="-", rad=0.0, ms=8):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", zorder=1, shrinkA=1, shrinkB=1))


def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


def placeholder(name, title, lines, h=1.9):
    """Kotak placeholder untuk grafik yang menunggu hasil Kaggle."""
    fig, ax = canvas(W, h, 10, 4)
    ax.add_patch(FancyBboxPatch((0.05, 0.05), 9.9, 3.9, boxstyle="round,pad=0,rounding_size=0.15", fc=PH_FILL,
                                ec=YELLOW, lw=1.4, ls=(0, (5, 3))))
    ax.text(5, 3.45, "MENUNGGU HASIL KAGGLE", ha="center", va="center", fontsize=11, weight="bold", color="#8a5a00")
    ax.text(5, 2.95, title, ha="center", va="center", fontsize=8.6, weight="bold", color=INK)
    body = "\n".join(textwrap.fill(s, 100) for s in lines)
    ax.text(5, 1.5, body, ha="center", va="center", fontsize=7.4, color=INK2, linespacing=1.45)
    save(fig, name)


def bar_labels(ax, bars, fmt, color=INK, size=7, pad=3, horizontal=False):
    for b in bars:
        v = b.get_width() if horizontal else b.get_height()
        if np.isnan(v):
            continue
        if horizontal:
            ax.annotate(fmt(v), (b.get_x() + v, b.get_y() + b.get_height() / 2), xytext=(pad, 0),
                        textcoords="offset points", ha="left", va="center", fontsize=size, color=color)
        else:
            ax.annotate(fmt(v), (b.get_x() + b.get_width() / 2, v), xytext=(0, pad), textcoords="offset points",
                        ha="center", va="bottom", fontsize=size, color=color)


def legend_below(fig, ax, ncol):
    """Legend di bawah semua panel supaya tidak menutupi batang."""
    fig.tight_layout()
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=ncol, fontsize=7,
               bbox_to_anchor=(0.5, 0.0))


def idn(x, d=0):
    return RS.num(x, d)


def _nz(v):
    """None -> NaN (0,0 tetap 0,0)."""
    return np.nan if v is None else v


def dodge(vals, gap):
    """Geser posisi label (urutan asli dipertahankan) supaya jarak antarlabel minimal `gap`."""
    order = np.argsort(vals)
    pos = np.array(vals, dtype=float)
    for a, b in zip(order[:-1], order[1:]):
        if pos[b] - pos[a] < gap:
            pos[b] = pos[a] + gap
    return pos


# ======================================================== BAB I-II: konteks & konsep
def fig_context():
    """Empat angka konteks (stat tiles)."""
    tiles = [
        ("≈ 2,8 miliar", "langganan 5G\ndi seluruh dunia\n(kuartal III 2025)", "Ericsson Mobility Report, Nov. 2025", BLUE),
        ("47,1 juta", "serangan DDoS\ndimitigasi Cloudflare\npada 2025 (naik 121%)", "Cloudflare DDoS Threat Report 2025 Q4",
         ORANGE),
        ("> 5 miliar", "anomali trafik\nterpantau di Indonesia\npada 2025", "BSSN, dikutip Infobank (2026)", RED),
        ("6,33%", "luas permukiman\nIndonesia yang\nterjangkau 5G (2025)", "Komdigi, dikutip Bisnis.com (2026)", AQUA),
    ]
    fig, ax = canvas(W, 1.75, 4, 1.75)
    for i, (big, lab, src, c) in enumerate(tiles):
        x = i + 0.04
        ax.add_patch(FancyBboxPatch((x, 0.05), 0.92, 1.62, boxstyle="round,pad=0,rounding_size=0.05", fc=PLANE,
                                    ec="#dddddd", lw=0.8))
        ax.add_patch(Rectangle((x + 0.06, 1.55), 0.25, 0.04, fc=c, ec="none"))
        ax.text(x + 0.06, 1.27, big, ha="left", va="center", fontsize=12.5, weight="bold", color=INK)
        ax.text(x + 0.06, 0.8, lab, ha="left", va="center", fontsize=6.9, color=INK, linespacing=1.3)
        ax.text(x + 0.06, 0.27, "\n".join(textwrap.wrap(src, 26)), ha="left", va="center", fontsize=5.9,
                color=INK2, style="italic", linespacing=1.2)
    save(fig, "fig_context")


def fig_illusion():
    """Lima kemungkinan sumber skor 99%."""
    fig, ax = canvas(W, 3.1, 10, 4.8)
    box(ax, 3.6, 4.0, 2.8, 0.62, "Skor uji ≈ 99%", fc=INK, ec=INK, color="#ffffff", size=10, weight="bold")
    items = [
        ("Perilaku serangan", "Model mengenali pola trafik yang memang membedakan serangan.", "Yang diharapkan", GOOD,
         "semua"),
        ("Penanda posisi", "Seq/Offset mencatat urutan record; satu blok = satu sesi serangan.", "Kebocoran", CRIT,
         "E1"),
        ("Label bertentangan", "Paket yang sama berlabel Benign di BS1 dan UDP Flood di BS2.", "Batas akurasi",
         CRIT, "E3, E8"),
        ("Flow yang sama", "Record Status dari satu flow tersebar di data latih dan tes.", "Unit evaluasi",
         SERIOUS, "E3"),
        ("Ciri testbed", "TTL, hop, dan respons server target membedakan lokasi, bukan serangan.", "Jalan pintas",
         SERIOUS, "E4, E5, E10"),
    ]
    xs = np.linspace(0.05, 8.05, 5)
    for x, (head, body, tag, c, exp) in zip(xs, items):
        arrow(ax, (5, 4.0), (x + 0.95, 2.95), color=AXIS, lw=0.9)
        ax.add_patch(FancyBboxPatch((x, 0.35), 1.9, 2.6, boxstyle="round,pad=0,rounding_size=0.08", fc="#ffffff",
                                    ec=c, lw=1.2, zorder=2))
        ax.add_patch(Rectangle((x, 2.62), 1.9, 0.33, fc=c, ec="none", zorder=3))
        ax.text(x + 0.95, 2.785, tag, ha="center", va="center", fontsize=6.6, weight="bold", color="#ffffff", zorder=4)
        ax.text(x + 0.95, 2.25, head, ha="center", va="center", fontsize=6.9, weight="bold", zorder=4)
        ax.text(x + 0.95, 1.35, "\n".join(textwrap.wrap(body, 22)), ha="center", va="center", fontsize=5.9,
                color=INK2, zorder=4, linespacing=1.3)
        ax.text(x + 0.95, 0.55, f"Diuji di: {exp}", ha="center", va="center", fontsize=6.2, weight="bold",
                color=INK, zorder=4)
    save(fig, "fig_illusion")


def fig_gap():
    """Matriks celah penelitian."""
    aspects = ["Tanpa Seq/\nOffset", "Klasifikasi\n9 kelas", "Audit\nsalinan", "Bukti\ntingkat paket",
               "Evaluasi\nper flow", "Antar-BS\ndua arah", "Pola baru\n(P4)", "TTL per\nkelas", "Sumber vs\ntujuan"]
    studies = ["Samarakoon dkk. (2022)", "Abraheem dkk. (2026)", "trungdatrung (2026, GitHub)",
               "Uccello & Nadjm-Tehrani (2026)", "Penelitian ini"]
    M = np.array([  # 2 = dilakukan, 1 = sebagian, 0 = tidak terlihat
        [0, 2, 0, 0, 0, 0, 0, 0, 0],
        [2, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 2, 1, 0, 1, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0],
        [2, 2, 2, 2, 2, 2, 2, 2, 2],
    ])
    fill = {0: NEUTRAL_LIGHT, 1: SEQ[1], 2: BLUE}
    sym = {0: "–", 1: "◐", 2: "✓"}
    fig, ax = plt.subplots(figsize=(W, 2.6))
    ax.set_xlim(0, len(aspects))
    ax.set_ylim(len(studies) + 0.7, 0)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    for i in range(len(studies)):
        for j in range(len(aspects)):
            v = M[i, j]
            ax.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, fc=fill[v], ec="#ffffff", lw=1.5))
            ax.text(j + 0.5, i + 0.5, sym[v], ha="center", va="center", fontsize=10 if v else 9,
                    color="#ffffff" if v == 2 else INK, family=SYM)
    ax.set_xticks(np.arange(len(aspects)) + 0.5)
    ax.set_xticklabels(aspects, fontsize=6.8)
    ax.xaxis.tick_top()
    ax.set_yticks(np.arange(len(studies)) + 0.5)
    ax.set_yticklabels(studies, fontsize=7.4)
    ax.get_yticklabels()[-1].set_weight("bold")
    ax.text(0, len(studies) + 0.4, "✓ dilakukan     ◐ sebagian (satu arah / dengan cara lain)     "
            "– tidak terlihat pada bagian yang diperiksa", fontsize=6.8, color=INK2, va="center", family=SYM)
    save(fig, "fig_gap")


def fig_argus():
    """Satu flow Argus menjadi banyak record; pembagian acak vs per flow."""
    fig, ax = canvas(W, 2.9, 13, 6.2)
    ax.text(0, 5.85, "Satu flow UDP Flood (5-tuple sama)", fontsize=8, weight="bold", va="center")
    ax.plot([0.2, 12.6], [5.2, 5.2], color=AXIS, lw=1)
    rng = np.random.default_rng(3)
    for t in np.sort(rng.uniform(0.3, 12.5, 70)):
        ax.plot([t, t], [5.05, 5.35], color=INK2, lw=0.6)
    ax.text(12.7, 5.2, "paket", fontsize=6.5, color=INK2, va="center")
    recs = [("Start", 0.3), ("Status", 2.8), ("Status", 5.3), ("Status", 7.8), ("Status", 10.3)]
    for k, (cause, x) in enumerate(recs):
        box(ax, x, 3.95, 2.2, 0.62, f"R{k + 1}: record {cause}", fc="#ffffff", ec=INK2, size=7)
        arrow(ax, (x + 1.1, 5.0), (x + 1.1, 4.6), color=AXIS, lw=0.8, ms=6)
    ax.text(0, 3.55, "Argus menulis record Start saat flow dimulai, lalu record Status berkala selama flow aktif.",
            fontsize=6.8, color=INK2, va="center")
    ax.text(0, 2.75, "Pembagian acak per baris (P1)", fontsize=8, weight="bold", va="center")
    side = ["latih", "tes", "latih", "latih", "tes"]
    for k, (x, s) in enumerate(zip([r[1] for r in recs], side)):
        box(ax, x, 1.95, 2.2, 0.5, f"R{k + 1} → {s}", fc=BLUE if s == "latih" else ORANGE,
            ec="#ffffff", color="#ffffff", size=7, weight="bold")
    ax.text(0, 1.6, "Model sudah melihat potongan lain dari flow yang sama, sehingga skor tes ikut terangkat.",
            fontsize=6.8, color=CRIT, va="center", weight="bold")
    ax.text(0, 1.0, "Pembagian per flow (P2-flow)", fontsize=8, weight="bold", va="center")
    ax.add_patch(FancyBboxPatch((0.3, 0.05), 12.2, 0.55, boxstyle="round,pad=0,rounding_size=0.06", fc=ORANGE,
                                ec="#ffffff"))
    ax.text(6.4, 0.325, "R1 ... R5 → seluruhnya ke tes (atau seluruhnya ke latih)", ha="center", va="center",
            fontsize=7, color="#ffffff", weight="bold")
    save(fig, "fig_argus")


# ======================================================== BAB III: material & metode
def fig_testbed():
    """Topologi pengambilan data 5G-NIDD dan asal grup A."""
    fig, ax = canvas(W, 3.3, 13, 6.6)
    box(ax, 0.1, 4.9, 2.6, 0.9, "Penyerang BS1\nRaspberry Pi 4", fc="#fdecec", ec=RED, size=6.8)
    box(ax, 0.1, 0.8, 2.6, 0.9, "Penyerang BS2\nRaspberry Pi 4", fc="#fdecec", ec=RED, size=6.8)
    box(ax, 0.1, 2.85, 2.6, 0.9, "Perangkat pengguna\n(trafik Benign)", fc="#eef5fd", ec=BLUE, size=6.8)
    box(ax, 3.4, 4.9, 2.2, 0.9, "Modem 5G\nHuawei", size=6.8)
    box(ax, 3.4, 0.8, 2.2, 0.9, "Modem 5G\nHuawei", size=6.8)
    box(ax, 6.3, 4.75, 2.4, 1.2, "BS1\nNokia Flexi Zone\nIndoor Pico", fc=PLANE, ec=INK2, size=6.8, weight="bold")
    box(ax, 6.3, 0.65, 2.4, 1.2, "BS2\nNokia Flexi Zone\nIndoor Pico", fc=PLANE, ec=INK2, size=6.8, weight="bold")
    box(ax, 9.3, 2.55, 1.6, 1.5, "Core 5G\nNSA\n(opsi 3a)", fc=PLANE, ec=INK2, size=6.8)
    box(ax, 11.3, 4.4, 1.65, 1.3, "Server target\n(MEC)", fc="#fdecec", ec=RED, size=6.6, weight="bold")
    box(ax, 11.3, 1.2, 1.65, 1.3, "Server MEC\nlain", fc="#eef5fd", ec=BLUE, size=6.6)
    for y in (5.35, 1.25):
        arrow(ax, (2.7, y), (3.4, y))
        arrow(ax, (5.6, y), (6.3, y))
    arrow(ax, (2.7, 3.45), (6.3, 4.95), color=BLUE)
    arrow(ax, (2.7, 3.15), (6.3, 1.55), color=BLUE)
    arrow(ax, (8.7, 5.2), (9.3, 3.8))
    arrow(ax, (8.7, 1.2), (9.3, 2.8))
    arrow(ax, (10.9, 3.6), (11.3, 4.9), color=RED)
    arrow(ax, (10.9, 3.0), (11.3, 1.9), color=BLUE)
    ax.text(7.5, 6.2, "● titik capture PCAP BS1", ha="center", va="center", fontsize=6.6, color=INK2, weight="bold")
    ax.text(7.5, 0.25, "● titik capture PCAP BS2", ha="center", va="center", fontsize=6.6, color=INK2,
            weight="bold")
    arrow(ax, (6.7, 1.9), (6.7, 4.7), color=CRIT, ls=(0, (3, 2)), lw=1.3)
    ax.text(6.85, 3.3, "Grup A: flood BS2\nikut terekam di\ncapture BS1, diberi\nlabel Benign", ha="left",
            va="center", fontsize=6.3, color=CRIT, weight="bold", linespacing=1.25)
    save(fig, "fig_testbed")


def fig_datapipe():
    """Dari PCAP ke berkas CSV resmi."""
    steps = [("PCAP\n2 base station", PLANE), ("Hapus GTP-U\nTraceWrangler", PLANE),
             ("Argus\n→ record flow", PLANE), ("Pelabelan\nIP penyerang\n+ server target", "#fdecec"),
             ("CSV per sesi\n(20 berkas)", PLANE), ("Combined.csv\n1.215.890 × 52", "#eef5fd")]
    fig, ax = canvas(W, 1.15, 12.4, 1.95)
    for i, (t, c) in enumerate(steps):
        x = i * 2.1
        box(ax, x, 0.45, 1.85, 1.2, t, fc=c, ec=INK2, size=6.6)
        if i:
            arrow(ax, (x - 0.25, 1.05), (x, 1.05))
    ax.text(0, 0.12, "fields_preserved.csv: baris sama 1:1 dengan Combined.csv, ditambah 61 kolom mentah (IP, port, "
            "StartTime, IP-ID) untuk audit, bukan fitur.", fontsize=6.5, color=INK2, va="center")
    save(fig, "fig_datapipe")


def fig_classdist():
    """Distribusi sembilan kelas (data A)."""
    items = sorted(AD.CLASS_ROWS.items(), key=lambda kv: kv[1])
    names = [k for k, _ in items]
    vals = np.array([v for _, v in items])
    fig, ax = plt.subplots(figsize=(W, 2.7))
    bars = ax.barh(names, vals / 1000, color=[NEUTRAL if n == "Benign" else BLUE for n in names], height=0.62)
    for b, v in zip(bars, vals):
        ax.annotate(f"{idn(v)}  ({RS.num(v / AD.N_ROWS * 100, 2)}%)", (b.get_width(), b.get_y() + b.get_height() / 2),
                    xytext=(3, 0), textcoords="offset points", va="center", fontsize=7, color=INK)
    ax.set_xlabel("jumlah record (ribu)")
    ax.set_xlim(0, 640)
    ax.grid(axis="y", visible=False)
    ax.text(630, 2.0, "Rasio Benign : ICMP Flood\n≈ 414 : 1", ha="right", va="center", fontsize=8, weight="bold")
    ax.text(630, 0.6, "abu-abu = Benign, biru = serangan", ha="right", va="center", fontsize=6.6, color=INK2)
    save(fig, "fig_classdist")


def fig_flowchart():
    """Alur penelitian."""
    groups = {"Data": ("#eef5fd", BLUE), "Desain": ("#fff4ec", ORANGE), "Model": ("#e8f8f4", AQUA),
              "Evaluasi": ("#f1edfd", VIOLET)}
    steps = [
        ("Data", "1. Akuisisi data resmi", "Etsin, CC BY 4.0; cek SHA-256 paket dan CSV"),
        ("Data", "2. Audit forensik", "20 blok = 2 BS, salinan grup A, aturan label, struktur record, TTL"),
        ("Data", "3. Versi data", "A asli · B tanpa grup A · C deduplikasi · S1 relabel · S2 tanpa A dan B"),
        ("Desain", "4. Kelompok fitur", "F0 Seq/Offset · F1 48 · F2 46 · F3 tanpa TTL/hop · Fsrc · Fdst"),
        ("Desain", "5. Skema pembagian", "P1 acak · P2-pola · P2-flow · P3a BS1→BS2 · P3b BS2→BS1 · P4 pola baru"),
        ("Model", "6. Preprocessing", "dipelajari dari data latih saja: one-hot, isi -1 + penanda kosong"),
        ("Model", "7. Tuning", "grid / random search, validasi per flow, kriteria macro-F1"),
        ("Model", "8. Pelatihan", "Mayoritas, Decision Tree, Random Forest, XGBoost; 3 seed atau 5 fold"),
        ("Evaluasi", "9. Evaluasi", "macro-F1, FPR, detection rate, recall per kelas, metrik per flow"),
        ("Evaluasi", "10. Analisis", "konfusi, TTL SYN Flood, sensitivitas label, implikasi operasional"),
    ]
    n = len(steps)
    fig, ax = canvas(W, 5.6, 10, n * 1.0 + 0.4)
    for i, (g, head, body) in enumerate(steps):
        y = (n - 1 - i) * 1.0 + 0.3
        fc, ec = groups[g]
        box(ax, 0.7, y, 2.5, 0.72, head, fc=fc, ec=ec, size=7.6, weight="bold")
        ax.text(3.45, y + 0.36, body, fontsize=7, color=INK2, va="center")
        if i < n - 1:
            arrow(ax, (1.95, y), (1.95, y - 0.28), color=INK2)
    spans = {}
    for i, (g, _, _) in enumerate(steps):
        spans.setdefault(g, []).append(i)
    for g, idx in spans.items():
        top = (n - 1 - idx[0]) * 1.0 + 1.02
        bot = (n - 1 - idx[-1]) * 1.0 + 0.3
        ax.add_patch(Rectangle((0.05, bot), 0.4, top - bot, fc=groups[g][1], ec="none"))
        ax.text(0.25, (top + bot) / 2, g.upper(), rotation=90, ha="center", va="center", fontsize=6.6,
                color="#ffffff", weight="bold")
    save(fig, "fig_flowchart")


def fig_versions():
    """Lima versi data."""
    rows = [("A  asli", AD.VERSIONS["A"], "seluruh record (pembanding penelitian lain)", NEUTRAL, INK),
            ("B  utama", AD.VERSIONS["B"], "buang grup A: Benign BS1 ke server target", BLUE, "#ffffff"),
            ("C  deduplikasi", AD.VERSIONS["C"], "B tanpa pasangan pola dan label berulang", AQUA, "#0b0b0b"),
            ("S1  relabel", AD.VERSIONS["S1"], "grup A diberi label UDP Flood", YELLOW, "#0b0b0b"),
            ("S2  ketat", AD.VERSIONS["S2"], "buang grup A dan pasangannya (UDP Flood BS2)", ORANGE, "#ffffff")]
    fig, ax = plt.subplots(figsize=(W, 2.2))
    for i, (lab, v, note, c, tc) in enumerate(rows[::-1]):
        ax.barh(i, v / 1000, color=c, height=0.62)
        ax.text(v / 1000 + 12, i, idn(v), va="center", fontsize=7.5, weight="bold")
        if v > 600_000:
            ax.text(12, i, note, va="center", fontsize=6.6, color=tc)
        else:
            ax.text(v / 1000 + 135, i, note, va="center", fontsize=6.6, color=INK2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows[::-1]], fontsize=8)
    ax.set_xlim(0, 1400)
    ax.set_xlabel("jumlah record (ribu)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_versions")


def fig_splits():
    """Enam skema pembagian data."""
    fig, ax = canvas(W, 3.5, 13.2, 7.6)
    flows = [0, 0, 0, 1, 1, 2, 2, 2, 3, 3, 4, 4]
    marks = ["●", "■", "▲", "▼", "★", "●"]
    rows = [
        ("P1  acak", "85% latih / 15% tes per baris", "LTLLTLLTLLTL"),
        ("P2-pola", "kelompok = pola 46 fitur", "LLTLLTTLLLLT"),
        ("P2-flow", "kelompok = flow 5-tuple", "LLLTTLLLLLTT"),
        ("P3a  BS1 → BS2", "latih BS1, tes seluruh BS2", "LLLLLLTTTTTT"),
        ("P3b  BS2 → BS1", "latih BS2, tes seluruh BS1", "TTTTTTLLLLLL"),
        ("P4  pola baru", "tes P3 yang polanya tidak ada di latih", "------T-T-TT"),
    ]
    for i, (title, desc, side) in enumerate(rows):
        y = 6.4 - i * 1.15
        ax.text(0, y + 0.3, title, fontsize=7.6, weight="bold", va="center")
        ax.text(0, y - 0.12, desc, fontsize=6.3, color=INK2, va="center")
        for k in range(12):
            s = side[k]
            fc = {"L": BLUE, "T": ORANGE, "-": NEUTRAL_LIGHT}[s]
            x = 4.6 + k * 0.72
            ax.add_patch(FancyBboxPatch((x, y - 0.22), 0.6, 0.6, boxstyle="round,pad=0,rounding_size=0.06", fc=fc,
                                        ec="#ffffff", lw=1))
            ax.text(x + 0.3, y + 0.08, marks[flows[k]], ha="center", va="center", fontsize=7, family=SYM,
                    color="#ffffff" if s != "-" else INK2)
    ax.text(4.6, 7.3, "BS1", fontsize=6.8, color=INK2, weight="bold")
    ax.text(4.6 + 6 * 0.72, 7.3, "BS2", fontsize=6.8, color=INK2, weight="bold")
    ax.plot([4.6 + 6 * 0.72 - 0.06] * 2, [0.45, 7.1], color=AXIS, lw=0.8, ls=(0, (2, 2)))
    lx = 4.6
    for lab, fc in (("latih", BLUE), ("tes", ORANGE), ("tidak dipakai", NEUTRAL_LIGHT)):
        ax.add_patch(Rectangle((lx, 0.0), 0.35, 0.3, fc=fc, ec="none"))
        ax.text(lx + 0.45, 0.15, lab, fontsize=6.6, va="center", color=INK2)
        lx += 2.0
    ax.text(lx, 0.15, "simbol = identitas flow", fontsize=6.6, va="center", color=INK2)
    save(fig, "fig_splits")


# ======================================================== BAB IV: hasil audit (final)
def fig_blocks():
    """Susunan 20 blok dan letak grup A."""
    fig, ax = plt.subplots(figsize=(W, 4.3))
    labels, ys = [], []
    for i, (bs, ses, rows, ben) in enumerate(AD.BLOCKS):
        yy = len(AD.BLOCKS) - 1 - i + (0.8 if bs == 1 else 0)
        ga = AD.GROUP_A if (bs == 1 and ses == "UDP Flood") else 0
        att = rows - ben
        ax.barh(yy, att / 1000, color=BLUE, height=0.7)
        ax.barh(yy, (ben - ga) / 1000, left=att / 1000, color=NEUTRAL, height=0.7)
        if ga:
            ax.barh(yy, ga / 1000, left=(att + ben - ga) / 1000, color="#fde3e3", edgecolor=CRIT, hatch="////",
                    height=0.7, lw=0.8)
            ax.annotate("grup A: 281.529 record Benign = salinan UDP Flood BS2", ((rows - ga / 2) / 1000, yy - 0.4),
                        xytext=(0, -16), textcoords="offset points", ha="center", va="top", fontsize=7, color=CRIT,
                        weight="bold", arrowprops=dict(arrowstyle="-", color=CRIT, lw=0.8))
        ax.text(rows / 1000 + 4, yy, idn(rows), va="center", fontsize=6.4, color=INK2)
        labels.append(f"{i + 1:>2}. {ses}")
        ys.append(yy)
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlim(0, 540)
    ax.set_xlabel("jumlah record (ribu)")
    ax.grid(axis="y", visible=False)
    ax.text(530, 19.5, "BS1", ha="right", va="center", fontsize=9, weight="bold")
    ax.text(530, 9.0, "BS2", ha="right", va="center", fontsize=9, weight="bold")
    ax.axhline(9.9, color=AXIS, lw=0.8, ls=(0, (3, 3)))
    h = [Rectangle((0, 0), 1, 1, fc=BLUE), Rectangle((0, 0), 1, 1, fc=NEUTRAL),
         Rectangle((0, 0), 1, 1, fc="#fde3e3", ec=CRIT, hatch="////")]
    ax.legend(h, ["serangan", "Benign", "grup A (Benign hasil salinan)"], loc="lower right", fontsize=7)
    save(fig, "fig_blocks")


def fig_copy():
    """Bukti salinan tingkat paket dan mekanismenya."""
    fig = plt.figure(figsize=(W, 2.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1], wspace=0.45)
    ax = fig.add_subplot(gs[0])
    names = [n for n, _ in AD.COPY_EQUALITY][::-1]
    vals = [v for _, v in AD.COPY_EQUALITY][::-1]
    bars = ax.barh(names, vals, color=[BLUE if v > 99 else NEUTRAL for v in vals], height=0.62)
    for b, v in zip(bars, vals):
        s = "0% (pembukuan)" if v == 0 else ("99,9996%" if v < 100 else "100%")
        ax.text(v + 2, b.get_y() + b.get_height() / 2, s, va="center", fontsize=6.4)
    ax.set_xlim(0, 150)
    ax.set_xticks([0, 50, 100])
    ax.set_xlabel("kesamaan berurutan (%)")
    ax.tick_params(axis="y", labelsize=6.8)
    ax.grid(axis="y", visible=False)
    ax.set_title("(a) Grup A vs UDP Flood BS2", fontsize=8, loc="left")
    ax2 = fig.add_subplot(gs[1])
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 10)
    ax2.axis("off")
    ax2.set_title("(b) Mekanisme pelabelan", fontsize=8, loc="left")
    box(ax2, 0.2, 7.6, 4.2, 1.6, "Penyerang BS2\n10.155.15.7", fc="#fdecec", ec=RED, size=7, weight="bold")
    box(ax2, 5.6, 7.6, 4.2, 1.6, "Server target\n10.41.150.68", fc="#fdecec", ec=RED, size=7, weight="bold")
    arrow(ax2, (4.4, 8.4), (5.6, 8.4), color=RED)
    box(ax2, 0.2, 3.6, 4.4, 2.6, "Capture BS2\nsumber = penyerang\nBS2 → UDP Flood\n(benar)", fc="#eef5fd", ec=BLUE,
        size=6.2)
    box(ax2, 5.4, 3.6, 4.4, 2.6, "Capture BS1\nsumber ≠ penyerang\nBS1 → Benign\n(salah)", fc="#fde3e3", ec=CRIT, size=6.2)
    arrow(ax2, (2.3, 7.6), (2.3, 6.2), color=INK2)
    arrow(ax2, (2.9, 7.6), (7.4, 6.2), color=CRIT, ls=(0, (3, 2)))
    ax2.text(5.0, 1.7, "Aturan: serangan = flow dari IP penyerang BS itu\nke server target. Salinan hanya satu "
             "arah\n(BS2 → BS1); flow Benign lain ke target: 0.", ha="center", va="center", fontsize=6.3,
             color=INK2, linespacing=1.35)
    save(fig, "fig_copy")


def fig_ceiling():
    """Batas akurasi teoretis akibat label bertentangan."""
    fig, axs = plt.subplots(1, 2, figsize=(W, 1.9), sharey=True)
    for ax, tgt in zip(axs, ("biner", "9 kelas")):
        vals = [AD.CEILING[("A", tgt)], AD.CEILING[("B", tgt)]]
        bars = ax.barh(["A (asli)", "B (tanpa grup A)"], [v[0] for v in vals], color=[ORANGE, BLUE], height=0.55)
        for b, (acc, conf) in zip(bars, vals):
            d = 4 if 99 < acc < 100 else 2
            ax.text(2, b.get_y() + b.get_height() / 2, f"maks. {RS.num(acc, d)}%", va="center", fontsize=7.2,
                    color="#ffffff", weight="bold")
            ax.text(acc + 1.5, b.get_y() + b.get_height() / 2, f"{idn(conf)} record\nbertentangan", va="center",
                    fontsize=6.3, color=INK2, linespacing=1.15)
        ax.set_xlim(0, 140)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_title(f"Target {tgt}", fontsize=8.5, loc="left")
        ax.set_xlabel("akurasi maksimum (%)")
        ax.grid(axis="y", visible=False)
    save(fig, "fig_ceiling")


def fig_flowshare():
    """Porsi baris tes acak yang flow-nya juga ada di data latih."""
    items = sorted(AD.FLOW_SHARE.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(W, 2.5))
    bars = ax.barh([k for k, _ in items], [v for _, v in items], height=0.62,
                   color=[ORANGE if v > 50 else BLUE for _, v in items])
    bar_labels(ax, bars, lambda v: RS.num(v, 1) + "%", horizontal=True)
    ax.axvline(AD.FLOW_SHARE_TOTAL, color=INK, lw=1, ls=(0, (4, 2)))
    ax.text(AD.FLOW_SHARE_TOTAL - 1.5, 1.0, f"seluruh data B:\n{RS.num(AD.FLOW_SHARE_TOTAL, 2)}%", ha="right",
            va="center", fontsize=7, weight="bold")
    ax.set_xlim(0, 112)
    ax.set_xlabel("baris tes yang flow 5-tuple-nya juga ada di data latih (%), pembagian acak 70:30")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_flowshare")


def fig_effective():
    """Jumlah record vs flow unik per kelas (skala log)."""
    items = sorted(AD.EFFECTIVE.items(), key=lambda kv: kv[1][0] + kv[1][2])
    fig, ax = plt.subplots(figsize=(W, 2.8))
    for i, (k, v) in enumerate(items):
        rows, flows = v[0] + v[2], v[1] + v[3]
        ax.plot([flows, rows], [i, i], color=AXIS, lw=2, solid_capstyle="round", zorder=1)
        ax.scatter([flows], [i], s=42, color=ORANGE, zorder=3, edgecolor="#ffffff", lw=1)
        ax.scatter([rows], [i], s=42, color=BLUE, zorder=3, edgecolor="#ffffff", lw=1)
        ax.text(rows * 1.3, i, f"{idn(rows)} record", va="center", fontsize=6.4, color=INK2)
        ax.text(flows / 1.3, i, f"{idn(flows)} flow", va="center", ha="right", fontsize=6.4, color=INK2)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([k for k, _ in items], fontsize=7.4)
    ax.set_xscale("log")
    ax.set_xlim(0.15, 5e6)
    ax.set_xlabel("jumlah (skala log), BS1 + BS2, data B")
    ax.grid(axis="y", visible=False)
    ax.scatter([], [], s=30, color=BLUE, label="record (baris)")
    ax.scatter([], [], s=30, color=ORANGE, label="flow 5-tuple unik")
    ax.legend(loc="lower right", fontsize=7)
    save(fig, "fig_effective")


def fig_synttl():
    """Nasib 4.792 SYN Flood BS1 pada model 9 kelas yang dilatih di BS2."""
    cats = [("SYN Flood (benar)", BLUE), ("port scan (salah jenis)", YELLOW), ("Benign (lolos)", CRIT)]

    def cat(p):
        return 0 if p == "SYN Flood" else (2 if p == "Benign" else 1)

    groups = [f"{s} · sTtl {t}\n(n = {idn(n)})" for s, t, n, _, _ in AD.SYN_TTL]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.5), sharey=True)
    for ax, idx, title in zip(axs, (3, 4), ("46 fitur (F2): recall 11,2%", "42 fitur tanpa TTL/hop (F3): recall 71,1%")):
        for gi, row in enumerate(AD.SYN_TTL):
            left, agg = 0, [0, 0, 0]
            for p, n in row[idx].items():
                agg[cat(p)] += n
            for ci, (_, c) in enumerate(cats):
                if agg[ci]:
                    ax.barh(gi, agg[ci], left=left, color=c, height=0.62, edgecolor="#ffffff", lw=0.8)
                    left += agg[ci]
            main = int(np.argmax(agg))
            ax.text(left + 40, gi, f"{idn(agg[main])} {['benar', 'salah jenis', 'lolos'][main]}", va="center",
                    fontsize=6.3, color=INK)
        ax.set_yticks(range(len(groups)))
        ax.set_yticklabels(groups, fontsize=6.8)
        ax.set_ylim(len(groups) - 0.5, -0.5)
        ax.set_xlim(0, 3700)
        ax.set_xticks([0, 1000, 2000, 3000])
        ax.set_xticklabels(["0", "1.000", "2.000", "3.000"])
        ax.set_title(title, fontsize=8, loc="left")
        ax.set_xlabel("jumlah record")
        ax.grid(axis="y", visible=False)
    h = [Rectangle((0, 0), 1, 1, fc=c) for _, c in cats]
    fig.legend(h, [l for l, _ in cats], loc="lower center", ncol=3, fontsize=7, bbox_to_anchor=(0.55, -0.16))
    save(fig, "fig_synttl")


def fig_srcdst():
    """Uji pendahuluan sumber vs tujuan."""
    feats = list(AD.PILOT_SRC_DST)
    scen = ["Acak", "BS1→BS2", "BS2→BS1"]
    cols = [NEUTRAL, ORANGE, BLUE]
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.35))
    x = np.arange(len(scen))
    w = 0.26
    for k, (f, c) in enumerate(zip(feats, cols)):
        f1 = [AD.PILOT_SRC_DST[f][s][1] for s in scen]
        fpr = [AD.PILOT_SRC_DST[f][s][2] for s in scen]
        axs[0].bar(x + (k - 1) * w, f1, w * 0.92, color=c, label=f)
        b2 = axs[1].bar(x + (k - 1) * w, fpr, w * 0.92, color=c)
        bar_labels(axs[1], b2, lambda v: RS.num(v, 1) if v >= 1 else "<1", size=6)
    axs[0].set_ylim(0, 1.05)
    axs[0].set_ylabel("macro-F1")
    axs[1].set_ylabel("FPR (%)")
    axs[1].set_ylim(0, 90)
    for ax in axs:
        ax.set_xticks(x)
        ax.set_xticklabels(scen)
        ax.grid(axis="x", visible=False)
    axs[0].set_title("(a) macro-F1", fontsize=8, loc="left")
    axs[1].set_title("(b) Benign yang dikira serangan", fontsize=8, loc="left")
    fig.tight_layout()
    fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=7,
               bbox_to_anchor=(0.5, -0.1))
    save(fig, "fig_srcdst")


# ======================================================== BAB IV: hasil Kaggle (otomatis / placeholder)
SCEN_LABEL = {"P1": "Acak (P1)", "P2pola": "Per pola (P2)", "P2flow": "Per flow", "P3a": "BS1→BS2",
              "P3b": "BS2→BS1"}
MODEL_LABEL = {"majority": "Mayoritas", "dt": "Decision Tree", "rf": "Random Forest", "xgb": "XGBoost"}


def _grouped(ax, xlabels, series, colors, ylim=(0, 1.08), ylabel="macro-F1", labels=True):
    """series: {label: [(mean, std, n) | None, ...]}"""
    x = np.arange(len(xlabels))
    n = len(series)
    w = 0.8 / n
    for k, ((lab, vals), c) in enumerate(zip(series.items(), colors)):
        m = [np.nan if v is None else v[0] for v in vals]
        s = [0 if v is None else v[1] for v in vals]
        bars = ax.bar(x + (k - (n - 1) / 2) * w, m, w * 0.9, yerr=s, color=c, label=lab, capsize=2,
                      error_kw=dict(lw=0.7, ecolor=INK2))
        if labels and n <= 3:  # label di atas ujung galat supaya tidak tertimpa error bar
            for b, mv, sv in zip(bars, m, s):
                if not np.isnan(mv):
                    ax.annotate(RS.num(mv, 2), (b.get_x() + b.get_width() / 2, mv + sv), xytext=(0, 2.5),
                                textcoords="offset points", ha="center", va="bottom", fontsize=5.8, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=7)
    ax.set_ylim(*ylim)
    ax.set_ylabel(ylabel)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: RS.num(v, 1)))


def fig_e1():
    name = "fig_e1"
    feats = [("Seq", "Seq saja"), ("Offset", "Offset saja"), ("F0", "Seq + Offset")]
    if not RS.AVAILABLE:
        return placeholder(name, "E1: Kebocoran penanda posisi (Decision Tree, data A, pembagian acak)",
                           ["Batang: akurasi dan macro-F1 untuk Seq saja, Offset saja, serta Seq + Offset; target 9 "
                            "kelas dan biner; rata-rata 3 seed dengan galat simpangan baku.",
                            "Garis acuan: batas akurasi 46 fitur pada data A (76,85%)."])
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.3), sharey=True)
    for ax, tgt, t in zip(axs, ("9c", "bin"), ("Target 9 kelas", "Target biner")):
        _grouped(ax, [f[1] for f in feats],
                 {"akurasi": [RS.get("A", f, "P1", "dt", tgt, "acc") for f, _ in feats],
                  "macro-F1": [RS.get("A", f, "P1", "dt", tgt, "macro_f1") for f, _ in feats]},
                 [BLUE, ORANGE], ylabel="skor")
        ax.axhline(0.7685, color=CRIT, lw=0.9, ls=(0, (4, 2)))
        ax.set_title(t, fontsize=8, loc="left")
    legend_below(fig, axs[0], 2)
    save(fig, name)


def fig_e3():
    name = "fig_e3"
    if not RS.AVAILABLE:
        return placeholder(name, "E3: Skor menurut unit evaluasi (data A, B, C; 46 fitur; 9 kelas)",
                           ["Dua panel (Decision Tree, XGBoost). Sumbu x: versi data A, B, C. Warna: pembagian acak "
                            "(P1), per pola (P2-pola), per flow (P2-flow). Tinggi batang: macro-F1 rata-rata 3 seed "
                            "atau 5 fold, galat = simpangan baku.",
                            "Hipotesis yang diuji (H6): skor turun saat unit evaluasi berpindah dari baris ke flow."])
    # Cleveland dot plot: semua skor berada di 0,85-1,00 sehingga batang dari nol menyembunyikan selisihnya
    rows = [(d, s) for d in "ABC" for s in ("P1", "P2pola", "P2flow")]
    dname = {"A": "A asli", "B": "B utama", "C": "C dedup"}
    sname = {"P1": "acak", "P2pola": "per pola", "P2flow": "per flow"}
    fig, ax = plt.subplots(figsize=(W, 3.1))
    ys = np.arange(len(rows))[::-1]
    for k in range(3):
        if k % 2 == 0:
            ax.axhspan(ys[3 * k + 2] - 0.5, ys[3 * k] + 0.5, color=PLANE, zorder=0)
    series = (("dt", "macro_f1", ORANGE, "o", ORANGE, "Decision Tree"),
              ("xgb", "macro_f1", BLUE, "D", BLUE, "XGBoost"),
              ("xgb", "macro_f1_noICMP", BLUE, "D", "#ffffff", "XGBoost, tanpa ICMP Flood"))
    for m, met, c, mk, fc, lab in series:
        for y, (d, s) in zip(ys, rows):
            r = RS.get(d, "F2", s, m, "9c", met)
            if r:
                ax.errorbar(r[0], y, xerr=r[1], fmt=mk, ms=5.2, color=c, mfc=fc, mec=c, mew=1.1, elinewidth=0.8,
                            capsize=2, zorder=3, label=lab if (d, s) == rows[0] else None)
        if m == "xgb" and met == "macro_f1":
            for y, (d, s) in zip(ys, rows):
                r, q = RS.get(d, "F2", s, m, "9c", met), RS.get(d, "F2", s, m, "9c", "macro_f1_noICMP")
                ax.text(1.012, y, f"{RS.f4(r[0])}  ({RS.f4(q[0])})", transform=ax.get_yaxis_transform(),
                        ha="left", va="center", fontsize=6.6, color=INK, clip_on=False)
    ax.text(1.012, ys[0] + 0.85, "XGB  (tanpa ICMP)", transform=ax.get_yaxis_transform(), ha="left",
            va="center", fontsize=6.4, color=INK2, weight="bold", clip_on=False)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{dname[d]} · {sname[s]}" for d, s in rows], fontsize=7)
    ax.set_xlim(0.84, 1.0)
    ax.set_ylim(-0.6, len(rows) - 0.1)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: RS.num(v, 2)))
    ax.set_xlabel("macro-F1 9 kelas (rata-rata ± sd)")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=3, fontsize=7, bbox_to_anchor=(0.45, 0.0))
    save(fig, name)


def fig_e4():
    name = "fig_e4"
    cfg = [("A", "P3a"), ("A", "P3b"), ("B", "P3a"), ("B", "P3b")]
    if not RS.AVAILABLE:
        return placeholder(name, "E4: Uji antar-base-station dua arah (46 fitur, 9 kelas)",
                           ["Sumbu x: data A/B × arah BS1→BS2 dan BS2→BS1. Warna: Mayoritas, Decision Tree, Random "
                            "Forest, XGBoost. Panel kiri macro-F1, panel kanan FPR Benign.",
                            "Hipotesis yang diuji: label salah di data A merusak uji antar-BS; data B memperlihatkan "
                            "penurunan yang khas pada arah BS2→BS1."])
    # Dua peta panas beranotasi: 20 batang berdampingan sulit dibaca, angka di sel langsung terbaca
    xl = [f"data {d}\n{SCEN_LABEL[s]}" for d, s in cfg]
    rows = [("F2", "majority", "Mayoritas"), ("F2", "dt", "Decision Tree"), ("F2", "rf", "Random Forest"),
            ("F2", "xgb", "XGBoost"), ("F1", "xgb", "XGBoost + Seq/Offset")]
    reds = matplotlib.colors.LinearSegmentedColormap.from_list("reds", ["#ffffff", "#fbd3c4", SERIOUS, CRIT])
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.55))
    for ax, met, cmap, t, fmt in ((axs[0], "macro_f1", BLUES, "(a) macro-F1 9 kelas", lambda v: RS.num(v, 3)),
                                  (axs[1], "fpr", reds, "(b) FPR Benign", lambda v: RS.num(v * 100, 2) + "%")):
        M = np.array([[_nz(RS.mean(d, f, s, m, "9c", met)) for d, s in cfg] for f, m, _ in rows])
        ax.imshow(np.nan_to_num(M), cmap=cmap, vmin=0, vmax=1, aspect="auto")
        ax.grid(False)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if not np.isnan(M[i, j]):
                    ax.text(j, i, fmt(M[i, j]), ha="center", va="center", fontsize=6.6,
                            color="#ffffff" if M[i, j] > 0.62 else INK, weight="bold" if i == 3 else "normal")
        ax.axhline(3.5, color="#ffffff", lw=2)
        ax.set_xticks(range(len(cfg)))
        ax.set_xticklabels(xl, fontsize=6.4)
        ax.xaxis.tick_top()
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([r[2] for r in rows] if ax is axs[0] else [], fontsize=6.8)
        ax.set_xlabel(t, fontsize=8, weight="bold", color=INK, labelpad=6)
        for sp in ax.spines.values():
            sp.set_visible(False)
    fig.tight_layout(w_pad=0.8)
    save(fig, name)


def fig_cm():
    name = "fig_cm"
    cms = [RS.confusion(f"B|F2|{s}|0|xgb|9c") for s in ("P3a", "P3b")]
    if any(c is None for c in cms):
        return placeholder(name, "Matriks konfusi XGBoost 9 kelas, data B, 46 fitur",
                           ["Dua matriks berdampingan: BS1→BS2 dan BS2→BS1 (seed 0). Sel dinormalisasi per baris "
                            "(recall); angka absolut ditulis di sel.",
                            "Fokus pembacaan: SYN Flood yang lolos sebagai Benign dan SYN Flood REQ yang dikira "
                            "port scan."])
    lab = [RS.PRETTY[c] for c in RS.CLASSES]
    fig, axs = plt.subplots(1, 2, figsize=(W, 3.55))
    syn, ben = RS.CLASSES.index("SYNFlood"), RS.CLASSES.index("Benign")
    for ax, cm, t in zip(axs, cms, ("(a) latih BS1, uji BS2", "(b) latih BS2, uji BS1")):
        cmn = cm / np.maximum(cm.sum(1, keepdims=True), 1)
        ax.imshow(cmn, cmap=BLUES, vmin=0, vmax=1)
        ax.grid(False)
        ax.set_xticks(range(9))
        ax.set_xticklabels(lab, rotation=90, ha="center", fontsize=6)
        ax.set_yticks(range(9))
        ax.set_yticklabels(lab if ax is axs[0] else [], fontsize=6)
        ax.set_xticks(np.arange(-0.5, 9), minor=True)
        ax.set_yticks(np.arange(-0.5, 9), minor=True)
        ax.grid(which="minor", color="#ffffff", lw=0.6)
        ax.tick_params(which="minor", length=0)
        for i in range(9):
            for j in range(9):
                if cm[i, j]:
                    v = cm[i, j]
                    ax.text(j, i, idn(v) if v < 1e4 else f"{v / 1e3:.0f}rb", ha="center", va="center",
                            fontsize=4.6, color="#ffffff" if cmn[i, j] > 0.55 else INK,
                            weight="bold" if i != j and v >= 100 else "normal")
        ax.set_title(t, fontsize=8, loc="left")
        ax.set_xlabel("prediksi", fontsize=7)
        for sp in ax.spines.values():
            sp.set_visible(False)
    # SYN Flood yang lolos sebagai Benign: kesalahan paling mahal secara operasional
    axs[1].add_patch(Rectangle((ben - 0.5, syn - 0.5), 1, 1, fill=False, ec=CRIT, lw=1.6, zorder=4))
    axs[1].add_patch(Rectangle((-0.5, syn - 0.5), 9, 1, fill=False, ec=CRIT, lw=0.8, ls=(0, (3, 2)), zorder=4))
    axs[0].set_ylabel("label sebenarnya", fontsize=7)
    save(fig, name)


def fig_recall_heat():
    name = "fig_recall_heat"
    scen = ["P1", "P2flow", "P3a", "P3b"]
    if not RS.AVAILABLE:
        return placeholder(name, "Recall per kelas XGBoost 9 kelas, data B, 46 fitur",
                           ["Peta panas: baris = 9 kelas, kolom = acak, per flow, BS1→BS2, BS2→BS1. Warna = recall "
                            "(biru tua = tinggi), angka di sel. Sel n/a = kelas tidak ada di data tes.",
                            "Menunjukkan kelas mana yang runtuh saat unit evaluasi atau lokasi berubah."])
    M = np.full((9, 4), np.nan)
    for j, s in enumerate(scen):
        for i, c in enumerate(RS.CLASSES):
            v = RS.mean("B", "F2", s, "xgb", "9c", f"rec_{c}")
            if v is not None:
                M[i, j] = v
    fig, ax = plt.subplots(figsize=(W * 0.72, 3.0))
    ax.imshow(np.nan_to_num(M, nan=0), cmap=BLUES, vmin=0, vmax=1, aspect="auto")
    ax.grid(False)
    for i in range(9):
        for j in range(4):
            t = "n/a" if np.isnan(M[i, j]) else RS.num(M[i, j] * 100, 1) + "%"
            if scen[j] == "P2flow" and RS.CLASSES[i] == "ICMPFlood":
                t += "*"
            ax.text(j, i, t, ha="center", va="center", fontsize=6.6,
                    color="#ffffff" if (not np.isnan(M[i, j]) and M[i, j] > 0.6) else INK,
                    weight="bold" if (not np.isnan(M[i, j]) and M[i, j] < 0.5) else "normal")
            if not np.isnan(M[i, j]) and M[i, j] < 0.5:
                ax.add_patch(Rectangle((j - 0.47, i - 0.45), 0.94, 0.9, fill=False, ec=CRIT, lw=1.4, zorder=3))
    ax.set_xticks(range(4))
    ax.set_xticklabels([SCEN_LABEL[s] for s in scen], fontsize=7)
    ax.xaxis.tick_top()
    ax.set_yticks(range(9))
    ax.set_yticklabels([RS.PRETTY[c] for c in RS.CLASSES], fontsize=7)
    ax.set_xticks(np.arange(-0.5, 4), minor=True)
    ax.set_yticks(np.arange(-0.5, 9), minor=True)
    ax.grid(which="minor", color="#ffffff", lw=1.0)
    ax.tick_params(which="minor", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel("* kedua flow ICMP Flood jatuh di fold tes yang sama, sehingga\nmodel fold itu tidak pernah melihat "
                  "ICMP Flood saat latih", fontsize=6, color=INK2, labelpad=5)
    save(fig, name)


def fig_e5():
    name = "fig_e5"
    if not RS.AVAILABLE:
        return placeholder(name, "E5: Dua wajah TTL (XGBoost, data B, F2 46 fitur vs F3 tanpa TTL/hop)",
                           ["Panel kiri: proporsi SYN Flood yang terdeteksi sebagai serangan (model biner) per arah "
                            "antar-BS. Panel kanan: recall UDP Scan (model 9 kelas) per arah.",
                            "Hipotesis yang diuji (H8): TTL membantu UDP Scan tetapi membuat SYN Flood lolos pada "
                            "arah BS2→BS1."])
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.4), sharey=True)
    for ax, (tgt, met, t) in zip(axs, (("bin", "det_SYNFlood", "(a) SYN Flood terdeteksi, model biner"),
                                       ("9c", "rec_UDPScan", "(b) recall UDP Scan, model 9 kelas"))):
        _grouped(ax, [SCEN_LABEL[s] for s in ("P3a", "P3b")],
                 {"F2 (46 fitur)": [RS.get("B", "F2", s, "xgb", tgt, met) for s in ("P3a", "P3b")],
                  "F3 (tanpa TTL/hop)": [RS.get("B", "F3", s, "xgb", tgt, met) for s in ("P3a", "P3b")]},
                 [BLUE, ORANGE], ylabel="proporsi")
        ax.set_title(t, fontsize=8, loc="left")
    legend_below(fig, axs[0], 2)
    save(fig, name)


def fig_e10():
    name = "fig_e10"
    if not RS.AVAILABLE:
        return placeholder(name, "E10: Fitur sisi sumber vs sisi tujuan (XGBoost, data B, 9 kelas, 3 seed)",
                           ["Panel kiri macro-F1, panel kanan FPR, untuk F2 (46), Fsrc (14 fitur sumber), dan Fdst "
                            "(14 fitur tujuan) pada pembagian acak, BS1→BS2, dan BS2→BS1.",
                            "Versi final dari uji pendahuluan pada Gambar 4.7 (dengan tuning dan 3 seed)."])
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.4))
    sc = ("P1", "P3a", "P3b")
    feats = {"F2 (46)": "F2", "Fsrc (14)": "Fsrc", "Fdst (14)": "Fdst"}
    cols = [NEUTRAL, BLUE, ORANGE]
    _grouped(axs[0], [SCEN_LABEL[s] for s in sc],
             {k: [RS.get("B", f, s, "xgb", "9c", "macro_f1") for s in sc] for k, f in feats.items()}, cols)
    _grouped(axs[1], [SCEN_LABEL[s] for s in sc],
             {k: [RS.get("B", f, s, "xgb", "9c", "fpr") for s in sc] for k, f in feats.items()}, cols,
             ylabel="FPR (proporsi)")
    axs[0].set_title("(a) macro-F1", fontsize=8, loc="left")
    axs[1].set_title("(b) FPR Benign", fontsize=8, loc="left")
    fig.tight_layout()
    fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=7,
               bbox_to_anchor=(0.5, -0.1))
    save(fig, name)


def fig_e8():
    name = "fig_e8"
    sc = ("P1", "P2flow", "P3a", "P3b")
    if not RS.AVAILABLE:
        return placeholder(name, "E8: Sensitivitas terhadap cara menangani salinan (XGBoost, 46 fitur, 9 kelas)",
                           ["Sumbu x: acak, per flow, BS1→BS2, BS2→BS1. Warna: B (buang grup A), S1 (grup A "
                            "dilabel UDP Flood), S2 (buang grup A dan pasangannya).",
                            "Jika ketiganya sejalan, kesimpulan tidak bergantung pada cara menangani salinan."])
    fig, ax = plt.subplots(figsize=(W, 2.4))
    _grouped(ax, [SCEN_LABEL[s] for s in sc],
             {d: [RS.get(d, "F2", s, "xgb", "9c", "macro_f1") for s in sc] for d in ("B", "S1", "S2")},
             [BLUE, YELLOW, ORANGE])
    legend_below(fig, ax, 3)
    save(fig, name)


SHORT = {"dt": "DT", "rf": "RF", "xgb": "XGB"}
MCOL = {"dt": ORANGE, "rf": AQUA, "xgb": BLUE}


def fig_rankflip():
    """Peringkat model terbalik ketika arah uji antar-BS dibalik."""
    name = "fig_rankflip"
    if not RS.AVAILABLE:
        return placeholder(name, "Peringkat model pada dua arah uji antar-BS", ["Menunggu hasil Kaggle."])
    ms = ("dt", "rf", "xgb")
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.55), gridspec_kw=dict(width_ratios=[1.15, 1]))
    va = [RS.mean("B", "F2", "P3a", m, "9c", "macro_f1") for m in ms]
    vb = [RS.mean("B", "F2", "P3b", m, "9c", "macro_f1") for m in ms]
    ra = {m: r for r, m in enumerate(sorted(ms, key=lambda k: -va[ms.index(k)]), 1)}
    rb = {m: r for r, m in enumerate(sorted(ms, key=lambda k: -vb[ms.index(k)]), 1)}
    la, lb = dodge(va, 0.0085), dodge(vb, 0.0085)
    for i, m in enumerate(ms):
        a.plot([0, 1], [va[i], vb[i]], color=MCOL[m], lw=2.2, marker="o", ms=6, mec="#ffffff", zorder=3)
        a.text(-0.08, la[i], f"#{ra[m]} {SHORT[m]}  {RS.num(va[i], 4)}", ha="right", va="center", fontsize=6.7,
               color=MCOL[m], weight="bold")
        a.text(1.08, lb[i], f"{RS.num(vb[i], 4)}  {SHORT[m]} #{rb[m]}", ha="left", va="center", fontsize=6.7,
               color=MCOL[m], weight="bold")
    a.set_xticks([0, 1], ["latih BS1\nuji BS2", "latih BS2\nuji BS1"], fontsize=7)
    a.set_xlim(-0.95, 1.95)
    a.set_ylim(0.885, 1.012)
    a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: RS.num(v, 2)))
    a.set_ylabel("macro-F1 9 kelas")
    a.grid(axis="x", visible=False)
    a.set_title("(a) peringkat model terbalik", fontsize=8, loc="left")
    y = np.arange(len(ms))[::-1]
    rec = [RS.mean("B", "F2", "P3b", m, "9c", "rec_SYNFlood") for m in ms]
    det = [RS.mean("B", "F2", "P3b", m, "9c", "det_SYNFlood") for m in ms]
    b1 = b.barh(y + 0.19, det, 0.36, color=SEQ[1], label="terdeteksi sebagai serangan apa pun")
    b2 = b.barh(y - 0.19, rec, 0.36, color=SEQ[5], label="dikenali sebagai SYN Flood (recall)")
    bar_labels(b, b1, lambda v: RS.num(v * 100, 1) + "%", size=6.4, horizontal=True)
    bar_labels(b, b2, lambda v: RS.num(v * 100, 1) + "%", size=6.4, horizontal=True)
    b.set_yticks(y, [MODEL_LABEL[m] for m in ms], fontsize=7)
    b.set_xlim(0, 1.25)
    b.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25", "50", "75", "100"])
    b.set_xlabel("SYN Flood BS1 (%)")
    b.grid(axis="y", visible=False)
    b.set_title("(b) nasib 4.792 SYN Flood di BS1", fontsize=8, loc="left")
    fig.tight_layout()
    fig.legend(*b.get_legend_handles_labels(), loc="upper center", ncol=2, fontsize=6.8, bbox_to_anchor=(0.62, 0.0))
    save(fig, name)


def fig_seqoffset():
    """Menambahkan Seq/Offset (F1) ke 46 fitur (F2) pada uji antar-BS."""
    name = "fig_seqoffset"
    if not RS.AVAILABLE:
        return placeholder(name, "Efek Seq/Offset pada uji antar-BS", ["Menunggu hasil Kaggle."])
    rows = [(s, m) for s in ("P3a", "P3b") for m in ("dt", "rf", "xgb")]
    fig, ax = plt.subplots(figsize=(W, 2.35))
    ys = np.arange(len(rows))[::-1]
    ax.axhspan(ys[5] - 0.5, ys[3] + 0.5, color=PLANE, zorder=0)
    for y, (s, m) in zip(ys, rows):
        f2 = RS.mean("B", "F2", s, m, "9c", "macro_f1")
        f1 = RS.mean("B", "F1", s, m, "9c", "macro_f1")
        ax.plot([f2, f1], [y, y], color=AXIS, lw=2.4, zorder=2, solid_capstyle="round")
        ax.scatter([f2], [y], s=34, color=BLUE, zorder=3, label="46 fitur (F2)" if y == ys[0] else None)
        ax.scatter([f1], [y], s=34, color=ORANGE, zorder=3, label="48 fitur, + Seq/Offset (F1)" if y == ys[0] else None)
        d = (f1 - f2) * 100
        ax.text(1.012, y, f"{'+' if d >= 0 else '−'}{RS.num(abs(d), 2)} poin", transform=ax.get_yaxis_transform(),
                ha="left", va="center", fontsize=6.7, color=CRIT if d < -1 else INK2,
                weight="bold" if d < -1 else "normal", clip_on=False)
    ax.text(1.012, ys[0] + 0.85, "F1 − F2", transform=ax.get_yaxis_transform(), ha="left", va="center",
            fontsize=6.5, color=INK2, weight="bold", clip_on=False)
    ax.set_yticks(ys, [f"{MODEL_LABEL[m]} · {SCEN_LABEL[s]}" for s, m in rows], fontsize=7)
    ax.set_xlim(0.82, 1.005)
    ax.set_ylim(-0.6, len(rows) - 0.1)
    ax.set_xticks(np.arange(0.82, 1.001, 0.02))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: RS.num(v, 2)))
    ax.set_xlabel("macro-F1 9 kelas, data B")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=2, fontsize=7, bbox_to_anchor=(0.45, 0.0))
    save(fig, name)


def _band(ax, x0, t0, b0, x1, t1, b1, color, alpha=0.45):
    """Pita alluvial dari segmen (t0,b0) di x0 ke segmen (t1,b1) di x1."""
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    xm = (x0 + x1) / 2
    v = [(x0, t0), (xm, t0), (xm, t1), (x1, t1), (x1, b1), (xm, b1), (xm, b0), (x0, b0), (x0, t0)]
    c = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
         Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=color, ec="none", alpha=alpha, zorder=1))


def fig_synflow():
    """Alluvial: nasib SYN Flood BS1 per kelompok State/sTtl, dengan dan tanpa TTL/hop."""
    name = "fig_synflow"
    left_rows, right_rows = RS.synflood("B|F2|P3b|0|xgb|9c"), RS.synflood("B|F3|P3b|0|xgb|9c")
    if not left_rows or not right_rows:
        return placeholder(name, "Alluvial SYN Flood BS1", ["Menunggu synflood_breakdown.jsonl."])
    cat = {"Benign": "Benign (lolos)", "SYNFlood": "SYN Flood (benar)", "SYNScan": "port scan (salah jenis)",
           "TCPConnectScan": "port scan (salah jenis)", "UDPScan": "port scan (salah jenis)"}
    order = ["Benign (lolos)", "SYN Flood (benar)", "port scan (salah jenis)", "serangan lain (salah jenis)"]
    col = dict(zip(order, [CRIT, BLUE, YELLOW, NEUTRAL]))
    groups = [("REQ", 63.0), ("RST", 63.0), ("RST", 64.0), ("RST", 255.0)]

    def agg(rows):
        out = {}
        for r in rows:
            k = ((r["State"], r["sTtl"]), cat.get(r["pred"], "serangan lain (salah jenis)"))
            out[k] = out.get(k, 0) + r["n"]
        return out

    L, R = agg(left_rows), agg(right_rows)
    total = sum(L.values())
    gap, unit = 0.045, 1.0 / total

    def stack(keys, counts):
        pos, top = {}, 1.0 + gap * (len(keys) - 1)
        for k in keys:
            h = counts[k] * unit
            pos[k] = [top, top - h]
            top -= h + gap
        return pos

    lc = {c: sum(v for (g, cc), v in L.items() if cc == c) for c in order}
    rc = {c: sum(v for (g, cc), v in R.items() if cc == c) for c in order}
    gc = {g: sum(v for (gg, _), v in L.items() if gg == g) for g in groups}
    lk, rk = [c for c in order if lc[c]], [c for c in order if rc[c]]
    lp, rp, gp = stack(lk, lc), stack(rk, rc), stack(groups, gc)
    xl, xm, xr, nw = 0.0, 0.5, 1.0, 0.035
    fig, ax = canvas(W, 3.25, 1, 1)
    ax.set_xlim(-0.42, 1.42)
    ax.set_ylim(-0.3, 1.33)
    curL, curR = {k: v[0] for k, v in lp.items()}, {k: v[0] for k, v in rp.items()}
    curGl, curGr = {g: v[0] for g, v in gp.items()}, {g: v[0] for g, v in gp.items()}
    for g in groups:
        for c in order:
            n = L.get((g, c), 0)
            if n:
                h = n * unit
                _band(ax, xl + nw, curL[c], curL[c] - h, xm - nw / 2, curGl[g], curGl[g] - h, col[c])
                curL[c] -= h
                curGl[g] -= h
            n = R.get((g, c), 0)
            if n:
                h = n * unit
                _band(ax, xm + nw / 2, curGr[g], curGr[g] - h, xr - nw, curR[c], curR[c] - h, col[c])
                curR[c] -= h
                curGr[g] -= h
    for k, (t, bt) in lp.items():
        ax.add_patch(Rectangle((xl, bt), nw, max(t - bt, 0.004), fc=col[k], ec="none", zorder=2))
        ax.text(xl - 0.02, (t + bt) / 2, f"{k}\n{idn(lc[k])}", ha="right", va="center", fontsize=6.6,
                color=INK, linespacing=1.2)
    for k, (t, bt) in rp.items():
        ax.add_patch(Rectangle((xr - nw, bt), nw, max(t - bt, 0.004), fc=col[k], ec="none", zorder=2))
        ax.text(xr + 0.02, (t + bt) / 2, f"{k}\n{idn(rc[k])}", ha="left", va="center", fontsize=6.6,
                color=INK, linespacing=1.2)
    for g, (t, bt) in gp.items():
        ax.add_patch(Rectangle((xm - nw / 2, bt), nw, max(t - bt, 0.004), fc=INK2, ec="none", zorder=2))
        lab = f"{g[0]} · TTL {int(g[1])}  (n = {idn(gc[g])})"
        yy = (t + bt) / 2 if t - bt > 0.06 else bt - 0.035
        ax.text(xm, yy, lab, ha="center", va="center", fontsize=6.3, color=INK, zorder=4,
                bbox=dict(boxstyle="round,pad=0.18", fc="#ffffff", ec="none", alpha=0.85))
    top = 1.0 + gap * 3 + 0.1
    for x, t in ((xl + nw / 2, "Prediksi dengan TTL/hop\n(F2, 46 fitur)"), (xm, "SYN Flood di BS1\n(State · sTtl)"),
                 (xr - nw / 2, "Prediksi tanpa TTL/hop\n(F3, 42 fitur)")):
        ax.text(x, top, t, ha="center", va="bottom", fontsize=7.2, weight="bold", color=INK, linespacing=1.2)
    r2 = RS.mean("B", "F2", "P3b", "xgb", "9c", "rec_SYNFlood")
    r3 = RS.mean("B", "F3", "P3b", "xgb", "9c", "rec_SYNFlood")
    ax.text(0.5, -0.24, f"Recall SYN Flood (rata-rata 3 seed): {RS.pct(r2)} dengan TTL/hop → {RS.pct(r3)} tanpa "
            f"TTL/hop. Model: XGBoost 9 kelas, latih BS2, uji BS1, seed 0.", ha="center", va="center", fontsize=6.4,
            color=INK2)
    save(fig, name)


# ======================================================== BAB V: pembahasan
JOURNEY =[("A · Seq+Offset\nDT, acak", ("A", "F0", "P1", "dt", "9c")),
           ("A · 46 fitur\nXGB, acak", ("A", "F2", "P1", "xgb", "9c")),
           ("B · 46 fitur\nXGB, acak", ("B", "F2", "P1", "xgb", "9c")),
           ("B · 46 fitur\nXGB, per flow", ("B", "F2", "P2flow", "xgb", "9c")),
           ("B · 46 fitur\nXGB, BS2→BS1", ("B", "F2", "P3b", "xgb", "9c"))]


def fig_journey():
    name = "fig_journey"
    if not RS.AVAILABLE:
        return placeholder(name, "Perjalanan skor: dari angka 99% ke angka yang bisa dipercaya",
                           ["Lima tahap: (1) A, Seq+Offset; (2) A, 46 fitur; (3) B, acak; (4) B, per flow; (5) B, "
                            "BS2→BS1. Dua garis: akurasi dan macro-F1; garis putus-putus = batas 76,85%.",
                            "Setiap perpindahan tahap memisahkan satu sumber skor: kebocoran, label salah, flow "
                            "bersama, dan perbedaan lokasi."])
    fig, ax = plt.subplots(figsize=(W, 2.6))
    x = np.arange(len(JOURNEY))
    for met, c, lab, off in (("acc", BLUE, "akurasi", 7), ("macro_f1", ORANGE, "macro-F1", -12)):
        y = [RS.mean(*cfg, met) for _, cfg in JOURNEY]
        y = [np.nan if v is None else v for v in y]
        ax.plot(x, y, color=c, lw=2, marker="o", ms=6, label=lab, mec="#ffffff")
        for xi, yi in zip(x, y):
            if not np.isnan(yi):
                ax.annotate(RS.num(yi * 100, 1) + "%", (xi, yi), xytext=(0, off), textcoords="offset points",
                            ha="center", fontsize=6.6)
    ax.axhline(0.7685, color=CRIT, lw=0.9, ls=(0, (4, 2)))
    ax.text(4.3, 0.78, "batas 76,85% (data A, 46 fitur)", ha="right", fontsize=6.4, color=CRIT)
    # lapisan yang dikupas pada tiap perpindahan tahap
    layers = (("buang Seq/Offset", "lapis 1: penanda posisi", VIOLET),
              ("buang grup A", "lapis 2: label salah", RED),
              ("bagi per flow", "lapis 3: flow bersama", AQUA),
              ("latih BS2, uji BS1", "lapis 4: lokasi & TTL", YELLOW))
    for i, (act, lay, c) in enumerate(layers):
        ax.axvspan(i + 0.08, i + 0.92, ymin=0.02, ymax=0.3, color=c, alpha=0.10, lw=0)
        ax.text(i + 0.5, 0.465, act, ha="center", va="center", fontsize=6.4, weight="bold", color=INK)
        ax.text(i + 0.5, 0.40, lay, ha="center", va="center", fontsize=6.0, color=INK2)
        arrow(ax, (i + 0.2, 0.345), (i + 0.8, 0.345), color=c, lw=1.2)
    ax.set_xticks(x)
    ax.set_xticklabels([s for s, _ in JOURNEY], fontsize=6.8)
    ax.set_ylim(0.3, 1.08)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: RS.num(v, 1)))
    ax.set_ylabel("skor")
    ax.grid(axis="x", visible=False)
    legend_below(fig, ax, 2)
    save(fig, name)


REL_OFFSET = {  # posisi label (titik) per kelas, diatur manual supaya tidak bertumpuk
    "Benign": (-8, 0, "right"), "HTTPFlood": (7, 0, "left"), "ICMPFlood": (8, 0, "left"),
    "SYNFlood": (8, 0, "left"), "SYNScan": (-7, 6, "right"), "SlowrateDoS": (7, 0, "left"),
    "TCPConnectScan": (7, -6, "left"), "UDPFlood": (12, 0, "left"), "UDPScan": (-8, 0, "right")}


def fig_reliability():
    """Matriks 2x2 (gaya portofolio): keragaman bukti vs kegagalan lintas BS per kelas."""
    name = "fig_reliability"
    if not RS.AVAILABLE:
        return placeholder(name, "Matriks keandalan deteksi per kelas", ["Menunggu hasil Kaggle."])
    pts = []
    for c in RS.CLASSES:
        e = AD.EFFECTIVE[RS.PRETTY[c]]
        rec = [RS.mean("B", "F2", s, "xgb", "9c", f"rec_{c}") for s in ("P3a", "P3b")]
        worst = min(r for r in rec if r is not None)
        pts.append((c, e[1] + e[3], e[0] + e[2], max(1 - worst, 1e-4)))
    fig, ax = plt.subplots(figsize=(W, 3.5))
    xt, yt = 1e3, 0.1
    for (x0, x1, y0, y1, fc) in ((0.6, xt, 1e-5, yt, "#fff6d6"), (xt, 2e6, 1e-5, yt, "#e7f6ea"),
                                 (xt, 2e6, yt, 4, "#fdecec"), (0.6, xt, yt, 4, PLANE)):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec="none", zorder=0))
    ax.axvline(xt, color=AXIS, lw=0.9, ls=(0, (4, 2)))
    ax.axhline(yt, color=AXIS, lw=0.9, ls=(0, (4, 2)))
    quad = ((1.0, 1.3e-5, "BUKTI TIPIS · skor tinggi, flow yang diuji sedikit", "#8a5a00", "left", "top"),
            (1.6e6, 1.3e-5, "BERTAHAN · banyak flow, tetap dikenali di BS lain", "#006c10", "right", "top"),
            (1.6e6, 3.4, "RAPUH LINTAS LOKASI · banyak flow, gagal saat lokasi berganti", CRIT, "right", "bottom"),
            (1.0, 3.4, "TAK TERUJI · flow sedikit dan gagal", INK2, "left", "bottom"))
    for x, y, t, c, ha, va in quad:
        ax.text(x, y, t, ha=ha, va=va, fontsize=6.4, weight="bold", color=c)
    mx = max(p[2] for p in pts)
    for c, flows, rows, miss in pts:
        colr = CRIT if miss > yt else (YELLOW if flows < xt else BLUE)
        ax.scatter([flows], [miss], s=25 + 360 * np.sqrt(rows / mx), color=colr, alpha=0.85, ec="#ffffff", lw=1,
                   zorder=3)
        dx, dy, ha = REL_OFFSET[c]
        lab = f"{RS.PRETTY[c]} ({'≤ 0,01' if miss <= 1e-4 else RS.num(miss * 100, 2)}%)"
        ax.annotate(lab, (flows, miss), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                    fontsize=6.4, color=INK, zorder=4)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.6, 2e6)
    ax.set_ylim(4, 1e-5)  # terbalik: kegagalan kecil di atas
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1], ["≤ 0,01%", "0,1%", "1%", "10%", "100%"])
    ax.set_xticks([1, 10, 100, 1e3, 1e4, 1e5, 1e6], ["1", "10", "100", "1.000", "10.000", "100.000", "1 juta"])
    ax.minorticks_off()
    ax.grid(False)
    ax.set_xlabel("jumlah flow 5-tuple unik (BS1 + BS2), skala log; bukan jumlah sesi")
    ax.set_ylabel("1 − recall terburuk lintas BS")
    save(fig, name)


def fig_scorecard():
    """Kerangka audit lima lapis: pertanyaan, uji, bukti final, dan status (scorecard)."""
    name = "fig_scorecard"
    if not RS.AVAILABLE:
        return placeholder(name, "Kerangka audit lima lapis", ["Menunggu hasil Kaggle."])
    m = RS.mean
    import readiness as RD
    per_h = RD.FLOWS_PER_HOUR[1]   # flow Benign per jam di BS1 (BS uji arah BS2→BS1)
    a_acc = m("A", "F2", "P1", "xgb", "9c", "acc")
    f2b, f3b = m("B", "F2", "P3b", "xgb", "bin", "flow_fpr"), m("B", "F3", "P3b", "xgb", "bin", "flow_fpr")
    L = [(VIOLET, "Posisi record", "Apakah kolom pembukuan (Seq, Offset) membawa informasi label?", "E1",
          f"Dua kolom pembukuan saja memberi akurasi {RS.pct(m('A', 'F0', 'P1', 'dt', '9c', 'acc'))} (9 kelas), "
          f"di atas batas 76,85% yang dapat dicapai 46 fitur trafik.", "Didukung", GOOD),
         (RED, "Integritas label", "Apakah ada paket sama yang berlabel bertentangan?", "Audit\nE3, E8",
          f"281.529 salinan UDP Flood berlabel Benign. XGBoost data A: akurasi {RS.pct(a_acc)} "
          f"({RS.num(a_acc / AD.CEILING[('A', '9 kelas')][0] * 10000, 1)}% dari batas); FPR "
          f"{RS.pct(m('A', 'F2', 'P1', 'xgb', '9c', 'fpr'))} turun ke {RS.pct(m('B', 'F2', 'P1', 'xgb', '9c', 'fpr'))}.",
          "Didukung", GOOD),
         (AQUA, "Unit evaluasi", "Apakah skor naik karena potongan yang sama ada di latih dan tes?", "E3",
          f"Per flow hampir tak berubah (tanpa ICMP {RS.f4(m('B', 'F2', 'P1', 'xgb', '9c', 'macro_f1_noICMP'))} → "
          f"{RS.f4(m('B', 'F2', 'P2flow', 'xgb', '9c', 'macro_f1_noICMP'))}), tetapi flow lebih halus dari sesi; "
          "hanya uji antar-BS yang memisahkan sesi.", "Sebagian", WARN),
         (YELLOW, "Lokasi & TTL", "Apakah model tetap bekerja di base station lain?", "E4, E5\nE10",
          f"XGBoost {RS.f4(m('B', 'F2', 'P3a', 'xgb', '9c', 'macro_f1'))} vs "
          f"{RS.f4(m('B', 'F2', 'P3b', 'xgb', '9c', 'macro_f1'))} (per flow "
          f"{RS.f4(m('B', 'F2', 'P3b', 'xgb', '9c', 'flow_macro_f1'))}); SYN Flood terdeteksi "
          f"{RS.pct(m('B', 'F2', 'P3b', 'xgb', 'bin', 'det_SYNFlood'))} → "
          f"{RS.pct(m('B', 'F3', 'P3b', 'xgb', 'bin', 'det_SYNFlood'))} tanpa TTL/hop.", "Didukung", GOOD),
         (BLUE, "Dampak operasional", "Berapa beban alarm palsu dan serangan lolos bagi analis?", "E5\n+ Pers.",
          f"Alarm palsu per flow ≈ {RS.num(f2b * per_h, 1)}/jam sambil meloloskan 2.871 SYN Flood; tanpa TTL/hop "
          f"≈ {RS.num(f3b * per_h, 1)}/jam dan hanya 2 yang lolos.", "Terukur", GOOD)]
    fig, ax = canvas(W, 4.0, 13, 8.0)
    hy = 7.62
    for x, t, ha in ((0.25, "Lapis", "left"), (2.75, "Pertanyaan audit", "left"), (6.15, "Uji", "center"),
                     (6.85, "Bukti kunci (hasil final)", "left"), (12.1, "Status", "center")):
        ax.text(x, hy, t, ha=ha, va="center", fontsize=7, weight="bold", color=INK2)
    rh, step = 1.3, 1.43
    for i, (c, layer, q, test, ev, st, sc) in enumerate(L):
        y0 = 6.95 - i * step - rh
        ax.add_patch(FancyBboxPatch((0.05, y0), 12.9, rh, boxstyle="round,pad=0,rounding_size=0.08", fc=PLANE,
                                    ec="#e2e2e2", lw=0.7, zorder=1))
        ax.add_patch(Rectangle((0.05, y0), 0.12, rh, fc=c, ec="none", zorder=2))
        ax.add_patch(Circle((0.62, y0 + rh / 2), 0.3, fc=c, ec="#ffffff", lw=1.2, zorder=3))
        ax.text(0.62, y0 + rh / 2, str(i + 1), ha="center", va="center", fontsize=9, weight="bold",
                color="#0b0b0b" if c == YELLOW else "#ffffff", zorder=4)
        ax.text(1.05, y0 + rh / 2, "\n".join(textwrap.wrap(layer, 12)), ha="left", va="center", fontsize=7.2,
                weight="bold", color=INK, linespacing=1.15)
        ax.text(2.75, y0 + rh / 2, "\n".join(textwrap.wrap(q, 27)), ha="left", va="center", fontsize=6.3,
                color=INK, linespacing=1.25)
        ax.text(6.15, y0 + rh / 2, test, ha="center", va="center", fontsize=6.4, weight="bold", color=INK2,
                linespacing=1.2)
        ax.text(6.85, y0 + rh / 2, "\n".join(textwrap.wrap(ev, 42)), ha="left", va="center", fontsize=6.2,
                color=INK, linespacing=1.25)
        ax.add_patch(FancyBboxPatch((11.45, y0 + rh / 2 - 0.27), 1.3, 0.54, boxstyle="round,pad=0,rounding_size=0.27",
                                    fc=sc, ec="none", zorder=3))
        ax.text(12.1, y0 + rh / 2, st, ha="center", va="center", fontsize=6.8, weight="bold",
                color="#0b0b0b" if sc == WARN else "#ffffff", zorder=4)
    save(fig, name)


def fig_alarms():
    """Menerjemahkan FPR menjadi alarm palsu per jam."""
    import readiness as RD
    fpr = np.logspace(-5, -0.3, 200)
    per_h = RD.FLOWS_PER_HOUR[1]   # flow Benign per jam di BS1
    fig, ax = plt.subplots(figsize=(W, 2.6))
    ax.plot(fpr * 100, fpr * per_h, color=BLUE, lw=2)
    for f, lab in ((0.0001, "0,01%"), (0.001, "0,1%"), (0.01, "1%"), (0.1, "10%")):
        v = f * per_h
        ax.scatter([f * 100], [v], s=30, color=BLUE, zorder=3, edgecolor="#ffffff")
        ax.annotate(f"FPR {lab} → {RS.num(v, 1 if v < 10 else 0)} alarm/jam", (f * 100, v), xytext=(7, -9),
                    textcoords="offset points", fontsize=6.6)
    ax.axhspan(0.01, 1, color=GOOD, alpha=0.08)
    ax.axhspan(100, 1e5, color=CRIT, alpha=0.06)
    ax.text(0.0013, 0.015, "≤ 1 alarm palsu/jam (batas ilustratif)", fontsize=6.6, color="#006c10")
    ax.text(0.0013, 1.2e4, "≥ 100 alarm palsu/jam (batas ilustratif)", fontsize=6.6, color=CRIT)
    if RS.AVAILABLE:
        for cfg, lab, c in ((("B", "F2", "P3b", "xgb", "bin"), "biner F2, BS2→BS1", ORANGE),
                            (("B", "F3", "P3b", "xgb", "bin"), "biner F3, BS2→BS1", AQUA)):
            v = RS.mean(*cfg, "flow_fpr")
            if v:
                ax.scatter([v * 100], [v * per_h], s=55, marker="D", color=c, zorder=4, label=lab)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(loc="lower right", fontsize=6.8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e-3, 60)
    ax.set_ylim(0.01, 3e4)
    ax.set_xticks([0.01, 0.1, 1, 10], ["0,01", "0,1", "1", "10"])
    yt = [0.01, 0.1, 1, 10, 100, 1000, 10000]
    ax.set_yticks(yt, ["0,01", "0,1", "1", "10", "100", "1.000", "10.000"])
    ax.minorticks_off()
    ax.set_xlabel("FPR per flow (%)")
    ax.set_ylabel("alarm palsu per jam di BS1")
    save(fig, "fig_alarms")


def fig_twostage():
    """Usulan IDS dua tahap untuk operasi jaringan."""
    fig, ax = canvas(W, 3.15, 13, 6.3)
    u = 1.3  # geser seluruh diagram ke atas untuk memberi ruang kartu bukti
    box(ax, 0.0, 1.9 + u, 1.9, 1.2, "Record flow\nArgus\n(per BS)", fc=PLANE, ec=INK2, size=6.8)
    box(ax, 2.5, 1.9 + u, 2.5, 1.2, "Tahap 1\nDetektor biner\ntanpa TTL/hop (F3)", fc="#eef5fd", ec=BLUE, size=6.8,
        weight="bold")
    box(ax, 5.7, 3.4 + u, 2.2, 1.0, "Benign\n→ log saja", fc=PLANE, ec=AXIS, size=6.6)
    box(ax, 5.7, 0.6 + u, 2.4, 1.2, "Tahap 2\nKlasifikasi jenis\ndengan TTL (F2)", fc="#fff4ec", ec=ORANGE, size=6.8,
        weight="bold")
    box(ax, 8.8, 0.6 + u, 2.0, 1.2, "Agregasi\nper flow\n(suara terbanyak)", fc=PLANE, ec=INK2, size=6.6)
    box(ax, 11.3, 0.6 + u, 1.7, 1.2, "Alarm SOC\n+ jenis\nserangan", fc="#fdecec", ec=CRIT, size=6.6, weight="bold")
    arrow(ax, (1.9, 2.5 + u), (2.5, 2.5 + u))
    arrow(ax, (5.0, 2.8 + u), (5.7, 3.8 + u))
    arrow(ax, (5.0, 2.2 + u), (5.7, 1.3 + u))
    arrow(ax, (8.1, 1.2 + u), (8.8, 1.2 + u))
    arrow(ax, (10.8, 1.2 + u), (11.3, 1.2 + u))
    ax.text(5.25, 3.65 + u, "normal", fontsize=6.3, color=INK2, ha="right")
    ax.text(5.25, 1.45 + u, "serangan", fontsize=6.3, color=INK2, ha="right")
    box(ax, 8.6, 3.2 + u, 4.4, 1.5, "Validasi lokal sebelum dipasang di BS baru: ukur recall per kelas dan alarm "
        "palsu per jam pada trafik setempat.", fc=PH_FILL, ec=YELLOW, size=6.4, wrap=42)
    if RS.AVAILABLE:  # bukti terukur tiap tahap (uji terpisah; pipeline gabungan belum diuji)
        b3, b2 = ("B", "F3", "P3b", "xgb", "bin"), ("B", "F2", "P3b", "xgb", "bin")
        s1 = (f"Bukti tahap 1 (latih BS2, uji BS1): SYN Flood terdeteksi {RS.pct(RS.mean(*b2, 'det_SYNFlood'))} "
              f"→ {RS.pct(RS.mean(*b3, 'det_SYNFlood'))}; FPR per flow {RS.pct(RS.mean(*b2, 'flow_fpr'), 3)} → "
              f"{RS.pct(RS.mean(*b3, 'flow_fpr'), 3)}")
        c2, c3 = ("B", "F2", "P3a", "xgb", "9c"), ("B", "F3", "P3a", "xgb", "9c")
        s2 = (f"Bukti tahap 2 (latih BS1, uji BS2): recall UDP Scan {RS.pct(RS.mean(*c2, 'rec_UDPScan'))} "
              f"dengan TTL, {RS.pct(RS.mean(*c3, 'rec_UDPScan'))} tanpa TTL")
        box(ax, 0.0, 0.75, 6.35, 1.05, s1, fc="#eef5fd", ec=BLUE, size=6.1, wrap=58, lw=0.7)
        box(ax, 6.65, 0.75, 6.35, 1.05, s2, fc="#fff4ec", ec=ORANGE, size=6.1, wrap=58, lw=0.7)
    ax.text(0, 0.25, "Alasan: TTL membuat SYN Flood lolos pada tahap deteksi, tetapi membantu membedakan UDP Scan dari "
            "UDP Flood pada tahap penamaan jenis.", fontsize=6.4, color=INK2)
    save(fig, "fig_twostage")


def fig_checklist():
    """Protokol evaluasi IDS yang jujur (infografis)."""
    steps = [("1", "Verifikasi berkas", "Cocokkan SHA-256 dengan repositori resmi."),
             ("2", "Audit label", "Cari paket yang sama di lebih dari satu titik capture."),
             ("3", "Buang penanda", "Seq, Offset, Rank, IdleTime, IP, dan port bukan fitur."),
             ("4", "Bagi per sesi", "Pisahkan sesi atau titik capture; flow 5-tuple saja belum cukup."),
             ("5", "Uji lintas lokasi", "Latih di satu BS, uji di BS lain, dua arah."),
             ("6", "Laporkan per kelas", "Recall tiap serangan, FPR, dan alarm palsu per jam.")]
    fig, ax = canvas(W, 2.2, 12, 4.2)
    cols = [BLUE, ORANGE, AQUA, YELLOW, VIOLET, GREEN]
    for i, ((n, head, body), c) in enumerate(zip(steps, cols)):
        x = i * 2.0
        ax.add_patch(FancyBboxPatch((x + 0.05, 0.1), 1.85, 3.3, boxstyle="round,pad=0,rounding_size=0.08",
                                    fc=PLANE, ec="#dddddd", lw=0.8))
        ax.add_patch(Circle((x + 0.975, 3.4), 0.42, fc=c, ec="#ffffff", lw=1.5, zorder=3))
        ax.text(x + 0.975, 3.4, n, ha="center", va="center", fontsize=11, weight="bold",
                color="#0b0b0b" if c == YELLOW else "#ffffff", zorder=4)
        ax.text(x + 0.975, 2.5, "\n".join(textwrap.wrap(head, 12)), ha="center", va="center", fontsize=7,
                weight="bold", linespacing=1.2)
        ax.text(x + 0.975, 1.25, "\n".join(textwrap.wrap(body, 18)), ha="center", va="center", fontsize=5.9,
                color=INK2, linespacing=1.3)
        if i < len(steps) - 1:
            arrow(ax, (x + 1.92, 3.4), (x + 2.03, 3.4), color=AXIS)
    save(fig, "fig_checklist")


# ======================================================== tambahan v2: abstrak grafis, konsep, NIDD Gate
# Token status dari docs/prototype/04_DESIGN_BRIEF.md §3.1 (dipakai gambar NIDD Gate supaya sama dengan prototype)
ST = {"pass": ("#2a9a5a", "#e4f4ea", "#177340", "✓", "Lolos"),
      "warn": ("#e39a12", "#fdf3da", "#855a00", "!", "Waspada"),
      "fail": ("#d8402a", "#fcebe7", "#a52c1b", "✕", "Gagal"),
      "na": ("#7d8088", "#efedea", "#55565b", "–", "N/A")}
VERDICT = {"ready": ("pass", "Siap"), "validate": ("warn", "Validasi dulu"), "not_ready": ("fail", "Tidak siap")}
LEAK = "#7c4ddb"
SIGNAL = "#0b7285"
GROUND = "#f5f4f1"


def pill(ax, x, y, w, h, text, fc, color, size=6.5, weight="bold", ec="none", lw=0.8, z=3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={h / 2}", fc=fc, ec=ec, lw=lw,
                                zorder=z))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, weight=weight, color=color,
            zorder=z + 1)


def status_dot(ax, x, y, status, r=0.2):
    full, soft, ink, sym, _ = ST[status]
    ax.add_patch(Circle((x, y), r, fc=soft, ec=full, lw=1.1, zorder=3))
    ax.text(x, y, sym, ha="center", va="center", fontsize=7, weight="bold", color=ink, family=SYM, zorder=4)


def fig_abstract():
    """Abstrak grafis: lapis demi lapis dari 99% yang dilaporkan sampai vonis kesiapan."""
    import readiness as RD
    m = RS.mean
    acc_pos = m("A", "F0", "P1", "dt", "9c", "acc")
    lab, cross = m("B", "F2", "P1", "xgb", "9c", "macro_f1"), m("B", "F2", "P3b", "xgb", "9c", "macro_f1")
    syn2, syn3 = m("B", "F2", "P3b", "xgb", "bin", "det_SYNFlood"), m("B", "F3", "P3b", "xgb", "bin", "det_SYNFlood")
    verdicts = [r["verdict"] for r in RD.table()]
    fig, ax = canvas(W, 3.55, 13, 7.1)
    ax.text(0.05, 6.85, "Apa yang sebenarnya diukur skor 99% pada 5G-NIDD?", fontsize=10.5, weight="bold", va="top")
    ax.text(0.05, 6.33, "Audit forensik berkas resmi + 243 run eksperimen (Decision Tree, Random Forest, XGBoost), "
            "dikupas satu lapis sumber skor setiap langkah", fontsize=6.8, color=INK2, va="top")
    cards = [(NEUTRAL, "#4a4a4a", "DILAPORKAN", "99,48%", "akurasi multikelas,\npembagian acak\n(paper asli)"),
             (LEAK, LEAK, "1 · BOCORAN POSISI", RS.pct(acc_pos), "akurasi dari Seq +\nOffset saja, tanpa\nfitur trafik"),
             (RED, RED, "2 · LABEL SALAH", "76,85%", "batas akurasi data\nasli: 281.529 salinan\nberlabel Benign"),
             (BLUE, BLUE, "3 · LABEL BERSIH", RS.f4(lab), "macro-F1 XGBoost,\nuji acak di lab"),
             (ORANGE, ORANGE, "4 · PINDAH LOKASI", RS.f4(cross), "macro-F1 latih BS2,\nuji BS1; peringkat\nmodel terbalik"),
             (YELLOW, "#9a6a00", "5 · JALAN PINTAS", RS.pct(syn2), f"deteksi SYN Flood\nXGBoost BS2→BS1;\n"
              f"{RS.pct(syn3)} tanpa TTL")]
    cw, gap, y0, ch = 1.95, 0.2, 2.35, 3.45
    for i, (c, ink, head, big, sub) in enumerate(cards):
        x = 0.05 + i * (cw + gap)
        ax.add_patch(FancyBboxPatch((x, y0), cw, ch, boxstyle="round,pad=0,rounding_size=0.12", fc="#ffffff", ec=c,
                                    lw=1.3, zorder=2))
        ax.add_patch(FancyBboxPatch((x, y0 + ch - 0.62), cw, 0.62, boxstyle="round,pad=0,rounding_size=0.12", fc=c,
                                    ec=c, lw=1.3, zorder=2))
        ax.add_patch(Rectangle((x, y0 + ch - 0.62), cw, 0.3, fc=c, ec="none", zorder=2))
        ax.text(x + cw / 2, y0 + ch - 0.31, head, ha="center", va="center", fontsize=5.6, weight="bold",
                color="#0b0b0b" if c == YELLOW else "#ffffff", zorder=3)
        ax.text(x + cw / 2, y0 + 1.95, big, ha="center", va="center", fontsize=13.5, weight="bold", color=ink,
                zorder=3)
        ax.text(x + cw / 2, y0 + 0.75, sub, ha="center", va="center", fontsize=5.9, color=INK2, zorder=3,
                linespacing=1.3)
        if i < len(cards) - 1:
            arrow(ax, (x + cw + 0.02, y0 + 1.95), (x + cw + gap - 0.02, y0 + 1.95), color=INK2, lw=1.0, ms=7)
    # pita vonis
    ax.add_patch(FancyBboxPatch((0.05, 0.1), 12.9, 1.85, boxstyle="round,pad=0,rounding_size=0.12", fc=GROUND,
                                ec="#ddd8cf", lw=0.8, zorder=1))
    n_ready = verdicts.count("ready")
    ax.text(0.35, 1.5, f"NIDD Gate: {n_ready} dari {len(verdicts)} konfigurasi lintas-BS berstatus Siap",
            fontsize=7.8, weight="bold", va="center", zorder=3)
    ax.text(0.35, 1.03, "Model yang dipindah ke base station baru harus divalidasi ulang di trafik setempat.",
            fontsize=6.2, color=INK2, va="center", zorder=3)
    for k, (t, c) in enumerate((("Pisahkan sesi saat uji", BLUE), ("Uji lintas BS, dua arah", ORANGE),
                                ("Recall per serangan + alarm/jam", AQUA))):
        pill(ax, 0.35 + k * 2.8, 0.3, 2.65 if k < 2 else 3.2, 0.4, t, "#ffffff", INK, size=5.1, ec=c, lw=1.0)
    for k, (key, (st, word)) in enumerate(VERDICT.items()):
        full, soft, ink, sym, _ = ST[st]
        x = 9.4 + k * 1.2
        ax.add_patch(FancyBboxPatch((x, 0.4), 1.12, 1.2, boxstyle="round,pad=0,rounding_size=0.1", fc=soft, ec=full,
                                    lw=1.2, zorder=3))
        ax.text(x + 0.56, 1.15, str(verdicts.count(key)), ha="center", va="center", fontsize=12, weight="bold",
                color=ink, zorder=4)
        ax.text(x + 0.56, 0.68, word, ha="center", va="center", fontsize=4.7, weight="bold", color=ink, zorder=4)
    save(fig, "fig_abstract")


def fig_shortcut():
    """Ilustrasi konsep shortcut learning pada 5G-NIDD: aturan TTL yang benar di BS2, salah di BS1."""
    m = RS.mean
    det = m("B", "F2", "P3b", "xgb", "bin", "det_SYNFlood")
    det3 = m("B", "F3", "P3b", "xgb", "bin", "det_SYNFlood")
    n_syn = 4792
    lolos = round((1 - det) * n_syn)
    fig, ax = canvas(W, 2.75, 13, 5.5)
    # panel kiri: dunia latih BS2
    ax.add_patch(FancyBboxPatch((0.05, 0.3), 4.3, 4.85, boxstyle="round,pad=0,rounding_size=0.12", fc=PLANE,
                                ec="#dddddd", lw=0.8))
    ax.text(2.2, 4.8, "Dilatih di BS2", ha="center", fontsize=8, weight="bold")
    ax.text(2.2, 4.38, "sebaran sTtl pada data latih", ha="center", fontsize=6.2, color=INK2)
    rows = [("sTtl 63", "SYN Flood", 4929, ORANGE), ("sTtl 64 / 255", "hanya Benign", 15529, BLUE)]
    for k, (lab, who, v, c) in enumerate(rows):
        y = 3.3 - k * 1.25
        ax.text(0.3, y + 0.42, lab, fontsize=6.6, weight="bold", va="center")
        ax.add_patch(Rectangle((0.3, y - 0.2), 3.6 * v / 15529, 0.38, fc=c, ec="none"))
        ax.text(0.3, y - 0.47, f"{idn(v)} record · {who}", fontsize=6, color=INK2, va="center")
    ax.text(2.2, 0.62, "Di BS2, sTtl 64 tidak pernah muncul\npada serangan apa pun", ha="center", fontsize=6,
            color=INK2, linespacing=1.3)
    # aturan di tengah
    box(ax, 4.85, 2.1, 3.2, 1.55, "Aturan yang\ndipelajari model:\n\"sTtl 64 → normal\"", fc="#f0eafd",
        ec=LEAK, size=6.8, weight="bold", color="#5b33b0", ls=(0, (4, 2)), lw=1.2)
    ax.text(6.45, 1.55, "benar di BS2, tetapi hanya\nciri lokasi, bukan perilaku", ha="center", fontsize=6,
            color=INK2, linespacing=1.3)
    arrow(ax, (4.38, 2.88), (4.82, 2.88), color=LEAK, lw=1.2)
    arrow(ax, (8.08, 2.88), (8.6, 2.88), color=LEAK, lw=1.2)
    # panel kanan: dunia uji BS1
    ax.add_patch(FancyBboxPatch((8.65, 0.3), 4.3, 4.85, boxstyle="round,pad=0,rounding_size=0.12", fc=PLANE,
                                ec="#dddddd", lw=0.8))
    ax.text(10.8, 4.8, "Dipasang di BS1", ha="center", fontsize=8, weight="bold")
    ax.text(10.8, 4.38, f"{idn(n_syn)} SYN Flood BS1 · XGBoost biner", ha="center", fontsize=6.2,
            color=INK2)
    cols, rws = 20, 6   # 120 ikon, satu ikon ≈ 40 record
    n_bad = round(cols * rws * (1 - det))
    for k in range(cols * rws):
        cx = 8.95 + (k % cols) * 0.19
        cy = 3.75 - (k // cols) * 0.27
        bad = k < n_bad
        ax.add_patch(Rectangle((cx, cy), 0.14, 0.2, fc=CRIT if bad else GOOD, ec="none", alpha=0.9 if bad else 0.75))
    ax.text(8.95, 1.95, f"■ {idn(lolos)} lolos sebagai Benign\n   (= jumlah SYN Flood ber-sTtl 64/255)", fontsize=6.2, color=CRIT,
            weight="bold", family=SYM)
    ax.text(8.95, 1.2, f"■ {idn(n_syn - lolos)} terdeteksi ({RS.pct(det)})", fontsize=6.2, color="#177340",
            weight="bold", family=SYM)
    ax.text(10.8, 0.62, f"TTL/hop dibuang: {RS.pct(det3)} terdeteksi", ha="center", fontsize=6.3, weight="bold",
            color=INK)
    save(fig, "fig_shortcut")


def fig_niddgate():
    """NIDD Gate: alur keputusan lima gate (atas) dan arsitektur prototype (bawah)."""
    fig, ax = canvas(W, 4.1, 13, 8.2)
    ax.text(0.05, 8.0, "a  Mesin vonis", fontsize=8, weight="bold", va="top")
    box(ax, 0.05, 5.15, 2.0, 2.15, "Konfigurasi\n\nmodel · fitur\nversi data\nBS latih → uji\ntarget", fc=GROUND,
        ec="#cfc8bc", size=6.3)
    gates = [("G1", "Bocoran\nposisi", "fitur tanpa\nSeq/Offset"), ("G2", "Integritas\nlabel", "data bersih\n(versi B)"),
             ("G3", "Unit\nevaluasi", "skor baris −\nskor flow"), ("G4", "Pindah\nlokasi", "skor lab −\nskor BS baru"),
             ("G5", "Jalan pintas\nTTL", "deteksi kelas\ndengan TTL")]
    for i, (g, name, rule) in enumerate(gates):
        x = 2.45 + i * 1.47
        ax.add_patch(FancyBboxPatch((x, 5.15), 1.32, 2.15, boxstyle="round,pad=0,rounding_size=0.1", fc="#ffffff",
                                    ec=SIGNAL, lw=1.0, zorder=2))
        ax.text(x + 0.66, 6.95, g, ha="center", va="center", fontsize=7.5, weight="bold", color=SIGNAL, zorder=3)
        ax.text(x + 0.66, 6.33, name, ha="center", va="center", fontsize=5.9, weight="bold", zorder=3,
                linespacing=1.15)
        ax.text(x + 0.66, 5.55, rule, ha="center", va="center", fontsize=5.1, color=INK2, zorder=3, linespacing=1.15)
    arrow(ax, (2.07, 6.22), (2.43, 6.22))
    arrow(ax, (9.79, 6.22), (10.15, 6.22))
    ax.text(10.2, 7.25, "Aturan vonis", fontsize=6.4, weight="bold")
    for k, (key, (st, word)) in enumerate(VERDICT.items()):
        full, soft, ink, sym, _ = ST[st]
        y = 6.5 - k * 0.62
        pill(ax, 10.15, y, 1.45, 0.46, word, soft, ink, size=5.4, ec=full)
    rules = ["tidak ada WARN/FAIL;\nsemua kelas ≥ 0,90", "ada WARN, kelas < 0,90,\natau alarm > anggaran",
             "ada FAIL, kelas < 0,50,\natau alarm > 10× anggaran"]
    for k, r in enumerate(rules):
        ax.text(11.7, 6.73 - k * 0.62, r, fontsize=4.5, color=INK2, va="center", linespacing=1.1)
    ax.text(0.05, 4.62, "ICMP Flood (1 flow per BS) selalu \"tidak cukup data\" dan tidak ikut aturan. Alarm palsu per "
            "jam = FPR per flow × flow Benign per jam di BS uji; anggaran awal 10 alarm/jam.", fontsize=5.6,
            color=INK2)
    # arsitektur
    ax.text(0.05, 4.05, "b  Arsitektur prototipe", fontsize=8, weight="bold", va="top")
    ax.add_patch(FancyBboxPatch((0.05, 0.1), 5.0, 3.35, boxstyle="round,pad=0,rounding_size=0.1", fc=GROUND,
                                ec="#ddd8cf", lw=0.7, ls=(0, (4, 2))))
    ax.text(0.25, 3.15, "OFFLINE (sekali, laptop tim)", fontsize=5.6, weight="bold", color=INK2)
    box(ax, 0.25, 1.75, 2.1, 1.1, "243 run Kaggle\n+ log audit\n+ berkas Etsin", fc="#ffffff", ec=AXIS, size=5.8)
    box(ax, 2.75, 1.75, 2.1, 1.1, "Pipeline Python\nimpor hasil,\nlaju alarm, 8 model", fc="#ffffff", ec=AXIS, size=5.8)
    box(ax, 1.5, 0.3, 2.1, 1.05, "nidd.db (read-only)\n+ model .joblib", fc="#eef5fd", ec=BLUE, size=5.8,
        weight="bold")
    arrow(ax, (2.37, 2.3), (2.73, 2.3))
    arrow(ax, (3.8, 1.73), (3.2, 1.37))
    ax.text(5.6, 3.15, "ONLINE", fontsize=5.6, weight="bold", color=INK2)
    box(ax, 5.6, 1.75, 2.35, 1.1, "FastAPI · HF Spaces\nmesin vonis, replay,\ncek CSV unggahan", fc="#ffffff",
        ec=SIGNAL, size=5.8, weight="bold")
    box(ax, 5.6, 0.3, 2.35, 1.05, "app.db: triase alarm\n& sign-off\n(label Demo)", fc="#e9effc",
        ec="#3b6fd4", size=5.5)
    box(ax, 8.45, 1.75, 2.15, 1.1, "Next.js · Vercel\nlayar Kesiapan,\nBukti, Data Trust", fc="#ffffff", ec=SIGNAL, size=5.8,
        weight="bold")
    arrow(ax, (3.62, 0.82), (5.58, 2.05), rad=-0.15)
    arrow(ax, (6.78, 1.73), (6.78, 1.37))
    arrow(ax, (7.97, 2.3), (8.43, 2.3))
    roles = [("Network Manager", "vonis & sign-off"), ("Security Analyst", "bukti 243 run"),
             ("Operator NOC", "replay & triase alarm")]
    for k, (r, d) in enumerate(roles):
        y = 2.55 - k * 1.0
        ax.add_patch(FancyBboxPatch((11.05, y), 1.9, 0.78, boxstyle="round,pad=0,rounding_size=0.1", fc=PLANE,
                                    ec="#dddddd", lw=0.7))
        ax.text(12.0, y + 0.52, r, ha="center", va="center", fontsize=5.6, weight="bold")
        ax.text(12.0, y + 0.22, d, ha="center", va="center", fontsize=5.1, color=INK2)
        arrow(ax, (10.62, 2.3), (11.03, y + 0.39), color=AXIS, lw=0.8, ms=6)
    save(fig, "fig_niddgate")


def fig_readiness():
    """Matriks vonis NIDD Gate untuk 16 konfigurasi lintas base station (hasil Kaggle + aturan TRD §5)."""
    import readiness as RD
    rows = RD.table()
    mname = {"dt": "Decision Tree", "rf": "Random Forest", "xgb": "XGBoost"}
    fname = {"F1": "48 fitur (+Seq/Offset)", "F2": "46 fitur", "F3": "42 fitur (tanpa TTL/hop)",
             "Fsrc": "14 fitur sisi sumber"}
    n = len(rows)
    rh = 0.5
    H = n * rh + 1.35
    fig, ax = canvas(W, H * 0.47, 13, H)
    top = H - 0.95
    heads = [(0.1, "Konfigurasi", "left"), (4.55, "Arah", "center"), (5.55, "G1", "center"), (6.15, "G2", "center"),
             (6.75, "G3", "center"), (7.35, "G4", "center"), (7.95, "G5", "center"),
             (9.45, "Deteksi terendah", "center"), (10.95, "Alarm/jam", "center"), (12.2, "Vonis", "center")]
    for x, t, ha in heads:
        ax.text(x, top + 0.5, t, ha=ha, va="center", fontsize=6.3, weight="bold", color=INK2)
    for i, r in enumerate(rows):
        y = top - i * rh
        if i % 2 == 0:
            ax.add_patch(Rectangle((0.0, y - rh * 2 + 0.02), 13, rh * 2 - 0.04, fc=PLANE, ec="none", zorder=0))
            ax.text(0.1, y - rh * 0.55, mname[r["model"]], fontsize=6.3, va="center", weight="bold")
            ax.text(0.1, y - rh * 1.45, f"{fname[r['feat']]} · data {r['data']}", fontsize=5.8, va="center",
                    color=INK2)
        ax.text(4.55, y - rh / 2, f"BS{r['train']}→BS{r['test']}", ha="center", va="center", fontsize=6)
        for k, g in enumerate(("G1", "G2", "G3", "G4", "G5")):
            status_dot(ax, 5.55 + k * 0.6, y - rh / 2, r["gates"][g], r=0.17)
        wd = r["worst_det"]
        st = "pass" if wd >= 0.9 else "warn" if wd >= 0.5 else "fail"
        ax.text(9.45, y - rh / 2, f"{RS.PRETTY[r['worst']]} {RS.pct(wd, 1)}", ha="center", va="center",
                fontsize=5.9, color=ST[st][2], weight="bold" if st != "pass" else "normal")
        al = "-" if r["alarms"] is None else ("< 1" if r["alarms"] < 1 else RS.num(r["alarms"], 1))
        ax.text(10.95, y - rh / 2, al, ha="center", va="center", fontsize=6)
        vst, vword = VERDICT[r["verdict"]]
        pill(ax, 11.55, y - rh / 2 - 0.17, 1.3, 0.34, vword, ST[vst][1], ST[vst][2], size=5.6, ec=ST[vst][0])
    ly = 0.25
    for k, s in enumerate(("pass", "warn", "fail", "na")):
        status_dot(ax, 0.3 + k * 1.55, ly, s, r=0.14)
        ax.text(0.52 + k * 1.55, ly, ST[s][4], va="center", fontsize=5.8, color=INK2)
    ax.text(6.4, ly, "\"-\": laju alarm hanya dihitung untuk data B. N/A: tidak ada run pembagian acak.",
            va="center", fontsize=5.5, color=INK2)
    save(fig, "fig_readiness")


def fig_niddgate_ui():
    """Rancangan layar Kesiapan NIDD Gate, diisi angka nyata konfigurasi default (XGBoost, 46 fitur, BS2→BS1)."""
    import readiness as RD
    a = RD.assess("xgb", "F2", "B", 2)
    cfg = ("B", "F2", "P3b", "xgb", "9c")
    fig, ax = canvas(W, 4.3, 13, 8.6)
    ax.add_patch(FancyBboxPatch((0.05, 0.05), 12.9, 8.45, boxstyle="round,pad=0,rounding_size=0.15", fc=GROUND,
                                ec="#cfc8bc", lw=0.9))
    ax.add_patch(Rectangle((0.05, 8.0), 12.9, 0.38, fc="#e9e5de", ec="none"))
    for k, c in enumerate(("#ec6a5e", "#f4bf4f", "#61c554")):
        ax.add_patch(Circle((0.35 + k * 0.28, 8.19), 0.08, fc=c, ec="none"))
    ax.text(6.5, 8.19, "nidd-gate.vercel.app/?model=xgb&feat=F2&data=B&train=2&target=9c", ha="center",
            va="center", fontsize=5, color=INK2)
    # sidebar
    ax.add_patch(Rectangle((0.05, 0.05), 2.2, 7.95, fc="#e9e5de", ec="none"))
    ax.text(0.3, 7.55, "◆ NIDD Gate", fontsize=7.4, weight="bold", color=SIGNAL, family=SYM)
    menu = [("Putuskan", None), ("Kesiapan", True), ("Ilusi 99%", False), ("Periksa", None), ("Replay NOC", False),
            ("Bukti (243)", False), ("Data Trust", False), ("Coba", None), ("Cek data Anda", False)]
    for k, (t, act) in enumerate(menu):
        y = 6.95 - k * 0.5
        if act is None:
            ax.text(0.3, y, t.upper(), fontsize=4.8, weight="bold", color=INK2)
        else:
            if act:
                ax.add_patch(FancyBboxPatch((0.2, y - 0.17), 1.9, 0.36, boxstyle="round,pad=0,rounding_size=0.08",
                                            fc="#ffffff", ec="none"))
            ax.text(0.42, y, t, fontsize=5.8, va="center", weight="bold" if act else "normal",
                    color=INK if act else INK2)
    # judul + konfigurasi
    ax.text(2.6, 7.6, "Siapkah IDS ini dipasang di base station lain?", fontsize=9, weight="bold", va="center")
    xs = 2.6
    for t in ("XGBoost", "46 fitur", "Data bersih", "Latih BS2 → uji BS1", "9 jenis"):
        w = 0.34 + 0.085 * len(t)
        pill(ax, xs, 6.85, w, 0.38, t, "#ffffff", INK, size=5.3, weight="normal", ec="#cfc8bc")
        xs += w + 0.15
    # vonis
    vst, vword = VERDICT[a["verdict"]]
    full, soft, ink, sym, _ = ST[vst]
    ax.add_patch(FancyBboxPatch((2.6, 5.55), 10.15, 1.05, boxstyle="round,pad=0,rounding_size=0.1", fc="#ffffff",
                                ec=full, lw=1.4))
    pill(ax, 2.8, 5.8, 1.75, 0.55, vword, soft, ink, size=7, ec=full)
    head = (f"Latih BS2, uji BS1: {RS.num(a['caught'], 1)} dari 10 serangan tertangkap, sekitar "
            f"{'< 1' if a['alarms'] < 1 else RS.num(a['alarms'], 0)} alarm palsu per jam.")
    ax.text(4.75, 6.25, head, fontsize=5.9, va="center")
    ax.text(4.75, 5.87, f"Alasan terkuat: G4 pindah lokasi gagal, skor turun {RS.f4(a['lab'])} → {RS.f4(a['cross'])}.",
            fontsize=5.9, va="center", weight="bold", color=ink)
    # KPI
    n_pass = list(a["gates"].values()).count("pass")
    kpis = [(f"{RS.num(a['caught'], 1)} / 10", "serangan tertangkap"),
            ("< 1" if a["alarms"] < 1 else RS.num(a["alarms"], 1), "alarm palsu/jam · Estimasi"),
            (f"{RS.f4(a['lab'])} → {RS.f4(a['cross'])}", "skor lab → lokasi baru"), (f"{n_pass} dari 5", "gate lolos")]
    for k, (v, lab) in enumerate(kpis):
        x = 2.6 + k * 2.56
        ax.add_patch(FancyBboxPatch((x, 4.1), 2.42, 1.2, boxstyle="round,pad=0,rounding_size=0.1", fc="#ffffff",
                                    ec="#e2ddd4", lw=0.7))
        ax.text(x + 0.18, 4.85, v, fontsize=9 if k != 2 else 7.4, weight="bold", va="center")
        ax.text(x + 0.18, 4.38, lab, fontsize=5.1, color=INK2, va="center")
    # gate
    ax.add_patch(FancyBboxPatch((2.6, 0.25), 4.9, 3.6, boxstyle="round,pad=0,rounding_size=0.1", fc="#ffffff",
                                ec="#e2ddd4", lw=0.7))
    ax.text(2.8, 3.55, "5 gate audit", fontsize=6.5, weight="bold", va="center")
    why = {"G1": "Seq/Offset tidak dipakai", "G2": "salinan grup A dibuang",
           "G3": f"skor baris − flow = {RS.f4(a['cross'] - a['flow'])}",
           "G4": f"skor lab − BS baru = {RS.f4(a['lab'] - a['cross'])}",
           "G5": f"SYN Flood terdeteksi {RS.pct(a['worst_det'], 1)}"}
    names = {"G1": "Bocoran posisi", "G2": "Integritas label", "G3": "Unit evaluasi", "G4": "Pindah lokasi",
             "G5": "Jalan pintas TTL"}
    for k, g in enumerate(("G1", "G2", "G3", "G4", "G5")):
        y = 2.95 - k * 0.6
        status_dot(ax, 3.0, y, a["gates"][g], r=0.17)
        ax.text(3.3, y + 0.1, f"{g} {names[g]}", fontsize=5.6, weight="bold", va="center")
        ax.text(3.3, y - 0.17, why[g], fontsize=4.9, color=INK2, va="center")
        ax.text(7.3, y, ST[a["gates"][g]][4], fontsize=5.3, ha="right", va="center", color=ST[a["gates"][g]][2],
                weight="bold")
    # per jenis serangan
    ax.add_patch(FancyBboxPatch((7.7, 0.25), 5.05, 3.6, boxstyle="round,pad=0,rounding_size=0.1", fc="#ffffff",
                                ec="#e2ddd4", lw=0.7))
    ax.text(7.9, 3.55, "Per jenis serangan (x dari 10 tertangkap)", fontsize=6.5, weight="bold", va="center")
    cls = ["HTTPFlood", "SlowrateDoS", "SYNFlood", "SYNScan", "TCPConnectScan", "UDPFlood", "UDPScan", "ICMPFlood"]
    for k, c in enumerate(cls):
        y = 3.1 - k * 0.36
        ax.text(7.9, y, RS.PRETTY[c], fontsize=5.1, va="center")
        ax.add_patch(Rectangle((9.55, y - 0.09), 2.4, 0.18, fc="#efedea", ec="none"))
        if c == "ICMPFlood":
            ax.text(10.75, y, "tidak cukup data (1 flow)", fontsize=4.7, color=ST["na"][2], ha="center", va="center")
            continue
        v = RS.mean(*cfg, f"det_{c}")
        st = "pass" if v >= 0.9 else "warn" if v >= 0.5 else "fail"
        ax.add_patch(Rectangle((9.55, y - 0.09), 2.4 * v, 0.18, fc=ST[st][0], ec="none"))
        ax.text(12.05, y, RS.num(v * 10, 1), fontsize=5.1, va="center", color=ST[st][2], weight="bold")
    save(fig, "fig_niddgate_ui")


# ======================================================== persamaan
EQUATIONS = {
    "eq_ceiling": r"$\mathrm{Akurasi}_{\max}=\dfrac{1}{N}\sum_{p}\ \max_{c}\ n_{p,c}$",
    "eq_gini": r"$G(t)=1-\sum_{c=1}^{K}p_{c}(t)^{2}$",
    "eq_xgb": r"$\mathcal{L}=\sum_{i}\ell\,(y_i,\hat{y}_i)+\sum_{k}\Omega(f_k),\qquad"
              r"\Omega(f)=\gamma T+\frac{1}{2}\lambda\Vert w\Vert^{2}$",
    "eq_prec_rec": r"$\mathrm{Precision}_k=\dfrac{TP_k}{TP_k+FP_k}\qquad\mathrm{Recall}_k=\dfrac{TP_k}{TP_k+FN_k}$",
    "eq_f1": r"$F1_k=\dfrac{2\cdot\mathrm{Precision}_k\cdot\mathrm{Recall}_k}{\mathrm{Precision}_k+\mathrm{Recall}_k}"
             r"\qquad\mathrm{Macro}\,F1=\dfrac{1}{K}\sum_{k=1}^{K}F1_k$",
    "eq_fpr_dr": r"$\mathrm{FPR}=\dfrac{\#\,\mathrm{Benign\ diprediksi\ serangan}}{\#\,\mathrm{Benign}}\qquad"
                 r"\mathrm{DR}=\dfrac{\#\,\mathrm{serangan\ diprediksi\ serangan\ apa\ pun}}{\#\,\mathrm{serangan}}$",
    "eq_mcc": r"$\mathrm{MCC}=\dfrac{TP\cdot TN-FP\cdot FN}{\sqrt{(TP+FP)(TP+FN)(TN+FP)(TN+FN)}}$",
    "eq_flowvote": r"$\hat{y}_{f}=\arg\max_{c}\ \sum_{i\in f}\mathbf{1}\,[\hat{y}_i=c]$",
    "eq_alarm": r"$\mathrm{Alarm\ palsu\ per\ jam}=\mathrm{FPR}_{\mathrm{flow}}\times"
                r"\dfrac{F_{\mathrm{Benign}}^{\,(\mathrm{BS\ uji})}}{T^{\,(\mathrm{BS\ uji})}}$",
}


def render_equations():
    for name, tex in EQUATIONS.items():
        fig = plt.figure(figsize=(0.1, 0.1))
        fig.text(0, 0, tex, fontsize=12.5, color=INK, family="serif")
        fig.savefig(os.path.join(OUT, name + ".png"), dpi=DPI, bbox_inches="tight", pad_inches=0.02)
        plt.close(fig)


ALL = [fig_context, fig_illusion, fig_gap, fig_argus, fig_testbed, fig_datapipe, fig_classdist, fig_flowchart,
       fig_versions, fig_splits, fig_blocks, fig_copy, fig_ceiling, fig_flowshare, fig_effective, fig_synttl,
       fig_srcdst, fig_e1, fig_e3, fig_e4, fig_rankflip, fig_seqoffset, fig_cm, fig_recall_heat, fig_e5, fig_synflow,
       fig_e10, fig_e8, fig_journey, fig_scorecard, fig_reliability, fig_alarms, fig_twostage, fig_checklist,
       fig_abstract, fig_shortcut, fig_niddgate, fig_readiness, fig_niddgate_ui]


def build_all():
    OVERLAPS.clear()
    for f in ALL:
        f()
    render_equations()
    return list(OVERLAPS)


if __name__ == "__main__":
    ov = build_all()
    print(f"{len(ALL)} gambar + {len(EQUATIONS)} persamaan; hasil Kaggle tersedia: {RS.AVAILABLE}")
    print("overlap:", ov or "tidak ada")
