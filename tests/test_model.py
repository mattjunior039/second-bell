import json
from pathlib import Path

import pytest

from study.model import yearly_return

CASES = json.loads((Path(__file__).parent / "cases.json").read_text())


@pytest.mark.parametrize("case", CASES)
def test_shared_cases(case):
    got = yearly_return(case["tuition"], **case["changes"])
    if case["expect"] is None:
        assert got is None
    else:
        assert got == pytest.approx(case["expect"], abs=1e-5)
