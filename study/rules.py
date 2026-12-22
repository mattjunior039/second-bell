"""The four questions and the three groups. RULES.md says the same thing in words."""
from study.model import yearly_return

# Lower edge of each family income band in the census table, and the top of the last counted band
BAND_EDGES = [0, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 75, 100, 125, 150, 200]
TOP_INCOME = 200_000

KIDS_PER_SPACE = 3
MIN_KIDS = 500
MUST_FILL = 75          # places
ONE_IN = 5              # families the center has to win
RETURN_TARGET = 0.06
INCOME_SHARE = 0.15
CLOSED_SINCE = 2020
SAME_PLACE_MILES = 0.15


def band_weights(income):
    """How much of each income band earns at least `income`, spreading its families evenly."""
    if income > TOP_INCOME:
        return [0.0] * 16
    tops = [edge * 1000 for edge in BAND_EDGES[1:]]
    lows = [edge * 1000 for edge in BAND_EDGES]
    return [min(1, max(0, (top - income) / (top - low))) for low, top in zip(lows, tops)] + [1.0]


def able_share(bands, income):
    """Share of families earning at least `income`."""
    total = sum(bands)
    return sum(n * w for n, w in zip(bands, band_weights(income))) / total if total else 0.0


def shortage(kids, spaces):
    return bool(kids > KIDS_PER_SPACE * spaces and kids >= MIN_KIDS)


def can_fill(able_kids, spaces, one_in=ONE_IN):
    return bool(able_kids - spaces >= MUST_FILL * one_in)


def money_works(tuition, target=RETURN_TARGET, **changes):
    return yearly_return(tuition, **changes) >= target


def candidate(closed, open_miles):
    return bool(closed >= CLOSED_SINCE and open_miles > SAME_PLACE_MILES)


def group(short, fill, money, cand):
    if not (short and cand):
        return "none"
    if fill is None or money is None:
        return "no_price"
    return "alone" if fill and money else "partner"
