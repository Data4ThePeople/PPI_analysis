"""Still PNG of the new-design diver's default view (latest month), with its CSV
and .meta.json, for the post's fallback picture (CHARTS.md, Outputs).

The scene is drawn on a canvas by the page itself, so the still is the page in
still mode (#still=1: no playback controls or footer) captured by headless
Chrome at 1600x1000, rather than a matplotlib redraw.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys

from common import DIST, PROCESSED, ROOT

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

OUT = ROOT / "posts" / "ppi-scuba-diver" / "images" / "v2"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stem = OUT / "ppi-scuba-diver-latest"
    page = DIST / "v2" / "index.html"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1600,1000",
                    "--virtual-time-budget=4000", f"--screenshot={stem}.png", f"file://{page}#embed=1&still=1"],
                   check=True, capture_output=True, timeout=120)
    m = json.loads((PROCESSED / "monthly.json").read_text())
    t = m["order"][-1]
    M = m["months"][t]
    items = sorted(M["items"], key=lambda i: -abs(i["contrib"]))
    with open(f"{stem}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "value", "series"])
        for i in items:
            w.writerow([t, round(i["contrib"], 5), i["name"]])
    up = max(items, key=lambda i: i["contrib"])
    dn = min(items, key=lambda i: i["contrib"])
    label = d4_label(t)
    alt = (f"A cartoon scuba diver in light blue water at the depth of {M['published']:.1f}%, the 12-month change in "
           f"PPI final demand in {label}. Orange and blue bubbles, one per item, hang below as anchors and float "
           f"above, sized by how much each added or took away. The largest anchor is {up['name'].lower()} "
           f"({up['contrib']:+.2f} points) and the largest float is {dn['name'].lower()} ({dn['contrib']:+.2f}).")
    d4.write_meta(stem, title="The PPI Scuba Diver",
                  caption="Each item's contribution to the 12-month change in PPI final demand, percentage points, monthly.",
                  source="U.S. Bureau of Labor Statistics", alt=alt, width="wide",
                  data_through=t, cadence="monthly",
                  method_link="https://github.com/Data4ThePeople/PPI_analysis/blob/main/DATASETS.md")
    print(f"{stem}.png, .csv, .meta.json ({label}); alt {len(alt)} characters")


def d4_label(t):
    from datetime import date
    return date(int(t[:4]), int(t[5:]), 1).strftime("%B %Y")


if __name__ == "__main__":
    main()
