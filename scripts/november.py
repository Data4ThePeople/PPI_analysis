"""Charts for the November 2026 takeaways post, in the new site design (CHARTS.md).

Six charts in charts/<TARGET>/: 01 headline, 02 drivers, 03 gasoline,
04 trucking, 05 margins, 06 machinery and vehicle wholesaling. Each writes the
PNG (1600 wide, no title or source drawn in), a CSV of every number drawn
(date, value, series) and a .meta.json with the title, caption, source and alt
text. november_tieout.py recomputes every number from the raw BLS files.

Item numbers come from data/processed/monthly_items.csv and monthly_summary.csv
(the numbers the diver shows); single-series histories come straight from the
BLS flat files.
"""
from __future__ import annotations

import csv
import os
import sys

import pandas as pd

from common import PROCESSED, ROOT, TARGET, month_add
from takeaways import raw_levels

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

d4.use()
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

MONTH = f"{TARGET[0]}-{TARGET[1]:02d}"
PREV = month_add(MONTH, -1)
OUT = ROOT / "charts" / MONTH
BLS = "U.S. Bureau of Labor Statistics"
METHOD = "https://github.com/Data4ThePeople/PPI_analysis/blob/main/DATASETS.md"
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
UP, DOWN = d4.DIVERGING[0], d4.DIVERGING[2]          # orange pushes the rate up, blue pulls it down

GASOLINE = "057104"      # unleaded regular gasoline
TRUCK = "301202"         # long-distance motor carrying
MACHINERY = "571103"     # machinery and vehicle wholesaling
TRADE = ("57", "58")     # wholesale (57) and retail (58) trade services: margins

SHORT = {
    "Unleaded regular gasoline": "Regular gasoline",
    "Unleaded premium gasoline": "Premium gasoline",
    "No. 2 diesel fuel": "Diesel fuel",
    "Machinery and vehicle wholesaling": "Machinery and vehicle wholesaling",
    "Automotive fuels and lubricants retailing": "Gas station margins (fuel retailing)",
    "Health and beauty care retailing, including optical goods": "Health and beauty retailing",
    "Automobile retailing (Partial)": "Car dealers (auto retailing)",
    "Bundled wired telecommunications access services": "Bundled telecom service",
    "Fresh vegetables, except potatoes": "Fresh vegetables",
    "Parts and supplies for machinery and equipment wholesaling": "Machinery parts wholesaling",
    "Securities brokerage, dealing, and investment advice": "Brokerage and investment advice",
    "Apparel, footwear, and accessories retailing": "Apparel retailing",
    "Residential electric power": "Home electricity",
    "Long-distance motor carrying": "Long-distance trucking",
}


def short(name):
    return SHORT.get(name, name)


def label(ym):
    return f"{MON[int(ym[5:]) - 1]} {ym[:4]}"


def mlabel(ym):
    return f"{MON[int(ym[5:]) - 1][:3]} {ym[:4]}"


def xpos(ym):
    return int(ym[:4]) + (int(ym[5:]) - 1) / 12


def yoy_series(lv):
    base = lambda m: f"{int(m[:4]) - 1}{m[4:]}"
    return {m: (lv[m] / lv[base(m)] - 1) * 100 for m in sorted(lv) if base(m) in lv and m <= MONTH}


def pct_axis(ax, signed=True, dec=0):
    ax.yaxis.set_major_formatter(FuncFormatter(
        lambda v, _: (f"{v:+.{dec}f}%" if signed and v else f"{v:.{dec}f}%").replace("-", "−")))


def year_ticks(ax, first, last, every=1):
    y0, y1 = int(first[:4]) + 1, int(last[:4])
    years = list(range(y0, y1 + 1, every))
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years])


def write(stem, rows, title, caption, alt, width="wide"):
    """CSV (date, value, series) and .meta.json next to the PNG."""
    with open(OUT / f"{stem}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "value", "series"])
        w.writerows(rows)
    d4.write_meta(OUT / stem, title=title, caption=caption, source=BLS, alt=alt, width=width,
                  data_through=MONTH, cadence="monthly", method_link=METHOD)


def note(ax, x, y, text, dx=0, dy=0, ha="center", va="bottom", color=None, weight="normal"):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                fontsize=d4.NOTE_PT, color=color or d4.TEXT, fontweight=weight)


def legend_words(ax, words, y=1.0):
    """Colored words in a row above the plot (a legend with no swatches), laid out by matplotlib."""
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], alpha=0) for _ in words]
    leg = ax.legend(handles, [w for w, _ in words], loc="lower left", bbox_to_anchor=(0, y), ncol=len(words),
                    handlelength=0, handletextpad=0, columnspacing=1.6, borderaxespad=0.3, frameon=False,
                    prop={"size": d4.LABEL_PT, "weight": "semibold"})
    for t, (_, color) in zip(leg.get_texts(), words):
        t.set_color(color)


# ---- 01 headline ------------------------------------------------------------------
def headline(items, summary):
    g = items.groupby(["month", "group"]).contrib.sum().unstack().fillna(0)
    s = summary.set_index("month")
    months = list(s.index)
    pub = s.published
    last, prev = pub[MONTH], pub[PREV]
    since = [m for m in months if m < MONTH and pub[m] <= last][-1]
    fig, ax = d4.figure()
    xs = [xpos(m) for m in months]
    w = 1 / 12 * 0.78
    pos = [0.0] * len(months)
    neg = [0.0] * len(months)
    groups = [("Goods", 0), ("Services", 1), ("Construction", 2)]
    for grp, slot in groups:
        vals = [g.loc[m, grp] for m in months]
        bottoms = [p if v >= 0 else n for v, p, n in zip(vals, pos, neg)]
        ax.bar(xs, vals, width=w, bottom=bottoms, color=d4.SERIES[slot], linewidth=0)
        pos = [p + max(v, 0) for v, p in zip(vals, pos)]
        neg = [n + min(v, 0) for v, n in zip(vals, neg)]
    ax.plot(xs, list(pub), color=d4.CONTEXT, lw=d4.LINE_PT, zorder=3)
    ax.plot([xs[-1]], [last], "o", color=d4.CONTEXT, zorder=4)
    note(ax, xs[-1], last, f"{last:.1f}%", dx=8, va="center", ha="left", weight="semibold")
    pk = pub.idxmax()
    note(ax, xpos(pk), pub[pk], f"{pub[pk]:.1f}%, {mlabel(pk)}", dy=8)
    d4.zero_line(ax)
    ax.set_ylim(min(neg) - 0.6, pub.max() + 1.6)
    pct_axis(ax, signed=False)
    year_ticks(ax, months[0], MONTH, every=2)
    ax.set_xlim(xs[0] - 0.2, xs[-1] + 0.9)
    # Legend: colored words, top left, clear of the bars
    legend_words(ax, [("Published rate", d4.TEXT_MUTED)] + [(grp, d4.SERIES_TEXT[slot]) for grp, slot in groups])
    d4.save(fig, OUT / "01-headline.png")
    plt.close(fig)
    rows = []
    for m in months:
        rows.append((m, round(pub[m], 4), "published_pct"))
        for grp, _ in groups:
            rows.append((m, round(g.loc[m, grp], 6), f"{grp.lower()}_pts"))
    write("01-headline", rows,
          f"Wholesale prices rose {last:.1f}% over 12 months",
          f"12-month change in PPI final demand, percent, monthly, {label(months[0])} to {label(MONTH)}. "
          "Bars split our item contributions into goods, services and construction.",
          f"Line and bar chart of the 12-month change in PPI final demand from {label(months[0])} to {label(MONTH)}. "
          f"It runs between about 1% and 3.5% until 2020, peaks at {pub[pk]:.1f}% in {label(pk)}, falls near zero in 2023, "
          f"and climbs again in 2026 to {prev:.1f}% in September and {label(PREV)} before easing to {last:.1f}% in {label(MONTH)}. "
          f"Services add more than goods in {label(MONTH)}.")
    return {"last": last, "prev": prev, "since": since, "peak": (pk, pub[pk]),
            "goods": g.loc[MONTH, "Goods"], "services": g.loc[MONTH, "Services"],
            "construction": g.loc[MONTH, "Construction"],
            "goods_prev": g.loc[PREV, "Goods"], "services_prev": g.loc[PREV, "Services"]}


# ---- 02 drivers -------------------------------------------------------------------
def drivers(items, summary, n=6):
    a = items[items.month == MONTH].set_index("code")
    b = items[items.month == PREV].set_index("code")
    if set(a.index) != set(b.index):
        raise RuntimeError("item lists differ between the two months")
    a = a.assign(prev_yoy=b.yoy, prev_contrib=b.contrib, change=a.contrib - b.contrib)
    up = a.sort_values("change", ascending=False).head(n)
    down = a.sort_values("change").head(n)
    rest = a.drop(up.index).drop(down.index)
    s = summary.set_index("month").published
    bars = ([(short(r["name"]), r.change, DOWN) for _, r in down.iterrows()]
            + [(f"The other {len(rest)} items, net", rest.change.sum(), d4.CONTEXT)]
            + [(short(r["name"]), r.change, UP) for _, r in up.iloc[::-1].iterrows()])
    fig, ax = d4.figure()
    ys = list(range(len(bars)))[::-1]
    for y, (lab, v, color) in zip(ys, bars):
        ax.barh(y, v, height=0.66, color=color)
        ax.text(v + (0.006 if v >= 0 else -0.006), y, f"{v:+.2f}".replace("-", "−"),
                ha="left" if v >= 0 else "right", va="center", fontsize=d4.NOTE_PT, color=d4.TEXT)
    ax.set_yticks(ys)
    ax.set_yticklabels([b[0] for b in bars])
    ax.tick_params(axis="y", labelsize=d4.NOTE_PT, labelcolor=d4.TEXT)
    ax.grid(False)
    ax.grid(axis="x", color=d4.GRID)
    ax.axvline(0, color=d4.TEXT_MUTED, lw=1)
    lo = min(v for _, v, _ in bars)
    hi = max(v for _, v, _ in bars)
    ax.set_xlim(lo - 0.13, hi + 0.09)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.1f}".replace("-", "−") if v else "0"))
    ax.text(0.0, 1.03, "Pulled the rate down", transform=ax.transAxes, color=d4.SERIES_TEXT[0],
            fontsize=d4.LABEL_PT, fontweight="semibold", va="bottom", ha="left")
    ax.text(1.0, 1.03, "Pushed it up", transform=ax.transAxes, color=d4.SERIES_TEXT[6],
            fontsize=d4.LABEL_PT, fontweight="semibold", va="bottom", ha="right")
    d4.save(fig, OUT / "02-drivers.png")
    plt.close(fig)
    tot = a.change.sum()
    rows = [(MONTH, round(v, 6), lab) for lab, v, _ in bars]
    rows += [(MONTH, round(tot, 6), "all items"), (MONTH, round(s[MONTH] - s[PREV], 6), "published change")]
    dn, upr = down.iloc[0], up.iloc[0]
    write("02-drivers", rows,
          f"What moved wholesale inflation from {s[PREV]:.1f}% to {s[MONTH]:.1f}%",
          f"Change in each item's contribution to the 12-month change in PPI final demand, percentage points, "
          f"{label(PREV)} to {label(MONTH)}.",
          f"Bar chart of the items that moved the 12-month PPI rate most from {label(PREV)} to {label(MONTH)}. "
          f"Bars to the left pulled it down, led by {short(dn['name']).lower()} at {dn.change:.2f} points and "
          f"{short(down.iloc[1]['name']).lower()} at {down.iloc[1].change:.2f}. Bars to the right pushed it up, led "
          f"by {short(upr['name']).lower()} at +{upr.change:.2f}. The other {len(rest)} items net "
          f"{rest.change.sum():+.2f}.")
    return {"down": [(r["name"], r.change, r.prev_yoy, r.yoy) for _, r in down.iterrows()],
            "up": [(r["name"], r.change, r.prev_yoy, r.yoy) for _, r in up.iterrows()],
            "rest": rest.change.sum(), "rest_n": len(rest), "total": tot, "published_change": s[MONTH] - s[PREV]}


# ---- 03 gasoline ------------------------------------------------------------------
def gasoline(items):
    lv = raw_levels(f"WPU{GASOLINE}")
    ks = sorted(m for m in lv if m <= MONTH)
    mom = {ks[i]: (lv[ks[i]] / lv[ks[i - 1]] - 1) * 100 for i in range(1, len(ks))}
    last = mom[MONTH]
    as_low = [m for m in mom if m < MONTH and mom[m] <= last]
    since = max(as_low)
    start = "2016-12"
    months = [m for m in sorted(mom) if m >= start]
    fig, ax = d4.figure()
    xs = [xpos(m) for m in months]
    ax.bar(xs, [mom[m] for m in months], width=1 / 12 * 0.8, linewidth=0,
           color=[UP if mom[m] >= 0 else DOWN for m in months])
    d4.zero_line(ax)
    note(ax, xpos(MONTH), last, f"{mlabel(MONTH)}: {last:.1f}%".replace("-", "\u2212"), dx=-10, ha="right",
         va="center", weight="semibold")
    note(ax, xpos(since), mom[since], f"{mlabel(since)}: {mom[since]:.1f}%".replace("-", "\u2212"), dx=10,
         ha="left", va="center")
    pct_axis(ax)
    year_ticks(ax, months[0], MONTH, every=2)
    ax.set_xlim(xs[0] - 0.2, xs[-1] + 0.3)
    lo = min(mom[m] for m in months)
    ax.set_ylim(lo - 6, max(mom[m] for m in months) + 4)
    d4.save(fig, OUT / "03-gasoline.png")
    plt.close(fig)
    it = items[(items.code == GASOLINE) & items.month.isin([PREV, MONTH])].set_index("month")
    fu = items[items.code.str.startswith("05")].groupby("month").contrib.sum()
    rows = [(m, round(mom[m], 4), "gasoline_mom_pct") for m in months]
    rows += [(m, round(it.yoy[m], 4), "gasoline_yoy_pct") for m in (PREV, MONTH)]
    rows += [(m, round(fu[m], 6), "fuels_pts") for m in (PREV, MONTH)]
    write("03-gasoline", rows,
          "Regular gasoline, one-month price change",
          f"Producer price index for unleaded regular gasoline, percent change from the month before, "
          f"not seasonally adjusted, {label(months[0])} to {label(MONTH)}.",
          f"Bar chart of the one-month change in the producer price of regular gasoline from {label(months[0])} to "
          f"{label(MONTH)}. Most months move less than 10% either way. The largest drops are "
          f"{mom[since]:.1f}% in {label(since)} and {mom['2020-03']:.1f}% in {label('2020-03')}. "
          f"{label(MONTH)}'s {last:.1f}% is the largest one-month drop since {label(since)}.")
    return {"mom": last, "since": since, "since_val": mom[since], "yoy_prev": it.yoy[PREV], "yoy": it.yoy[MONTH],
            "fuels_prev": fu[PREV], "fuels": fu[MONTH], "first": min(ks)}


# ---- 04 trucking ------------------------------------------------------------------
def trucking(items):
    y = yoy_series(raw_levels(f"WPU{TRUCK}"))
    months = list(y)
    vals = [y[m] for m in months]
    last = y[MONTH]
    avg = sum(vals[:-1]) / len(vals[:-1])
    rank = sorted(vals, reverse=True).index(last) + 1
    rec = max(months, key=y.get)
    low = min(months, key=y.get)
    fig, ax = d4.figure()
    xs = [xpos(m) for m in months]
    ax.plot(xs, vals, color=d4.SERIES[0])
    ax.plot([xs[0], xs[-1]], [avg, avg], color=d4.CONTEXT, lw=1.5, ls=(0, (4, 3)))
    ax.plot([xs[-1]], [last], "o", color=d4.SERIES[0])
    # Labels at the right end, past the last month, where no line runs.
    note(ax, xs[-1], last, f"{mlabel(MONTH)}\n{last:+.1f}%", dx=10, ha="left", va="center", color=d4.SERIES_TEXT[0],
         weight="semibold")
    note(ax, xs[-1], avg, f"Average\n{avg:+.1f}%", dx=10, ha="left", va="center", color=d4.TEXT_MUTED)
    note(ax, xpos(rec), y[rec], f"Record: {y[rec]:+.1f}%, {mlabel(rec)}", dx=-10, ha="right", va="center")
    d4.zero_line(ax)
    pct_axis(ax)
    year_ticks(ax, months[0], MONTH, every=2)
    ax.set_xlim(xs[0] - 0.2, xs[-1] + 1.8)
    ax.set_ylim(min(vals) - 3, max(vals) + 6)
    d4.save(fig, OUT / "04-trucking.png")
    plt.close(fig)
    it = items[(items.code == TRUCK) & (items.month == MONTH)].iloc[0]
    rows = [(m, round(y[m], 4), "trucking_yoy_pct") for m in months]
    rows += [(MONTH, round(avg, 4), "average_before"), (MONTH, round(it.contrib, 6), "trucking_pts")]
    write("04-trucking", rows,
          "Long-distance trucking, 12-month price change",
          f"Producer price index for long-distance motor carrying, percent change from a year earlier, "
          f"not seasonally adjusted, {label(months[0])} to {label(MONTH)}. Dashed line: average before "
          f"{label(MONTH)}.",
          f"Line chart of the 12-month change in long-distance trucking prices from {label(months[0])} to "
          f"{label(MONTH)}. It stays between about minus 5% and plus 10% for most years, against an average of "
          f"{avg:+.1f}%, peaks at {y[rec]:+.1f}% in {label(rec)}, falls as low as {y[low]:.1f}% in {label(low)}, and climbs again in "
          f"2026 to {y[PREV]:+.1f}% in {label(PREV)} and {last:+.1f}% in {label(MONTH)}.")
    return {"last": last, "prev": y[PREV], "avg": avg, "rank": rank, "n": len(vals), "record": (rec, y[rec]),
            "contrib": it.contrib, "weight": it.weight_base, "first": months[0]}


# ---- 05 margins -------------------------------------------------------------------
def margins(items, n=6):
    trade = items[items.code.str[:2].isin(TRADE)]
    tot = trade.groupby("month").contrib.sum()
    a = trade[trade.month == MONTH].set_index("code")
    b = trade[trade.month == PREV].set_index("code")
    a = a.assign(prev_yoy=b.yoy, change=a.contrib - b.contrib)
    top = a.sort_values("change", ascending=False).head(n)
    fig, ax = d4.figure()
    labs = [short(r["name"]) for _, r in top.iterrows()]
    ys = list(range(len(top)))[::-1]
    h = 0.36
    for y, (_, r) in zip(ys, top.iterrows()):
        for off, v, color in ((h / 2, r.prev_yoy, d4.CONTEXT), (-h / 2, r.yoy, d4.SERIES[0])):
            ax.barh(y + off, v, height=h, color=color)
            ax.text(v + (0.5 if v >= 0 else -0.5), y + off, f"{v:+.1f}%".replace("-", "−"),
                    ha="left" if v >= 0 else "right", va="center", fontsize=d4.NOTE_PT - 1, color=d4.TEXT)
    ax.set_yticks(ys)
    ax.set_yticklabels(labs)
    ax.tick_params(axis="y", labelsize=d4.NOTE_PT, labelcolor=d4.TEXT)
    ax.grid(False)
    ax.grid(axis="x", color=d4.GRID)
    ax.axvline(0, color=d4.TEXT_MUTED, lw=1)
    lo = min(top.prev_yoy.min(), top.yoy.min(), 0)
    hi = max(top.prev_yoy.max(), top.yoy.max())
    ax.set_xlim(lo - 6, hi + 6)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: (f"{v:+.0f}%" if v else "0%").replace("-", "−")))
    legend_words(ax, [(label(PREV), d4.TEXT_MUTED), (label(MONTH), d4.SERIES_TEXT[0])])
    d4.save(fig, OUT / "05-margins.png")
    plt.close(fig)
    rows = []
    for _, r in top.iterrows():
        rows += [(PREV, round(r.prev_yoy, 4), short(r["name"])), (MONTH, round(r.yoy, 4), short(r["name"]))]
    rows += [(m, round(tot[m], 6), "trade_margins_pts") for m in (PREV, MONTH)]
    f0 = top.iloc[0]
    write("05-margins", rows,
          "Retail and wholesale margins, 12-month change",
          f"12-month change in the gap between what sellers pay and what they charge, percent, {label(PREV)} and {label(MONTH)}. "
          f"The six trade items that added the most to the 12-month rate from {label(PREV)} to {label(MONTH)}.",
          f"Bar chart comparing 12-month changes in six retail and wholesale margins in {label(PREV)} and "
          f"{label(MONTH)}. {short(f0['name'])} went from {f0.prev_yoy:+.1f}% to {f0.yoy:+.1f}%. "
          + " ".join(f"{short(r['name'])}: {r.prev_yoy:+.1f}% to {r.yoy:+.1f}%." for _, r in top.iloc[1:].iterrows()))
    return {"items": [(r["name"], r.prev_yoy, r.yoy, r.change) for _, r in top.iterrows()],
            "total_prev": tot[PREV], "total": tot[MONTH], "n_trade": len(a)}


# ---- 05b margins history ------------------------------------------------------------
def margins_history(items, summary):
    """Points the 33 trade (margin) items added to the 12-month rate, every month the diver covers."""
    trade = items[items.code.str[:2].isin(TRADE)]
    tot = trade.groupby("month").contrib.sum()
    n_items = trade.groupby("month").code.count()
    pub = summary.set_index("month").published
    months = list(tot.index)
    vals = [tot[m] for m in months]
    last = tot[MONTH]
    avg = sum(vals) / len(vals)
    above = sum(v > last for v in vals)
    pk, lo = tot.idxmax(), tot.idxmin()
    fig, ax = d4.figure()
    xs = [xpos(m) for m in months]
    ax.bar(xs, vals, width=1 / 12 * 0.78, color=d4.SERIES[0], linewidth=0)
    ax.plot(xs, [pub[m] for m in months], color=d4.CONTEXT, lw=d4.LINE_PT, zorder=3)
    note(ax, xs[-1], last, f"{mlabel(MONTH)}: {last:.2f}", dx=8, ha="left", va="center",
         color=d4.SERIES_TEXT[0], weight="semibold")
    ax.annotate(f"{mlabel(pk)}: {tot[pk]:.2f}", (xpos(pk), tot[pk]), xytext=(2017.6, 5.6), ha="left",
                va="center", fontsize=d4.NOTE_PT, color=d4.SERIES_TEXT[0],
                arrowprops=dict(arrowstyle="-", color=d4.SERIES_TEXT[0], lw=1, shrinkA=4, shrinkB=2))
    note(ax, xpos(lo), tot[lo], f"{mlabel(lo)}: {tot[lo]:.2f}".replace("-", "−"), dy=-6, va="top",
         color=d4.SERIES_TEXT[0])
    d4.zero_line(ax)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}".replace("-", "−")))
    year_ticks(ax, months[0], MONTH, every=2)
    ax.set_xlim(xs[0] - 0.2, xs[-1] + 1.6)
    ax.set_ylim(min(min(vals), pub[months].min()) - 0.8, pub.max() + 1.4)
    legend_words(ax, [("Margins, points added", d4.SERIES_TEXT[0]),
                      ("PPI final demand, 12-month change", d4.TEXT_MUTED)])
    d4.save(fig, OUT / "05b-margins-history.png")
    plt.close(fig)
    rows = [(m, round(tot[m], 6), "trade_margins_pts") for m in months]
    rows += [(m, round(pub[m], 4), "published_pct") for m in months]
    write("05b-margins-history", rows,
          "What retail and wholesale margins added to the 12-month rate",
          f"Bars: percentage points all retail and wholesale trade items ({int(n_items[MONTH])} in {label(MONTH)}) added to the 12-month change in "
          f"PPI final demand, {label(months[0])} to {label(MONTH)}. Line: the published 12-month change, "
          f"percent. Not seasonally adjusted. Contributions computed by Data 4 The People.",
          f"Bar chart of the points that retail and wholesale margins added to the 12-month change in PPI final "
          f"demand each month from {label(months[0])} to {label(MONTH)}, with the published rate as a line. "
          f"Margins added between 0 and about 1 point in every month before 2021, rose to a high of "
          f"{tot[pk]:.2f} points in {label(pk)}, when the rate was {pub[pk]:.1f}%, and fell to {tot[lo]:.2f} "
          f"in {label(lo)}. In {label(MONTH)} they added {last:.2f} point of a {pub[MONTH]:.1f}% rate.")
    return {"last": last, "avg": avg, "months_above": above, "n_months": len(vals), "peak": (pk, tot[pk]),
            "low": (lo, tot[lo]), "n_items": int(n_items[MONTH]), "first": months[0],
            "share_last": last / pub[MONTH]}


# ---- 06 machinery and vehicle wholesaling ---------------------------------------------
def machinery(items):
    lv = raw_levels(f"WPU{MACHINERY}")
    months = [m for m in sorted(lv) if m <= MONTH]
    y = yoy_series(lv)
    pk = max((m for m in months if m >= "2026-01"), key=lv.get)
    since = max(m for m in months if m < MONTH and lv[m] <= lv[MONTH])
    yb, yp = f"{int(MONTH[:4]) - 1}{MONTH[4:]}", f"{int(PREV[:4]) - 1}{PREV[4:]}"
    fig, ax = d4.figure()
    xs = [xpos(m) for m in months]
    ax.plot(xs, [lv[m] for m in months], color=d4.SERIES[0])
    # Each marked month gets a label in open space with a thin leader to its point.
    marks = [(pk, (xpos(pk) - 1.6, lv[pk] + 6), d4.TEXT),
             (yb, (xpos(yb) - 2.2, lv[yb] + 16), d4.TEXT),
             (yp, (xpos(yp) - 1.9, lv[yp] - 24), d4.TEXT),
             (PREV, (xs[-1] + 0.35, lv[PREV] + 6), d4.SERIES_TEXT[0]),
             (MONTH, (xs[-1] + 0.35, lv[MONTH] - 6), d4.SERIES_TEXT[0])]
    for m, (tx, ty), color in marks:
        ax.plot([xpos(m)], [lv[m]], "o", color=color, zorder=4)
        ax.annotate(f"{mlabel(m)}: {lv[m]:.1f}", (xpos(m), lv[m]), xytext=(tx, ty), textcoords="data",
                    ha="left", va="center", fontsize=d4.NOTE_PT, color=color,
                    arrowprops={"arrowstyle": "-", "color": d4.CONTEXT, "lw": 0.8, "shrinkA": 2, "shrinkB": 4})
    year_ticks(ax, months[0], MONTH)
    ax.set_xlim(xs[0] - 0.2, xs[-1] + 2.0)
    vals = [lv[m] for m in months]
    ax.set_ylim(min(vals) - 12, max(vals) + 12)
    d4.save(fig, OUT / "06-machinery.png")
    plt.close(fig)
    it = items[(items.code == MACHINERY) & (items.month == MONTH)].iloc[0]
    rows = [(m, lv[m], "index") for m in months]
    rows += [(m, round(y[m], 4), "yoy_pct") for m in (PREV, MONTH, "2026-04")]
    rows += [(MONTH, round(it.contrib, 6), "machinery_pts"), (MONTH, round(it.weight_base, 4), "weight_pct")]
    write("06-machinery", rows,
          "Machinery and vehicle wholesaling margins, index",
          f"Producer price index for machinery and vehicle wholesaling (the gap between what wholesalers pay and what they charge), "
          f"not seasonally adjusted, {label(months[0])} to {label(MONTH)}.",
          f"Line chart of the machinery and vehicle wholesaling margin index from {label(months[0])} to "
          f"{label(MONTH)}. It peaks at {lv[pk]:.1f} in {label(pk)} and falls to {lv[MONTH]:.1f} in {label(MONTH)}, "
          f"the lowest since {label(since)}. A year earlier it was {lv[yp]:.1f} in {label(yp)} and {lv[yb]:.1f} in "
          f"{label(yb)}, so the 12-month change goes from {y[PREV]:+.1f}% to {y[MONTH]:+.1f}%.")
    return {"yoy": y[MONTH], "yoy_prev": y[PREV], "peak": (pk, lv[pk]), "now": lv[MONTH], "since": since,
            "base": (yb, lv[yb]), "base_prev": (yp, lv[yp]), "contrib": it.contrib, "weight": it.weight_base,
            "drop_from_peak": (lv[MONTH] / lv[pk] - 1) * 100, "mom": (lv[MONTH] / lv[PREV] - 1) * 100}


# ---- 07 machinery outlook: what if the index stays where it is --------------------------
RI_MACH = {"2024-12": 3.133, "2025-12": 3.493}   # BLS relative importance, December 2024 and 2025
SWING = 0.10                                       # range shown: index 10% lower to 10% higher


def chain_contrib(T, I, F, RI):
    """The diver's chained contribution (DATASETS.md, Method) for one item."""
    y, m = int(T[:4]), int(T[5:])
    B, DN, DP = f"{y - 1}-{m:02d}", f"{y - 1}-12", f"{y - 2}-12"
    wB = RI[DP] * (I[B] / I[DP]) / (F[B] / F[DP])
    t1 = 0.0 if m == 12 else wB * (I[DN] / I[B] - 1)
    return t1 + (F[DN] / F[B]) * RI[DN] * (I[T] / I[DN] - 1)


def machinery_outlook(items):
    I0, F0 = raw_levels(f"WPU{MACHINERY}"), raw_levels("WPUFD4")
    fut = [month_add(MONTH, k) for k in range(1, 13)]
    hold = I0[MONTH]

    def run(level):
        I, F = dict(I0), dict(F0)
        for T in fut:
            I[T], F[T] = level, F0[MONTH]          # final demand held flat too; it does not change the result
        RI = dict(RI_MACH)
        RI["2026-12"] = RI["2025-12"] * (I["2026-12"] / I["2025-12"]) / (F["2026-12"] / F["2025-12"])
        return {T: chain_contrib(T, I, F, RI) for T in fut}, {T: (I[T] / I[month_add(T, -12)] - 1) * 100 for T in fut}

    flat, flat_yoy = run(hold)
    lo, _ = run(hold * (1 - SWING))
    hi, _ = run(hold * (1 + SWING))
    act = items[(items.code == MACHINERY) & (items.month >= "2025-01")].set_index("month").contrib
    for T in ("2026-09", "2026-10", "2026-11"):           # the formula reproduces the diver
        if abs(chain_contrib(T, I0, F0, RI_MACH) - act[T]) > 1e-4:
            raise RuntimeError(f"chain formula does not match the diver in {T}")

    fig, ax = d4.figure()
    w = 1 / 12 * 0.78
    ax.bar([xpos(m) for m in act.index], act.values, width=w, color=d4.SERIES[0], linewidth=0)
    xf = [xpos(T) for T in fut]
    ax.bar(xf, [flat[T] for T in fut], width=w, color=d4.SERIES[0], alpha=0.35, linewidth=0)
    ax.vlines(xf, [lo[T] for T in fut], [hi[T] for T in fut], color=d4.TEXT_MUTED, lw=1.4)
    ax.axvline(xpos(MONTH) + 1 / 24, color=d4.GRID, lw=1.2, ls=(0, (3, 3)))
    d4.zero_line(ax)
    apr = "2027-04"
    note(ax, xpos(apr), lo[apr], f"{mlabel(apr)}: {flat[apr]:.2f}".replace("-", "\u2212"), dy=-8, va="top",
         weight="semibold", color=d4.SERIES_TEXT[0])
    note(ax, xpos("2026-04"), act["2026-04"], f"{mlabel('2026-04')}: +{act['2026-04']:.2f}", dy=8)
    note(ax, xpos(MONTH), act[MONTH], f"{mlabel(MONTH)}: {act[MONTH]:.2f}".replace("-", "\u2212"), dx=-8, dy=-6,
         ha="right", va="top")
    ax.text(0.01, 1.02, "Actual", transform=ax.transAxes, color=d4.SERIES_TEXT[0], fontsize=d4.LABEL_PT,
            fontweight="semibold", va="bottom", ha="left")
    ax.text(0.99, 1.02, f"If the index stays at {hold:.1f}", transform=ax.transAxes, color=d4.SERIES_TEXT[0],
            fontsize=d4.LABEL_PT, fontweight="semibold", va="bottom", ha="right", alpha=0.75)
    ax.text(0.99, 0.97, "Lines: index 10% lower or higher", transform=ax.transAxes, color=d4.TEXT_MUTED,
            fontsize=d4.NOTE_PT, va="top", ha="right")
    ax.set_yticks([-1.0, -0.75, -0.5, -0.25, 0, 0.25, 0.5])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.2f}".replace("-", "\u2212") if v else "0"))
    ax.set_xticks([2025, 2026, 2027])
    ax.set_xticklabels(["2025", "2026", "2027"])
    ax.set_xlim(2025 - 0.06, xpos(fut[-1]) + 0.1)
    ax.set_ylim(min(lo.values()) - 0.25, max(max(act), max(hi.values())) + 0.2)
    d4.save(fig, OUT / "07-machinery-outlook.png")
    plt.close(fig)
    rows = [(m, round(v, 6), "actual_pts") for m, v in act.items()]
    rows += [(T, round(flat[T], 6), "flat_pts") for T in fut]
    rows += [(T, round(flat_yoy[T], 4), "flat_yoy_pct") for T in fut]
    rows += [(T, round(lo[T], 6), "index_10pct_lower_pts") for T in fut]
    rows += [(T, round(hi[T], 6), "index_10pct_higher_pts") for T in fut]
    write("07-machinery-outlook", rows,
          "If machinery wholesaling margins stay flat, the drag grows",
          f"Contribution of machinery and vehicle wholesaling to the 12-month change in PPI final demand, percentage "
          f"points, monthly. Actual through {label(MONTH)}; after that, what it would be if the index stayed at its "
          f"{label(MONTH)} level. Lines show the index 10% lower to 10% higher.",
          f"Bar chart of machinery and vehicle wholesaling's contribution to the 12-month PPI rate, January 2025 to "
          f"{label(fut[-1])}. Actual bars swing between about +0.5 and -0.4 points and reach {act[MONTH]:.2f} in "
          f"{label(MONTH)}. If the index stays at its {label(MONTH)} level, the drag deepens to about "
          f"{flat['2026-12']:.2f} in December 2026 and {flat[apr]:.2f} in April 2027, when April 2026's peak becomes "
          f"the comparison month, then fades to zero by {label(fut[-1])}.")
    return {"flat": flat, "flat_yoy": flat_yoy, "lo": lo, "hi": hi, "hold": hold, "apr26": act["2026-04"]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = pd.read_csv(PROCESSED / "monthly_items.csv", dtype={"code": str, "old_code": str}, low_memory=False)
    summary = pd.read_csv(PROCESSED / "monthly_summary.csv")
    facts = {"headline": headline(items, summary), "drivers": drivers(items, summary),
             "gasoline": gasoline(items), "trucking": trucking(items), "margins": margins(items),
             "margins_history": margins_history(items, summary),
             "machinery": machinery(items), "outlook": machinery_outlook(items)}
    for k, v in facts.items():
        print(k, v)


if __name__ == "__main__":
    main()
