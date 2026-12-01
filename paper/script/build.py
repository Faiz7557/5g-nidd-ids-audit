"""Satu perintah untuk semuanya:  python build.py

Urutan: gambar -> cek -> DOCX (python-docx) -> PDF (Microsoft Word via docx2pdf) -> render tiap halaman PDF
ke script/_render/ untuk dicek manual. Isi hanya diedit di content.py / figures.py / references.py.
Layout meniru paper contoh di "Contoh Kating": US Letter, margin 1 inci, Times New Roman, bab I-VII.
"""
import os
import re
import shutil
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from PIL import Image

import checks
import content as C
import figures
import references as REF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "output")
DOCX = os.path.join(OUT_DIR, "Paper_UAS_Manajemen_Jaringan_5G-NIDD.docx")
PDF = DOCX[:-5] + ".pdf"
RENDER = os.path.join(HERE, "_render")
FONT = "Times New Roman"
TEXT_W = 6.5  # inci
ALIGN = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER, "r": WD_ALIGN_PARAGRAPH.RIGHT}
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}


# ------------------------------------------------------------------ penomoran & rujukan
def chapter_label(title):
    """'IV. Result' -> 4; 'Lampiran B. ...' -> 'B' (nomor objek lampiran: Gambar B.1)."""
    if title.startswith("Lampiran"):
        return title.split()[1].rstrip(".")
    return ROMAN[title.split(".")[0]]


def number_objects():
    labels, ch, cnt = {}, 0, {}
    for b in C.BLOCKS:
        if b[0] == "h1":
            ch = chapter_label(b[1])
            cnt = {"fig": 0, "tab": 0, "eq": 0}
        elif b[0] in ("fig", "tab", "eq"):
            cnt[b[0]] += 1
            labels[(b[0], b[1])] = f"{ch}.{cnt[b[0]]}"
    return labels


LABELS = number_objects()
WORD = {"fig": "Gambar", "tab": "Tabel", "eq": "Persamaan"}


def resolve(text):
    def rep(m):
        k, n = m.group(1), m.group(2)
        lab = LABELS[(k, n)]
        return f"{WORD[k]} ({lab})" if k == "eq" else f"{WORD[k]} {lab}"
    return re.sub(r"\{(fig|tab|eq):([a-z0-9_]+)\}", rep, text)


# ------------------------------------------------------------------ util XML
def set_cell_shading(cell, hex_fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    cell._tc.get_or_add_tcPr().append(shd)


def para_border_bottom(p, sz=8):
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", str(sz)), ("w:space", "1"), ("w:color", "000000")):
        b.set(qn(k), v)
    bdr.append(b)
    p._p.get_or_add_pPr().append(bdr)


def row_flag(row, tag):
    el = OxmlElement(tag)
    el.set(qn("w:val"), "true")
    row._tr.get_or_add_trPr().append(el)


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), tag)
            run._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = text
            run._r.append(it)
    run.font.size = Pt(10)
    run.font.name = FONT


def fmt(p, size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=0, line=1.15, first=0.0, left=0.0,
        keep=False):
    pf = p.paragraph_format
    pf.alignment = align
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if first:
        pf.first_line_indent = Inches(first)
    if left:
        pf.left_indent = Inches(left)
    pf.keep_with_next = keep
    pf.widow_control = True
    return p


TOKEN = re.compile(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|\[\[.+?\]\]|~[^~]+~)")
ITAL = re.compile(r"(\*[^*\s][^*]*?\*)")


def _run(p, text, size, bold, italic, hl=False, sub=False):
    r = p.add_run(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.subscript = sub
    if hl:
        r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def add_runs(p, text, size=12, bold=False, italic=False):
    """Render markup inline: **tebal**, *miring*, [[placeholder]], ~subskrip~ (miring boleh di dalam tebal/kuning)."""
    for part in TOKEN.split(resolve(text)):
        if not part:
            continue
        if part.startswith("**"):
            outer = dict(bold=True)
            part = part[2:-2]
        elif part.startswith("[["):
            outer = dict(hl=True)
            part = part[2:-2]
        elif part.startswith("~"):
            _run(p, part[1:-1], size, bold, italic, sub=True)
            continue
        elif part.startswith("*") and len(part) > 2:
            _run(p, part[1:-1], size, bold, not italic)
            continue
        else:
            _run(p, part, size, bold, italic)
            continue
        for sp in ITAL.split(part):
            if not sp:
                continue
            it = sp.startswith("*") and sp.endswith("*") and len(sp) > 2
            _run(p, sp[1:-1] if it else sp, size, outer.get("bold", bold), italic ^ it, hl=outer.get("hl", False))
    return p


# ------------------------------------------------------------------ dokumen
def new_document():
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))
    sec.footer_distance = Inches(0.5)
    add_page_number(sec)
    return doc


def title_block(doc):
    p = fmt(doc.add_paragraph(), 16, WD_ALIGN_PARAGRAPH.CENTER, after=10, line=1.0)
    add_runs(p, C.TITLE, 16, bold=True)
    p = fmt(doc.add_paragraph(), 12, WD_ALIGN_PARAGRAPH.CENTER, line=1.1)
    for k, (name, nim) in enumerate(C.AUTHORS):
        add_runs(p, name, 12)
        r = p.add_run("1")
        r.font.superscript, r.font.size, r.font.name = True, Pt(12), FONT
        add_runs(p, f" ({nim})" + (", " if k < len(C.AUTHORS) - 1 else ""), 12)
    p = fmt(doc.add_paragraph(), 11, WD_ALIGN_PARAGRAPH.CENTER, after=6, line=1.1)
    r = p.add_run("1")
    r.font.superscript, r.font.size, r.font.name, r.italic = True, Pt(11), FONT, True
    add_runs(p, C.AFFILIATION, 11, italic=True)
    para_border_bottom(p)


def abstract_block(doc):
    p = fmt(doc.add_paragraph(), 14, WD_ALIGN_PARAGRAPH.LEFT, before=8, after=6, line=1.0)
    add_runs(p, "Abstract", 14, bold=True)
    for label, text in C.ABSTRACT:
        p = fmt(doc.add_paragraph(), 9, after=6, line=1.1)
        add_runs(p, f"**{label}:** " + text, 9)
    p = fmt(doc.add_paragraph(), 9, after=6, line=1.1)
    add_runs(p, "**Keywords:** " + C.KEYWORDS, 9, italic=True)
    if C.GRAPHICAL_ABSTRACT:  # abstrak grafis tanpa nomor, di bawah kata kunci
        name, caption = C.GRAPHICAL_ABSTRACT
        p = fmt(doc.add_paragraph(), align=WD_ALIGN_PARAGRAPH.CENTER, before=4, after=2, line=1.0, keep=True)
        p.add_run().add_picture(os.path.join(figures.OUT, name + ".png"), width=Inches(5.75))  # muat di hlm 1
        p = fmt(doc.add_paragraph(), 9, WD_ALIGN_PARAGRAPH.CENTER, after=10, line=1.0)
        add_runs(p, "**Graphical abstract.** " + caption, 9)
    para_border_bottom(p)


def heading(doc, level, text):
    size = {1: 14, 2: 12.5, 3: 12}[level]
    before = {1: 14, 2: 10, 3: 8}[level]
    p = fmt(doc.add_paragraph(), size, WD_ALIGN_PARAGRAPH.LEFT, before=before, after=4, line=1.15, keep=True)
    add_runs(p, text, size, bold=True, italic=level == 3)


def figure(doc, name, caption, width):
    path = os.path.join(figures.OUT, name + ".png")
    w_px, h_px = Image.open(path).size
    w = min(width, TEXT_W)
    if w * h_px / w_px > 7.6:          # gambar + caption tetap muat satu halaman
        w = 7.6 * w_px / h_px
    p = fmt(doc.add_paragraph(), align=WD_ALIGN_PARAGRAPH.CENTER, before=6, after=2, line=1.0, keep=True)
    p.add_run().add_picture(path, width=Inches(w))
    cap = fmt(doc.add_paragraph(), 10, WD_ALIGN_PARAGRAPH.CENTER, after=8, line=1.0)
    add_runs(cap, f"**Gambar {LABELS[('fig', name)]}** " + caption, 10)


def equation(doc, name):
    path = os.path.join(figures.OUT, name + ".png")
    w_px, h_px = Image.open(path).size
    w = min(w_px / figures.DPI, 5.6)
    h_pt = w * h_px / w_px * 72
    p = fmt(doc.add_paragraph(), align=WD_ALIGN_PARAGRAPH.LEFT, before=4, after=4, line=1.0)
    ts = p.paragraph_format.tab_stops
    ts.add_tab_stop(Inches(TEXT_W / 2), WD_TAB_ALIGNMENT.CENTER)
    ts.add_tab_stop(Inches(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
    p.add_run("\t")
    p.add_run().add_picture(path, width=Inches(w))
    r = p.add_run(f"\t({LABELS[('eq', name)]})")
    r.font.name, r.font.size = FONT, Pt(12)
    pos = OxmlElement("w:position")  # naikkan nomor ke tengah tinggi gambar (satuan setengah poin)
    pos.set(qn("w:val"), str(max(0, int(h_pt - 12))))
    r._r.get_or_add_rPr().append(pos)


def _borders(parent, tag, **sides):
    """Pasang w:tblBorders / w:tcBorders. sides: top=12 (1/8 pt), none untuk sisi lain."""
    el = OxmlElement(tag)
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        sz = sides.get(side)
        b.set(qn("w:val"), "single" if sz else "nil")
        if sz:
            b.set(qn("w:sz"), str(sz))
            b.set(qn("w:space"), "0")
            b.set(qn("w:color"), "000000")
        el.append(b)
    parent.append(el)


def table(doc, name, caption, header, rows, widths, note, size, align):
    """Tabel gaya IEEE: judul di atas (TABEL n + judul kapital kecil), tiga garis horizontal, tanpa garis tegak."""
    cap = fmt(doc.add_paragraph(), 9, WD_ALIGN_PARAGRAPH.CENTER, before=8, after=4, line=1.0, keep=True)
    r = cap.add_run(f"TABEL {LABELS[('tab', name)]}")
    r.font.name, r.font.size = FONT, Pt(9)
    r.add_break()
    add_runs(cap, caption, 9)
    for run in cap.runs[1:]:
        run.font.small_caps = True
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    scale = TEXT_W / sum(widths) if sum(widths) > TEXT_W else 1
    align = align or ["l"] * len(header)
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")  # Word hanya menghormati lebar kolom lewat tblGrid + layout fixed
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    _borders(tblPr, "w:tblBorders", top=12, bottom=12)
    mar = OxmlElement("w:tblCellMar")  # sel rapat
    for side, v in (("top", 15), ("bottom", 15), ("left", 70), ("right", 70)):
        m = OxmlElement(f"w:{side}")
        m.set(qn("w:w"), str(v))
        m.set(qn("w:type"), "dxa")
        mar.append(m)
    tblPr.append(mar)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * scale * 1440)))
    for c_i, w in enumerate(widths):
        t.columns[c_i].width = Inches(w * scale)
    for r_i, row in enumerate([header] + rows):
        tr = t.rows[r_i]
        row_flag(tr, "w:cantSplit")
        if r_i == 0:
            row_flag(tr, "w:tblHeader")
        for c_i, val in enumerate(row):
            cell = tr.cells[c_i]
            cell.width = Inches(widths[c_i] * scale)
            if r_i == 0:
                _borders(cell._tc.get_or_add_tcPr(), "w:tcBorders", top=12, bottom=6)
            p = cell.paragraphs[0]
            fmt(p, size, ALIGN["c" if r_i == 0 else align[c_i]], line=1.0, keep=r_i < min(len(rows), 4))
            add_runs(p, str(val), size)
    if note:
        p = fmt(doc.add_paragraph(), 8, WD_ALIGN_PARAGRAPH.LEFT, before=2, line=1.0)
        add_runs(p, note, 8)
    fmt(doc.add_paragraph(), 4, line=1.0, after=0)


def ordered(doc, items):
    for k, it in enumerate(items, 1):
        p = fmt(doc.add_paragraph(), 12, line=1.15, left=0.5, first=-0.25, after=2)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.5))
        add_runs(p, f"{k}.\t" + it, 12)


def references(doc):
    heading(doc, 1, "VII. References")
    for ref in REF.sorted_refs():
        p = fmt(doc.add_paragraph(), 11, WD_ALIGN_PARAGRAPH.LEFT, after=6, line=1.0, left=0.5, first=-0.5)
        add_runs(p, ref, 11)


def build_docx():
    doc = new_document()
    title_block(doc)
    abstract_block(doc)
    for i, b in enumerate(C.BLOCKS):
        kind = b[0]
        nxt = C.BLOCKS[i + 1][0] if i + 1 < len(C.BLOCKS) else None
        if kind in ("h1", "h2", "h3"):
            heading(doc, int(kind[1]), b[1])
        elif kind == "p":  # paragraf yang langsung diikuti persamaan ikut menempel ke persamaannya
            add_runs(fmt(doc.add_paragraph(), 12, first=0.5 if b[2] else 0.0, keep=nxt == "eq"), b[1], 12)
        elif kind == "fig":
            figure(doc, *b[1:])
        elif kind == "eq":
            equation(doc, b[1])
        elif kind == "tab":
            table(doc, *b[1:])
        elif kind == "ol":
            ordered(doc, b[1])
        elif kind == "refs":
            references(doc)
        elif kind == "pagebreak":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    if not any(b[0] == "refs" for b in C.BLOCKS):
        references(doc)
    os.makedirs(OUT_DIR, exist_ok=True)
    doc.save(DOCX)


def to_pdf():
    from docx2pdf import convert
    t0 = os.path.getmtime(DOCX)
    try:
        convert(DOCX, PDF)
    except Exception as e:  # Word kadang gagal di word.Quit() setelah PDF selesai ditulis
        if not (os.path.exists(PDF) and os.path.getmtime(PDF) >= t0):
            raise
        print("catatan: Word error saat menutup, PDF sudah terbentuk:", e)


def render_pages(zoom=1.6):
    import pymupdf
    shutil.rmtree(RENDER, ignore_errors=True)
    os.makedirs(RENDER)
    d = pymupdf.open(PDF)
    for i, page in enumerate(d):
        page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(os.path.join(RENDER, f"page_{i + 1:02d}.png"))
    return d.page_count


def main():
    errs = checks.run(figures.build_all(), figures.OUT)
    if errs:
        print("CEK GAGAL:\n  " + "\n  ".join(errs))
        sys.exit(1)
    build_docx()
    if "--no-pdf" in sys.argv:
        print("DOCX saja:", DOCX)
        return
    to_pdf()
    n = render_pages()
    nfig = sum(1 for b in C.BLOCKS if b[0] == "fig")
    ntab = sum(1 for b in C.BLOCKS if b[0] == "tab")
    def texts(x):  # hanya string isi; repr list tabel juga memuat "[[" dan dulu ikut terhitung
        if isinstance(x, str):
            yield x
        elif isinstance(x, (list, tuple)):
            for y in x:
                yield from texts(y)
    ph = sum(t.count("[[") for b in C.BLOCKS for t in texts(b[1:])) + sum(t.count("[[") for _, t in C.ABSTRACT)
    import pymupdf
    doc = pymupdf.open(PDF)
    pages = [p.get_text() for p in doc]
    loose = []  # halaman dengan sisa ruang bawah > 1 inci (selain halaman terakhir)
    for i, pg in enumerate(doc):
        ys = [b[3] for b in pg.get_text("blocks") if b[4].strip() and b[1] < 740]
        ys += [im["bbox"][3] for im in pg.get_image_info() if im["bbox"][1] < 740]
        if ys and i < len(doc) - 1 and 720 - max(ys) > 72:
            loose.append(f"{i + 1} ({720 - max(ys):.0f} pt)")
    if loose:
        print("PERINGATAN ruang kosong > 1 inci di halaman:", ", ".join(loose))
    ref_pg = next((i + 1 for i, t in enumerate(pages) if "VII. References" in t), n)
    concl_pg = next((i + 1 for i, t in enumerate(pages) if "VI. Conclusion" in t), n)
    print(f"OK: {n} halaman, {nfig} gambar, {ntab} tabel, {ph} placeholder kuning; hasil Kaggle tersedia: "
          f"{C.RS.AVAILABLE}\n  inti (s.d. VI. Conclusion): mulai VI di hlm {concl_pg}, References di hlm {ref_pg}"
          f"\n  {DOCX}\n  {PDF}\n  render: {RENDER}")


if __name__ == "__main__":
    main()
