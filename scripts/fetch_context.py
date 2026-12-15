"""Raw context series for the November 2026 post, saved as fetched.

- CPI gasoline (BLS API v1, no key): CUUR0000SETB01 gasoline (all types) and
  CUUR0000SS47014 regular gasoline, U.S. city average, not seasonally adjusted,
  saved to data/raw/cu/cpi_gasoline.json.
- EIA weekly U.S. distillate fuel oil stocks, WDISTUS1 (API v2), saved to
  data/raw/eia/WDISTUS1.json.

november_tieout.py reads these files; run with --force to pull again.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request

from common import ROOT, USER_AGENT

CU = ROOT / "data" / "raw" / "cu" / "cpi_gasoline.json"
DIST = ROOT / "data" / "raw" / "eia" / "WDISTUS1.json"
CPI_IDS = ["CUUR0000SETB01", "CUUR0000SS47014"]


def cpi(force=False):
    if CU.exists() and not force:
        return
    req = urllib.request.Request(
        "https://api.bls.gov/publicAPI/v1/timeseries/data/",
        data=json.dumps({"seriesid": CPI_IDS, "startyear": "2025", "endyear": "2026"}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    r = json.load(urllib.request.urlopen(req, timeout=60))
    if r["status"] != "REQUEST_SUCCEEDED":
        raise SystemExit(r)
    CU.parent.mkdir(parents=True, exist_ok=True)
    json.dump(r, open(CU, "w"), indent=1)


def distillate(force=False):
    if DIST.exists() and not force:
        return
    sys.path.insert(0, os.path.expanduser("~/.claude/d4tp-process"))
    from d4tp_env import get_key, load_env
    load_env()
    q = urllib.parse.urlencode({"api_key": get_key("EIA_API_KEY"), "frequency": "weekly", "data[0]": "value",
                                "facets[series][]": "WDISTUS1", "start": "2025-01-01",
                                "sort[0][column]": "period", "sort[0][direction]": "asc", "length": 5000})
    r = json.load(urllib.request.urlopen("https://api.eia.gov/v2/petroleum/stoc/wstk/data/?" + q, timeout=60))
    rows = [{"period": d["period"], "value": d["value"]} for d in r["response"]["data"]]
    json.dump(rows, open(DIST, "w"), indent=1)


if __name__ == "__main__":
    f = "--force" in sys.argv
    cpi(f)
    distillate(f)
    print("ok", CU, DIST)
