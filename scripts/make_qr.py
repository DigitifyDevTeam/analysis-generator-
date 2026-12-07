"""
Generate a standalone QR code PNG for a product analysis.

    python scripts/make_qr.py "Amnesia 15 % CBD (Sans THC)" sans_thc
    -> https://originecbd.fr/analyses/Amnesia_15_CBD_Sans_THC.pdf
       saved to qr_codes/Amnesia_15_CBD_Sans_THC.png

Types: sans_thc, hpc, thcx
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import qrcode

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analyses.public_url import DEFAULT_BASE_URL, TYPE_SUFFIXES, public_url  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.replace("%", "%%"), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("product_name", help='e.g. "Amnesia 15 %% CBD"')
    parser.add_argument("analysis_type", choices=sorted(TYPE_SUFFIXES))
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "qr_codes")
    args = parser.parse_args()

    url = public_url(args.product_name, args.analysis_type, args.base_url)

    qr = qrcode.QRCode(version=None, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = args.out_dir / (Path(url).stem + ".png")
    img.save(out)

    print(url)
    print(f"QR saved: {out}")


if __name__ == "__main__":
    main()
