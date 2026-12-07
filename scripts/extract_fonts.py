from pathlib import Path

import pymupdf

doc = pymupdf.open("templates_pdf/hpc_blank.pdf")
fonts_dir = Path("assets_extracted/fonts")
fonts_dir.mkdir(parents=True, exist_ok=True)
seen = set()
for f in doc.get_page_fonts(0):
    xref = f[0]
    if xref in seen:
        continue
    seen.add(xref)
    data = doc.extract_font(xref)
    basename, ext, _kind, buf = data[0], data[1], data[2], data[3]
    print(basename, ext, len(buf) if buf else 0)
    if buf:
        # Normalize name for local use
        clean = basename.split("+")[-1]
        out = fonts_dir / f"{clean}.{ext or 'ttf'}"
        out.write_bytes(buf)
        print("wrote", out)
doc.close()
