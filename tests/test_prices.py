import pandas as pd
import pytest

from study.load import price_table, price

INDEX = {2020: 100.0, 2022: 110.0, 2023: 120.0, "latest": 150.0}


def row(county, year, infant=400.0, toddler=320.0, preschool=280.0, state="CA"):
    return dict(COUNTY_FIPS_CODE=county, STATE_ABBREVIATION=state, STUDYYEAR=year,
                MCINFANT=infant, MCTODDLER=toddler, MCPRESCHOOL=preschool)


def table(*rows):
    return price_table(pd.DataFrame(rows), INDEX)


def test_mix_of_ages():
    t = table(row(6037, 2023))
    assert price("06037", "CA", t) == (pytest.approx(16_640), pytest.approx(16_640 * 1.25), "county")


def test_adjusts_from_the_year_the_price_was_measured():
    t = table(row(6037, 2020), row(6037, 2022))
    assert price("06037", "CA", t)[0] == pytest.approx(16_640 * 120 / 110)


def test_old_county_price_falls_back_to_state():
    t = table(row(6037, 2019), row(6001, 2023, 100, 100, 100), row(6003, 2023, 200, 200, 200), row(6005, 2023, 900, 900, 900))
    assert price("06037", "CA", t)[::2] == (pytest.approx(10_400), "state")


def test_county_missing_one_age_falls_back_to_state():
    t = table(row(6037, 2023, toddler=None), row(6001, 2023, 100, 100, 100))
    assert price("06037", "CA", t)[::2] == (pytest.approx(5_200), "state")


def test_nothing_known_returns_none():
    assert price("18075", "IN", table(row(6037, 2023))) == (None, None, "none")


def test_real_file_covers_every_state_but_two():
    t = price_table()
    states = {s for s in t.index if not s.isdigit()} - {"PR"}
    assert len(states) == 49 and not states & {"IN", "NM"}
    assert t.y2023.between(3_000, 40_000).all()
