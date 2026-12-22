"""The sample school and what it earns. Assumptions, not data from a real building."""

SAMPLE = dict(
    sqft=40_000,        # whole school
    buy=2_000_000,      # purchase price
    spaces=100,         # licensed childcare spaces
    fitout=25_000,      # cost per childcare space
    child_sqft=100,     # floor area per childcare space
    repair=40,          # light repairs per sq ft, rest of the building
    other_rent=8,       # yearly rent per sq ft, other tenants
    other_let=0.9,      # share of the rest that is leased
    owner_cost=0.10,    # share of rent spent on running the building
    full=0.75,          # how full the childcare center is
    rent_share=0.15,    # childcare rent as a share of tuition collected
)


def yearly_return(tuition, **changes):
    """Yearly income after owner costs, divided by total cost. No borrowing."""
    s = SAMPLE | changes
    if unknown := changes.keys() - SAMPLE.keys():
        raise TypeError(f"unknown assumption: {sorted(unknown)}")
    rest = s["sqft"] - s["spaces"] * s["child_sqft"]
    income = s["spaces"] * s["full"] * tuition * s["rent_share"] + rest * s["other_rent"] * s["other_let"]
    cost = s["buy"] + s["spaces"] * s["fitout"] + rest * s["repair"]
    return income * (1 - s["owner_cost"]) / cost if cost > 0 else None
