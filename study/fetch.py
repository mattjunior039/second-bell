"""Download each public data file once and keep it in data/raw/."""
import io
import json
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).parent.parent / "data" / "raw"
CENSUS = "https://www2.census.gov/"
ACS = CENSUS + "programs-surveys/acs/summary_file/2023/table-based-SF/data/5YRData/acsdt5y2023-"
# Businesses by county and trade, 2023
COUNTY_BUSINESS = CENSUS + "programs-surveys/cbp/datasets/2023/cbp23co.zip"
GAZ = CENSUS + "geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_tracts_national.zip"
CENTERS = ("https://services5.arcgis.com/HDRa0B57OVrv2E1q/arcgis/rest/services/Child_Care_Centers/FeatureServer/0/query"
           "?where=1%3D1&f=json")
SCHOOLS = "https://educationdata.urban.org/api/v1/schools/ccd/directory/{}/?school_status={}&per_page=10000"
# Consumer price index for day care and preschool
CPI = "https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SEEB03?startyear=2018&endyear=2026"
STATES = [f for f in range(1, 57) if f not in (3, 7, 14, 43, 52)]  # Census codes: 50 states and DC
RUNNING = (3, 4, 5, 8)  # new, added, changed district, reopened: also operating
PRICES_PAGE = "https://www.dol.gov/agencies/wb/topics/featured-childcare"
SCHOOL_FIELDS = ("year ncessch school_name lea_name leaid city_location state_location latitude longitude county_code "
                 "school_type charter virtual urban_centric_locale enrollment school_level").split()


def get(url):
    for wait in (2, 6, None):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return r.read()
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def get_json(url):
    return json.loads(get(url))


def save(name, chunks):
    """Write chunks() to RAW/name, unless it is already there. A failure never leaves a half-written file."""
    path = RAW / name
    if path.exists():
        return
    part = path.with_suffix(path.suffix + ".part")
    try:
        with part.open("wb") as f:
            for chunk in chunks():
                f.write(chunk)
        part.rename(path)
    finally:
        part.unlink(missing_ok=True)


def _complete(rows, expected, what):
    if len(rows) != expected:
        raise ValueError(f"{what}: got {len(rows)} rows, expected {expected}")
    return rows


def schools(year, status, extra=""):
    page = get_json(SCHOOLS.format(year, status) + extra)
    rows = page["results"]
    while page.get("next"):
        page = get_json(page["next"])
        rows = rows + page["results"]
    _complete(rows, page["count"], f"schools {year}{extra}")
    return [{k: r.get(k) for k in SCHOOL_FIELDS} for r in rows]


def open_schools():
    # The national list of ordinary open schools takes minutes, so ask for it state by state.
    asks = [(1, f"&fips={f}") for f in STATES] + [(n, "") for n in RUNNING]
    with ThreadPoolExecutor(4) as pool:
        return [r for rows in pool.map(lambda a: schools(2024, *a), asks) for r in rows]


def centers():
    total = get_json(CENTERS + "&returnCountOnly=true")["count"]
    page = CENTERS + "&outFields=*&returnGeometry=false&orderByFields=OBJECTID_1&resultRecordCount=2000&resultOffset="
    with ThreadPoolExecutor(4) as pool:
        pages = pool.map(lambda start: get_json(f"{page}{start}")["features"], range(0, total, 2000))
        return _complete([f["attributes"] for p in pages for f in p], total, "childcare centers")


def closed():
    with ThreadPoolExecutor(4) as pool:
        return [r for year in pool.map(lambda y: schools(y, 2), range(2015, 2025)) for r in year]


def check_prices():
    if not (RAW / "NDCP2022.xlsx").exists():
        raise FileNotFoundError(f"Save the 2008-2022 data file from {PRICES_PAGE} as {RAW / 'NDCP2022.xlsx'}")


def fetch_all():
    RAW.mkdir(parents=True, exist_ok=True)
    as_json = lambda make: lambda: [json.dumps(make()).encode()]
    save("b09001.dat", lambda: [get(ACS + "b09001.dat")])
    save("b19131.dat", lambda: [get(ACS + "b19131.dat")])
    save("cenpop.txt", lambda: [get(CENSUS + "geo/docs/reference/cenpop2020/tract/CenPop2020_Mean_TR.txt")])
    save("gaz_tracts.txt", lambda: [zipfile.ZipFile(io.BytesIO(get(GAZ))).read("2023_Gaz_tracts_national.txt")])
    save("cbp23co.txt", lambda: [zipfile.ZipFile(io.BytesIO(get(COUNTY_BUSINESS))).read("cbp23co.txt")])
    save("cpi.json", lambda: [get(CPI)])
    save("centers.json", as_json(centers))
    save("closed.json", as_json(closed))
    save("open2024.json", as_json(open_schools))
    check_prices()


if __name__ == "__main__":
    fetch_all()
    for f in sorted(RAW.iterdir()):
        print(f"{f.name:20} {f.stat().st_size / 1e6:8.1f} MB")
