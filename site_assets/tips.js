{ // Tooltips, by mouse, keyboard or tap, for headings and labels that need a word of explanation.
const TIPS = {
  'Rating': 'Elo-style rating from wins and losses only. Every guild starts at 1,500.',
  'Perf+': 'Wins compared with the wins expected from GP and stop-loss, over up to 10 wars since Oct 2026. Above 100 is more than expected, below 100 is fewer.',
  'Median Join': 'The typical total GP of the members who joined, in millions.',
  'Last 10': 'The last 10 wars, newest on the right. A filled dot is a win, a hollow dot is a loss.',
  'Upset Wins': 'How many of the last 10 wars were won with a win chance by rating under 40%.',
  'Rating Before': 'This guild’s rating going into the war.',
  'Opp. Rating Before': 'The opponent’s rating going into the war.',
  'Winner\'s Rating': 'The winner’s rating going into the war.',
  'Loser\'s Rating': 'The loser’s rating going into the war.',
  'Win Chance by Rating': 'The chance to win before the war, from the two guilds’ ratings only.',
  'Winner\'s Chance by Rating': 'The winner’s chance before the war, from the two guilds’ ratings only.',
  'Win Chance by GP': 'An estimate from both guilds’ full roster GP, joined GP and stop-loss, not their ratings. Blank when a roster is not known.',
  'Join': 'Total GP of the members who joined, in millions.',
  'Full Clear': 'Full clear. Our estimate from the score and the number of slots, because the game does not report it. Only sure ones are marked.',
};
const byLower = Object.fromEntries(Object.keys(TIPS).map(k => [k.toLowerCase(), k]));
const label = e => byLower[e.textContent.replace(/[↑↓]/g, '').trim().toLowerCase()];
const tip = document.createElement('div'); tip.id = 'tip'; tip.setAttribute('role', 'tooltip'); tip.hidden = true; document.body.append(tip);
let on, timer, touch; // touch: older iPhones do not say so on the click itself
addEventListener('pointerdown', e => { touch = e.pointerType === 'touch'; }, true);
function hide() { clearTimeout(timer); tip.hidden = true; on?.removeAttribute?.('aria-describedby'); on = null; }
function show(e, text) {
  hide(); on = e; tip.textContent = text; tip.hidden = false; e.setAttribute('aria-describedby', 'tip');
  const r = e.getBoundingClientRect(), t = tip.getBoundingClientRect(), W = document.documentElement.clientWidth;
  tip.style.left = Math.max(8, Math.min(W - t.width - 8, r.left + r.width / 2 - t.width / 2)) + 'px';
  tip.style.top = (r.top - t.height - 6 < 4 ? r.bottom + 6 : r.top - t.height - 6) + 'px';
}
const find = t => { const e = t.closest?.('[data-tip]'); return e && [e, TIPS[e.dataset.tip] || e.dataset.tip]; };
addEventListener('pointerover', e => {
  if (e.pointerType === 'touch') return;
  if (tip.contains(e.target)) return clearTimeout(timer);
  const f = find(e.target); clearTimeout(timer);
  if (f) { if (f[0] !== on) show(...f); } else if (on) timer = setTimeout(hide, 150);
});
addEventListener('click', e => { if (tip.contains(e.target)) return; const f = find(e.target), same = f && f[0] === on; if (!touch) return; if (same || !f) return hide();
  setTimeout(() => { const t = f[0].isConnected ? f[0] : document.querySelector(`#head [data-tip="${f[0].dataset.tip}"]`); if (t) show(t, f[1]); }, 60); // sorting redraws the headings
 });
addEventListener('focusin', e => { const f = e.target.matches(':focus-visible') && find(e.target); f ? show(...f) : hide(); });
addEventListener('focusout', hide); addEventListener('scroll', hide, true);
addEventListener('keydown', e => { if (e.key === 'Escape') hide(); });

// Marks the headings and labels that have a tooltip.
function mark() {
  for (const e of document.querySelectorAll('th:not([data-seen]),.stats span:not([data-seen])')) {
    e.dataset.seen = ''; const k = label(e); if (!k) continue;
    let t = e.querySelector('button') || (e.tagName === 'SPAN' ? e : null);
    if (!t) { t = document.createElement('span'); t.append(...e.childNodes); e.append(t); }
    t.dataset.tip = k; if (t.tagName !== 'BUTTON') t.tabIndex = 0;
  }
}
let due; new MutationObserver(() => { due ??= requestAnimationFrame(() => { due = null; mark(); if (on && !on.isConnected) hide(); }); }).observe(document.body, { childList: true, subtree: true });
mark();
}
