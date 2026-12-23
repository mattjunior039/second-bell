import pandas as pd
import pytest

from study import load


def school(**kw):
    base = dict(year=2021, ncessch="060000000001", school_name="Oak", lea_name="D", city_location="X", state_location="CA",
                latitude=34.0, longitude=-118.0, county_code="6037", school_type=1, charter=0, virtual=None,
                urban_centric_locale=21)
    return base | kw


def test_no_state_loses_its_children():
    t = load.tracts()
    assert abs(t.kids.sum() - 22_847_032) < 23_000
    assert t[t.geoid.str[:2] == "09"].kids.sum() == 219_461
    assert t.geoid.is_unique and t.lat.notna().all()


def test_family_bands_add_up_to_families_with_children():
    # B19131 rows 003, 039 and 074 are the published totals for the three family types.
    t = load.tracts()
    assert load.FAMS == [f"fam{i:02}" for i in range(16)]
    assert t[load.FAMS].sum(axis=1).sum() == t.families.sum()


def test_only_states_and_dc():
    s = load.closed_schools()
    assert not set(s.state) & {"PR", "GU", "VI", "AS", "MP", "AE", "AP", "-1"}
    assert s.state.nunique() == 50  # Hawaii has no closed regular public school in the list


def test_matches_rough_test():
    # The rough test wrongly kept 67 online schools, 21 on military bases (some overseas),
    # 117 with a new or reopened school in the same place, and 11 open under their own number elsewhere.
    s = load.closed_schools()
    assert abs((s.open_miles > 0.15).sum() - (3_115 - 67 - 21 - 117 - 11)) <= 10


def test_unknown_center_size_uses_state_middle_value():
    c = load.clean_centers(pd.DataFrame([
        dict(LATITUDE=1.0, LONGITUDE=1.0, STATE="CA", POPULATION=p) for p in (40, 60, 80, -999)]))
    assert list(c.spaces) == [40, 60, 80, 60]
    assert list(c.spaces_known) == [True, True, True, False]


def test_reopened_school_has_zero_open_miles():
    got = load.clean_closed(pd.DataFrame([school()]), pd.DataFrame([school(ncessch="060000000002", school_name="New Oak")]))
    assert got.open_miles[0] == pytest.approx(0, abs=1e-6)


def test_school_still_open_under_its_own_number_has_zero_open_miles():
    moved = school(year=2024, latitude=34.02, school_name="Oak Academy")
    assert load.clean_closed(pd.DataFrame([school()]), pd.DataFrame([moved])).open_miles[0] == 0


def test_school_closed_twice_appears_once():
    got = load.clean_closed(pd.DataFrame([school(year=2016), school(year=2022)]), pd.DataFrame([school(latitude=35)]))
    assert list(got.closed) == [2022]


@pytest.mark.parametrize("bad", [dict(charter=1), dict(virtual=1), dict(school_type=2), dict(ncessch="720000000001"), dict(ncessch="580000000001"),
                                 dict(latitude=None), dict(school_name="Oak Virtual Academy")])
def test_drops_schools_outside_the_study(bad):
    assert load.clean_closed(pd.DataFrame([school(**bad)]), pd.DataFrame([school(latitude=35)])).empty


def test_blank_state_is_read_from_the_school_id():
    got = load.clean_closed(pd.DataFrame([school(state_location="-1")]), pd.DataFrame([school(latitude=35)]))
    assert list(got.state) == ["CA"]


def test_within_uses_miles():
    la = pd.DataFrame(dict(lat=[34.0522], lon=[-118.2437]))
    assert [list(x) for x in load.within([32.7157], [-117.1611], la, 115)] == [[0]]
    assert [list(x) for x in load.within([32.7157], [-117.1611], la, 107)] == [[]]


def test_within_takes_a_different_circle_for_each_place():
    la = pd.DataFrame(dict(lat=[34.0522], lon=[-118.2437]))
    got = load.within([32.7157, 32.7157], [-117.1611, -117.1611], la, [115, 107])
    assert [len(x) for x in got] == [1, 0]
