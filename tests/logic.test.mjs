import test from 'node:test';
import assert from 'node:assert/strict';
import { answers, checkedText, findPlace, foundText, handCheck, leadText, nearest, priceText, tidyName } from '../docs/logic.js';

const site = (more = {}) => ({
  id: '1', name: 'Oak', lat: 34, lon: -118, closed: 2021, rural: false, kids: 5000, spaces: 1000, able: 3000,
  tuition: 15000, price_source: 'county', short: true, fill: true, money: true, ret: 0.06075, cand: true, group: 'alone', ...more,
});
const down = async () => { throw new Error('offline'); };
const reply = body => async () => ({ ok: true, json: async () => body });

test('nearest finds the closest school even far away', () => {
  const got = nearest([site({ id: 'far', lat: 40 }), site({ id: 'near', lat: 38.4 })], 34, -118, 1);
  assert.equal(got[0].id, 'near');
  assert.ok(Math.abs(got[0].miles - 304) < 2, String(got[0].miles));
});

test('nearest puts schools in order and keeps to n', () => {
  const got = nearest([3, 1, 2].map(i => site({ id: String(i), lat: 34 + i })), 34, -118, 2);
  assert.deepEqual(got.map(s => s.id), ['1', '2']);
});

test('answers says yes with the numbers behind it', () => {
  const a = answers(site());
  assert.deepEqual(a.map(x => x.answer), ['Yes', 'Yes', 'Yes', 'Yes']);
  assert.match(a[0].detail, /5,000 children under 6 and 1,000 licensed spaces within 5 miles/);
  assert.match(a[0].detail, /5\.0 children for each space/);
  assert.match(a[1].detail, /2,000 are left/);
});

test('a missing price is never shown as No', () => {
  const a = answers(site({ able: null, tuition: null, price_source: 'none', fill: null, money: null, ret: null, group: 'no_price' }));
  assert.equal(a[1].answer, "We don't have a price here");
  assert.equal(a[2].answer, "We don't have a price here");
});

test('answers copes with no licensed spaces at all', () => {
  const text = answers(site({ kids: 600, spaces: 0 }))[0].detail;
  assert.match(text, /no licensed spaces/);
  assert.doesNotMatch(text, /Infinity|NaN/);
});

test('answers says why a school is not a candidate', () => {
  assert.match(answers(site({ closed: 2016, cand: false }))[3].detail, /before 2020/);
  assert.match(answers(site({ cand: false }))[3].detail, /was operating there in 2024/);
});

test('a return that just misses does not read as 6.0%', () => {
  assert.match(answers(site({ money: false, ret: 0.0599 }))[2].detail, /just under 6%/);
});

test('findPlace uses the map service first', async () => {
  const got = await findPlace('1 Main St', reply([{ lat: '1.5', lon: '2.5', display_name: 'Main St, Oak, Ohio, US' }]));
  assert.deepEqual(got, { lat: 1.5, lon: 2.5, name: 'Main St, Oak, Ohio' });
});

test('findPlace falls back to the city list when search is down', async () => {
  assert.equal((await findPlace('100 Main St, Cerritos, CA', down)).name, 'Cerritos, CA');
  assert.equal((await findPlace('Cerritos', async () => ({ ok: false }))).name, 'Cerritos, CA');
});

test('the fallback never swaps in a city from another state', async () => {
  assert.equal((await findPlace('Portland, IN', down)).name, 'Portland, IN');
  assert.ok((await findPlace('Chicago, TX', down)).error);
});

test('the fallback matches whole words only', async () => {
  assert.ok((await findPlace('Bostonville', down)).error);
});

test('findPlace explains what to try next', async () => {
  assert.equal((await findPlace('zzzz', reply([]))).error, "We couldn't find that place. Try a city and state.");
  assert.equal((await findPlace('   ', down)).error, 'Type an address or a city first.');
});

test('names in capitals are calmed down', () => {
  assert.equal(tidyName('FRONT STREET ELEMENTARY SCHOOL'), 'Front Street Elementary School');
  assert.equal(tidyName('P.S. 9 - ST. MARY\'S'), "P.S. 9 - St. Mary's");
  assert.equal(tidyName('Worthington TK-6 Elementary'), 'Worthington TK-6 Elementary');
});

test('a building that is taken is never offered as available', () => {
  for (const status of ['in use', 'sold', 'torn down'])
    assert.match(handCheck({ check: status, link: 'https://x.org' }).short, /not available/);
  assert.match(handCheck({ check: 'empty' }).short, /empty/);
});

test('an unchecked or unclear building is never called empty', () => {
  assert.match(handCheck({ check: null }).long, /do not know if it is empty/);
  assert.match(handCheck({ check: 'unknown' }).long, /could not tell/);
  assert.equal(handCheck({ check: null }).short, '');
});

test('the count of taken buildings leaves out empty and unknown ones', () => {
  const text = checkedText({ 'in use': 28, sold: 2, 'torn down': 1, empty: 3, unknown: 16 });
  assert.match(text, /looked up 50/);
  assert.match(text, /31 are already in use, sold or torn down/);
  assert.match(text, /3 were empty/);
  assert.match(text, /could not tell for 16/);
});

test('with nothing looked up, the page says so', () => assert.match(checkedText({}), /have not checked/));

test('a shortage is marked as shaky where the center list looks incomplete', () => {
  const s = { kids: 9000, spaces: 100, able: 900, rural: false, short: true, fill: true, money: true, ret: 0.07, tuition: 15000, cand: true, closed: 2022, price_source: 'county' };
  assert.match(answers({ ...s, patchy: true })[0].detail, /looks incomplete/);
  assert.doesNotMatch(answers({ ...s, patchy: false })[0].detail, /looks incomplete/);
});

test('a lead says how many children and spaces are near, what is known, and when', () => {
  const lead = { kids: 25497, spaces: 5349, rural: false, note: 'The town owns it.', source_date: '2026-10' };
  assert.deepEqual(leadText(lead), {
    need: '25,497 children under 6 and 5,349 licensed spaces within 5 miles.',
    source: 'Source, October 2026',
  });
  assert.equal(leadText({ ...lead, source_date: '2026', rural: true }).source, 'Source, 2026');
  assert.match(leadText({ ...lead, rural: true }).need, /10 miles/);
});

test('a lead that was left out for its data says so', () => {
  const lead = { kids: 2992, spaces: 233, rural: false, note: '', source_date: '2026-04', patchy: false, holds: true };
  assert.doesNotMatch(leadText(lead).need, /But/);
  assert.match(leadText({ ...lead, patchy: true }).need, /list of centers looks incomplete here/);
  assert.match(leadText({ ...lead, holds: false }).need, /state's current list of centers gives a different answer/);
});

test('the price line gives a price and a lease, and says when even free is too much', () => {
  assert.equal(priceText(2071250, 'MN'), 'The most we could pay and still earn 6% is about $2.1 million, or $124,000 a year for a long lease.');
  assert.match(priceText(2071250, 'CA'), /California .* lease/);
  assert.equal(priceText(-5, 'MN'), 'Even if the school were free, it would not earn 6%.');
});

test('the search note does not hide closer closed schools', () => {
  assert.equal(foundText([{ miles: 3 }], 0, false), 'The five closest closed schools in places short of childcare, on paper. Pick one to see its answers.');
  assert.equal(foundText([{ miles: 3 }], 0, true), 'The five closest closed schools, on paper. Pick one to see its answers.');
  const far = foundText([{ miles: 94 }], 2, false);
  assert.match(far, /^No closed school in a place short of childcare within 25 miles\. The closest one is 94 miles away\./);
  assert.match(far, /Closed schools that are not a match are nearer\. Tick the box below to see them\.$/);
});
