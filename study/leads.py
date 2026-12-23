"""Answer the questions for the vacant buildings in leads.csv, pick the first 10, and write docs/data/leads.json."""
import json

import pandas as pd

from study import california, rules, run


def first_ten(d):
    """Most children without a space first: one per district, at most three that need a partner."""
    d = d[d.group.isin(["alone", "partner"]) & ~d.patchy & d.holds]
    d = d.assign(need=d.kids - rules.KIDS_PER_SPACE * d.spaces).sort_values("need", ascending=False).drop_duplicates("district")
    return d[(d.group == "alone") | ((d.group == "partner").cumsum() <= 3)].head(10)


def answered():
    d = pd.read_csv(run.ROOT / "leads.csv", dtype={"county": str, "source_date": str, "closed_year": str, "zip": str})
    # The owner says the building is vacant, so question 4 is a yes whatever year it closed.
    d = run.study(sites=d.assign(closed=rules.CLOSED_SINCE, open_miles=99.0))
    # California publishes a current center list, so its leads must get the same answer there.
    ca = d[d.state == "CA"]
    d["holds"] = (california.regroup(ca, california.current_centers()) == ca.group).reindex(d.index, fill_value=True)
    return d.drop(columns=["closed", "open_miles", "cand"])


if __name__ == "__main__":
    d = answered()
    d["first"] = d.index.isin(first_ten(d).index)
    d["need"] = d.kids - rules.KIDS_PER_SPACE * d.spaces
    d = d.sort_values(["first", "need"], ascending=False)
    (run.OUT / "leads.json").write_text(d.round({"spaces": 0, "able": 0, "tuition": 0, "ret": 5}).to_json(orient="records"))
    print(d.group.value_counts().to_dict())
    print(d[["first", "name", "city", "state", "group", "kids", "spaces", "need", "able", "ret"]].to_string(index=False))
