"""Run the study and write docs/data/sites.json and docs/data/summary.json."""
import csv
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from study import load, rules
from study.model import yearly_return

ROOT = Path(__file__).parent.parent
OUT = ROOT / "docs" / "data"
TOWN_MILES, RURAL_MILES = 5, 10

# One change at a time. RULES.md lists these.
CHANGES = {
    "As planned": {},
    "Return of at least 5%": {"target": 0.05},
    "Return of at least 7%": {"target": 0.07},
    "Return of at least 8%": {"target": 0.08},
    "Care costs at most 10% of income": {"income_share": 0.10},
    "Care costs at most 20% of income": {"income_share": 0.20},
    "3-mile circle": {"circle": 3},
    "10-mile circle": {"circle": 10},
    "Win one family in three": {"one_in": 3},
    "Win one family in ten": {"one_in": 10},
    "Other rent $6 a square foot": {"model": {"other_rent": 6}},
    "Other rent $12 a square foot": {"model": {"other_rent": 12}},
    "Owner pays other tenants' bills": {"model": {"other_rent": 1.27}},
    "Childcare rent 10% of tuition": {"model": {"rent_share": 0.10}},
    "Center 67% full": {"model": {"full": 0.67}},
    "School costs $1 million": {"model": {"buy": 1_000_000}},
    "School costs $5 million": {"model": {"buy": 5_000_000}},
    "Repairs $80 a square foot": {"model": {"repair": 80}},
    "Childcare price 20% lower": {"price_factor": 0.8},
    "Childcare price 20% higher": {"price_factor": 1.2},
    "Leave out centers of unknown size": {"known_only": True},
    "Vouchers: every family can pay": {"vouchers": True},
}

# Reported conversions: city, state, cost, children. Shown at their real cost, never scored.
CONVERSIONS = [("Detroit", "MI", 1.0e6, 76), ("Austin", "TX", 3.0e6, 120),
               ("Grand Island", "NE", 6.5e6, 150), ("Vallejo", "CA", 20.0e6, 200)]
PORTLAND = {"lat": 40.4345, "lon": -84.9778, "weekly_price": 190, "reported": 2026}


def _around(s, circle):
    t, c = load.tracts(), load.centers()
    miles = circle or np.where(s.rural, RURAL_MILES, TOWN_MILES)
    return load.within(s.lat, s.lon, t, miles), load.within(s.lat, s.lon, c, miles)


@lru_cache
def _near(circle):
    return _around(load.closed_schools(), circle)


def _able(tract_rows, income):
    """Children under 6 in these neighborhoods whose families earn at least `income`."""
    t = load.tracts()
    fams = t[load.FAMS].to_numpy()[tract_rows]
    total = fams.sum(axis=1)
    share = np.divide(fams @ rules.band_weights(income), total, out=np.zeros(len(total)), where=total > 0)
    return float((t.kids.to_numpy()[tract_rows] * share).sum())


def study(circle=None, known_only=False, income_share=rules.INCOME_SHARE, price_factor=1.0, vouchers=False,
          one_in=rules.ONE_IN, target=rules.RETURN_TARGET, model=None, sites=None):
    """Every closed school (or each of `sites`) with its four answers and its group."""
    s = (load.closed_schools() if sites is None else sites).copy()
    near_tracts, near_centers = _near(circle) if sites is None else _around(s, circle)
    kids, c = load.tracts().kids.to_numpy(), load.centers()
    listed_badly = load.tracts().geoid.str[:5].isin(load.patchy_counties()).to_numpy()
    size = np.where(c.spaces_known, c.spaces, 0) if known_only else c.spaces.to_numpy()
    rows = []
    for site, tr, ce in zip(s.itertuples(), near_tracts, near_centers):
        k, spaces = int(kids[tr].sum()), float(size[ce].sum())
        y2023, latest, source = load.price(site.county, site.state)
        able = ret = fill = money = None
        if y2023 is not None:
            able = k if vouchers else _able(tr, y2023 * price_factor / income_share)
            latest *= price_factor
            ret = yearly_return(latest, **(model or {}))
            fill = rules.can_fill(able, spaces, one_in)
            money = rules.money_works(latest, target, **(model or {}))
        short, cand = rules.shortage(k, spaces), rules.candidate(site.closed, site.open_miles)
        rows.append((k, spaces, able, latest, source, short, fill, money, ret, cand, rules.group(short, fill, money, cand),
                     bool(kids[tr][listed_badly[tr]].sum() > k / 4)))
    columns = ["kids", "spaces", "able", "tuition", "price_source", "short", "fill", "money", "ret", "cand", "group", "patchy"]
    return pd.concat([s, pd.DataFrame(rows, columns=columns, index=s.index)], axis=1)


@lru_cache
def national_shortage():
    """Share of US children under 6 living where there are more than 3 of them per licensed space within 5 miles."""
    t, c = load.tracts(), load.centers()
    kids, spaces = t.kids.to_numpy(), c.spaces.to_numpy()
    k = np.array([kids[i].sum() for i in load.within(t.lat, t.lon, t, TOWN_MILES)])
    n = np.array([spaces[i].sum() for i in load.within(t.lat, t.lon, c, TOWN_MILES)])
    return float(kids[k > rules.KIDS_PER_SPACE * n].sum() / kids.sum())


def children_near(sites):
    """Different children under 6 living within 5 miles of at least one of these schools."""
    if sites.empty:
        return 0
    t = load.tracts()
    rows = np.unique(np.concatenate([np.array(r, int) for r in load.within(sites.lat, sites.lon, t, TOWN_MILES)]))
    return int(t.kids.to_numpy()[rows].sum())


def portland(base):
    t, c, index = load.tracts(), load.centers(), load.price_index()
    price = PORTLAND["weekly_price"] * 52 * index[2023] / index[PORTLAND["reported"]]
    tr, ce = (load.within([PORTLAND["lat"]], [PORTLAND["lon"]], p, TOWN_MILES)[0] for p in (t, c))
    able, spaces = _able(tr, price / rules.INCOME_SHARE), float(c.spaces.to_numpy()[ce].sum())
    says_no = not rules.can_fill(able, spaces)
    priced = base[base.short & base.fill.notna()]
    yes_share = float(priced.fill.astype(bool).mean())
    return {"kids": int(t.kids.to_numpy()[tr].sum()), "able": round(able), "spaces": round(spaces),
            "price_2023": round(price), "says_no": says_no, "yes_share_elsewhere": round(yes_share, 3),
            "passed": says_no and yes_share >= 0.25}


def conversions():
    out = []
    for city, state, cost, children in CONVERSIONS:
        r = yearly_return(load.price("", state)[1], spaces=children, fitout=cost / children, buy=0, repair=0, other_let=0)
        out.append({"place": f"{city}, {state}", "cost": cost, "children": children, "ret": round(r, 4)})
    return out


def pick_50(sites):
    """The schools to look up by hand: 25 per group, most children without a space first, one per district."""
    s = sites.assign(need=sites.kids - rules.KIDS_PER_SPACE * sites.spaces).sort_values("need", ascending=False)
    picked, districts = [], set()
    for group in ("alone", "partner"):
        d = s[(s.group == group) & ~s.leaid.isin(districts)].drop_duplicates("leaid").head(25)
        picked += list(d.id)
        districts |= set(d.leaid)
    return picked


def _checks():
    with (ROOT / "checks.csv").open() as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def main():
    base, checks = study(), _checks()
    counts = {name: int((study(**change).group == "alone").sum()) for name, change in CHANGES.items()}
    groups = base.groupby("group")
    short_cand = base[base.short & base.cand]
    summary = {
        "schools": len(base),
        "no_open_school_there": int((base.open_miles > rules.SAME_PLACE_MILES).sum()),
        "candidates": int(base.cand.sum()),
        "groups": {g: len(d) for g, d in groups},
        "children_near": {g: children_near(d) for g, d in groups if g != "none"} | {"all_shortage_candidates": children_near(short_cand)},
        "why_partner": {"cannot_fill_only": int((short_cand.fill.eq(False) & short_cand.money.eq(True)).sum()),
                        "money_only": int((short_cand.fill.eq(True) & short_cand.money.eq(False)).sum()),
                        "both": int((short_cand.fill.eq(False) & short_cand.money.eq(False)).sum())},
        "national_share_short": round(national_shortage(), 3),
        "site_share_short": round(float((base.kids > 3 * base.spaces)[base.open_miles > rules.SAME_PLACE_MILES].mean()), 3),
        "center_sizes_unknown": round(float(1 - load.centers().spaces_known.mean()), 3),
        "patchy": int(short_cand.patchy.sum()),
        "changes": counts,
        "portland": portland(base),
        "conversions": conversions(),
        "checks": dict(Counter(c["status"] for c in checks.values())),
    }
    keep = ["id", "name", "district", "city", "state", "lat", "lon", "closed", "rural", "kids", "spaces", "able", "tuition",
            "price_source", "short", "fill", "money", "ret", "cand", "group", "patchy"]
    sites = json.loads(base[keep].round({"lat": 5, "lon": 5, "spaces": 0, "able": 0, "tuition": 0, "ret": 5}).to_json(orient="records"))
    for s in sites:
        found = checks.get(s["id"], {})
        s.update(check=found.get("status"), link=found.get("link"), note=found.get("note"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sites.json").write_text(json.dumps(sites, separators=(",", ":")))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
