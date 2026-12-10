"""Tahap 6: sampel unggahan format Combined, 5.000 baris per BS (02 §4)."""
from pathlib import Path

from .load import F46, IDX, LAB, META
from .replay import mask_ip

COLS = [IDX, "Seq"] + F46 + ["Offset"] + LAB + META


def write(df_b, out_dir: Path, n: int = 5000) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for bs in (1, 2):
        d = df_b[df_b.bs == bs]
        d = d.sample(min(n, len(d)), random_state=0).sort_values(IDX)[COLS].copy()
        for c in ("SrcAddr", "DstAddr"):
            d[c] = "ip-" + d[c].map(mask_ip)
        p = out_dir / f"sample_bs{bs}.csv"
        d.rename(columns={IDX: ""}).to_csv(p, index=False, lineterminator="\n")
        paths.append(p)
    return paths
