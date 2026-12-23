// The sample school. Same numbers and formula as study/model.py; tests/cases.json checks both.
export const SAMPLE = {
  sqft: 40000, buy: 2000000, spaces: 100, fitout: 25000, child_sqft: 100,
  repair: 40, other_rent: 8, other_let: 0.9, owner_cost: 0.10, full: 0.75, rent_share: 0.15,
};

export function yearlyIncome(tuition, changes = {}) {
  const s = { ...SAMPLE, ...changes };
  const rest = s.sqft - s.spaces * s.child_sqft;
  const childcare = s.spaces * s.full * tuition * s.rent_share;
  const other = rest * s.other_rent * s.other_let;
  return {
    childcare, other,
    net: (childcare + other) * (1 - s.owner_cost),
    cost: s.buy + s.spaces * s.fitout + rest * s.repair,
  };
}

export function yearlyReturn(tuition, changes = {}) {
  const { net, cost } = yearlyIncome(tuition, changes);
  return cost > 0 ? net / cost : null;
}

// The purchase price at which the sample school earns exactly the target. Below zero: not even for free.
export function topPrice(tuition, changes = {}, target = 0.06) {
  const { net, cost } = yearlyIncome(tuition, { ...changes, buy: 0 });
  return net / target - cost;
}

export function showReturn(r) {
  return Number.isFinite(r) ? `${(r * 100).toFixed(1)}% a year` : "can't be worked out";
}
