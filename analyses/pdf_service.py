"""
PDF generation: load a lean blank master (built from the reference bulletins),
stamp the variable Montserrat text and the QR code. Output matches the
reference bulletins in doc/ and stays ~100-300 KB.
"""

from __future__ import annotations

import io
from decimal import Decimal
from pathlib import Path

import pymupdf
import qrcode
from django.conf import settings
from django.core.files.base import ContentFile

from .models import Analysis
from .public_url import public_url
from .pdf_coordinates import (
    BLACK,
    COORDINATES,
    MARK_SIZE,
    META,
    ND_SIZE,
    QR_CENTER,
    QR_SIZE,
    SAMPLE_BAR,
    TEMPLATE_FILES,
    VALUE_SIZE,
    ResultRow,
    TextField,
    font_path,
)

ND_MARK = "π"  # reference prints "n.d" followed by this superscript mark


def _build_qr_png(url: str) -> bytes:
    qr = qrcode.QRCode(version=None, box_size=8, border=1)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


class _Fonts:
    """Montserrat fonts, embedded on a page only when first used (so unused
    weights are not shipped), with measuring helpers."""

    def __init__(self, page: pymupdf.Page) -> None:
        self._page = page
        self._registered: set[str] = set()
        self._measure: dict[str, pymupdf.Font] = {}
        for kind in ("medium", "bold"):
            path = font_path(kind)
            if not path.exists():
                raise FileNotFoundError(f"Font missing: {path}")
            self._measure[kind] = pymupdf.Font(fontfile=str(path))

    def use(self, kind: str) -> str:
        alias = f"montserrat-{kind}"
        if kind not in self._registered:
            self._page.insert_font(fontname=alias, fontfile=str(font_path(kind)))
            self._registered.add(kind)
        return alias

    def width(self, text: str, kind: str, size: float) -> float:
        return self._measure[kind].text_length(text, fontsize=size)


def _text(page, fonts: _Fonts, x: float, y: float, text: str, size: float, kind: str) -> None:
    page.insert_text((x, y), text, fontsize=size, fontname=fonts.use(kind), color=BLACK)


def _stamp_field(page, fonts: _Fonts, field: TextField, text: str) -> None:
    _text(page, fonts, field.x, field.y, text, field.fontsize, field.font)


_NAME_FIELD = META["product_name"]  # the bar repeats the name in this exact style
NAME_HEADER_MAX_WIDTH = 230.0  # header value must stop before the right column (x=365)
BAR_MAX_LINES = 3  # the teal bar holds 3 lines at most
BAR_MID_Y = 315.8  # vertical middle of the two reference baselines (311 / 320.6)
MIN_NAME_SIZE = 4.0
_measure_fonts: dict[str, pymupdf.Font] = {}


def _name_width(text: str, size: float) -> float:
    kind = _NAME_FIELD.font
    if kind not in _measure_fonts:
        _measure_fonts[kind] = pymupdf.Font(fontfile=str(font_path(kind)))
    return _measure_fonts[kind].text_length(text, fontsize=size)


def _wrap_name(name: str, size: float) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in name.split():
        candidate = f"{current} {word}".strip()
        if current and _name_width(candidate, size) > SAMPLE_BAR.name_max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def name_layout(name: str) -> tuple[float, list[str]]:
    """One font size for the product name, used both on the 'NOM DU PRODUIT'
    line and in the teal bar, so the two always look identical. It is the
    reference 8 pt unless the name is too long to fit either place, in which
    case both shrink together. Returns (size, bar lines)."""
    size = _NAME_FIELD.fontsize
    while True:
        lines = _wrap_name(name, size)
        fits = (
            _name_width(name, size) <= NAME_HEADER_MAX_WIDTH
            and len(lines) <= BAR_MAX_LINES
            and all(_name_width(line, size) <= SAMPLE_BAR.name_max_width for line in lines)
        )
        if fits or size <= MIN_NAME_SIZE:
            return size, lines
        size -= 0.25


def _stamp_product_name(page, fonts: _Fonts, name: str) -> None:
    size, lines = name_layout(name)
    field = _NAME_FIELD
    _text(page, fonts, field.x, field.y, name, size, field.font)

    bar = SAMPLE_BAR
    if len(lines) <= 2:
        # Same baselines as the reference bulletins.
        step = bar.name_line_height
        first_y = bar.name_y
    else:
        step = size * 1.08
        first_y = BAR_MID_Y - step * (len(lines) - 1) / 2
    for i, line in enumerate(lines):
        x = bar.name_center_x - _name_width(line, size) / 2
        _text(page, fonts, x, first_y + i * step, line, size, field.font)


def _stamp_result(page, fonts: _Fonts, row: ResultRow, value: Decimal | None) -> None:
    _text(page, fonts, row.colon_x, row.y, ":", VALUE_SIZE, "medium")
    if value is None:
        _text(page, fonts, row.value_x, row.y, "n.d", ND_SIZE, row.nd_font)
        mark_x = row.value_x + fonts.width("n.d", row.nd_font, ND_SIZE)
        _text(page, fonts, mark_x, row.y - row.mark_raise, ND_MARK, MARK_SIZE, "medium")
    else:
        _text(page, fonts, row.value_x, row.y, f"{value:.2f}", VALUE_SIZE, "medium")


def public_pdf_url(analysis: Analysis) -> str:
    """URL encoded in the QR: https://originecbd.fr/analyses/<Nom>_<Type>.pdf"""
    return public_url(analysis.product_name, analysis.analysis_type, settings.QR_BASE_URL)


def generate_analysis_pdf(analysis: Analysis) -> Analysis:
    analysis_type = analysis.analysis_type
    if analysis_type not in TEMPLATE_FILES:
        raise ValueError(f"Unsupported analysis type: {analysis_type}")

    template_path = Path(settings.PDF_TEMPLATES_DIR) / TEMPLATE_FILES[analysis_type]
    if not template_path.exists():
        raise FileNotFoundError(f"Blank template missing: {template_path}")

    coords = COORDINATES[analysis_type]

    qr_target = public_pdf_url(analysis)

    doc = pymupdf.open(template_path)
    try:
        page = doc[0]
        fonts = _Fonts(page)
        meta = coords["meta"]

        _stamp_field(page, fonts, meta["product_identification"], analysis.product_identification)
        _stamp_field(page, fonts, meta["lot_number"], analysis.lot_number)
        _stamp_field(page, fonts, meta["sample_type"], analysis.sample_type)
        _stamp_field(page, fonts, meta["analysis_date"], analysis.analysis_date.strftime("%d/%m/%Y"))
        _stamp_field(page, fonts, meta["analytical_method"], analysis.analytical_method)

        _stamp_product_name(page, fonts, analysis.product_name)
        _stamp_field(page, fonts, SAMPLE_BAR.lot, analysis.lot_number)

        if coords["hpc_label"] is not None:
            _stamp_field(page, fonts, coords["hpc_label"], "HPC")

        for key, row in coords["rows"].items():
            _stamp_result(page, fonts, row, getattr(analysis, key, None))

        half = QR_SIZE / 2
        qr_rect = pymupdf.Rect(
            QR_CENTER[0] - half, QR_CENTER[1] - half, QR_CENTER[0] + half, QR_CENTER[1] + half
        )
        page.insert_image(qr_rect, stream=_build_qr_png(qr_target))

        doc.subset_fonts()
        pdf_bytes = doc.tobytes(deflate=True, garbage=4)
    finally:
        doc.close()

    filename = f"{analysis.public_id}_{analysis.lot_number}.pdf"
    analysis.pdf_file.save(filename, ContentFile(pdf_bytes), save=False)
    analysis.qr_url = public_pdf_url(analysis)
    analysis.save()
    return analysis
