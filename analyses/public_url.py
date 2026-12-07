"""
Public URL encoded in the QR code:

    https://originecbd.fr/analyses/<Nom_du_produit>_<Type>.pdf

e.g. "Amnesia 15 % CBD (Sans THC)" + sans_thc
     -> https://originecbd.fr/analyses/Amnesia_15_CBD_Sans_THC.pdf

Rules: the "%" sign is dropped (the number stays), accents are stripped,
punctuation becomes "_", and the type suffix is not repeated when the name
already ends with it. No Django import, so scripts can use it directly.
"""

from __future__ import annotations

import re
import unicodedata

DEFAULT_BASE_URL = "https://originecbd.fr/analyses/"

TYPE_SUFFIXES = {
    "sans_thc": "Sans_THC",
    "hpc": "HPC",
    "thcx": "THCX",
}


def slugify_product_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", name)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("%", " ")
    text = re.sub(r"THC\s*-\s*X", "THCX", text, flags=re.IGNORECASE)
    text = re.sub(r"[^A-Za-z0-9]+", "_", text)
    return text.strip("_")


def public_filename(product_name: str, analysis_type: str) -> str:
    if analysis_type not in TYPE_SUFFIXES:
        raise ValueError(f"Unknown analysis type: {analysis_type}")
    suffix = TYPE_SUFFIXES[analysis_type]
    name = slugify_product_name(product_name)
    if name.lower() == suffix.lower() or name.lower().endswith("_" + suffix.lower()):
        stem = name
    else:
        stem = f"{name}_{suffix}" if name else suffix
    return f"{stem}.pdf"


def public_url(product_name: str, analysis_type: str, base_url: str = DEFAULT_BASE_URL) -> str:
    return base_url.rstrip("/") + "/" + public_filename(product_name, analysis_type)
