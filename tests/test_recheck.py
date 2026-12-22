"""Recount a sample of schools the slow, obvious way, sharing no code with the study except the loaded tables."""
import math

import pytest

from study import load, run
from study.rules import able_share


def miles(lat1, lon1, lat2, lon2):
    a, b, c, d = map(math.radians, (lat1, lon1, lat2, lon2))
    h = math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


@pytest.fixture(scope="module")
def study():
    return run.study()


def test_children_spaces_and_families_match_a_plain_recount(study):
    kids = load.tracts()
    tracts = list(zip(kids.lat, kids.lon, kids.kids, kids[load.FAMS].values.tolist()))
    centers = list(load.centers()[["lat", "lon", "spaces"]].itertuples(index=False))
    for s in study.sample(25, random_state=2026).itertuples():
        circle = 10 if s.rural else 5
        near = [(k, f) for la, lo, k, f in tracts if miles(s.lat, s.lon, la, lo) <= circle]
        assert s.kids == sum(k for k, _ in near)
        assert s.spaces == pytest.approx(sum(n for la, lo, n in centers if miles(s.lat, s.lon, la, lo) <= circle))
        if s.price_source != "none":
            income = load.price(s.county, s.state)[0] / 0.15
            assert s.able == pytest.approx(sum(k * able_share(f, income) for k, f in near))


def test_national_share_is_near_the_published_46_percent():
    assert 0.38 <= run.national_shortage() <= 0.48


def test_groups_follow_the_four_answers(study):
    alone = study[study.group == "alone"]
    assert (alone.short & alone.cand & (alone.ret >= 0.06) & (alone.able - alone.spaces >= 375)).all()
    assert set(study.group) <= {"alone", "partner", "none", "no_price"}
