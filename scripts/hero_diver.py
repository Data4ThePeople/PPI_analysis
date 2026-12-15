"""Hero image for the ppi-scuba-diver post (1680x1080), in the new site design.

Renders dist/index.html in its hero mode (#hero=1: the scene alone, zoomed on
the diver, with the title) for a given month, in headless Chrome. The site's
fonts (Inter, Schibsted Grotesk for the title) are loaded from the D4TP fonts
folder for this render only; the page itself uses system fonts as fallback.

    python hero_diver.py [YYYY-MM]      # default 2026-09, the month of the first hero
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from common import DIST, ROOT

FONTS = Path(os.path.expanduser("~/.claude/d4tp-process/fonts"))
OUT = ROOT / "posts" / "ppi-scuba-diver" / "images" / "v2" / "ppi-scuba-diver-hero-1680x1080.png"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def main():
    month = sys.argv[1] if len(sys.argv) > 1 else "2026-09"
    faces = "".join(
        f'@font-face{{font-family:"{fam}";src:url("file://{FONTS / f}");font-weight:{wt}}}'
        for fam, f, wt in [("Inter", "Inter-Regular.ttf", 400), ("Inter", "Inter-Medium.ttf", 500),
                           ("Inter", "Inter-SemiBold.ttf", 600), ("Inter", "Inter-Bold.ttf", 700),
                           ("Schibsted Grotesk", "SchibstedGrotesk-Bold.ttf", 700)])
    css = faces + "#herocap .t{font-family:var(--d4-font-headline)}"
    page = (DIST / "index.html").read_text().replace("</style>", css + "</style>", 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "hero.html"
        p.write_text(page)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        "--window-size=1680,1080", "--virtual-time-budget=1500", f"--screenshot={OUT}",
                        f"file://{p}#hero=1&month={month}"], check=True, capture_output=True, timeout=120)
    from PIL import Image
    im = Image.open(OUT)
    assert im.size == (1680, 1080), im.size
    print(f"{OUT} {im.size}, {month}")


if __name__ == "__main__":
    main()
