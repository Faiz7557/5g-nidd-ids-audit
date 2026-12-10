"""Guard angka (02 6.3): setiap angka di jawaban harus ada di fakta."""
import re

_NUM = re.compile(r"\d+(?:[.,]\d+)*(\s*%)?")
_THOUSANDS = re.compile(r"^\d{1,3}(?:[.,]\d{3})+$")


def _values(tok: str) -> list[tuple[float, int]]:
    """Tafsir mungkin sebuah token: [(nilai, presisi tertulis)]. Koma/titik bisa desimal atau ribuan."""
    out = []
    if _THOUSANDS.match(tok) and not tok.startswith("0"):
        out.append((float(re.sub(r"[.,]", "", tok)), 0))
    last = max(tok.rfind("."), tok.rfind(","))
    if last < 0:
        out.append((float(tok), 0))
    else:
        out.append((float(re.sub(r"[.,]", "", tok[:last]) + "." + tok[last + 1:]), len(tok) - last - 1))
    return out


def _leaves(x):
    if isinstance(x, bool) or x is None:
        return
    if isinstance(x, (int, float)):
        yield float(x)
    elif isinstance(x, str):
        for m in _NUM.finditer(x):
            for v, _ in _values(m.group().rstrip(" %").strip()):
                yield v
    elif isinstance(x, dict):
        for v in x.values():
            yield from _leaves(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _leaves(v)


def numbers_ok(answer: str, facts: dict) -> bool:
    pool = list(_leaves(facts))
    for m in _NUM.finditer(answer):
        pct = bool(m.group(1))
        for v, d in _values(m.group().rstrip(" %").strip()):
            if v in (1, 2) or (v == int(v) and v <= 10 and d == 0):
                break
            r = round(v, d)
            if any(abs(round(f, d) - r) < 1e-9 or (pct and abs(round(f * 100, d) - r) < 1e-9) for f in pool):
                break
        else:
            return False
    return True
