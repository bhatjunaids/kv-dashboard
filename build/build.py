#!/usr/bin/env python3
"""Pack both dashboards into one self-contained landing page.

Each source dashboard is a complete HTML document. They are gzipped and
base64'd before being embedded, for two reasons: base64 contains no "<", so a
dashboard's own </script> tags cannot close the container element, and gzip
keeps the combined file far smaller than raw base64 would.

    python3 build/build.py
"""

import base64
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
DOCS = ROOT / "docs"

APPS = [("__BV__", "balvatika.html"), ("__TG__", "tgtd.html")]


def main():
    html = (ROOT / "build" / "shell.html").read_text()
    total_raw = 0

    for marker, filename in APPS:
        src = SOURCES / filename
        raw = src.read_bytes()
        packed = base64.b64encode(gzip.compress(raw, 9)).decode("ascii")
        assert marker in html, f"marker {marker} missing from shell.html"
        html = html.replace(marker, packed)
        total_raw += len(raw)
        print(f"{filename:16} {len(raw)/1e6:5.2f} MB -> {len(packed)/1e6:5.2f} MB embedded")

    DOCS.mkdir(exist_ok=True)
    out = DOCS / "index.html"
    out.write_text(html)
    print(f"\nwrote {out}  ({len(html)/1e6:.2f} MB, from {total_raw/1e6:.2f} MB of source)")


if __name__ == "__main__":
    main()
