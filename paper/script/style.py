"""Gaya visual bersama untuk semua gambar (palet tervalidasi skill dataviz, mode terang/cetak)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Palet kategorikal (urutan tetap, tidak diputar). Lihat README bagian "Palet".
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
SERIES = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED]
# Ramp sekuensial biru (100 -> 700)
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
# Status (selalu disertai ikon/label, tidak pernah warna saja)
GOOD, WARN, SERIOUS, CRIT = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d"
# Tinta dan kerangka
INK, INK2, GRID, AXIS, SURF, PLANE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff", "#f9f9f9"
NEUTRAL = "#b8b8b8"      # konteks / "tidak disorot"
NEUTRAL_LIGHT = "#e9e9e9"

FONT = "Segoe UI"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": [FONT, "Segoe UI Symbol", "DejaVu Sans"],
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.titlecolor": INK,
    "axes.labelsize": 9,
    "axes.labelcolor": INK2,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "legend.fontsize": 8,
    "legend.frameon": False,
    "text.color": INK,
    "figure.facecolor": SURF,
    "axes.facecolor": SURF,
    "savefig.facecolor": SURF,
    "mathtext.fontset": "stix",
    "hatch.linewidth": 0.8,
})

DPI = 300
