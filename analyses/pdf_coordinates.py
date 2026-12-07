"""
Coordinate maps for stamping variable fields onto the lean blank masters
(templates_pdf/, built from doc/ by scripts/build_lean_templates.py).

All positions are copied from the reference bulletins in doc/ (PyMuPDF
baseline coordinates, points). Nothing here draws bars or decorations: the
reference bulletins only contain text + the QR code.
"""

from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

BLACK = (0.0, 0.0, 0.0)


@dataclass(frozen=True)
class TextField:
    x: float
    y: float
    fontsize: float = 8
    font: str = "medium"  # medium | bold


@dataclass(frozen=True)
class ResultRow:
    """One cannabinoid line: ': value' next to its printed label."""

    colon_x: float
    value_x: float
    y: float  # baseline of the colon / value
    nd_font: str = "medium"  # reference prints "n.d" bold in the left column
    mark_raise: float = 5.8  # height of the superscript mark above the baseline


@dataclass(frozen=True)
class SampleBar:
    """Teal 'sample name / Sample n°' bar."""

    name_center_x: float = 261.0
    name_y: float = 311.0
    name_line_height: float = 9.6
    name_max_width: float = 88.0
    lot: TextField = TextField(389.4, 311.0)


TEMPLATE_FILES = {
    "hpc": "hpc_blank.pdf",
    "thcx": "thcx_blank.pdf",
    "sans_thc": "sans_thc_blank.pdf",
}

FONT_FILES = {
    "medium": "Montserrat-Medium-full.ttf",
    "bold": "Montserrat-Bold-full.ttf",
}


def font_path(kind: str = "medium") -> Path:
    return Path(settings.BASE_DIR) / "assets_extracted" / "fonts" / FONT_FILES[kind]


# Value font sizes in the reference
VALUE_SIZE = 12.0
ND_SIZE = 10.6
MARK_SIZE = 6.0

# QR: the master carries an empty framed box; the QR is centred inside it.
QR_CENTER = (531.2, 68.05)
QR_SIZE = 84.0

META = {
    "product_identification": TextField(173.8, 186.7),
    "product_name": TextField(127.6, 198.9),
    "lot_number": TextField(122.4, 210.7),
    "sample_type": TextField(469.9, 186.7),
    "analysis_date": TextField(471.4, 198.5),
    "analytical_method": TextField(471.6, 210.7),
}

# Left column (labels at x=37.6) — HPC / sans-THC bulletins
_L_NUM_ROWS = {
    "cbd": ResultRow(94.1, 103.3, 337.2, nd_font="bold", mark_raise=4.1),
    "delta9_thc": ResultRow(94.1, 103.3, 351.6, nd_font="bold", mark_raise=4.1),
    "cbc": ResultRow(94.1, 103.3, 366.0, nd_font="bold", mark_raise=4.1),
    "cbg": ResultRow(94.1, 103.3, 380.4, nd_font="bold", mark_raise=4.1),
    "delta8_thc": ResultRow(94.1, 103.3, 394.8, nd_font="bold", mark_raise=4.1),
}

# Right column (labels at x=332.4)
_RIGHT_ROWS = {
    "cbdv": ResultRow(372.2, 384.1, 338.4),
    "thcv": ResultRow(372.2, 384.1, 352.8),
    "cbn": ResultRow(372.2, 384.1, 367.2),
    "cbl": ResultRow(372.2, 384.1, 381.6),
}

HPC_ROW = ResultRow(375.2, 381.8, 397.4)
HPC_LABEL = TextField(332.4, 397.4, fontsize=VALUE_SIZE)

# THC-X bulletin: THC / CBD block on the left (labels at x=37.6, colon at 79.5)
_THCX_LEFT_ROWS = {
    "cbd": ResultRow(79.5, 88.7, 339.1, nd_font="bold", mark_raise=4.1),
    "thc": ResultRow(79.5, 88.7, 353.5, nd_font="bold", mark_raise=4.1),
    "cbc": ResultRow(79.5, 88.7, 367.9, nd_font="bold", mark_raise=4.1),
    "cbg": ResultRow(79.5, 88.7, 382.3, nd_font="bold", mark_raise=4.1),
}

COORDINATES = {
    "hpc": {
        "meta": META,
        "rows": {**_L_NUM_ROWS, **_RIGHT_ROWS, "hpc": HPC_ROW},
        "hpc_label": HPC_LABEL,
    },
    "sans_thc": {
        "meta": META,
        "rows": {**_L_NUM_ROWS, **_RIGHT_ROWS},
        "hpc_label": None,
    },
    "thcx": {
        "meta": META,
        "rows": {**_THCX_LEFT_ROWS, **_RIGHT_ROWS},
        "hpc_label": None,
    },
}

SAMPLE_BAR = SampleBar()
