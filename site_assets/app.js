{ // One-page version of the site (twc site --one-page): home, browser and guild views, chosen by the #name in the address.
const G = window.GUILDS, META = window.META, at = new Map(G.map((g, i) => [g[1], i]));
const enc = id => id.replace(/[-_]/g, c => c === '-' ? '-0' : '-1'), dec = s => s.replace(/-([01])/g, (_, c) => c === '0' ? '-' : '_');
window.guildHref = id => '#g-' + enc(id);
const VIEWS = ['home', 'guilds', 'guild'], main = document.getElementById('guild'), shards = {};
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), num = n => n == null ? '–' : n.toLocaleString('en-US');
const pct = p => p == null ? '–' : (p < .005 ? '&lt;1' : p > .995 ? '&gt;99' : Math.round(p * 100)) + '%', M = x => x.toFixed(1) + 'M';
const clear = (n, yes) => yes ? `<span class="fc" data-tip="Full Clear" tabindex="0">${num(n)}<span class="sr"> (full clear)</span></span>` : num(n);
const score = x => x[10] == null ? '–' : clear(x[10], x[12] & 1) + '–' + clear(x[11], x[12] & 2);
const topShare = r => { const p = 100 * r / META.ranked; return `Top ${p <= 1 ? Math.ceil(p * 10 - 1e-9) / 10 : Math.ceil(p - 1e-9)}%`; };
const day = d => new Date(d + 'T00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric' });
const link = g => `<a href="${guildHref(g[1])}">${esc(g[2])}</a>`, WORD = { W: 'Won', L: 'Lost', T: 'Tied' };
const load = i => { const k = i % META.shards; return shards[k] ??= fetch(`logs/${k}.json`).then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).catch(e => { delete shards[k]; throw e; }); };
// g: rank, id, name, elo, perf, join, won of last 10, last 10, upsets, wars, last war
// log row, newest first: date, opponent, result, elo then, opponent elo then, elo chance, elo after, join, opponent join, roster chance, score, opponent score, full clear (1 own, 2 opponent, 3 both)
function page(g, log) {
  const peak = log.reduce((a, b) => b[6] >= a[6] ? b : a), n = r => log.filter(x => x[2] === r).length, first = log.at(-1)[0];
  const stats = [[g[0] ? '#' + num(g[0]) : 'Unranked', g[0] ? `${topShare(g[0])} of ${num(META.ranked)}` : 'see Home for the rule'], [num(g[3]), 'rating now'],
    [num(peak[6]), 'highest, ' + day(peak[0])], [num(g[4]), 'Perf+'], [M(g[5]), 'median join'], [`${n('W')}–${n('L')}`, 'since ' + day(first)]];
  const near = G.filter(p => p[0] && p !== g).sort((a, b) => Math.abs(a[5] - g[5]) - Math.abs(b[5] - g[5]) || (a[1] < b[1] ? -1 : 1)).slice(0, 6).sort((a, b) => b[3] - a[3]);
  return `<header><h1>${esc(g[2])}</h1><div class="stats">${stats.map(([v, k]) => `<div><b>${v}</b><span>${k}</span></div>`).join('')}</div></header>
<section><h2>Rating After Each War</h2><div id="chart"></div><p class="note">Hollow dots are losses. Point at the line to see each war.</p></section>
<section><h2>War Log</h2><div class="scroll"><table id="log" class="t-log"><thead><tr><th class="l">War</th><th class="l nm">Opponent</th><th>Result</th><th>Score</th><th>Rating Before</th><th>Opp. Rating Before</th><th>Win Chance by Rating</th><th>Join</th><th>Opp. Join</th><th>Win Chance by GP</th></tr></thead><tbody>
${log.map(x => `<tr data-d="${x[0]}" data-e="${x[6]}" data-r="${x[2]}"><td class="l">${day(x[0])}</td><td class="l nm">${link(G[x[1]])}</td><td class="res ${x[2]}">${WORD[x[2]]}</td><td>${score(x)}</td><td>${num(x[3])}</td><td>${num(x[4])}</td><td>${pct(x[5])}</td><td>${M(x[7])}</td><td>${M(x[8])}</td><td>${pct(x[9])}</td></tr>`).join('')}
</tbody></table></div><p class="note">A colored score is a full clear, marked only when we are sure, from Dec 16, 2026 on.<span class="wider w-log"> A wider screen shows more columns.</span>${first < META.full_from ? ` Some wars before ${day(META.full_from)} are missing, because older records cover only some guilds.` : ''}</p></section>
<section><h2>Ranked Guilds Closest in Join</h2><ul class="near">${near.map(p => `<li>${link(p)} <span class="mute">${M(p[5])}, rating ${num(p[3])}</span></li>`).join('')}</ul></section>`;
}
async function route(e) {
  const h = location.hash.slice(1), i = h.startsWith('g-') ? at.get(dec(h.slice(2))) : undefined;
  const view = i != null ? 'guild' : h === 'guilds' ? 'guilds' : 'home';
  VIEWS.forEach(v => { document.getElementById(v).hidden = v !== view; });
  document.querySelectorAll('nav a[data-v]').forEach(a => a.toggleAttribute('aria-current', a.dataset.v === view));
  if (e) scrollTo(0, 0);
  if (view !== 'guild') return;
  main.innerHTML = '<p class="mute">Loading the war log…</p>';
  try {
    const log = (await load(i))[i];
    if (location.hash.slice(1) !== h) return; // moved on while loading
    main.innerHTML = page(G[i], log); showGuild();
  } catch { main.innerHTML = '<p>The war log did not load. Reload the page to try again.</p>'; }
}
document.querySelector('#home form').addEventListener('submit', e => {
  e.preventDefault();
  const q = document.getElementById('q'); q.value = document.getElementById('hq').value; q.dispatchEvent(new Event('input')); location.hash = 'guilds';
});
addEventListener('hashchange', route); route();
}
