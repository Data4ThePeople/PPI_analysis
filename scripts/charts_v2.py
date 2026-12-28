"""Charts and covers for ppi-september-2026 and ppi-october-2026, redrawn in the new site design.

Follows ~/.claude/d4tp-process/CHARTS.md, "Rebuilding an older chart": only the
look changes. BLS revises the PPI every month, so nothing here is read from
data/raw or data/processed, which hold later releases. Every number comes from
the CSVs saved with the published charts, charts/2026-09/numbers and
charts/2026-10/numbers. The September price changes next to the waterfall's
items come from charts/2026-09-breadth/numbers/yoy_2026-09_items.csv, the same
release.

Each chart writes a PNG, a CSV (date, value, series) and a .meta.json to
posts/<slug>/images/v2/.

    python3 scripts/charts_v2.py [ppi-september-2026] [ppi-october-2026]
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
import d4tp_chart_style as d4  # noqa: E402

d4.use()

ROOT = Path(__file__).resolve().parents[1]
BLS = "U.S. Bureau of Labor Statistics"
OURS = BLS + "; contributions computed by Data 4 The People"
METHOD = "https://github.com/Data4ThePeople/PPI_analysis/blob/main/DATASETS.md"
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
       "November", "December"]
BLUE = d4.ACCENT
UP, DOWN = d4.DIVERGING[0], d4.DIVERGING[2]          # orange pushes the rate up, blue pulls it down
UP_TEXT, DOWN_TEXT = d4.SERIES_TEXT[6], d4.SERIES_TEXT[0]
FUEL, FUEL_TEXT = d4.SERIES[1], d4.SERIES_TEXT[1]
BOLD = {"fontweight": "semibold"}


def label(ym):
    return f"{MON[int(ym[5:]) - 1]} {ym[:4]}"


def xpos(ym):
    return int(ym[:4]) + (int(ym[5:]) - 1) / 12


def minus(s):
    return s.replace("-", "\u2212")


def pct(v, dec=1):
    return minus(f"{v:+.{dec}f}%")


def is_month(s):
    return len(s) == 7 and s[4] == "-" and s[:4].isdigit()


def legend_words(ax, words, size=d4.LABEL_PT):
    """Colored words in a row above the plot, no swatches."""
    leg = ax.legend([Line2D([], [], alpha=0) for _ in words], [w for w, _ in words], loc="lower left",
                    bbox_to_anchor=(0, 1.0), ncol=len(words), handlelength=0, handletextpad=0, columnspacing=1.6,
                    borderaxespad=0.3, frameon=False, prop={"size": size, "weight": "semibold"})
    for t, (_, color) in zip(leg.get_texts(), words):
        t.set_color(color)


def note(ax, x, y, text, dx=0, dy=0, ha="center", va="bottom", color=d4.TEXT, size=d4.NOTE_PT, **kw):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va, fontsize=size,
                color=color, annotation_clip=False, linespacing=1.15, **kw)


class Post:
    def __init__(self, slug, month):
        self.slug, self.month = slug, month
        self.num = ROOT / "charts" / month / "numbers"
        self.dir = ROOT / "posts" / slug / "images" / "v2"
        self.dir.mkdir(parents=True, exist_ok=True)

    def read(self, stem):
        with open(self.num / f"{stem}.csv", newline="") as fh:
            return list(csv.DictReader(fh))

    def out(self, fig, stem, rows, *, source=BLS, width="column", **meta):
        d4.save(fig, self.dir / f"{stem}.png")
        plt.close(fig)
        with open(self.dir / f"{stem}.csv", "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["date", "value", "series"])
            w.writerows(rows)
        d4.write_meta(self.dir / stem, source=source, width=width, data_through=self.month, cadence="monthly",
                      method_link=METHOD, **meta)

    # ---- shared chart shapes -------------------------------------------------------
    def lines(self, stem, series, *, ylim, yticks, xticks, fmt, legend=None, avg=None, notes=(), csv_rows,
              **meta):
        """series = [(xs, ys, color, end label, label color, label nudge in points)]."""
        fig, ax = d4.figure()
        d4.zero_line(ax)
        for xs, ys, color, end, tcolor, dy in series:
            ax.plot(xs, ys, color=color, zorder=3)
            ax.plot(xs[-1], ys[-1], "o", color=color, zorder=4)
            note(ax, xs[-1], ys[-1], end, dx=9, dy=dy, ha="left", va="center", color=tcolor, size=d4.TICK_PT, **BOLD)
        first, last = series[0][0][0], series[0][0][-1]
        if avg is not None:
            ax.plot([first, last], [avg, avg], color=d4.CONTEXT, lw=1.6, ls=(0, (4, 3)), zorder=2)
            note(ax, last, avg, f"Average\n{pct(avg)}", dx=9, ha="left", va="center", color=d4.TEXT_MUTED)
        for args, kw in notes:
            note(ax, *args, **kw)
        ax.set_xlim(first - 0.012 * (last - first), last + 0.012 * (last - first))
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks, [fmt(t) for t in yticks])
        ax.set_xticks(xticks, [str(t) for t in xticks])
        if legend:
            legend_words(ax, legend)
        self.out(fig, stem, csv_rows, **meta)

    def headline(self, **meta):
        rows = self.read("01-headline")
        months = [r["month"] for r in rows]
        xs = [xpos(m) for m in months]
        pub = [float(r["published_pct"]) for r in rows]
        fig, ax = d4.figure()
        pos, neg = [0.0] * len(rows), [0.0] * len(rows)
        groups = [("Goods", 0), ("Services", 1), ("Construction", 2)]
        for name, slot in groups:
            v = [float(r[f"{name.lower()}_pts"]) for r in rows]
            ax.bar(xs, v, width=0.78 / 12, bottom=[p if a >= 0 else n for a, p, n in zip(v, pos, neg)],
                   color=d4.SERIES[slot], linewidth=0)
            pos = [p + max(a, 0) for a, p in zip(v, pos)]
            neg = [n + min(a, 0) for a, n in zip(v, neg)]
        ax.plot(xs, pub, color=d4.CONTEXT, zorder=3)
        ax.plot(xs[-1], pub[-1], "o", color=d4.CONTEXT, zorder=4)
        note(ax, xs[-1], pub[-1], f"{pub[-1]:.1f}%", dx=9, ha="left", va="center", size=d4.TICK_PT, **BOLD)
        k = pub.index(max(pub))
        note(ax, xs[k], pub[k], f"{pub[k]:.1f}%, {label(months[k])}", dy=9)
        d4.zero_line(ax)
        ax.set_ylim(min(neg) - 0.5, max(pub) + 1.4)
        ticks = range(-2, 13, 2)
        ax.set_yticks(ticks, [minus(f"{t}%") for t in ticks])
        ax.set_xticks(range(2017, 2027, 2))
        ax.set_xlim(xs[0] - 0.15, xs[-1] + 0.15)
        legend_words(ax, [("Published rate", d4.TEXT_MUTED)] + [(n, d4.SERIES_TEXT[s]) for n, s in groups])
        out = [(r["month"], r["published_pct"], "published_pct") for r in rows]
        out += [(r["month"], r[f"{n.lower()}_pts"], f"{n.lower()}_pts") for n, _ in groups for r in rows]
        self.out(fig, "01-headline", out, source=OURS, **meta)

    def trucking(self, stem, **meta):
        rows = self.read(stem)
        avg = float(rows[-1]["yoy_pct"])
        assert rows[-1]["month"].startswith("average_before_")
        rows = rows[:-1]
        xs, ys = [xpos(r["month"]) for r in rows], [float(r["yoy_pct"]) for r in rows]
        self.lines(stem, [(xs, ys, BLUE, pct(ys[-1]), BLUE, 0)], ylim=(-22, 32), yticks=range(-20, 31, 10),
                   xticks=range(2011, 2027, 2), fmt=lambda t: pct(t, 0) if t else "0%", avg=avg,
                   title="Long-distance trucking, 12-month price change",
                   csv_rows=[(r["month"], r["yoy_pct"], "Long-distance trucking") for r in rows]
                   + [(f"before {self.month}", avg, "Average")], **meta)

    def table_bars(self, height, heads, xs_text, x_axis, lim, rows, legend):
        """Rows of label, one or two columns of price changes, and a bar. rows hold (cells, left, width, color, text)."""
        fig = plt.figure(figsize=(8, height / d4.DPI), dpi=d4.DPI)
        top, foot = 200, 30
        ax = fig.add_axes([x_axis[0], foot / height, x_axis[1] - x_axis[0], 1 - (top + foot) / height])
        n = len(rows)
        tr = ax.get_yaxis_transform()
        w = x_axis[1] - x_axis[0]
        ax_x = lambda f: (f - x_axis[0]) / w  # noqa: E731
        for i, (cells, left, v, color, txt, strong) in enumerate(rows):
            y = n - 1 - i
            ax.barh(y, abs(v), left=left if v >= 0 else left + v, height=0.66, color=color)
            end = left + v
            ax.annotate(txt, (end, y), xytext=(5 if v >= 0 else -5, 0), textcoords="offset points", va="center",
                        ha="left" if v >= 0 else "right", fontsize=d4.NOTE_PT, **(BOLD if strong else {}))
            for j, (x, c) in enumerate(zip(xs_text, cells)):
                ax.text(ax_x(x), y, c, transform=tr, va="center", ha="left" if j == 0 else "right",
                        fontsize=d4.NOTE_PT, color=d4.TEXT if j == 0 else d4.TEXT_MUTED,
                        **(BOLD if strong else {}))
        for x, h in heads:
            fig.text(x, 1 - (top - 12) / height, h, ha="right", va="bottom", fontsize=d4.NOTE_PT, color=d4.TEXT_MUTED,
                     linespacing=1.1)
        x = xs_text[0]
        r = fig.canvas.get_renderer()
        for word, color in legend:
            t = fig.text(x, 1 - 34 / height, word, fontsize=d4.NOTE_PT, color=color, va="top", **BOLD)
            x += t.get_window_extent(r).width / fig.bbox.width + 0.035
        ax.set_ylim(-0.6, n - 0.4)
        ax.set_xlim(*lim)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        ax.spines["bottom"].set_visible(False)
        ax.axvline(0, color=d4.TEXT_MUTED, lw=1, zorder=0.5)
        return fig, ax

    def cover(self, headline, sub, draw):
        """1680x1080: words on the left, the chart on the right (PROCESS.md, Step 2d)."""
        fig = plt.figure(figsize=(1680 / 200, 1080 / 200), dpi=200)
        ax = fig.add_axes([800 / 1680, 270 / 1080, 750 / 1680, 540 / 1080])
        draw(ax)
        t = lambda y, s, size, font, c, w: fig.text(140 / 1680, 1 - y / 1080, s, fontsize=size * 0.36,  # noqa: E731
                                                    family=font, color=c, fontweight=w, va="top")
        y = 540 - (8 + 40 + 30 + 32 + 76 * len(headline) + 26 + 48 * len(sub)) // 2
        fig.add_artist(plt.Rectangle((140 / 1680, 1 - (y + 8) / 1080), 64 / 1680, 8 / 1080, color=BLUE,
                                     transform=fig.transFigure))
        t(y + 48, "DATA STORY", 30, "Inter", BLUE, "semibold")
        y += 110
        for s in headline:
            t(y, s, 64, "Schibsted Grotesk", d4.TEXT, "bold")
            y += 76
        y += 26
        for s in sub:
            t(y, s, 36, "Inter", d4.TEXT_MUTED, "normal")
            y += 48
        t(970, "Data 4 The People", 28, "Inter", d4.TEXT, "semibold")
        d4.save(fig, self.dir / f"{self.slug}-hero-1680x1080.png")
        plt.close(fig)


# ---- September 2026 -------------------------------------------------------------------
def september():
    p = Post("ppi-september-2026", "2026-09")
    p.headline(
        title="Wholesale prices rose 6.3% over 12 months",
        caption="12-month change in PPI final demand, not seasonally adjusted. Bars are the sum of our item "
                "contributions for goods, services and construction.",
        alt="Line and bar chart of the 12-month change in PPI final demand from October 2016 to September 2026. It "
            "runs near 2% to 3% until 2020, dips below zero in 2020, peaks at 11.7% in March 2022, falls to about 0% "
            "in mid-2023, and climbs again in 2026 to 6.3% in September. Blue bars for goods and orange bars for "
            "services each add a large share. Black bars for construction add little.")

    # 02 waterfall: contributions, with each item's 12-month price change from the same release
    steps = p.read("02-waterfall")
    code = {"Regular gasoline": "057104", "Long-distance trucking": "301202", "Portfolio management": "402101",
            "No. 2 diesel fuel": "057303", "Other goods wholesaling": "579101", "Airline passenger services": "302201",
            "Hospital inpatient care": "512101", "Premium gasoline": "057103",
            "Fuel retailing (gas stations)": "58F101", "Car dealers": "586101", "Eggs": "017107", "Pork": "022104"}
    with open(ROOT / "charts/2026-09-breadth/numbers/yoy_2026-09_items.csv", newline="") as fh:
        yoy = {r["code"]: float(r["change"]) for r in csv.DictReader(fh)}
    rows, run, out = [], 0.0, []
    for s in steps:
        name, v, total = s["step"], float(s["contrib_pts"]), s["step"] == "All items"
        fuel = code.get(name, "").startswith("05")
        color = (d4.TEXT if total else d4.CONTEXT if name not in code else FUEL if fuel else UP if v >= 0 else DOWN)
        change = pct(yoy[code[name]]) if name in code else ""
        rows.append(((name, change), 0.0 if total else run, v, color, minus(f"{v:+.2f}"), total))
        out.append(("2026-09", s["contrib_pts"], name))
        if name in code:
            out.append(("2026-09", yoy[code[name]], f"{name}, 12-month price change"))
        if not total:
            run += v
    assert abs(run - float(steps[-1]["contrib_pts"])) < 1e-5
    fig, ax = p.table_bars(1450, [(0.49, "12-month\nprice change")], (0.02, 0.49), (0.51, 0.985), (0, 8.0), rows,
                           [("Fuels, pushed up", FUEL_TEXT), ("Other items, pushed up", UP_TEXT),
                            ("Pulled down", DOWN_TEXT), ("Everything else", d4.TEXT_MUTED)])
    n, run = len(steps), 0.0
    for i, s in enumerate(steps[:-1]):               # thin steps from one bar to the next
        run += float(s["contrib_pts"])
        ax.plot([run, run], [n - 1 - i - 0.33, n - 2 - i + 0.33], color=d4.CONTEXT, lw=0.9)
    p.out(fig, "02-waterfall", out, source=OURS,
          title="What added up to wholesale inflation, September 2026",
          caption="Each bar is the item's contribution to the 12-month change in PPI final demand, in percentage "
                  "points. Our items add up to 6.35 points; BLS publishes 6.34%.",
          alt="Waterfall chart of what added up to wholesale inflation in September 2026. Regular gasoline, up 66.1%, "
              "added 0.76 percentage points. Long-distance trucking added 0.45, portfolio management 0.42, diesel fuel "
              "(up 115.2%) 0.39, other goods wholesaling 0.35, airline passenger services 0.19, hospital inpatient "
              "care 0.19 and premium gasoline 0.18. The other 811 items added 3.75. Gas station margins, car dealer "
              "margins, eggs and pork pulled it down. The total is 6.35.")

    # 03 jet fuel and airline fares: the fares line breaks at October 2025
    d = p.read("03-jet-fuel")
    jet = {r["month"]: float(r["yoy_pct"]) for r in d if r["item"].startswith("Jet")}
    fare = {r["month"]: float(r["yoy_pct"]) for r in d if r["item"].startswith("Airline")}
    months = sorted(jet)
    assert [m for m in months if m not in fare] == ["2025-10"]
    xs = [xpos(m) for m in months]
    fares = [fare.get(m, float("nan")) for m in months]
    p.lines("03-jet-fuel", [(xs, [jet[m] for m in months], BLUE, pct(jet[months[-1]]), BLUE, 0),
                            (xs, fares, d4.SERIES[1], pct(fares[-1]), d4.SERIES_TEXT[1], 0)],
            ylim=(-110, 210), yticks=range(-100, 201, 50), xticks=range(2017, 2027, 2),
            fmt=lambda t: pct(t, 0) if t else "0%",
            legend=[("Jet fuel (PPI)", BLUE), ("Airline fares (CPI)", d4.SERIES_TEXT[1])],
            csv_rows=[(r["month"], r["yoy_pct"], r["item"]) for r in d],
            title="Jet fuel and airline fares, 12-month price change",
            caption="12-month price change, not seasonally adjusted. June to September 2026 jet fuel figures are "
                    "preliminary. BLS did not collect CPI data for October 2025.",
            alt="Line chart of 12-month price changes, October 2016 to September 2026. Jet fuel, in blue, swings "
                "widely, from about minus 68% in 2020 to plus 170% in 2021 and plus 132% in 2022, falls below zero "
                "through most of 2023 to 2025, and climbs in 2026 to plus 104.4% in September. Airline fares in the "
                "CPI, in orange, move in a much narrower range, between about minus 29% and plus 43%, and end at plus "
                "22.4%. The fares line has a gap at October 2025.")

    # 05 portfolio management and the S&P 500. The post calls the S&P 500 "the blue line", so it keeps blue.
    d = [r for r in p.read("05-portfolio") if is_month(r["month"])]
    xs = [xpos(r["month"]) for r in d]
    pm, sp = [float(r["portfolio_mgmt_yoy_pct"]) for r in d], [float(r["sp500_yoy_pct"]) for r in d]
    p.lines("05-portfolio", [(xs, sp, BLUE, pct(sp[-1]), BLUE, -9),
                             (xs, pm, d4.SERIES[1], pct(pm[-1]), d4.SERIES_TEXT[1], 9)],
            ylim=(-22, 62), yticks=range(-20, 61, 10), xticks=range(2017, 2027, 2),
            fmt=lambda t: pct(t, 0) if t else "0%",
            legend=[("Portfolio management (PPI)", d4.SERIES_TEXT[1]), ("S&P 500, one month earlier", BLUE)],
            csv_rows=[(r["month"], r["portfolio_mgmt_yoy_pct"], "Portfolio management (PPI)") for r in d]
            + [(r["sp500_month"], r["sp500_yoy_pct"], "S&P 500") for r in d],
            source=BLS + "; S&P Dow Jones Indices via FRED and Yahoo Finance",
            title="Portfolio fees and the stock market, 12-month change",
            caption="Portfolio management is the 12-month change in its PPI. The S&P 500 line is the 12-month change "
                    "in its month-end close, to the end of the month before.",
            alt="Line chart of 12-month changes, October 2016 to September 2026. Portfolio management (PPI), in "
                "orange, and the S&P 500, in blue and shifted one month, rise and fall together. The S&P 500 swings "
                "more widely, from about minus 19% to plus 54%, while portfolio management runs from about minus 14% "
                "to plus 33%. In September 2026 portfolio management is up 21.2%, and the S&P 500 was up 19.0% over "
                "the 12 months to the end of August.")

    p.trucking("06-trucking",
               caption="12-month price change in long-distance motor carrying. The dashed line is the average of all "
                       "months before September 2026. June to September 2026 are preliminary.",
               alt="Line chart of the 12-month price change in long-distance trucking, June 2010 to September 2026. "
                   "The line stays between about minus 3% and plus 9% from 2010 to 2020, against an average of plus "
                   "3.6%. It climbs to a peak of plus 26.9% in May 2022, falls to about minus 14% in 2023, and climbs "
                   "again in 2026 to plus 22.8% in September, the fifth-highest of 196 months. The four higher months "
                   "are March to June 2022.")

    d = p.read("06-trucking")
    avg = float(d[-1]["yoy_pct"])
    d = [r for r in d[:-1] if r["month"] >= "2019-01"]

    def draw(ax):
        xs = [xpos(r["month"]) for r in d]
        ys = [float(r["yoy_pct"]) for r in d]
        ax.axhline(0, color=d4.TEXT_MUTED, lw=1, zorder=1)
        ax.plot([xs[0], xs[-1]], [avg, avg], color=d4.CONTEXT, lw=1.6, ls=(0, (4, 3)))
        ax.plot(xs, ys, color=BLUE, lw=3.2)
        ax.plot(xs[-1], ys[-1], "o", color=BLUE)
        cover_axes(ax, range(-20, 31, 10), range(2019, 2027, 2), (-20, 32), (xs[0] - 0.1, xs[-1] + 0.15))
        ax.text(xs[0] + 0.32, avg + 0.7, "Average\nsince 2010", fontsize=10, color=d4.TEXT_MUTED, va="bottom",
                linespacing=1.1)
    p.cover(["Wholesale", "prices in", "September"], ["Long-haul trucking price", "changes, 2019 to 2026"], draw)


def cover_axes(ax, yt, xt, ylim, xlim):
    ax.set_yticks(yt, [pct(t, 0) if t else "0%" for t in yt])
    ax.set_xticks(list(xt), [str(t) for t in xt])
    ax.tick_params(labelsize=11)
    ax.set_ylim(*ylim)
    ax.set_xlim(*xlim)


# ---- October 2026 ---------------------------------------------------------------------
def october():
    p = Post("ppi-october-2026", "2026-10")
    p.headline(
        title="Wholesale prices rose 6.5% over 12 months",
        caption="12-month change in PPI final demand, not seasonally adjusted. Bars are the sum of our item "
                "contributions for goods, services and construction.",
        alt="Line and bar chart of the 12-month change in PPI final demand from November 2016 to October 2026. It "
            "runs near 2% to 3% until 2020, dips below zero in 2020, peaks at 11.7% in March 2022, falls to near 0% "
            "in mid-2023, and climbs again in 2026 to 6.5% in October. Blue bars for goods and orange bars for "
            "services each add a large share. Black bars for construction add little.")

    # 02 drivers
    d = p.read("02-drivers")
    rows, out = [], []
    for r in d[:-2]:
        v, rest = float(r["contrib_change_pts"]), r["item"].startswith("The other")
        a, b = r["yoy_2026-09"], r["yoy_2026-10"]
        rows.append(((r["item"], "" if rest else pct(float(a)), "" if rest else pct(float(b))), 0.0, v,
                     d4.CONTEXT if rest else UP if v >= 0 else DOWN, minus(f"{v:+.3f}"), False))
        out.append(("2026-09 to 2026-10", r["contrib_change_pts"], r["item"]))
        if not rest:
            out += [("2026-09", a, f"{r['item']}, 12-month price change"),
                    ("2026-10", b, f"{r['item']}, 12-month price change")]
    out += [("2026-09 to 2026-10", r["contrib_change_pts"], r["item"]) for r in d[-2:]]
    fig, _ = p.table_bars(1750, [(0.516, "Sept."), (0.619, "Oct.")], (0.02, 0.516, 0.619), (0.626, 0.998),
                          (-0.315, 0.266), rows,
                          [("Pushed the rate up", UP_TEXT), ("Pulled it down", DOWN_TEXT),
                           ("Everything else", d4.TEXT_MUTED)])
    fig.text(0.619, 1 - 146 / 1750, "12-month price change", ha="right", va="bottom", fontsize=d4.NOTE_PT,
             color=d4.TEXT_MUTED)
    p.out(fig, "02-drivers", out, source=OURS,
          title="What moved wholesale inflation from 6.3% to 6.5%",
          caption="Bars: change in each item's contribution to the 12-month change in PPI final demand from September "
                  "to October 2026, in percentage points. Columns: the item's 12-month price change in each month. "
                  "September is as revised.",
          alt="Bar chart of what moved the 12-month rate from September to October 2026. Ten orange bars to the right "
              "show the items that pushed it up most, led by long-distance trucking at 0.109 points, health and beauty "
              "retailing at 0.099 and food wholesaling at 0.095. The other 803 items together added 0.128. Ten blue "
              "bars to the left show the items that pulled it down most, led by other goods wholesaling at minus 0.179 "
              "and system software publishing at minus 0.122.")

    p.trucking("03-trucking",
               caption="12-month price change in long-distance motor carrying. The dashed line is the average of all "
                       "months before October 2026. July to October 2026 are preliminary.",
               alt="Line chart of the 12-month price change in long-distance trucking, June 2010 to October 2026. The "
                   "line stays between about minus 3% and plus 9% from 2010 to 2020, against an average of plus 3.7%. "
                   "It climbs to a peak of plus 26.9% in May 2022, falls to about minus 14% in 2023, and climbs again "
                   "in 2026 to plus 28.8% in October, the highest of all 197 months.")

    # 04 software
    d = [r for r in p.read("04-software") if is_month(r["month"])]
    xs, ys = [xpos(r["month"]) for r in d], [float(r["yoy_pct"]) for r in d]
    k = ys.index(max(ys))
    p.lines("04-software", [(xs, ys, BLUE, pct(ys[-1]), BLUE, 0)], ylim=(-25, 22), yticks=range(-20, 21, 10),
            xticks=[2024, 2025, 2026], fmt=lambda t: pct(t, 0) if t else "0%",
            notes=[((xs[k], ys[k], f"{pct(ys[k])}, {label(d[k]['month'])}"), {"dy": 9})],
            csv_rows=[(r["month"], r["yoy_pct"], "System software publishing") for r in d],
            title="System software publishing, 12-month price change",
            caption="12-month price change in system software publishing, not seasonally adjusted. July to October "
                    "2026 are preliminary.",
            alt="Line chart of the 12-month price change in system software publishing, May 2023 to October 2026. The "
                "line rises from about plus 4% in 2023 to a high of plus 13.2% in July 2024, stays near plus 10% to "
                "12% into early 2025, then falls below zero in mid-2025. It moves between about minus 6% and plus 3% "
                "through mid-2026, then drops to minus 18.7% in October 2026, the lowest of all 42 months.")

    # 05 fuels
    d = [r for r in p.read("05-fuels") if is_month(r["month"])]
    xs = [xpos(r["month"]) for r in d]
    fu, ot = [float(r["fuels_pts"]) for r in d], [float(r["other_pts"]) for r in d]
    k = fu.index(max(fu))
    p.lines("05-fuels", [(xs, fu, BLUE, minus(f"{fu[-1]:+.2f}"), BLUE, 0),
                         (xs, ot, d4.CONTEXT, minus(f"{ot[-1]:+.2f}"), d4.TEXT_MUTED, 0)],
            ylim=(-2.4, 11), yticks=range(-2, 11, 2), xticks=range(2017, 2027, 2),
            fmt=lambda t: minus(f"{t:+d}") if t else "0",
            legend=[("Fuels", BLUE), ("All other items", d4.TEXT_MUTED)],
            notes=[((xs[k], fu[k], f"{fu[k]:+.2f}\nJun 2022"), {"dx": -9, "dy": 7, "color": BLUE})],
            csv_rows=[(r["month"], r["fuels_pts"], "Fuels") for r in d]
            + [(r["month"], r["other_pts"], "All other items") for r in d], source=OURS,
            title="Fuels added 1.9 points to wholesale inflation",
            caption="Contribution to the 12-month change in PPI final demand, in percentage points. Fuels are BLS "
                    "commodity group 05, fuels and related products and power.",
            alt="Line chart of contributions to the 12-month change in PPI final demand, November 2016 to October "
                "2026. Fuels, in blue, stay between about minus 2 and plus 1 point most years, peak at plus 3.16 "
                "points in June 2022, and climb in 2026 to plus 1.92 in October. All other items, in gray, peak above "
                "plus 9 points in 2022 and end at plus 4.60 in October 2026.")

    # 06 data centers
    d = [r for r in p.read("06-data-centers") if r["yoy_2025-10"] and r["group"] in
         ("Computer hardware", "Power equipment", "Services")]
    assert len(d) == 9
    fig = plt.figure(figsize=(8, 7.75), dpi=d4.DPI)
    ax = fig.add_axes([0.50, 0.02, 0.48, 0.89])
    tr = ax.get_yaxis_transform()
    y, group = 0.0, None
    wrap = {"Integrated circuits, including microprocessors": "Integrated circuits,\nincluding microprocessors",
            "Printed circuit assemblies and modules": "Printed circuit\nassemblies and modules",
            "Switchgear and switchboard apparatus": "Switchgear and\nswitchboard apparatus",
            "Power and distribution transformers": "Power and distribution\ntransformers",
            "Hosting and IT infrastructure services": "Hosting and IT\ninfrastructure services"}
    for r in d:
        if r["group"] != group:
            y -= 0.25 if group else 0
            group = r["group"]
            ax.text(-0.04, y, group, transform=tr, ha="right", va="center", fontsize=d4.TICK_PT, **BOLD)
            y -= 0.9
        a, b = float(r["yoy_2025-10"]), float(r["yoy_2026-10"])
        for v, dy, color, kw in ((a, 0.2, d4.CONTEXT, {}), (b, -0.2, BLUE, BOLD)):
            ax.barh(y + dy, v, height=0.38, color=color, linewidth=0)
            ax.annotate(pct(v), (max(v, 0), y + dy), xytext=(5, 0), textcoords="offset points", ha="left",
                        va="center", fontsize=d4.NOTE_PT, **kw)
        ax.text(-0.04, y, wrap.get(r["item"], r["item"]), transform=tr, ha="right", va="center",
                fontsize=d4.NOTE_PT, linespacing=1.1)
        y -= 1
    ax.axvline(0, color=d4.TEXT_MUTED, lw=1)
    ax.set_xlim(-6, 204)
    ax.set_ylim(y + 0.45, 0.45)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["bottom"].set_visible(False)
    legend_words(ax, [("October 2025", d4.TEXT_MUTED), ("October 2026", BLUE)])
    p.out(fig, "06-data-centers", [(m, r[f"yoy_{m}"], r["item"]) for r in d for m in ("2025-10", "2026-10")],
          title="Circuit boards and storage led data center price increases",
          caption="12-month price change, not seasonally adjusted. July to October 2026 are preliminary.",
          alt="Bar chart of 12-month price changes in October 2025 and 2026 for nine data center items. Hardware: "
              "printed circuit assemblies and modules 23.7% to 155.7%, computer storage devices 9.2% to 80.4%, bare "
              "printed circuit boards 3.7% to 46.4%, computers -0.2% to 3.5%, integrated circuits -2.5% to 0.8%. "
              "Power: wire and cable 9.2% to 19.6%, switchgear 12.0% to 14.0%, transformers 5.9% to 6.9%. Hosting "
              "services 6.4% to 2.8%.")

    # 07 printed circuit assemblies since 1983
    d = [r for r in p.read("07-circuit-history") if is_month(r["month"])]
    yo = {r["month"]: float(r["yoy_pct"]) for r in d}
    xs, ys = [xpos(m) for m in yo], list(yo.values())
    pk, lo = max(yo, key=yo.get), min(yo, key=yo.get)
    pre = max((m for m in yo if m < "2026-01"), key=yo.get)
    fig, ax = d4.figure()
    d4.zero_line(ax)
    ax.plot(xs, ys, color=BLUE, zorder=3)
    ax.plot(xs[-1], ys[-1], "o", color=BLUE, zorder=4)
    note(ax, xs[-1], ys[-1], f"{pct(ys[-1])}\nOct. 2026", dx=9, ha="left", va="center", color=BLUE, **BOLD)
    note(ax, xpos(pk), yo[pk], f"{pct(yo[pk])}\n{label(pk)}", dx=-9, ha="right", va="center")
    note(ax, xpos(lo), yo[lo], f"{pct(yo[lo])}, {label(lo)}", dy=-8, va="top")
    ax.annotate(f"{pct(yo[pre])}\n{label(pre)}", (xpos(pre), yo[pre]), xytext=(xpos(pre) - 5, 58), ha="center",
                va="bottom", fontsize=d4.NOTE_PT, linespacing=1.15,
                arrowprops=dict(arrowstyle="-", color=d4.CONTEXT, lw=1, shrinkB=2))
    ax.set_ylim(-40, 190)
    ax.set_yticks([0, 50, 100, 150], ["0%", "+50%", "+100%", "+150%"])
    ax.set_xticks(range(1985, 2026, 10))
    ax.set_xlim(xs[0] - 0.3, xs[-1] + 0.5)
    p.out(fig, "07-circuit-history", [(m, v, "Printed circuit assemblies and modules") for m, v in yo.items()],
          title="Printed circuit assemblies, 12-month price change",
          caption="12-month price change in printed circuit assemblies, loaded boards, modules and consumer external "
                  "modems, not seasonally adjusted. July to October 2026 are preliminary.",
          alt="Line chart of the 12-month price change in printed circuit assemblies and modules, June 1983 to October "
              "2026. For about 40 years the line stays between about minus 13% and plus 10%. It falls to minus 15.8% "
              "in May 2023, rises to plus 25.6% in August 2025, then climbs above 100% in April 2026, peaks at plus "
              "172.0% in June 2026 and is plus 155.7% in October 2026.")

    def draw(ax):
        ax.axhline(0, color=d4.TEXT_MUTED, lw=1, zorder=1)
        ax.plot(xs, ys, color=BLUE, lw=3)
        ax.plot(xs[-1], ys[-1], "o", color=BLUE)
        cover_axes(ax, (0, 50, 100, 150), range(1985, 2026, 10), (-25, 180), (xs[0] - 0.5, xs[-1] + 1))
    p.cover(["Wholesale", "prices in", "October"], ["Circuit assembly price", "changes, 1983 to 2026"], draw)


POSTS = {"ppi-september-2026": september, "ppi-october-2026": october}

if __name__ == "__main__":
    for slug in sys.argv[1:] or POSTS:
        POSTS[slug]()
