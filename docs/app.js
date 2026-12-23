import { CITIES } from './cities.js';
import { answers, checkedText, findPlace, handCheck, leadText, nearest, priceText, tidyName } from './logic.js';
import { SAMPLE, showReturn, topPrice, yearlyIncome, yearlyReturn } from './model.js';

const $ = id => document.getElementById(id);
const number = n => Math.round(n).toLocaleString('en-US');
const dollars = n => `$${number(n)}`;
const GROUPS = {
  alone: 'Could stand on its own',
  partner: 'Needs a partner to share the cost',
  no_price: 'No childcare price here',
  none: 'Not a match',
};
const LEGEND = {
  alone: 'could stand on their own, on paper',
  partner: 'need a partner to share the cost',
  no_price: 'have no local childcare price',
};
// Fixed places, so a live demo works even with address search down.
const EXAMPLES = [
  { name: 'Cerritos, CA', lat: 33.8583, lon: -118.0648 },
  { name: 'Yonkers, NY', lat: 40.9312, lon: -73.8988 },
  { name: 'Portland, IN', lat: 40.4345, lon: -84.9778 },
];

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in node ? (node[k] = v) : node.setAttribute(k, v);
  node.append(...children);
  return node;
}
const mark = group => el('span', { className: `win mark ${group}`, ariaHidden: 'true' });

let sites = [], leads = [], byId = new Map(), summary, map, dots, pins, here, place = null;

// ---------- The building at the top ----------
function drawFacade() {
  const list = sites.filter(s => s.group !== 'none').sort((a, b) => a.lon - b.lon);
  const width = Math.min(document.documentElement.clientWidth, 1500) - 44;
  const rows = width < 560 ? 20 : width < 900 ? 10 : 7;
  const cols = Math.ceil((list.length + 6) / rows);
  const gap = width < 560 ? 4 : 5;
  const w = Math.max(6, Math.floor((width - gap * (cols - 1)) / cols));
  const facade = $('facade');
  facade.style.cssText = `--w:${w}px;--gap:${gap}px;grid-template-rows:repeat(${rows},auto)`;
  const middle = Math.floor(cols / 2);
  const door = el('span', { className: 'door' });
  door.style.gridArea = `${rows - 1} / ${middle} / span 2 / span 3`;
  facade.replaceChildren(door, ...list.map((s, i) => {
    const win = el('span', { className: `win ${s.group}` });
    win.dataset.id = s.id;
    win.style.setProperty('--i', i);
    return win;
  }));
}

function showTip(event) {
  const site = byId.get(event.target.dataset?.id), tip = $('tip');
  tip.hidden = !site;
  if (!site) return;
  tip.replaceChildren(el('b', {}, site.title), `${site.city}, ${site.state}`, el('br'), GROUPS[site.group]);
  tip.style.left = `${Math.min(event.clientX + 14, innerWidth - tip.offsetWidth - 8)}px`;
  tip.style.top = `${Math.min(event.clientY + 14, innerHeight - tip.offsetHeight - 8)}px`;
}

// ---------- Map ----------
function drawMap() {
  if (!window.L) { $('map').textContent = 'The map did not load. The list still works.'; return; }
  map = L.map('map', { scrollWheelZoom: false, preferCanvas: true }).setView([39, -96], 4);
  const esri = 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_';
  L.tileLayer(`${esri}Base/MapServer/tile/{z}/{y}/{x}`, { maxZoom: 16, attribution: 'Map: Esri, HERE, Garmin, OpenStreetMap contributors' }).addTo(map);
  L.tileLayer(`${esri}Reference/MapServer/tile/{z}/{y}/{x}`, { maxZoom: 16 }).addTo(map);
  dots = L.layerGroup();
  pins = L.layerGroup().addTo(map);
  for (const s of sites) {
    const point = s.group === 'none'
      ? L.circleMarker([s.lat, s.lon], { radius: 4, weight: 1, color: '#fff', fillColor: '#5d7488', fillOpacity: 1 })
      : L.marker([s.lat, s.lon], { keyboard: false, icon: L.divIcon({ className: '', iconSize: [13, 17], html: `<span class="win pin ${s.group}"></span>` }) });
    point.bindTooltip(() => el('span', {}, `${s.title}, ${s.city}`)).on('click', () => { location.hash = `school=${s.id}`; });
    point.addTo(s.group === 'none' ? dots : pins);
  }
}

// ---------- Buildings that may be available ----------
function leadRow(lead) {
  const { need, source } = leadText(lead);
  return el('li', {}, mark(lead.group), el('div', {},
    el('b', {}, lead.name),
    el('span', {}, `${lead.address}, ${lead.city}, ${lead.state}`),
    el('span', {}, `${GROUPS[lead.group]}, on paper. ${need} ${priceText(topPrice(lead.tuition))}`),
    el('span', {}, `${lead.note} `, el('a', { href: lead.link, ariaLabel: `${source}, for ${lead.name}` }, source))));
}

function drawLeads() {
  const rest = leads.filter(l => !l.first);
  $('lead-rows').replaceChildren(...leads.filter(l => l.first).map(leadRow));
  $('lead-more').replaceChildren(...rest.map(leadRow));
  $('lead-more-count').textContent = rest.length;
}

// ---------- Search ----------
function say(text, bad = false) {
  $('message').textContent = text;
  $('message').classList.toggle('bad', bad);
}

function showResults() {
  const all = $('show-all').checked;
  if (map) all ? dots.addTo(map) : dots.remove();
  if (!place) return;
  const found = nearest(all ? sites : sites.filter(s => s.group !== 'none'), place.lat, place.lon);
  $('find-title').textContent = `Closest to ${place.name}`;
  const far = found[0].miles > 25;
  $('find-note').textContent = far
    ? `Nothing within 25 miles. The closest one is ${number(found[0].miles)} miles away.`
    : 'The five closest closed schools, on paper. Pick one to see its answers.';
  $('results').replaceChildren(...found.map(s => el('li', {}, mark(s.group), el('div', {},
    el('a', { href: `#school=${s.id}` }, s.title),
    el('span', {}, `${s.city}, ${s.state}, ${s.miles < 10 ? s.miles.toFixed(1) : number(s.miles)} miles away`),
    el('span', {}, GROUPS[s.group]),
    handCheck(s).short && el('span', { className: 'checked' }, handCheck(s).short)))));
  if (!map) return;
  here?.remove();
  here = L.marker([place.lat, place.lon], { keyboard: false, interactive: false, icon: L.divIcon({ className: 'here', iconSize: [16, 16] }) }).addTo(map);
  map.fitBounds([[place.lat, place.lon], ...found.map(s => [s.lat, s.lon])], { padding: [40, 40], maxZoom: 13 });
}

function goTo(found) {
  place = found;
  say(`Showing schools near ${found.name}.`);
  showResults();
  $('find-title').focus({ preventScroll: true });
  $('find').scrollIntoView();
}

const fetchSoon = url => fetch(url, { signal: AbortSignal.timeout(6000), headers: { 'Accept-Language': 'en' } });

async function search(event) {
  event.preventDefault();
  say('Looking…');
  const button = event.target.querySelector('button');
  button.disabled = true;
  const towns = sites.map(s => [s.city, s.state, s.lat, s.lon]);
  const found = await findPlace($('place').value, fetchSoon, [...CITIES, ...towns]);
  button.disabled = false;
  found.error ? say(found.error, true) : goTo(found);
}

// ---------- One school ----------
const SLIDERS = [
  { key: 'buy', label: 'Purchase price', min: 0, max: 6e6, step: 5e4, show: dollars },
  { key: 'repair', label: 'Repairs, per square foot', min: 0, max: 150, step: 1, show: dollars },
  { key: 'full', label: 'How full the childcare center is', min: 0, max: 1, step: 0.01, show: v => `${Math.round(v * 100)}%` },
  { key: 'tuition', label: 'Tuition for one child, per year', min: 4000, max: 40000, step: 100, show: dollars },
  { key: 'other_rent', label: 'Rent from other tenants, per square foot a year', min: 0, max: 25, step: 0.5, show: v => `$${v.toFixed(2)}` },
];
function sampleSchool(site) {
  const start = { ...SAMPLE, tuition: Math.round(site.tuition ?? 15000) };
  const now = { ...start };
  let closed = false;

  const rooms = Array.from({ length: 40 }, (_, i) => el('span', { className: `room ${i % 10 < 2 || (i > 19 && i < 30 && i % 10 < 4) ? 'care' : ''}` }));
  const care = rooms.filter(r => r.classList.contains('care')), rest = rooms.filter(r => !r.classList.contains('care'));
  const plan = el('div', { className: 'plan', role: 'img' });
  for (let i = 0; i < 40; i += 10) {
    plan.append(el('div', { className: 'rooms' }, ...rooms.slice(i, i + 10)));
    if (i === 0 || i === 20) plan.append(el('div', { className: 'hall' }));
  }

  const big = el('span', { className: 'return' }), line = el('p'), who = el('p'), top = el('p');
  const outcome = el('div', { className: 'outcome', role: 'status' }, big, line, who, top);
  const toggle = el('button', { type: 'button', className: 'switch', role: 'switch' }, el('i', { ariaHidden: 'true' }), 'The childcare center closes for 12 months');

  const controls = SLIDERS.map(s => {
    const id = `slide-${s.key}`, out = el('output', { htmlFor: id });
    // Line the steps up with the local price, so it is not rounded.
    const min = s.key === 'tuition' ? s.min + start.tuition % s.step : s.min;
    const input = el('input', { type: 'range', id });
    Object.assign(input, { min, max: Math.max(s.max, start[s.key]), step: s.step });
    input.addEventListener('input', () => { now[s.key] = +input.value; update(); });
    return { ...s, input, out, node: el('div', { className: 'slider' }, el('label', { htmlFor: id }, s.label, out), input) };
  });

  function update() {
    const { tuition, ...changes } = now;
    const usual = yearlyIncome(tuition, changes), normal = yearlyReturn(tuition, changes);
    const full = closed ? 0 : now.full;
    const result = yearlyReturn(tuition, { ...changes, full });
    big.textContent = showReturn(result);
    line.textContent = closed
      ? `For that year, instead of ${showReturn(normal)}. The building loses ${dollars(usual.childcare)} of rent.`
      : result === null ? 'There is no cost to compare the rent with.'
        : `This is after running costs, with no borrowing. Our target is 6%.`;
    who.textContent = closed
      ? `The other tenants still pay ${dollars(usual.other)}.`
      : `The childcare center pays ${dollars(usual.childcare)} a year in rent. Other tenants pay ${dollars(usual.other)}.`;
    top.textContent = priceText(topPrice(tuition, { ...changes, full: now.full }), site.state);
    const careOn = Math.round(care.length * full), restOn = Math.round(rest.length * now.other_let);
    care.forEach((r, i) => r.classList.toggle('on', i < careOn));
    rest.forEach((r, i) => r.classList.toggle('on', i < restOn));
    plan.ariaLabel = `Floor plan of the sample school. ${careOn} of ${care.length} childcare rooms are in use, and ${restOn} of ${rest.length} other rooms are rented.`;
    toggle.setAttribute('aria-checked', closed);
    for (const c of controls) {
      c.input.value = now[c.key];
      c.out.textContent = c.show(now[c.key]);
      c.input.setAttribute('aria-valuetext', c.show(now[c.key]));
    }
  }
  toggle.addEventListener('click', () => { closed = !closed; update(); });
  const reset = el('button', { type: 'button', className: 'plain' }, 'Start over');
  reset.addEventListener('click', () => { Object.assign(now, start); closed = false; update(); });
  update();

  return el('section', { className: 'sample' },
    el('h2', {}, 'What a school like this could earn'),
    el('p', { className: 'warn' }, "This is a sample school, not this building's real accounts."),
    el('p', {}, `The sample is a 40,000 square foot school with room for 100 children. Setting up the childcare rooms costs $25,000 for each child. ${site.tuition == null ? 'We have no local price, so tuition starts at our sample of $15,000.' : 'Tuition starts at the local price.'}`),
    el('div', { className: 'sample-grid' },
      el('div', {}, plan,
        el('ul', { className: 'key' },
          el('li', {}, el('i', { style: 'background:var(--lamp)' }), 'Childcare rooms in use'),
          el('li', {}, el('i', { style: 'background:#8fb3d6' }), 'Clinics, after-school programs, small offices'),
          el('li', {}, el('i', { style: 'background:#fff' }), 'Empty')),
        toggle),
      el('div', {}, outcome, ...controls.map(c => c.node), reset)));
}

function showSchool(site) {
  const back = el('a', { href: place ? '#find' : '#' }, place ? `Back to schools near ${place.name}` : 'Back to all schools');
  const check = el('p', {}, handCheck(site).long);
  if (site.note) check.append(' ', site.note);
  if (/^https:\/\//.test(site.link ?? '')) check.append(' ', el('a', { href: site.link }, 'See the source'), '.');
  $('school').replaceChildren(back,
    el('h1', { tabIndex: -1 }, site.title),
    el('p', { className: 'lead' }, `${site.city}, ${site.state}. Listed as closed in ${site.closed}.`),
    el('p', { className: 'verdict' }, mark(site.group), site.group === 'no_price' ? 'Short of childcare, but no local price' : `${GROUPS[site.group]}, on paper`),
    check,
    el('ul', { className: 'answers' }, ...answers(site).map(a => el('li', {},
      el('h2', {}, a.question), el('p', { className: 'answer' }, a.answer), el('p', {}, a.detail)))),
    sampleSchool(site));
}

// ---------- Results for the whole country ----------
function drawCountry() {
  const { groups, children_near: near, candidates, changes, portland: p } = summary;
  const total = groups.alone + groups.partner + groups.no_price;
  const millions = n => `${(n / 1e6).toFixed(1)} million`;
  $('hero-count').textContent = number(total);
  $('facade').ariaLabel = `A drawing of a school with ${total} windows, one for each closed school in a childcare shortage area. ${groups.alone} are lit, ${groups.partner} are half lit and ${groups.no_price} have no price.`;
  $('legend').replaceChildren(...['alone', 'partner', 'no_price'].map(g => el('li', {}, mark(g), el('b', {}, number(groups[g])), ` ${LEGEND[g]}`)));
  $('country-lead').textContent = `${number(candidates)} regular public schools closed between 2020 and 2024 and had no school operating there afterward. ${total} of them are in places short of childcare, and ${millions(near.all_shortage_candidates)} children under 6 live within 5 miles.`;
  $('ca-alone').textContent = `${sites.filter(s => s.group === 'alone' && s.state === 'CA').length} of the ${groups.alone}`;
  $('group-rows').replaceChildren(...['alone', 'partner', 'no_price'].map(g => el('tr', {},
    el('th', { scope: 'row' }, mark(g), GROUPS[g]), el('td', { className: 'num' }, number(groups[g])), el('td', { className: 'num' }, number(near[g])))));
  const most = Math.max(...Object.values(changes));
  $('change-rows').replaceChildren(...Object.entries(changes).map(([name, n]) => {
    const bar = el('span', { className: 'bar', ariaHidden: 'true' });
    bar.style.width = `${n / most * 80}%`;
    return el('tr', { className: name === 'As planned' ? 'planned' : '' }, el('th', { scope: 'row' }, name), el('td', {}, bar, number(n)));
  }));
  $('portland').replaceChildren(
    'A closed school in Portland, Indiana was turned into a childcare center with room for about 160 children. ',
    el('a', { href: 'https://www.wvxu.org/2026-01-08/a-4-million-child-care-center-sits-empty-in-rural-indiana-heres-why' }, 'About 30 were enrolled'),
    `, because families could not afford it. Our second question ${p.says_no ? 'says no there, which matches' : 'says yes there, which is wrong'}. It was close: we count ${number(p.able - p.spaces)} children where 375 are needed. The same question says yes for ${Math.round(p.yes_share_elsewhere * 100)}% of schools in shortage areas, so it does not turn everything down.`);
  $('conversion-rows').replaceChildren(...summary.conversions.map(c => el('tr', {}, el('th', { scope: 'row' }, c.place),
    el('td', { className: 'num' }, `$${c.cost / 1e6} million`), el('td', { className: 'num' }, number(c.children)), el('td', { className: 'num' }, showReturn(c.ret)))));
  $('unknown-sizes').textContent = `${Math.round(summary.center_sizes_unknown * 100)}%`;
  $('patchy').textContent = summary.patchy;
  $('hero-checked').textContent = checkedText(summary.checks);
}

// ---------- Moving between the two views ----------
function route() {
  const id = decodeURIComponent(location.hash).match(/^#school=(\w+)$/)?.[1], site = byId.get(id);
  $('tip').hidden = true;
  $('home').hidden = !!site;
  $('school').hidden = !site;
  document.title = site ? `${site.title}, Second Bell` : 'Second Bell';
  if (site) {
    showSchool(site);
    scrollTo(0, 0);
    $('school').querySelector('h1').focus({ preventScroll: true });
  } else {
    map?.invalidateSize();
    if (place) showResults();
    const target = location.hash.length > 1 && $(location.hash.slice(1));
    if (target) target.scrollIntoView(); else if (id) say('That school is not on our list.', true);
  }
}

async function start() {
  try {
    [sites, summary, leads] = await Promise.all(['data/sites.json', 'data/summary.json', 'data/leads.json'].map(async f => {
      const r = await fetch(f);
      if (!r.ok) throw new Error(`${f}: ${r.status}`);
      return r.json();
    }));
  } catch (error) {
    console.error(error);
    say('The list of schools did not load. Check your connection and reload the page.', true);
    return;
  }
  for (const s of sites) { s.title = tidyName(s.name); s.city = tidyName(s.city); }
  byId = new Map(sites.map(s => [s.id, s]));
  drawLeads();
  drawCountry();
  drawFacade();
  setTimeout(() => $('facade').classList.add('done'), 2500); // light up once, not on every visit
  drawMap();
  $('examples').append(...EXAMPLES.flatMap((e, i) => {
    const b = el('button', { type: 'button', className: 'link' }, e.name);
    b.addEventListener('click', () => { $('place').value = e.name; goTo(e); });
    return i ? [i === EXAMPLES.length - 1 ? ' or ' : ', ', b] : [b];
  }));
  // The address after # picks the view, so the skip link must not change it.
  document.querySelector('.skip').addEventListener('click', e => { e.preventDefault(); $('main').focus(); });
  $('search').addEventListener('submit', search);
  $('show-all').addEventListener('change', showResults);
  $('facade').addEventListener('mousemove', showTip);
  $('facade').addEventListener('mouseleave', () => { $('tip').hidden = true; });
  $('facade').addEventListener('click', e => { if (e.target.dataset.id) location.hash = `school=${e.target.dataset.id}`; });
  let width = innerWidth;
  addEventListener('resize', () => { if (innerWidth !== width) { width = innerWidth; drawFacade(); } });
  addEventListener('hashchange', route);
  route();
}

start();
