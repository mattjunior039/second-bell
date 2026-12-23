"""Numbers typed into the README and the page must match the study."""
import json

from study import run

S = json.loads((run.OUT / "summary.json").read_text())
SHORT = sum(n for g, n in S["groups"].items() if g != "none")


def test_readme_numbers_match_the_study():
    text = (run.ROOT / "README.md").read_text()
    for part in (f"- {S['candidates']:,} regular public schools", f"- {SHORT} of them are listed", f"- {S['groups']['alone']} of the {SHORT} could stand",
                 f"falls to {S['changes']['School costs $5 million']} if", f"rises to {S['changes']['School costs $1 million']} if"):
        assert part in text, part


def test_headline_number_matches_the_study():
    assert f'<span id="hero-count">{SHORT}</span>' in (run.ROOT / "docs" / "index.html").read_text()
