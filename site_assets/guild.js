window.showGuild = () => { // Elo chart, drawn from the war log table on the page.
const DAY = 864e5, box = document.getElementById('chart'), NS = 'http://www.w3.org/2000/svg';
const pts = [...document.querySelectorAll('#log tbody tr')].reverse().map(r => ({
  t: Date.parse(r.dataset.d), elo: +r.dataset.e, res: r.dataset.r, date: r.cells[0].textContent, opp: r.cells[1].textContent }));
const s = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; };
function draw() {
  if (!box.isConnected || !box.clientWidth) return;
  const W = box.clientWidth - 20, H = box.clientHeight - 20, v = pts.map(p => p.elo);
  const lo = Math.floor((Math.min(...v) - 40) / 100) * 100, hi = Math.ceil((Math.max(...v) + 40) / 100) * 100;
  const t0 = pts[0].t, t1 = pts.at(-1).t, X = p => t1 === t0 ? W / 2 : 62 + (p.t - t0) / (t1 - t0) * (W - 98), Y = e => H - 28 - (e - lo) / (hi - lo) * (H - 44);
  const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `Elo from ${v[0]} to ${v.at(-1)} over ${v.length} wars` });
  const step = Math.max(100, Math.ceil((hi - lo) / 400) * 100);
  for (let g = lo; g <= hi; g += step) svg.append(s('line', { x1: 46, x2: W, y1: Y(g), y2: Y(g), class: 'grid' }), s('text', { x: 40, y: Y(g) + 4, 'text-anchor': 'end' }, g.toLocaleString('en-US')));
  const long = t1 - t0 > 300 * DAY, label = d => long ? d.replace(/ \d+,/, '') : d.split(',')[0];
  let last = -99;
  pts.forEach((p, i) => { const end = i === pts.length - 1; if (X(p) - last > 64 && (end || X(pts.at(-1)) - X(p) > 64)) { svg.append(s('text', { x: X(p), y: H - 6, 'text-anchor': 'middle' }, label(p.date))); last = X(p); } });
  svg.append(s('path', { d: pts.map((p, i) => (i && p.t - pts[i - 1].t < 60 * DAY ? 'L' : 'M') + X(p) + ' ' + Y(p.elo)).join(''), class: 'line' }));
  pts.forEach(p => { const c = s('circle', { cx: X(p), cy: Y(p.elo), r: pts.length > 150 ? 2.5 : pts.length > 60 ? 3.5 : 5.5, class: 'dot ' + p.res }); c.append(s('title', {}, `${p.date}: ${{ W: 'won', L: 'lost', T: 'tied' }[p.res]} vs ${p.opp}, Elo ${p.elo}`)); svg.append(c); });
  box.replaceChildren(svg);
}
const ro = new ResizeObserver(draw); ro.observe(box);
// Long logs: show the newest wars first, the rest on request (all rows are in the page either way).
const rows = [...document.querySelectorAll('#log tbody tr')], SHOW = 30;
if (rows.length > SHOW + 10) {
  rows.slice(SHOW).forEach(r => r.hidden = true);
  const div = document.createElement('div'), b = document.createElement('button');
  div.className = 'pager'; b.textContent = `Show all ${rows.length} wars`;
  b.addEventListener('click', () => { rows.forEach(r => r.hidden = false); div.remove(); });
  div.append(b); document.querySelector('#log').parentElement.after(div);
}
};
if (document.getElementById('log')) showGuild();
