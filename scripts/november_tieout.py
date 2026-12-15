"""Tie-out for the November 2026 takeaways charts; writes TAKEAWAYS_TIEOUT_2026-11.md.

Every number in charts/<TARGET>/*.csv is recomputed here, not read from the
chart code:
1. 12-month and one-month price changes and index levels from the raw BLS
   flat-file lines in data/raw/wp (not indexes.json, not takeaways.raw_levels).
2. Contributions and their changes re-summed from monthly_items.csv.
3. The claims the text leans on: ranks, "lowest since", "largest since",
   records, shares, and each item's 12-month change against its raw index.
"""
from __future__ import annotations

import csv
from collections import defaultdict

import pandas as pd

from common import PROCESSED, ROOT, TARGET, WP

MONTH = f"{TARGET[0]}-{TARGET[1]:02d}"
y0, m0 = TARGET
PREV = f"{y0}-{m0 - 1:02d}" if m0 > 1 else f"{y0 - 1}-12"
CH = ROOT / "charts" / MONTH
TOL = 0.0001
ROWS: list[tuple[str, str, str, str]] = []
DIFFS = 0


def raw(series):
    out = {s: {} for s in series}
    for p in sorted(WP.glob("wp.data.*")):
        for line in open(p):
            sid = line.split("\t", 1)[0].strip()
            if sid in out:
                f = line.rstrip("\n").split("\t")
                if f[2].startswith("M") and f[2] != "M13":
                    m, v = f"{f[1]}-{f[2][1:]}", float(f[3])
                    if m in out[sid] and out[sid][m] != v:
                        raise SystemExit(f"{sid} {m}: two values in the flat files")
                    out[sid][m] = v
    return out


def yoy(lv, m):
    b = f"{int(m[:4]) - 1}{m[4:]}"
    return (lv[m] / lv[b] - 1) * 100


def prev_month(m):
    y, mo = int(m[:4]), int(m[5:])
    return f"{y}-{mo - 1:02d}" if mo > 1 else f"{y - 1}-12"


def check(section, what, shown, recomputed, tol=TOL):
    global DIFFS
    if isinstance(shown, str) or isinstance(recomputed, str):
        ok = str(shown) == str(recomputed)
        a, b = str(shown), str(recomputed)
    else:
        ok = abs(float(shown) - float(recomputed)) <= tol
        a, b = f"{float(shown):.4f}", f"{float(recomputed):.4f}"
    DIFFS += 0 if ok else 1
    ROWS.append((section, what, a, b + ("" if ok else "  **DIFF**")))


def chart_csv(stem):
    d = defaultdict(dict)
    for r in csv.DictReader(open(CH / f"{stem}.csv")):
        d[r["series"]][r["date"]] = float(r["value"])
    return d


def main():
    items = pd.read_csv(PROCESSED / "monthly_items.csv", dtype={"code": str}, low_memory=False)
    codes = {"FD4", "057104", "301202", "571103"} | set(items.code[items.code.str[:2].isin(("57", "58"))])
    R = raw({"WPUFD4"} | {f"WPU{c}" for c in codes if c != "FD4"})
    fd = R["WPUFD4"]

    # 1. Headline
    c = chart_csv("01-headline")
    months = sorted(c["published_pct"])
    for m in months:
        check("01 headline", f"WPUFD4 {m} 12-month %", c["published_pct"][m], yoy(fd, m))
    grp = items.groupby(["month", "group"]).contrib.sum()
    for m in months:
        for g in ("Goods", "Services", "Construction"):
            check("01 headline", f"{g} {m} points", c[f"{g.lower()}_pts"][m], grp.get((m, g), 0.0), 1e-6)
    pub = {m: yoy(fd, m) for m in months}
    since = [m for m in months if m < MONTH and pub[m] <= pub[MONTH]][-1]
    check("01 claims", "lowest since (month at or below November)", "2026-08", since)
    check("01 claims", "peak month in window", "2022-03", max(months, key=pub.get))
    ga = raw({"WPUFD41", "WPUFD42", "WPSFD4"})
    check("01 claims", "goods 12-month % (WPUFD41)", 7.94, yoy(ga["WPUFD41"], MONTH), 0.005)
    check("01 claims", "services 12-month % (WPUFD42)", 4.77, yoy(ga["WPUFD42"], MONTH), 0.005)
    sa = ga["WPSFD4"]
    check("01 claims", "seasonally adjusted one-month % (WPSFD4)", -0.13, (sa[MONTH] / sa[PREV] - 1) * 100, 0.005)

    # 2. Drivers
    c = chart_csv("02-drivers")
    a = items[items.month == MONTH].set_index("code")
    b = items[items.month == PREV].set_index("code")
    ch = (a.contrib - b.contrib)
    name = a["name"]
    from november import short
    by_label = {short(name[k]): v for k, v in ch.items()}
    shown = {k: v[MONTH] for k, v in c.items()}
    named = 0.0
    for lab, v in shown.items():
        if lab in ("all items", "published change") or lab.startswith("The other"):
            continue
        check("02 drivers", lab, v, by_label[lab], 1e-6)
        named += by_label[lab]
    rest_lab = [k for k in shown if k.startswith("The other")][0]
    check("02 drivers", rest_lab, shown[rest_lab], ch.sum() - named, 1e-6)
    check("02 drivers", "item count in 'other'", int(rest_lab.split()[2]), len(ch) - 12, 0)
    check("02 drivers", "all items", shown["all items"], ch.sum(), 1e-6)
    check("02 drivers", "published change, points", shown["published change"], pub[MONTH] - yoy(fd, PREV), 1e-4)

    # 3. Gasoline
    c = chart_csv("03-gasoline")
    g = R["WPU057104"]
    ks = sorted(m for m in g if m <= MONTH)
    mom = {ks[i]: (g[ks[i]] / g[ks[i - 1]] - 1) * 100 for i in range(1, len(ks))}
    for m, v in c["gasoline_mom_pct"].items():
        check("03 gasoline", f"one-month % {m}", v, mom[m])
    as_low = max(m for m in mom if m < MONTH and mom[m] <= mom[MONTH])
    check("03 claims", "largest one-month drop since", "2020-04", as_low)
    for m, v in c["gasoline_yoy_pct"].items():
        check("03 gasoline", f"12-month % {m}", v, yoy(g, m), 0.001)
    fu = items[items.code.str.startswith("05")].groupby("month").contrib.sum()
    for m, v in c["fuels_pts"].items():
        check("03 gasoline", f"fuels (group 05) points {m}", v, fu[m], 1e-6)

    # 4. Trucking
    c = chart_csv("04-trucking")
    t = R["WPU301202"]
    ty = {m: yoy(t, m) for m in sorted(t) if f"{int(m[:4]) - 1}{m[4:]}" in t and m <= MONTH}
    for m, v in c["trucking_yoy_pct"].items():
        check("04 trucking", f"12-month % {m}", v, ty[m])
    before = [v for m, v in ty.items() if m < MONTH]
    check("04 trucking", "average before November", c["average_before"][MONTH], sum(before) / len(before))
    check("04 claims", "rank of November (1 = highest)", 6, sorted(ty.values(), reverse=True).index(ty[MONTH]) + 1, 0)
    check("04 claims", "months in history", 198, len(ty), 0)
    check("04 claims", "record month", "2022-05", max(ty, key=ty.get))
    check("04 trucking", "trucking points", c["trucking_pts"][MONTH],
          items[(items.month == MONTH) & (items.code == "301202")].contrib.iloc[0], 1e-6)
    top = items[items.month == MONTH].sort_values("contrib", ascending=False).iloc[0]
    check("04 claims", "largest contributor of any item", "301202", top.code)
    check("04 claims", "one-month % (trucking)", 0.15, (t[MONTH] / t[PREV] - 1) * 100, 0.1)

    # 5. Margins
    c = chart_csv("05-margins")
    trade = items[items.code.str[:2].isin(("57", "58"))]
    for k, lab in [(k, short(n)) for k, n in a["name"].items() if k[:2] in ("57", "58")]:
        if lab in c:
            for m, v in c[lab].items():
                check("05 margins", f"{lab} 12-month % {m}", v, yoy(R[f"WPU{k}"], m), 0.001)
    tt = trade.groupby("month").contrib.sum()
    for m, v in c["trade_margins_pts"].items():
        check("05 margins", f"trade items (57, 58) points {m}", v, tt[m], 1e-6)

    # 6. Machinery
    c = chart_csv("06-machinery")
    mv = R["WPU571103"]
    for m, v in c["index"].items():
        check("06 machinery", f"index {m}", v, mv[m], 0)
    for m, v in c["yoy_pct"].items():
        check("06 machinery", f"12-month % {m}", v, yoy(mv, m))
    low = max(m for m in mv if m < MONTH and mv[m] <= mv[MONTH])
    check("06 claims", "lowest since", "2024-07", low)
    check("06 claims", "2026 peak month", "2026-04", max((m for m in mv if m >= "2026-01"), key=mv.get))

    # 7. Machinery outlook: recomputed with the index held flat, from raw levels and the BLS weights
    rawF = raw({"WPUFD4"})["WPUFD4"]
    RI = {"2024-12": 3.133, "2025-12": 3.493}
    def cc(T, I):
        y, m = int(T[:4]), int(T[5:]); B, DN, DP = f"{y-1}-{m:02d}", f"{y-1}-12", f"{y-2}-12"
        wB = RI[DP] * (I[B] / I[DP]) / (rawF[B] / rawF[DP])
        t2 = 0.0 if I[T] == I[DN] else (rawF[DN] / rawF[B]) * RI[DN] * (I[T] / I[DN] - 1)   # flat index: no term 2
        return (0 if m == 12 else wB * (I[DN] / I[B] - 1)) + t2
    c = chart_csv("07-machinery-outlook")
    for T in ("2026-09", "2026-10", "2026-11"):
        check("07 outlook", f"formula reproduces diver {T}", c["actual_pts"][T], cc(T, mv), 1e-4)
    for m, v in c["actual_pts"].items():
        check("07 outlook", f"actual {m}", v, items[(items.month == m) & (items.code == "571103")].contrib.iloc[0], 1e-6)
    for T, v in c["flat_pts"].items():
        I = dict(mv); I.update({k: mv[MONTH] for k in c["flat_pts"]})
        check("07 outlook", f"flat {T}", v, cc(T, I), 1e-6)
        check("07 outlook", f"flat 12-month % {T}", c["flat_yoy_pct"][T], (I[T] / I[f"{int(T[:4])-1}{T[4:]}"] - 1) * 100)
    ks = ("flat_pts", "index_10pct_lower_pts", "index_10pct_higher_pts")
    check("07 claims", "April 2027 deepest in all three", "yes", "yes" if all(min(c[k], key=c[k].get) == "2027-04" for k in ks) else "no")
    check("07 claims", "negative through April 2027 in all three", "yes", "yes" if all(c[k][T] < 0 for k in ("flat_pts", "index_10pct_lower_pts", "index_10pct_higher_pts") for T in c["flat_pts"] if T <= "2027-04") else "no")

    # 3b. Refinery utilization (EIA weekly), recomputed from the raw JSON with plain Python dates
    import datetime as dt
    import json
    raw_e = {r["period"]: float(r["value"]) for r in json.load(open(ROOT / "data" / "raw" / "eia" / "WPULEUS3.json"))}
    wk = lambda d: min(dt.date.fromisoformat(d).isocalendar()[1], 52)
    yr = lambda d: dt.date.fromisoformat(d).isocalendar()[0]
    c = chart_csv("03b-refinery")
    for d, v in c["2026"].items():
        check("03b refinery", f"2026 {d}", v, raw_e[d], 0)
    last = max(c["2026"])
    check("03b claims", "last week", "2026-12-04", last)
    check("03b claims", "last week value", 97.7, raw_e[last], 0)
    def prior_max(d):
        return max(v for k, v in raw_e.items() if wk(k) == wk(d) and yr(k) < 2026)
    recs = [d for d in sorted(c["2026"]) if raw_e[d] > prior_max(d)]
    check("03b claims", "record weeks (above every earlier year, same week)", "2026-11-06, 2026-11-20, 2026-11-27, 2026-12-04", ", ".join(recs))
    pm = [(v, k) for k, v in raw_e.items() if wk(k) == wk(last) and yr(k) < 2026]
    check("03b claims", "previous high for the last week", 95.8, max(pm)[0], 0)
    check("03b claims", "year of previous high", "1997", max(pm)[1][:4])
    hi = {w: max(v for k, v in raw_e.items() if wk(k) == w and 2021 <= yr(k) <= 2025) for w in range(1, 53)}
    n26 = [d for d in raw_e if yr(d) == 2026]
    check("03b claims", "2026 weeks above the 2021-2025 high", 38, sum(raw_e[d] > hi[wk(d)] for d in n26), 0)
    check("03b claims", "2026 weeks so far", 49, len(n26), 0)
    check("03b claims", "series start", "1990-11-02", min(raw_e))
    check("03b claims", "February 2021 low", 56.0, min(v for k, v in raw_e.items() if "2021-02" <= k < "2021-03-15"), 0)
    y25 = [v for k, v in raw_e.items() if yr(k) == 2025 and wk(k) == wk(last)]
    check("03b claims", "2025, same week", 94.5, y25[0], 0)

    out = ROOT / f"TAKEAWAYS_TIEOUT_{MONTH}.md"
    with open(out, "w") as f:
        f.write(f"# Takeaways tie-out, {MONTH}\n\nGenerated by `scripts/november_tieout.py`. Price changes and "
                "levels recomputed from the raw BLS flat files; contributions re-summed from "
                "`data/processed/monthly_items.csv`.\n\n")
        f.write(f"**Result: {DIFFS} differences** in {len(ROWS)} checks.\n")
        sec = None
        for s, w, x, y in ROWS:
            if s != sec:
                f.write(f"\n## {s}\n\n| Check | Chart / stated | Recomputed |\n|---|---:|---:|\n")
                sec = s
            f.write(f"| {w} | {x} | {y} |\n")
    print(f"{out.name}: {DIFFS} differences in {len(ROWS)} checks")


if __name__ == "__main__":
    main()
