import csv

import pandas as pd

from study import leads, load, run


def frame(*rows):
    return pd.DataFrame(rows, columns=["name", "district", "group", "kids", "spaces"]).assign(patchy=False, holds=True)


def test_a_lead_is_answered_exactly_like_a_school_in_the_study():
    some = load.closed_schools().sample(20, random_state=1)
    got, want = run.study(sites=some), run.study().loc[some.index]
    pd.testing.assert_frame_equal(got[["kids", "spaces", "able", "tuition", "ret", "group"]],
                                  want[["kids", "spaces", "able", "tuition", "ret", "group"]], check_dtype=False)


def test_first_ten_ranks_by_children_without_a_space():
    d = frame(("a", "1", "alone", 900, 100), ("b", "2", "alone", 5000, 1600), ("c", "3", "alone", 1000, 0))
    assert list(leads.first_ten(d).name) == ["c", "a", "b"]


def test_first_ten_takes_one_per_district():
    d = frame(("a", "1", "alone", 900, 0), ("b", "1", "alone", 800, 0), ("c", "2", "alone", 700, 0))
    assert list(leads.first_ten(d).name) == ["a", "c"]


def test_first_ten_takes_at_most_three_that_need_a_partner():
    d = frame(*[(f"p{i}", f"p{i}", "partner", 9000 - i, 0) for i in range(5)], *[(f"a{i}", f"a{i}", "alone", 100 - i, 0) for i in range(9)])
    got = leads.first_ten(d)
    assert len(got) == 10 and (got.group == "partner").sum() == 3 and list(got.name[:4]) == ["p0", "p1", "p2", "a0"]


def test_schools_without_a_shortage_or_a_price_are_left_out():
    d = frame(("a", "1", "none", 900, 0), ("b", "2", "no_price", 900, 0), ("c", "3", "alone", 700, 0))
    assert list(leads.first_ten(d).name) == ["c"]


def test_every_lead_has_recent_evidence():
    for r in csv.DictReader((run.ROOT / "leads.csv").open()):
        assert r["link"].startswith("https://") and r["source_date"][:4] in ("2025", "2026") and r["quote"], r
        assert 24 < float(r["lat"]) < 72 and -180 < float(r["lon"]) < -66 and len(r["county"]) == 5, r


def test_patchy_counties_are_the_ones_where_the_list_misses_most_centers():
    bad = load.patchy_counties()
    assert {"22071", "49049"} <= bad          # New Orleans and Utah County
    assert not bad & {"06037", "17031", "27123"}   # Los Angeles, Chicago, St. Paul
    assert not any(c.startswith("09") for c in bad)  # Connecticut only changed its county codes


def test_a_lead_in_a_patchy_place_is_left_out():
    d = frame(("a", "1", "alone", 9000, 0), ("b", "2", "alone", 700, 0)).assign(patchy=[True, False])
    assert list(leads.first_ten(d).name) == ["b"]


def test_a_lead_that_fails_on_the_states_current_center_list_is_left_out():
    d = frame(("a", "1", "alone", 9000, 0), ("b", "2", "alone", 700, 0)).assign(holds=[False, True])
    assert list(leads.first_ten(d).name) == ["b"]


def test_only_california_leads_can_fail_the_current_list():
    d = leads.answered()
    assert d[d.state != "CA"].holds.all()
    assert not d.set_index("name").holds["Lakeview Elementary"]
