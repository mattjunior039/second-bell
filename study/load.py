"""Turn the raw files into clean tables: children, childcare centers and closed schools."""
import json
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from study.fetch import RAW

EARTH_MILES = 3958.8
FAMS = [f"fam{i:02}" for i in range(16)]
# First of the 16 income bands for married, male-householder and female-householder families with children
BAND_STARTS = (4, 40, 75)


def _points(lat, lon):
    lat, lon = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return EARTH_MILES * np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]


def _chord(miles):
    # The tree measures straight lines through the Earth; people measure along the ground.
    return 2 * EARTH_MILES * np.sin(np.asarray(miles, float) / (2 * EARTH_MILES))


def within(lat, lon, points, miles):
    """Row numbers of `points` inside a circle around each place. `miles` may differ by place."""
    return cKDTree(_points(points.lat, points.lon)).query_ball_point(_points(lat, lon), _chord(miles), workers=4)


def _acs(name, columns):
    d = pd.read_csv(RAW / name, sep="|", usecols=["GEO_ID", *columns])
    d = d[d.GEO_ID.str.startswith("1400000US")]
    d.insert(0, "geoid", d.pop("GEO_ID").str[9:])
    return d[d.geoid.str[:2] < "60"]


@lru_cache
def tracts():
    kids = ["B09001_E003", "B09001_E004", "B09001_E005"]
    bands = [[f"B19131_E{s + i:03}" for s in BAND_STARTS] for i in range(16)]
    totals = [f"B19131_E{s - 1:03}" for s in BAND_STARTS]
    k = _acs("b09001.dat", kids)
    f = _acs("b19131.dat", [c for b in bands for c in b] + totals)
    out = pd.DataFrame({"geoid": f.geoid, "families": f[totals].sum(axis=1)}
                       | {n: f[b].sum(axis=1) for n, b in zip(FAMS, bands)})
    out = pd.DataFrame({"geoid": k.geoid, "kids": k[kids].sum(axis=1)}).merge(out, on="geoid", validate="1:1")

    c = pd.read_csv(RAW / "cenpop.txt", dtype=str, encoding="utf-8-sig")
    c = pd.DataFrame({"geoid": c.STATEFP + c.COUNTYFP + c.TRACTCE, "lat": c.LATITUDE, "lon": c.LONGITUDE})
    # Connecticut's county codes changed after 2020, so its tracts only match the 2023 file.
    g = pd.read_csv(RAW / "gaz_tracts.txt", sep="\t", dtype=str).rename(columns=str.strip)
    g = g[g.USPS == "CT"][["GEOID", "INTPTLAT", "INTPTLONG"]].set_axis(["geoid", "lat", "lon"], axis=1)
    where = pd.concat([c[c.geoid.str[:2] != "09"], g]).astype({"lat": float, "lon": float})
    return where.merge(out, on="geoid", validate="1:1").reset_index(drop=True)


def clean_centers(d):
    known = d.POPULATION > 0
    spaces = d.POPULATION.where(known).astype(float)
    spaces = spaces.fillna(spaces.groupby(d.STATE).transform("median")).fillna(spaces.median())
    return pd.DataFrame({"lat": d.LATITUDE, "lon": d.LONGITUDE, "state": d.STATE,
                         "spaces": spaces, "spaces_known": known}).reset_index(drop=True)


@lru_cache
def centers():
    return clean_centers(pd.DataFrame(json.loads((RAW / "centers.json").read_text())))


@lru_cache
def patchy_counties():
    """Counties where the center list has under half as many centers as the Census counts childcare businesses."""
    b = pd.read_csv(RAW / "cbp23co.txt", dtype=str, usecols=["fipstate", "fipscty", "naics", "est"])
    b = b[b.naics.str.strip("/-").eq("624410")]
    # Connecticut changed its county codes in 2022, so its rows cannot be compared.
    businesses = b.assign(county=b.fipstate.str.zfill(2) + b.fipscty.str.zfill(3), est=b.est.astype(int)).query("est >= 10 and fipstate != '09'")
    listed = pd.DataFrame(json.loads((RAW / "centers.json").read_text())).COUNTYFIPS.astype(str).str.zfill(5).value_counts()
    return {c for c, n in zip(businesses.county, businesses.est) if listed.get(c, 0) < n / 2}


@lru_cache
def _state_codes():
    """Census state number to postal code, for the 50 states and DC."""
    g = pd.read_csv(RAW / "gaz_tracts.txt", sep="\t", dtype=str, usecols=["USPS", "GEOID"])
    return {geoid[:2]: usps for usps, geoid in zip(g.USPS, g.GEOID) if usps != "PR"}


def clean_closed(closed, opened):
    # A school's ID starts with its state number; the state column itself is sometimes blank.
    c = closed.assign(state=closed.ncessch.str[:2].map(_state_codes()))
    c = c[(c.school_type == 1) & (c.charter != 1) & (c.virtual != 1) & c.latitude.notna()
          & c.state.notna()
          # The data stops flagging online schools after 2015, so check names too.
          & ~c.school_name.str.contains(r"\b(?:virtual|online|cyber)\b", case=False)]
    c = c.sort_values("year").drop_duplicates("ncessch", keep="last").reset_index(drop=True)
    o = opened[opened.latitude.notna()]
    miles = cKDTree(_points(o.latitude, o.longitude)).query(_points(c.latitude, c.longitude))[0] if len(c) else []
    # A school open under its own number has not closed, even if its map point moved.
    miles = np.where(c.ncessch.isin(opened.ncessch), 0, miles)
    return pd.DataFrame({
        "id": c.ncessch, "leaid": c.ncessch.str[:7], "name": c.school_name, "district": c.lea_name, "city": c.city_location,
        "state": c.state, "county": c.county_code.astype(str).str.zfill(5),
        "lat": c.latitude, "lon": c.longitude, "closed": c.year,
        "rural": c.urban_centric_locale.isin([41, 42, 43]), "open_miles": miles})


@lru_cache
def closed_schools():
    read = lambda name: pd.DataFrame(json.loads((RAW / name).read_text()))
    return clean_closed(read("closed.json"), read("open2024.json"))


@lru_cache
def price_index():
    """Childcare price index: a mean for each year, and the newest month."""
    months = json.loads((RAW / "cpi.json").read_text())["Results"]["series"][0]["data"]
    d = pd.DataFrame(months)
    d = d.assign(value=pd.to_numeric(d.value, errors="coerce")).dropna(subset="value")
    return d.groupby(d.year.astype(int)).value.mean().to_dict() | {"latest": d.value.iloc[0]}


def _price_rows():
    cache = RAW / "prices.csv"  # the workbook takes half a minute to open
    if not cache.exists():
        cols = ["STATE_ABBREVIATION", "COUNTY_FIPS_CODE", "STUDYYEAR", "MCINFANT", "MCTODDLER", "MCPRESCHOOL"]
        pd.read_excel(RAW / "NDCP2022.xlsx", usecols=lambda c: c.upper() in cols).rename(columns=str.upper).to_csv(cache, index=False)
    return pd.read_csv(cache)


@lru_cache
def _real_prices():
    return price_table(_price_rows(), price_index())


def price_table(rows=None, index=None):
    """Yearly center price by county code and by state, in 2023 dollars and in the latest dollars."""
    if rows is None:
        return _real_prices()
    r = rows[rows.STUDYYEAR >= 2020].dropna(subset=["MCINFANT", "MCTODDLER", "MCPRESCHOOL"])
    r = r.sort_values("STUDYYEAR").drop_duplicates("COUNTY_FIPS_CODE", keep="last")
    week = 0.25 * r.MCINFANT + 0.25 * r.MCTODDLER + 0.5 * r.MCPRESCHOOL
    base = 52 * week / r.STUDYYEAR.map(index)
    t = pd.DataFrame({"y2023": base * index[2023], "latest": base * index["latest"]})
    states = t.groupby(r.STATE_ABBREVIATION).median()
    return pd.concat([t.set_axis(r.COUNTY_FIPS_CODE.astype(str).str.zfill(5)), states])


def price(county, state, table=None):
    t = price_table() if table is None else table
    for key, source in ((county, "county"), (state, "state")):
        if key in t.index:
            return float(t.y2023[key]), float(t.latest[key]), source
    return None, None, "none"
