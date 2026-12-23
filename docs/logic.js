import { CITIES } from './cities.js';
import { showReturn } from './model.js';

const number = n => Math.round(n).toLocaleString('en-US');
const NO_PRICE = "We don't have a price here";

export function milesBetween(lat1, lon1, lat2, lon2) {
  const r = Math.PI / 180;
  const h = Math.sin((lat2 - lat1) * r / 2) ** 2
    + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin((lon2 - lon1) * r / 2) ** 2;
  return 2 * 3958.8 * Math.asin(Math.sqrt(h));
}

export function nearest(sites, lat, lon, n = 5) {
  return sites.map(s => ({ ...s, miles: milesBetween(lat, lon, s.lat, s.lon) }))
    .sort((a, b) => a.miles - b.miles).slice(0, n);
}

// The federal list has some names in capitals.
export function tidyName(name) {
  if (name !== name.toUpperCase()) return name;
  return name.toLowerCase().replace(/(^|[\s\-.(/])([a-z])/g, (_, before, letter) => before + letter.toUpperCase());
}

const yesNo = answer => (answer ? 'Yes' : 'No');

export function leadText(lead) {
  const [year, month] = lead.source_date.split('-');
  const when = month ? `${new Date(year, month - 1).toLocaleString('en-US', { month: 'long' })} ${year}` : year;
  return {
    need: `${number(lead.kids)} children under 6 and ${number(lead.spaces)} licensed spaces within ${lead.rural ? 10 : 5} miles.`
      + (lead.patchy ? ' But the national list of centers looks incomplete here.' : '')
      + (lead.holds === false ? " But the state's current list of centers gives a different answer." : ''),
    source: `Source, ${when}`,
  };
}

export function foundText(found, nearerHidden, all) {
  const miles = found[0].miles;
  const kind = all ? '' : ' in places short of childcare';
  return (miles > 25
    ? `No closed school${all ? '' : ' in a place short of childcare'} within 25 miles. The closest one is ${number(miles)} miles away.`
    : `The five closest closed schools${kind}, on paper. Pick one to see its answers.`)
    + (nearerHidden ? ' Closed schools that are not a match are nearer. Tick the box below to see them.' : '');
}

export function priceText(top, state) {
  if (top <= 0) return 'Even if the school were free, it would not earn 6%.';
  return `The most we could pay and still earn 6% is about $${(top / 1e6).toFixed(1)} million, or $${number(top * 0.06 / 1000)},000 a year for a long lease.`
    + (state === 'CA' ? ' California districts agreed to prices from $8 million to $13 million for closed schools in 2026, so only a lease could work here.' : '');
}

export function answers(s) {
  const circle = s.rural ? 10 : 5;
  const ratio = s.spaces
    ? ` That is ${(s.kids / s.spaces).toFixed(1)} children for each space.`
    : '';
  const left = Math.round(s.able) - Math.round(s.spaces);
  const known = s.price_source !== 'none';
  const from = s.price_source === 'state' ? "the state's middle price" : 'the county price';
  const returns = !s.money && s.ret >= 0.0595 ? 'just under 6% a year' : showReturn(s.ret);
  return [
    {
      question: 'Is there a childcare shortage?', answer: yesNo(s.short),
      detail: `${number(s.kids)} children under 6 and ${s.spaces ? number(s.spaces) : 'no'} licensed spaces within ${circle} miles.${ratio} `
        + 'We say yes above 3 for each space, if at least 500 children live there.'
        + (s.patchy ? ' But the national list of centers looks incomplete here, so the shortage may be smaller than this.' : ''),
    },
    {
      question: 'Can families fill it?', answer: known ? yesNo(s.fill) : NO_PRICE,
      detail: known
        ? `About ${number(s.able)} of those children have families who can afford ${from}. Take away the licensed spaces already there and ${left > 0 ? `${number(left)} are left` : 'none are left'}. We need 375.`
        : 'This state does not publish childcare prices, so we cannot tell who could afford it.',
    },
    {
      question: 'Could the money work?', answer: known ? yesNo(s.money) : NO_PRICE,
      detail: known
        ? `With childcare at $${number(s.tuition)} a year, our sample school returns ${returns}. We need 6%.`
        : 'Without a local price we cannot work out the rent.',
    },
    {
      question: 'Is it a candidate on paper?', answer: yesNo(s.cand),
      detail: s.cand ? `It was listed as closed in ${s.closed}, and no school was operating there in 2024.`
        : s.closed < 2020 ? `It was listed as closed in ${s.closed}, before 2020. We only count newer closures.`
          : `It was listed as closed in ${s.closed}, but a school was operating there in 2024.`,
    },
  ];
}

const plain = text => text.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();

function fromList(text, cities) {
  const words = ` ${plain(text)} `;
  const state = (text.match(/\b([A-Za-z]{2})\s*(?:\d{5}(?:-\d{4})?)?\s*$/) || [])[1]?.toUpperCase();
  const states = new Set(cities.map(c => c[1]));
  const found = cities
    .filter(([city, st]) => words.includes(` ${plain(city)} `) && (!states.has(state) || state === st))
    .sort((a, b) => b[0].length - a[0].length)[0];
  return found && { lat: found[2], lon: found[3], name: `${found[0]}, ${found[1]}` };
}

export async function findPlace(text, fetcher, cities = CITIES) {
  text = text.trim();
  if (!text) return { error: 'Type an address or a city first.' };
  try {
    const r = await fetcher('https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=us&q=' + encodeURIComponent(text));
    if (r.ok) {
      const [hit] = await r.json();
      if (hit) return { lat: +hit.lat, lon: +hit.lon, name: hit.display_name.split(',').slice(0, 3).map(s => s.trim()).join(', ') };
    }
  } catch { /* search is down: use the list below */ }
  return fromList(text, cities) || { error: "We couldn't find that place. Try a city and state." };
}

const CHECKS = {
  empty: ['Checked: empty when last reported', 'We looked it up, and a source says the building was empty.'],
  'in use': ['Checked: in use, so not available', 'We looked it up: the building is in use, so it is not available.'],
  sold: ['Checked: sold, so not available', 'We looked it up: the building was sold, so it is not available.'],
  'torn down': ['Checked: torn down, so not available', 'We looked it up: the building was torn down.'],
  unknown: ['Checked: we could not tell if it is empty', 'We looked it up and could not tell if the building is empty.'],
};

export function handCheck(site) {
  const [short, long] = CHECKS[site.check] ?? ['', 'We have not checked this building yet, so we do not know if it is empty.'];
  return { short, long };
}

export function checkedText(checks) {
  const n = status => checks[status] ?? 0, total = Object.values(checks).reduce((a, b) => a + b, 0);
  if (!total) return 'We have not checked whether any of these buildings are empty.';
  return `We looked up ${total} of them: ${n('in use') + n('sold') + n('torn down')} are already in use, sold or torn down, ${n('empty')} were empty, and we could not tell for ${n('unknown')}.`;
}
