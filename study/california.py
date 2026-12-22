"""Test the old national childcare list against California's own current list. Prints the change; edits nothing."""
import json
import urllib.parse

import pandas as pd

from study import fetch, load, rules, run

URL = "https://services.arcgis.com/XLPEppdz2H9dOiqp/arcgis/rest/services/CDSS_CCL_Facilities/FeatureServer/0/query?"
CACHE = load.RAW / "ca_centers.json"


def current_centers():
    """Licensed infant, preschool and combined centers. School-age centers are left out: they do not take children under 6."""
    if not CACHE.exists():
        rows, page = [], None
        while page is None or page:
            q = {"where": "STATUS=3 AND TYPE IN (830,850,860)", "outFields": "CAPACITY,FAC_LATITUDE,FAC_LONGITUDE",
                 "orderByFields": "ObjectId", "resultOffset": len(rows), "resultRecordCount": 1000,
                 "returnGeometry": "false", "f": "json"}
            page = [f["attributes"] for f in fetch.get_json(URL + urllib.parse.urlencode(q))["features"]]
            rows += page
        CACHE.write_text(json.dumps(rows))
    d = pd.DataFrame(json.loads(CACHE.read_text()))
    return pd.DataFrame({"lat": d.FAC_LATITUDE.astype(float), "lon": d.FAC_LONGITUDE.astype(float), "spaces": d.CAPACITY.astype(float)})


def regroup(sites, centers):
    miles = sites.rural.map({True: run.RURAL_MILES, False: run.TOWN_MILES}).to_numpy()
    spaces = [centers.spaces.iloc[i].sum() for i in load.within(sites.lat, sites.lon, centers, miles)]
    return pd.Series([rules.group(rules.shortage(s.kids, n), rules.can_fill(s.able, n), s.money, s.cand)
                      for s, n in zip(sites.itertuples(), spaces)], index=sites.index)


if __name__ == "__main__":
    base = run.study()
    ca = base[base.state == "CA"]
    print(pd.crosstab(ca.group, regroup(ca, current_centers()), rownames=["old list"], colnames=["current list"]))
