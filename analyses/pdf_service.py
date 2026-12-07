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


def _wrap(fonts: _Fonts, text: str, size: float, max_width: float) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and fonts.width(candidate, "medium", size) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def _stamp_sample_name(page, fonts: _Fonts, name: str) -> None:
    """Centred in the teal bar, wrapped on two lines like the reference."""
    bar = SAMPLE_BAR
    size = 8.0
    lines = _wrap(fonts, name, size, bar.name_max_width)
    while len(lines) > 2 and size > 5.5:
        size -= 0.5
        lines = _wrap(fonts, name, size, bar.name_max_width)
    for i, line in enumerate(lines[:2]):
        x = bar.name_center_x - fonts.width(line, "medium", size) / 2
        _text(page, fonts, x, bar.name_y + i * bar.name_line_height, line, size, "medium")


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
        _stamp_field(page, fonts, meta["product_name"], analysis.product_name)
        _stamp_field(page, fonts, meta["lot_number"], analysis.lot_number)
        _stamp_field(page, fonts, meta["sample_type"], analysis.sample_type)
        _stamp_field(page, fonts, meta["analysis_date"], analysis.analysis_date.strftime("%d/%m/%Y"))
        _stamp_field(page, fonts, meta["analytical_method"], analysis.analytical_method)

        _stamp_sample_name(page, fonts, analysis.product_name)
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
