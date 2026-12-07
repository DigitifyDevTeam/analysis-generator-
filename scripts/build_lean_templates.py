"""
Build lightweight blank masters (templates_pdf/*.pdf) from the reference
bulletins in doc/.

Why: the Photoshop-exported blanks were ~12 MB each (45 full-page 2500x3508
JPEG slices), which made every generated bulletin ~12 MB and visually off.
The reference bulletins are ~100 KB and contain live Montserrat text, so we
simply strip the *variable* text from them and keep everything else (logo,
banner, footer, signature, labels) untouched.

Usage:  python scripts/build_lean_templates.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pymupdf

BASE = Path(__file__).resolve().parent.parent
DOC = BASE / "doc"
OUT = BASE / "templates_pdf"

# Frame drawn around the QR (the reference QR image carries its own frame,
# so the whole image area is wiped and redrawn).
QR_BOX = pymupdf.Rect(481.3, 20.4, 581.1, 115.7)
QR_BORDER = 1.4


def _is_variable(span: dict) -> bool:
    """True for spans that hold per-analysis data (to be wiped from the master)."""
    x0, y0, x1, y1 = span["bbox"]
    text = span["text"]
    font = span["font"]
    size = span["size"]
    ymid = (y0 + y1) / 2
    bold = "Bold" in font

    # Meta block (identification / name / lot / type / date / method): values are Medium.
    if 180 <= ymid <= 214 and not bold and x0 > 100:
        return True
    # Sample bar: product name (1-2 lines), the spacer and the lot value; labels are Bold.
    if 304 <= ymid <= 325 and not bold:
        return True
    # Results grid: ": value", "n.d", superscript marks, HPC row.
    if 330 <= ymid <= 400:
        t = text.strip()
        if t.startswith(":") or t.startswith("n.d") or t == "π":
            return True
        if t.startswith("HPC"):  # "HPC     : 20.13" — label is re-stamped separately
            return True
    return False


def build(src: Path, dst: Path) -> None:
    doc = pymupdf.open(src)
    page = doc[0]

    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                if _is_variable(span):
                    # Shrink vertically: span boxes of 12pt rows overlap their
                    # neighbours' labels (e.g. the HPC row would erase "CBL").
                    r = pymupdf.Rect(span["bbox"])
                    h = r.height
                    page.add_redact_annot(
                        pymupdf.Rect(r.x0 - 0.5, r.y0 + 0.30 * h, r.x1 + 0.5, r.y1 - 0.05 * h)
                    )
    # Text only: leave every image / vector alone.
    page.apply_redactions(
        images=pymupdf.PDF_REDACT_IMAGE_NONE,
        graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
    )

    # Wipe the reference QR (+ its frame) and redraw an empty framed box.
    page.draw_rect(QR_BOX, color=(0, 0, 0), fill=(1, 1, 1), width=QR_BORDER)

    doc.subset_fonts()
    doc.save(dst, garbage=4, deflate=True, clean=True)
    doc.close()
    print(f"{dst.name}: {dst.stat().st_size / 1024:.0f} KB")


def main() -> int:
    OUT.mkdir(exist_ok=True)
    build(DOC / "Dry-Sift-HPC.pdf", OUT / "hpc_blank.pdf")
    build(DOC / "Dry-Sift-HPC.pdf", OUT / "sans_thc_blank.pdf")  # same master; HPC row simply not stamped
    build(DOC / "Red-Tiger.pdf", OUT / "thcx_blank.pdf")
    return 0


if __name__ == "__main__":
    sys.exit(main())
