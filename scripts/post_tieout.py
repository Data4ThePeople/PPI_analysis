"""Check the diver post's own words against the latest month's data.

    python post_tieout.py [path/to/POST.md]

Run after build.py and before every Prismic push. Exits 1 on any problem.

tieout.py checks the chart; nothing there reads POST.md. In November and December
2026 the "What it shows right now" paragraph kept September's top items while
the FAQ on the same page was updated. This script:
1. writes each current-month sentence fact from the data and looks for it, word
   for word, in every section that states it;
2. fails on any number in those sections that no fact here accounts for, so a
   left-over or newly added number cannot pass unread.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from common import PROCESSED, ROOT, TARGET, _MONTHS

# Plain names used in the post. A new top item stops the check until it is named.
NAMES = {
    "Long-distance motor carrying": "Long-distance trucking",
    "Unleaded regular gasoline": "Gasoline",
    "Machinery and vehicle wholesaling": "Machinery and vehicle wholesaling",
    "Automotive fuels and lubricants retailing": "Fuel retailing margins",
    "System software publishing": "System software publishing",
    "Portfolio management": "Portfolio management",
}
WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
         "fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()


def word(n):
    return WORDS[n] if n < len(WORDS) else str(n)


def label(m):
    return f"{_MONTHS[int(m[5:]) - 1]} {m[:4]}"


def pct(v, d=1):
    return f"{v:.{d}f}".replace("-", "−") + "%"


def name(item):
    if item["name"] not in NAMES:
        raise SystemExit(f"FAIL: add a plain name for the top item {item['name']!r} to NAMES")
    return NAMES[item["name"]]


def section(text, heading):
    m = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^#|\Z)", text, re.M | re.S)
    if not m:
        raise SystemExit(f"FAIL: section not found: {heading}")
    return m.group(1)


def facts():
    month = f"{TARGET[0]}-{TARGET[1]:02d}"
    summ = {r["month"]: r for r in csv.DictReader(open(PROCESSED / "monthly_summary.csv"))}
    items = [r for r in csv.DictReader(open(PROCESSED / "monthly_items.csv")) if r["month"] == month]
    s = summ[month]
    prev = f"{TARGET[0]}-{TARGET[1] - 1:02d}" if TARGET[1] > 1 else f"{TARGET[0] - 1}-12"
    p = summ[prev]
    pub, was = float(s["published"]), float(p["published"])
    items.sort(key=lambda r: float(r["contrib"]))
    low, second, top = items[0], items[-2], items[-1]
    pts = lambda r: f"{abs(float(r['contrib'])):.2f}"
    gap = float(s["gap"])
    big = sum(r["own_index"] == "True" and r["yoy_source"] == "published"
              and float(r["yoy"]) > 50 for r in items)

    head = f"In {label(month)}, PPI final demand was {pct(pub)} higher than a year earlier"
    adds = (f"{name(top)} added the most, {pts(top)} points, with a price "
            f"{pct(float(top['yoy']))} higher than a year earlier.")
    takes = f"{name(low)} took away the most, {pts(low)} points."
    hi = max(summ.values(), key=lambda r: float(r["published"]))
    lo = min(summ.values(), key=lambda r: float(r["published"]))
    neg = sum(float(r["published"]) < 0 for r in summ.values())

    passing = [r for r in summ.values() if r["status"] == "pass"]
    flagged = [r for r in summ.values() if r["status"] != "pass"]
    worst = max(passing, key=lambda r: abs(float(r["gap"])))
    gaps = [abs(float(r["gap"])) for r in passing]
    return {
        "### What it shows right now": [
            head,
            f"{'down' if round(pub, 1) < round(was, 1) else 'up'} from {pct(was)} in {label(prev).split()[0]}.",
            f"{word(big).capitalize()} items with their own published index rose more than 50%.",
            f"BLS's index was {float(s['fd_T']):.3f}, against {float(s['fd_B']):.3f} in "
            f"{label(month).split()[0]} {TARGET[0] - 1}.",
            f"Our {s['items_n']} items add up to {float(s['items']):.3f}%, which is {abs(gap):.3f} points "
            f"{'more' if gap > 0 else 'less'} than BLS's figure",
            f"{s['filled_items']} had no published index for the months needed, and they carried "
            f"{float(s['filled_share']):.1f}% of final demand.",
            adds,
            f"{name(second)} was second, at {pts(second)} points.",
            takes,
            f"Over the {len(summ) // 12} years",
            f"the 12-month change peaked at {pct(float(hi['published']))} in {label(hi['month'])}.",
            f"It was lowest in {label(lo['month'])}, at {pct(float(lo['published']))}, one of {word(neg)} months in 2020",
        ],
        "### What is driving PPI right now?": [head + ".", adds, takes],
        "### What is the Producer Price Index (PPI)?": [head + "."],
        "### Step 6: Check the numbers": [
            f"The {len(passing)} months from {label(passing[0]['month'])} to {label(passing[-1]['month'])} pass.",
            f"by {sum(gaps) / len(gaps):.3f} points on average, and by {max(gaps):.3f} points at most ({label(worst['month'])}).",
            f"In {sum(g <= 0.02 for g in gaps)} of them, they are within 0.02 points.",
            f"The {len(flagged)} months from {label(flagged[0]['month'])} to {label(flagged[-1]['month'])} are flagged",
        ],
    }


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "posts" / "ppi-scuba-diver" / "POST.md"
    text = path.read_text()
    problems = checked = 0
    for heading, want in facts().items():
        body = section(text, heading)
        left = body
        for f in want:
            checked += 1
            if f in body:
                left = left.replace(f, " ")
            else:
                problems += 1
                print(f"MISSING  {heading}\n         data says: {f}")
        # Step 6 also describes one-time checks, so its other numbers are not swept.
        if not heading.startswith("### Step 6"):
            left = re.sub(r"\b12-month\b", " ", left)
            for n in re.findall(r"[−-]?\d[\d.,]*%?", left):
                problems += 1
                print(f"UNCHECKED  {heading}: {n!r} is not backed by any fact in this script")
    print(f"{path.name}: {checked} facts for {label(f'{TARGET[0]}-{TARGET[1]:02d}')}, {problems} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
