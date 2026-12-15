"""Seasonal chart of weekly U.S. refinery utilization for the November 2026 post.

EIA series PET.WPULEUS3.W (percent utilization of operable capacity, weekly),
cached in data/raw/eia/WPULEUS3.json; pass --force to pull it again. Draws
charts/<TARGET>/03b-refinery.png with its CSV and .meta.json, and prints the
record-for-the-week checks the post leans on.

Weeks are ISO weeks of the year, with week 53 folded into week 52. The gray band
is the lowest and highest reading for each week in 2021-2025; the dotted line is
the highest for each week in 1991-2025 (the weekly series starts in late 1990,
so 1991 is its first full year).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

from common import ROOT, TARGET

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

SID = "WPULEUS3"
RAW = ROOT / "data" / "raw" / "eia" / f"{SID}.json"
OUT = ROOT / "charts" / f"{TARGET[0]}-{TARGET[1]:02d}"
METHOD = "https://github.com/Data4ThePeople/PPI_analysis/blob/main/DATASETS.md"


def fetch():
    from d4tp_env import get_key, load_env
    load_env()
    key = get_key("EIA_API_KEY")
    rows, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"api_key": key, "offset": offset, "length": 5000})
        req = urllib.request.Request(f"https://api.eia.gov/v2/seriesid/PET.{SID}.W?{q}",
                                     headers={"User-Agent": "d4tp-research-client"})
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.load(r)
        d = j["response"]["data"]
        rows += d
        offset += len(d)
        if not d or offset >= int(j["response"].get("total", len(rows))):
            break
    rows = sorted({r["period"]: r for r in rows}.values(), key=lambda r: r["period"])
    RAW.parent.mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(RAW, "w"))


def load():
    if "--force" in sys.argv or not RAW.exists():
        fetch()
    r = json.load(open(RAW))
    u = pd.Series({pd.Timestamp(a["period"]): float(a["value"]) for a in r}).sort_index()
    iso = u.index.isocalendar()
    return pd.DataFrame({"v": u.values, "wk": iso.week.clip(upper=52).values, "yr": iso.year.values}, index=u.index)


def main():
    df = load()
    base = df[(df.yr >= 2021) & (df.yr <= 2025)]
    lo, hi, avg = base.groupby("wk").v.min(), base.groupby("wk").v.max(), base.groupby("wk").v.mean()
    rec = df[(df.yr >= 1991) & (df.yr <= 2025)].groupby("wk").v.max()
    y25 = df[df.yr == 2025].groupby("wk").v.mean()
    y26 = df[df.yr == 2026]
    wks = np.arange(1, 53)

    d4.use()
    import matplotlib.pyplot as plt
    fig, ax = d4.figure()
    ax.fill_between(wks, lo.reindex(wks), hi.reindex(wks), color=d4.GRID, lw=0, zorder=1)
    ax.plot(wks, avg.reindex(wks), color=d4.CONTEXT, lw=1.8, zorder=2)
    ax.plot(wks, rec.reindex(wks), color=d4.CONTEXT, lw=1.6, ls=(0, (1, 2.2)), zorder=2)
    ax.plot(y25.index, y25.values, color=d4.SERIES[1], lw=2.2, zorder=3)
    ax.plot(y26.wk, y26.v, color=d4.SERIES[0], lw=d4.LINE_PT + 0.5, zorder=4)
    lw_, lv, last = y26.wk.iloc[-1], y26.v.iloc[-1], y26.index[-1]
    ax.plot([lw_], [lv], "o", color=d4.SERIES[0], ms=8, zorder=5)
    ax.plot([lw_, 52.9], [lv, 98.4], color=d4.SERIES[0], lw=0.8, zorder=4)
    ax.text(53.1, 98.4, f"2026\n{lv:.1f}%", va="center", ha="left", fontsize=d4.LABEL_PT, fontweight="semibold",
            color=d4.SERIES_TEXT[0], linespacing=1.05)
    ax.text(53.1, y25.values[-1] - 0.4, "2025", va="top", ha="left", fontsize=d4.LABEL_PT, fontweight="semibold",
            color=d4.SERIES_TEXT[1])
    ax.text(5, 95.2, "Highest,\n1991-2025", color=d4.TEXT_MUTED, fontsize=d4.NOTE_PT, ha="left", va="bottom",
            linespacing=1.05)
    ax.annotate("Range,\n2021-2025", (12, 81), xytext=(16.5, 74), color=d4.TEXT_MUTED, fontsize=d4.NOTE_PT,
                ha="left", va="center", linespacing=1.05,
                arrowprops=dict(arrowstyle="-", color=d4.CONTEXT, lw=0.8, shrinkA=2, shrinkB=0))
    ax.annotate("Average,\n2021-2025", (32, avg.loc[32]), xytext=(32, 77), color=d4.TEXT_MUTED, fontsize=d4.NOTE_PT,
                ha="center", va="center", linespacing=1.05,
                arrowprops=dict(arrowstyle="-", color=d4.CONTEXT, lw=0.8))
    fw = df.loc["2021-02-01":"2021-03-15"]
    mw = fw.v.idxmin()
    ax.annotate("Texas freeze,\nFebruary 2021", (fw.loc[mw, "wk"], fw.v.min()), xytext=(14, 22),
                textcoords="offset points", va="center", ha="left", color=d4.TEXT_MUTED, fontsize=d4.NOTE_PT)
    ax.set_ylim(55, 101)
    ax.set_yticks([60, 70, 80, 90, 100])
    ax.set_yticklabels([f"{t}%" for t in [60, 70, 80, 90, 100]])
    ax.set_xlim(1, 57.5)
    mt = [(dt.date(2026, m, 1) - dt.date(2026, 1, 1)).days / 7 + 1 for m in (1, 3, 5, 7, 9, 11)]
    ax.set_xticks(mt)
    ax.set_xticklabels(["Jan", "Mar", "May", "Jul", "Sep", "Nov"])
    ax.spines["bottom"].set_bounds(1, 52)
    ax.spines["bottom"].set_color(d4.GRID)
    stem = OUT / "03b-refinery"
    d4.save(fig, str(stem) + ".png")
    plt.close(fig)

    wk_date = {w: dt.date.fromisocalendar(2026, int(w), 5).isoformat() for w in wks}
    rows = []
    for name, s in [("2021-2025 low", lo), ("2021-2025 high", hi), ("2021-2025 average", avg.round(2)),
                    ("Highest 1991-2025", rec)]:
        rows += [(wk_date[w], s[w], name) for w in wks if w in s.index]
    rows += [(d.date().isoformat(), v, "2025") for d, v in df[df.yr == 2025].v.items()]
    rows += [(d.date().isoformat(), v, "2026") for d, v in y26.v.items()]
    pd.DataFrame(rows, columns=["date", "value", "series"]).to_csv(str(stem) + ".csv", index=False)

    # Checks the post leans on.
    pm = rec.reindex(y26.wk).values
    records = y26[y26.v.values > pm]
    above = int((y26.v.values > hi.reindex(y26.wk).values).sum())
    prior = df[(df.wk == lw_) & (df.yr < 2026)]
    print("series starts", df.index[0].date(), "| last", last.date(), lv)
    print("2026 weeks above 2021-2025 high:", above, "of", len(y26))
    print("2026 weeks above every 1991-2025 reading for that week:", [(str(i.date()), v) for i, v in records.v.items()])
    print("last week prior high", prior.v.max(), prior.v.idxmax().date(), "| 2021-2025 avg", round(avg[lw_], 1),
          "| 2025", y25.get(lw_))
    print("Feb 2021 low", mw.date(), fw.v.min())

    d4.write_meta(stem, title="U.S. refineries ran at record rates for late fall",
                  caption="Percent of operable refining capacity in use, weekly.",
                  source="U.S. Energy Information Administration, Weekly Petroleum Status Report",
                  alt=(f"Line chart of U.S. refinery utilization by week of the year. In 2026 it ran above the "
                       f"2021-2025 range for most of the year and reached {lv:.1f}% in the week ending "
                       f"{last:%B} {last.day}, higher than any reading for that week since the weekly data began in "
                       f"1990. In 2025 it was {y25.get(lw_):.1f}% that week. A dip to {fw.v.min():.0f}% in February 2021 marks the "
                       "Texas freeze."),
                  width="column", data_through=last.date().isoformat(), cadence="weekly",
                  method_link=METHOD, source_ids=["PET.WPULEUS3.W"])


if __name__ == "__main__":
    main()
