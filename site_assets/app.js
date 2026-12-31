{ // One-page version of the site (twc site --one-page): home, browser and guild views, chosen by the #name in the address.
const G = window.GUILDS, META = window.META, at = new Map(G.map((g, i) => [g[1], i]));
const enc = id => id.replace(/[-_]/g, c => c === '-' ? '-0' : '-1'), dec = s => s.replace(/-([01])/g, (_, c) => c === '0' ? '-' : '_');
window.guildHref = id => '#g-' + enc(id);
const VIEWS = ['home', 'guilds', 'guild'], main = document.getElementById('guild'), shards = {};
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), num = n => n == null ? '–' : n.toLocaleString('en-US');
const pct = p => p == null ? '–' : Math.round(p * 100) + '%', M = x => x.toFixed(1) + 'M', signed = d => (d < 0 ? '' : '+') + d;
const day = d => new Date(d + 'T00:00Z').toLocaleDateString('en-US', { timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric' });
const link = g => `<a href="${guildHref(g[1])}">${esc(g[2])}</a>`, WORD = { W: 'Won', L: 'Lost', T: 'Tied' };
const load = i => { const k = i % META.shards; return shards[k] ??= fetch(`logs/${k}.json`).then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).catch(e => { delete shards[k]; throw e; }); };
// g: rank, id, name, elo, perf, join, won of last 10, last 10, upsets, wars, last war
// log row, newest first: date, opponent, result, elo then, opponent elo then, elo chance, elo after, join, opponent join, roster chance
function page(g, log) {
  const peak = log.reduce((a, b) => b[6] >= a[6] ? b : a), n = r => log.filter(x => x[2] === r).length, first = log.at(-1)[0];
  const stats = [[g[0] ? '#' + num(g[0]) : 'Unranked', g[0] ? 'of ' + num(META.ranked) : 'see Home for the rule'], [num(g[3]), 'TW Elo now'],
    [num(peak[6]), 'highest, ' + day(peak[0])], [num(g[4]), 'Perf+'], [M(g[5]), 'median join'], [`${n('W')}–${n('L')}`, 'since ' + day(first)]];
  const near = G.filter(p => p[0] && p !== g).sort((a, b) => Math.abs(a[5] - g[5]) - Math.abs(b[5] - g[5]) || (a[1] < b[1] ? -1 : 1)).slice(0, 6).sort((a, b) => b[3] - a[3]);
  return `<header><h1>${esc(g[2])}</h1><div class="stats">${stats.map(([v, k]) => `<div><b>${v}</b>${k}</div>`).join('')}</div></header>
<section><h2>Elo after each war</h2><div id="chart"></div></section>
<section><h2>War log</h2><div class="scroll"><table id="log"><thead><tr><th class="l">War</th><th class="l nm">Opponent</th><th>Result</th><th>Elo then</th><th>Opp. Elo then</th><th>Elo chance</th><th>Elo after</th><th>Join</th><th>Opp. join</th><th>Roster chance</th></tr></thead><tbody>
${log.map(x => `<tr data-d="${x[0]}" data-e="${x[6]}" data-r="${x[2]}"><td class="l">${day(x[0])}</td><td class="l nm">${link(G[x[1]])}</td><td class="res ${x[2]}">${WORD[x[2]]}</td><td>${num(x[3])}</td><td>${num(x[4])}</td><td>${pct(x[5])}</td><td>${num(x[6])} <span class="mute">(${signed(x[6] - x[3])})</span></td><td>${M(x[7])}</td><td>${M(x[8])}</td><td>${pct(x[9])}</td></tr>`).join('')}
</tbody></table></div><p class="note">“Elo then” is each guild's rating going into that war, from earlier results only.${first < META.full_from ? ` Some wars before ${day(META.full_from)} are missing, because older records cover only some guilds.` : ''}</p></section>
<section><h2>Ranked guilds closest in join</h2><ul class="near">${near.map(p => `<li>${link(p)} <span class="mute">${M(p[5])}, Elo ${num(p[3])}</span></li>`).join('')}</ul></section>`;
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
