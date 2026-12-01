"""Cek otomatis sebelum DOCX dibangun. Gagal = build berhenti.

1. Tidak ada em dash di konten (pilihan gaya user).
2. Tidak ada label teks gambar yang saling tumpuk (dari figures.OVERLAPS).
3. Semua gambar/persamaan yang dipakai content.py ada filenya.
4. Semua rujukan {fig:}/{tab:}/{eq:} menunjuk objek yang ada, dan setiap gambar/tabel dirujuk di teks.
"""
import os
import re

import content as C
import references as REF

EMDASH = "—"


def _texts():
    yield C.TITLE
    for _, v in C.ABSTRACT:
        yield v
    yield C.KEYWORDS
    for b in C.BLOCKS:
        for part in b[1:]:
            if isinstance(part, str):
                yield part
            elif isinstance(part, list):
                for x in part:
                    if isinstance(x, str):
                        yield x
                    elif isinstance(x, list):
                        yield from (y for y in x if isinstance(y, str))
    yield from REF.REFS


def run(overlaps, fig_dir):
    errors = []
    for t in _texts():
        if EMDASH in t:
            i = t.index(EMDASH)
            errors.append(f"em dash ditemukan: ...{t[max(0, i - 30):i + 30]}...")
    errors += [f"overlap label: {o}" for o in overlaps]
    names = {"fig": set(), "tab": set(), "eq": set()}
    for b in C.BLOCKS:
        if b[0] in ("fig", "eq"):
            names[b[0]].add(b[1])
            if not os.path.exists(os.path.join(fig_dir, b[1] + ".png")):
                errors.append(f"file gambar tidak ada: {b[1]}.png")
        if b[0] == "tab":
            names["tab"].add(b[1])
    refs = re.findall(r"\{(fig|tab|eq):([a-z0-9_]+)\}", "\n".join(_texts()))
    for kind, name in refs:
        if name not in names[kind]:
            errors.append(f"rujukan tidak dikenal: {{{kind}:{name}}}")
    cited = set(refs)
    for kind in ("fig", "tab"):
        for name in names[kind]:
            if (kind, name) not in cited:
                errors.append(f"{kind} tidak pernah dirujuk di teks: {name}")
    body = "\n".join(t for t in _texts() if t not in REF.REFS)
    for ref in REF.REFS:  # setiap entri pustaka harus dikutip (nama penulis pertama + tahun)
        author = re.split(r",| \(", ref, maxsplit=1)[0].rstrip(".")
        year = re.search(r"\((\d{4}[ab]?|t\.t\.)", ref).group(1)
        if not re.search(re.escape(author) + r".{0,60}?" + re.escape(year), body, re.S):
            errors.append(f"pustaka tidak dikutip di teks: {author} ({year})")
    return errors


if __name__ == "__main__":
    import figures
    print("\n".join(run(figures.build_all(), figures.OUT)) or "semua cek lolos")
