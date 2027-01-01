window.showGuild = () => { // Rating chart, drawn from the war log table on the page.
const DAY = 864e5, box = document.getElementById('chart'), NS = 'http://www.w3.org/2000/svg';
const pts = [...document.querySelectorAll('#log tbody tr')].reverse().map(r => ({
  t: Date.parse(r.dataset.d), elo: +r.dataset.e, res: r.dataset.r, date: r.cells[0].textContent, opp: r.cells[1].textContent }));
const s = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; };
const N = pts.length, fmt = n => n.toLocaleString('en-US');
let a = 0, b = N - 1, strip, info, buttons = []; // the wars in view, first and last
const since = days => Math.max(0, Math.min(N - 2, pts.findIndex(p => p.t >= pts[N - 1].t - days * DAY)));
const joined = i => pts[i] && pts[i + 1] && pts[i + 1].t - pts[i].t < 60 * DAY; // no line across a break of 60 days or more
const path = (from, to, X, Y) => { let d = ''; for (let i = from; i <= to; i++) d += (i > from && joined(i - 1) ? 'L' : 'M') + X(pts[i].t).toFixed(1) + ' ' + Y(pts[i].elo).toFixed(1); return d; };
// Evenly spaced date labels: calendar months, or weeks when only a few are in view.
function ticks(t0, t1, room) {
  if (t1 === t0) return [[t0, pts[a].date]];
  const fits = ms => ms / (t1 - t0) * room >= 52, name = (t, o) => new Date(t).toLocaleDateString('en-US', { timeZone: 'UTC', ...o }), out = [];
  if (t1 - t0 < 80 * DAY) {
    const k = [7, 14, 28].find(k => fits(k * DAY)) || 28;
    for (let t = t1; t >= t0; t -= k * DAY) out.push([t, name(t, { month: 'short', day: 'numeric' })]);
    return out;
  }
  const k = [1, 2, 3, 6, 12].find(k => fits(k * 28 * DAY)) || 24, d = new Date(t0);
  for (let m = Math.ceil((d.getUTCFullYear() * 12 + d.getUTCMonth() + (d.getUTCDate() > 1)) / k) * k; ; m += k) {
    const t = Date.UTC(Math.floor(m / 12), m % 12);
    if (t > t1) return out;
    out.push([t, name(t, { month: 'short', ...(!out.length || m % 12 === 0 ? { year: 'numeric' } : {}) })]);
  }
}
function draw() {
  if (!box.isConnected || !box.clientWidth) return;
  const W = box.clientWidth - 20, H = box.clientHeight - 20, seen = pts.slice(a, b + 1), v = seen.map(p => p.elo), many = seen.length > 60;
  const pad = 20, unit = Math.max(...v) - Math.min(...v) < 160 ? 50 : 100;
  const lo = Math.floor((Math.min(...v) - pad) / unit) * unit, hi = Math.ceil((Math.max(...v) + pad) / unit) * unit;
  const t0 = seen[0].t, t1 = seen.at(-1).t, X = t => t1 === t0 ? W / 2 : 62 + (t - t0) / (t1 - t0) * (W - 78), Y = e => H - 28 - (e - lo) / (hi - lo) * (H - 44);
  const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `Rating from ${v[0]} to ${v.at(-1)} over ${v.length} wars` });
  const step = unit * Math.ceil((hi - lo) / unit / 4);
  for (let g = lo; g <= hi; g += step) svg.append(s('line', { x1: 46, x2: W, y1: Y(g), y2: Y(g), class: 'grid' }), s('text', { x: 40, y: Y(g) + 4, 'text-anchor': 'end' }, fmt(g)));
  for (const [t, text] of ticks(t0, t1, W - 78)) {
    const x = X(t);
    svg.append(s('line', { x1: x, x2: x, y1: H - 28, y2: H - 22, class: 'grid' }), s('text', { x: Math.min(x, W - 30), y: H - 6, 'text-anchor': 'middle' }, text));
  }
  svg.append(s('path', { d: path(a, b, X, Y), class: 'line' }));
  // Dots shrink as wars get closer together; each keeps a larger invisible circle to point at.
  const gap = (W - 78) / seen.length, R = Math.max(1.75, Math.min(4, gap * .22));
  svg.style.setProperty('--w', Math.max(1.25, Math.min(2, R * .55)));
  seen.forEach((p, n) => {
    const i = a + n, lone = !(n && joined(i - 1)) && !(i < b && joined(i));
    const at = { cx: X(p.t), cy: Y(p.elo) }, hit = s('circle', { ...at, r: Math.max(6, Math.min(12, gap / 2)), class: 'hit' });
    const c = s('circle', { ...at, r: R, class: 'dot ' + p.res + (many ? ' many' : '') + (lone ? ' lone' : '') });
    hit.setAttribute('data-tip', `${p.date}: ${{ W: 'won', L: 'lost', T: 'tied' }[p.res]} vs ${p.opp}, rating ${p.elo}`); svg.append(hit, c);
  });
  box.replaceChildren(svg);
  if (strip) overview();
  list();
}
// The strip under the chart shows the whole history; its window picks the wars in the chart.
let SX, SW;
function overview() {
  const H = strip.clientHeight, v = pts.map(p => p.elo), lo = Math.min(...v), hi = Math.max(...v) + 1;
  SW = strip.clientWidth; SX = t => 14 + (t - pts[0].t) / (pts[N - 1].t - pts[0].t) * (SW - 28);
  const x0 = SX(pts[a].t), x1 = SX(pts[b].t);
  const svg = strip.firstChild; svg.setAttribute('viewBox', `0 0 ${SW} ${H}`);
  svg.replaceChildren(s('rect', { x: x0, y: 0, width: x1 - x0, height: H, class: 'win' }), s('path', { d: path(0, N - 1, SX, e => H - 8 - (e - lo) / (hi - lo) * (H - 16)), class: 'line' }));
  [[x0, a, 'First'], [x1, b, 'Last']].forEach(([x, i], k) => {
    const h = strip.children[k + 1]; h.style.left = x + 'px';
    for (const [n, val] of [['valuemin', k ? a + 1 : 0], ['valuemax', k ? N - 1 : b - 1], ['valuenow', i], ['valuetext', pts[i].date]]) h.setAttribute('aria-' + n, val);
  });
  info.textContent = `${pts[a].date} to ${pts[b].date}, ${b - a + 1} wars`;
  buttons.forEach(([el, days]) => el.setAttribute('aria-pressed', b === N - 1 && a === (days ? since(days) : 0)));
}
// A button under a long table that shows all of it or only the start. It stays where it was clicked when the table shrinks.
function expander(toggle) {
  const d = document.createElement('div'), q = document.createElement('button'); d.className = 'pager'; q.type = 'button'; d.append(q);
  const label = (open, n, what) => { q.textContent = open ? `Show fewer ${what}` : `Show all ${n} ${what}`; q.setAttribute('aria-expanded', open); };
  q.addEventListener('click', () => {
    const y = q.getBoundingClientRect().top, open = q.getAttribute('aria-expanded') !== 'true'; toggle(open);
    if (!open) scrollBy({ top: q.getBoundingClientRect().top - y, behavior: 'instant' });
  });
  return [d, label];
}
// The war log lists the wars in the chart: the newest 30 first, the rest on request (all rows are in the page either way).
const rows = [...document.querySelectorAll('#log tbody tr')], SHOW = 30, tally = (ps, r) => ps.filter(p => p.res === r).length;
let all = false;
const [more, moreLabel] = expander(open => { all = open; list(); }), about = document.createElement('p'); about.className = 'mute';
document.querySelector('#log').parentElement.after(more);
function list() {
  const n = b - a + 1, cut = all || n <= SHOW + 10 ? n : SHOW, seen = pts.slice(a, b + 1);
  rows.forEach((r, k) => { const i = N - 1 - k; r.hidden = i > b || i <= b - cut; });
  more.hidden = n <= SHOW + 10; moreLabel(all, n, 'wars');
  about.textContent = `${pts[a].date} to ${pts[b].date}: ${tally(seen, 'W')} won, ${tally(seen, 'L')} lost. Follows the dates picked on the chart.`;
}
// Head to head: every opponent in the whole log, most frequent first.
{
  const met = new Map();
  rows.forEach((r, k) => {
    const a = r.cells[1].querySelector('a'), o = met.get(a.href) || { a, W: 0, L: 0, T: 0, last: r.cells[0].textContent, k };
    o[r.dataset.r]++; met.set(a.href, o);
  });
  const sec = document.createElement('section'), pair = document.createElement('div'), h2 = document.createElement('h2'), foot = document.createElement('p');
  h2.textContent = 'Head to Head'; pair.className = 'pair'; foot.className = 'note';
  foot.textContent = `Every war in the log since ${pts[0].date}, whatever dates the chart shows. Most frequent first.`;
  for (const [res, other, title] of [['W', 'L', 'Guilds They Beat'], ['L', 'W', 'Guilds They Lost To']]) {
    const os = [...met.values()].filter(o => o[res]).sort((x, y) => y[res] - x[res] || x[other] - y[other] || x.k - y.k);
    const div = document.createElement('div');
    div.innerHTML = `<h3>${title} <span class="mute">${os.length}</span></h3>` + (os.length ? '<div class="scroll"><table class="t-h2h"><thead><tr><th class="l nm">Guild</th><th>Won</th><th>Lost</th><th>Last Met</th></tr></thead><tbody></tbody></table></div>' : '<p class="mute">None in this log.</p>');
    os.forEach((o, i) => {
      const tr = div.querySelector('tbody').insertRow(), nm = tr.insertCell(); nm.className = 'l nm'; nm.append(o.a.cloneNode(true));
      for (const v of [o.W, o.L, o.last]) tr.insertCell().textContent = v;
      tr.hidden = os.length > 13 && i >= 10;
    });
    if (os.length > 13) {
      const [d, label] = expander(open => { div.querySelectorAll('tbody tr').forEach((r, i) => { r.hidden = !open && i >= 10; }); label(open, os.length, 'guilds'); });
      label(false, os.length, 'guilds'); div.append(d);
    }
    pair.append(div);
  }
  sec.append(h2, pair, foot); document.querySelector('.near').closest('section').after(sec);
}
// Links to the sections, in a bar that stays at the top of the window.
{
  const head = box.closest('section').previousElementSibling, toc = document.createElement('div'), links = [];
  const SHORT = { 'Rating After Each War': 'Rating', 'Ranked Guilds Closest in Join': 'Closest Guilds' };
  toc.className = 'toc'; toc.setAttribute('role', 'navigation'); toc.setAttribute('aria-label', 'On this page');
  const add = (to, id, text, label) => {
    const l = document.createElement('a'); to.id = id; l.href = '#' + id; l.textContent = text; if (label) l.setAttribute('aria-label', label);
    if (window.GUILDS) l.addEventListener('click', e => { e.preventDefault(); to.scrollIntoView(); }); // the one-page version keeps its #name for the guild
    links.push([l, to]); toc.append(l);
  };
  add(head, 'top', '↑', 'Top of the page');
  for (const h of head.parentElement.querySelectorAll('section > h2')) { const text = SHORT[h.textContent] || h.textContent; add(h.parentElement, text.toLowerCase().replaceAll(' ', '-'), text); }
  head.after(toc);
  const spy = () => {
    if (!toc.isConnected) return removeEventListener('scroll', spy);
    const end = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
    const on = end && scrollY ? links.at(-1) : links.filter(([, to]) => to.getBoundingClientRect().top < 120).pop() || links[0];
    links.forEach(l => l[0].toggleAttribute('aria-current', l === on && l !== links[0]));
  };
  addEventListener('scroll', spy, { passive: true });
  const at = !window.GUILDS && links.find(([l]) => l.hash === location.hash); if (at) requestAnimationFrame(() => at[1].scrollIntoView());
}
function view(x, y) { a = Math.max(0, Math.min(x, N - 2)); b = Math.min(N - 1, Math.max(y, a + 1)); draw(); }
if (N > 12 && pts[N - 1].t - pts[0].t > 100 * DAY) {
  const el = (tag, cls, attrs = {}) => { const e = document.createElement(tag); e.className = cls; for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  const bar = el('div', 'range', { role: 'group', 'aria-label': 'Time shown' }); info = el('span', 'mute');
  for (const [text, days] of [['3 Months', 91], ['6 Months', 183], ['1 Year', 365], ['All', 0]]) {
    if (days && pts[N - 1].t - pts[0].t <= days * DAY) continue;
    const q = el('button', '', { type: 'button' }); q.textContent = text; q.addEventListener('click', () => view(days ? since(days) : 0, N - 1));
    buttons.push([q, days]); bar.append(q);
  }
  bar.append(info); box.before(bar);
  strip = el('div', 'strip'); strip.append(s('svg', { 'aria-hidden': 'true' }));
  ['First war shown', 'Last war shown'].forEach((name, k) => {
    const h = el('div', 'grip', { role: 'slider', tabindex: 0, 'aria-label': name });
    h.addEventListener('keydown', e => {
      const by = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -10, PageUp: 10, Home: -N, End: N }[e.key];
      if (!by) return; e.preventDefault();
      k ? view(a, Math.max(a + 1, b + by)) : view(Math.min(b - 1, a + by), b);
    });
    strip.append(h);
  });
  const near = x => { let best = 0; pts.forEach((p, i) => { if (Math.abs(SX(p.t) - x) < Math.abs(SX(pts[best].t) - x)) best = i; }); return best; };
  let drag;
  strip.addEventListener('pointerdown', e => {
    if (e.button) return;
    const x = e.clientX - strip.getBoundingClientRect().left, x0 = SX(pts[a].t), x1 = SX(pts[b].t), d0 = Math.abs(x - x0), d1 = Math.abs(x - x1);
    const mode = Math.min(d0, d1) < 16 && !(x > x0 + 6 && x < x1 - 6 && x1 - x0 < 40) ? (d0 < d1 ? 'a' : 'b') : 'move';
    drag = { mode, x, x0, x1 };
    if (mode === 'move' && (x < x0 || x > x1)) { drag.x = (x0 + x1) / 2; slide(x); }
    strip.setPointerCapture(e.pointerId); e.preventDefault();
  });
  function slide(x) {
    if (drag.mode === 'a') return view(Math.min(near(x), b - 1), b);
    if (drag.mode === 'b') return view(a, Math.max(near(x), a + 1));
    const by = Math.max(14 - drag.x0, Math.min(SW - 14 - drag.x1, x - drag.x)); view(near(drag.x0 + by), near(drag.x1 + by));
  }
  strip.addEventListener('pointermove', e => { if (drag) slide(e.clientX - strip.getBoundingClientRect().left); });
  for (const n of ['pointerup', 'pointercancel']) strip.addEventListener(n, () => { drag = null; });
  box.after(strip);
  const note = strip.nextElementSibling; note.textContent += ' Drag the strip under the chart, or its ends, to change the dates.';
  a = since(183); document.querySelector('#log').parentElement.before(about);
}
const ro = new ResizeObserver(draw); ro.observe(box);
};
if (document.getElementById('log')) showGuild();
