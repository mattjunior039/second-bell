import pytest

from study.load import FAMS
from study.rules import able_share, can_fill, candidate, group, money_works, shortage


def test_cutoffs():
    assert shortage(501, 166) and not shortage(501, 167) and not shortage(499, 0)
    assert can_fill(1375, 1000) and not can_fill(1374, 1000)
    assert money_works(14_600) and not money_works(14_500)
    assert candidate(2020, 0.16) and not candidate(2019, 1) and not candidate(2024, 0.15)


def test_groups():
    assert group(True, True, True, True) == "alone"
    assert group(True, False, True, True) == "partner"
    assert group(True, True, False, True) == "partner"
    assert group(True, None, None, True) == "no_price"
    assert group(False, None, None, True) == "none"
    assert group(True, True, True, False) == "none"


def bands(**kw):
    return [kw.get(f, 0) for f in FAMS]


def test_able_share_splits_a_band():
    assert able_share(bands(fam12=80), 112_500) == pytest.approx(0.5)  # $100,000 to $124,999
    assert able_share(bands(fam12=80), 210_000) == 0
    assert able_share(bands(fam15=80), 210_000) == 0


def test_able_share_counts_every_richer_band():
    assert able_share(bands(fam00=60, fam12=20, fam15=20), 90_000) == pytest.approx(0.4)
    assert able_share(bands(fam00=60, fam15=20), 200_000) == pytest.approx(0.25)


def test_able_share_of_an_empty_neighborhood_is_zero():
    assert able_share(bands(), 50_000) == 0
