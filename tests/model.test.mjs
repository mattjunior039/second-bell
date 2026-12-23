import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { showReturn, topPrice, yearlyIncome, yearlyReturn } from '../docs/model.js';

const cases = JSON.parse(readFileSync(new URL('./cases.json', import.meta.url)));

for (const { tuition, changes, expect } of cases)
  test(`matches the Python study: ${tuition} ${JSON.stringify(changes)}`, () => {
    const got = yearlyReturn(tuition, changes);
    if (expect === null) assert.equal(got, null);
    else assert.ok(Math.abs(got - expect) < 1e-5, `${got} is not ${expect}`);
  });

test('shows a return in plain words', () => {
  assert.equal(showReturn(0.06075), '6.1% a year');
  assert.equal(showReturn(null), "can't be worked out");
  assert.equal(showReturn(NaN), "can't be worked out");
  assert.equal(showReturn(Infinity), "can't be worked out");
});

test('splits rent by who pays it', () => {
  const y = yearlyIncome(15000);
  assert.equal(Math.round(y.childcare), 168750);
  assert.equal(Math.round(y.other), 216000);
  assert.equal(yearlyIncome(15000, { full: 0 }).childcare, 0);
});

test('the most we could pay is the price that earns exactly 6%', () => {
  const top = topPrice(15000);
  assert.ok(Math.abs(yearlyReturn(15000, { buy: top }) - 0.06) < 1e-9);
  assert.equal(Math.round(top / 1000), 2071);
  assert.ok(topPrice(15000, { full: 0, other_rent: 1 }) < 0);
});
