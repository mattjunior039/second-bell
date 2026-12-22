import csv

import pandas as pd

from study import run

STATUSES = {"empty", "in use", "sold", "torn down", "unknown"}


def sites(*rows):
    return pd.DataFrame(rows, columns=["id", "group", "kids", "spaces", "leaid"])


def test_pick_ranks_by_children_without_a_space():
    s = sites(("a", "alone", 900, 100, "1"), ("b", "alone", 5000, 1600, "2"), ("c", "alone", 1000, 0, "3"))
    assert run.pick_50(s) == ["c", "a", "b"]


def test_pick_takes_one_school_per_district():
    s = sites(("a", "alone", 900, 0, "1"), ("b", "alone", 800, 0, "1"), ("c", "partner", 700, 0, "2"), ("d", "partner", 600, 0, "2"))
    assert run.pick_50(s) == ["a", "c"]


def test_a_district_is_used_once_across_both_groups():
    s = sites(("a", "alone", 900, 0, "1"), ("b", "partner", 9000, 0, "1"), ("c", "partner", 700, 0, "2"))
    assert run.pick_50(s) == ["a", "c"]


def test_pick_takes_25_from_each_group():
    s = sites(*[(f"{g}{i}", g, 1000 + i, 0, f"{g}{i}") for g in ("alone", "partner", "none") for i in range(40)])
    got = run.pick_50(s)
    assert len(got) == 50 and sum(i.startswith("alone") for i in got) == 25 and not any(i.startswith("none") for i in got)


def test_every_check_is_backed_up():
    rows = list(csv.DictReader((run.ROOT / "checks.csv").open()))
    ids = set(run.load.closed_schools().id)
    assert len({r["id"] for r in rows}) == len(rows)
    for r in rows:
        assert r["id"] in ids and r["status"] in STATUSES and r["checked_on"], r
        assert r["status"] == "unknown" or r["link"].startswith("https://"), r
