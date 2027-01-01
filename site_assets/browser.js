{
const $ = id => document.getElementById(id), fmt = n => n == null ? '–' : n.toLocaleString('en-US');
const KEYS = ['rank', 'id', 'name', 'elo', 'perf', 'join', 'w10', 'n10', 'upsets', 'wars', 'last', 'res'];
const ROWS = window.GUILDS.map(r => Object.fromEntries(KEYS.map((k, i) => [k, r[i]])));
// [key, heading, first click sorts high to low, cell text]
const COLS = [['rank', 'Rank', false, g => fmt(g.rank)], ['name', 'Guild', false, null], ['elo', 'Rating', true, g => fmt(g.elo)],
  ['perf', 'Perf+', true, g => fmt(g.perf)], ['join', 'Median Join', true, g => g.join.toFixed(1) + 'M'],
  ['w10', 'Last 10', true, null], ['upsets', 'Upset Wins', true, g => g.upsets], ['wars', 'Wars', true, g => g.wars]];
const FIELDS = ['q', 'jmin', 'jmax', 'emin', 'emax', 'show'], PER = 100;
let sort = 'rank', desc = false, page = 0;

// Filters live in the address, so a filtered view can be shared.
const url = new URLSearchParams(location.search);
FIELDS.forEach(f => { if (url.has(f)) $(f).value = url.get(f); });
if (COLS.some(c => c[0] === url.get('sort'))) { sort = url.get('sort'); desc = url.get('desc') === '1'; }
if (!$('show').value) $('show').value = 'ranked';

function remember() {
  if (window.guildHref) return; // one-page version: the address only carries #views
  const p = new URLSearchParams();
  FIELDS.forEach(f => { const v = $(f).value; if (v && !(f === 'show' && v === 'ranked')) p.set(f, v); });
  if (sort !== 'rank' || desc) { p.set('sort', sort); if (desc) p.set('desc', '1'); }
  try { history.replaceState(null, '', String(p) ? '?' + p : location.pathname); } catch { /* opened from a folder */ }
}
function draw() {
  const q = $('q').value.trim().toLowerCase(), lim = f => $(f).value === '' ? null : +$(f).value;
  const [a, b, c, d] = ['jmin', 'jmax', 'emin', 'emax'].map(lim), all = $('show').value === 'all';
  const r = ROWS.filter(g => (all || g.rank != null) && (!q || g.name.toLowerCase().includes(q))
    && (a == null || g.join >= a) && (b == null || g.join <= b) && (c == null || g.elo >= c) && (d == null || g.elo <= d));
  const v = g => sort === 'w10' ? g.w10 / g.n10 : g[sort];
  r.sort((x, y) => {
    const i = v(x), j = v(y);
    if (i == null || j == null) return (i == null) - (j == null) || y.elo - x.elo; // blanks last either way
    return (sort === 'name' ? i.localeCompare(j) : i - j) * (desc ? -1 : 1) || y.elo - x.elo;
  });
  const pages = Math.max(1, Math.ceil(r.length / PER)); page = Math.min(page, pages - 1);
  $('rows').replaceChildren(...r.slice(page * PER, page * PER + PER).map(g => {
    const tr = document.createElement('tr');
    COLS.forEach(([k, , , text]) => {
      const td = document.createElement('td');
      if (k === 'name') { td.className = 'l nm'; const l = document.createElement('a'); l.href = window.guildHref ? guildHref(g.id) : `g/${g.id}.html`; l.textContent = g.name; td.append(l); }
      else if (k === 'w10') { // dots, oldest first: filled = won, hollow = lost
        const s = document.createElement('span'); s.className = 'dots'; s.setAttribute('role', 'img');
        s.setAttribute('aria-label', `${g.w10} of last ${g.n10} won`); s.dataset.tip = `${g.w10} of last ${g.n10} won, newest on the right`;
        for (const r of g.res) { const i = document.createElement('i'); i.className = r; s.append(i); }
        td.className = 'l'; td.append(s);
      } else td.textContent = text(g);
      tr.append(td);
    });
    return tr;
  }));
  const had = $('head').contains(document.activeElement);
  $('head').replaceChildren(...COLS.map(([k, h, high]) => {
    const th = document.createElement('th'), btn = document.createElement('button');
    if (k === 'name') th.className = 'l nm'; else if (k === 'w10') th.className = 'l';
    btn.type = 'button'; btn.textContent = h + (k === sort ? (desc ? ' ↓' : ' ↑') : '');
    if (k === sort) th.setAttribute('aria-sort', desc ? 'descending' : 'ascending');
    btn.onclick = () => { if (sort === k) desc = !desc; else { sort = k; desc = high; } page = 0; draw(); };
    th.append(btn); return th;
  }));
  if (had) $('head').querySelector('[aria-sort] button').focus();
  $('count').textContent = r.length ? `${fmt(r.length)} guild${r.length === 1 ? '' : 's'}` : 'No guilds match. Try a wider range, or show all guilds.';
  $('page').textContent = `Page ${page + 1} of ${pages}`;
  $('prev').disabled = page === 0; $('next').disabled = page >= pages - 1;
  remember();
}
FIELDS.forEach(f => $(f).addEventListener('input', () => { page = 0; draw(); }));
$('reset').onclick = () => { FIELDS.forEach(f => { $(f).value = f === 'show' ? 'ranked' : ''; }); sort = 'rank'; desc = false; page = 0; draw(); };
$('prev').onclick = () => { page--; draw(); };
$('next').onclick = () => { page++; draw(); };
draw();
}
