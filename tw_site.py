"""Build the static ratings website from the public dataset (twc.rating.public).

Every guild gets its own ready-made page, so links to a guild work anywhere and show its name
and rating in a preview (Discord, for example). No server is needed. Pages:

  index.html     top guilds, latest upsets, how to read the ratings
  guilds.html    guild browser: search, sort, filter (reads guilds.js)
  g/<id>.html    one per guild: rating history and war log with both guilds' ratings at the time

With a base_url, every page also names its permanent address and sitemap.xml lists them all, so
search engines can index each guild. Pages are named by game guild id: a rename keeps the link.

All links are relative, so the site works at a domain root, under a sub-path, or from a folder.
"""
from __future__ import annotations

import html
import json
import math
import pathlib
import re
import shutil

import pandas as pd

ASSETS = pathlib.Path(__file__).with_name("site_assets")
SITE = "Territory War Index"
CREDIT = 'Many older war results are from <a href="https://www.patreon.com/cw/resrcify">RMC</a> and <a href="https://swgoh.gg/">SWGOH.GG</a>, with thanks.'


def esc(x) -> str:
    return html.escape(str(x), quote=True)


def num(x) -> str:
    return f"{int(x):,}"


def day(d: str, year: bool = True) -> str:
    t = pd.Timestamp(d)
    return f"{t:%b} {t.day}" + (f", {t.year}" if year else "")


def rank(r, none="–") -> str:
    return none if pd.isna(r) else "#" + num(r)


def top(r, n: int) -> str:
    """Share of ranked guilds at this rank or above, rounded up: Top 0.4%, Top 12%."""
    p = 100 * r / n
    return f"Top {math.ceil(p * 10 - 1e-9) / 10 if p <= 1 else math.ceil(p - 1e-9):g}%"


def marks(guilds: pd.DataFrame) -> str:
    """What a good rating is today: the lowest rating in the top 1%, 10% and 25% of ranked guilds."""
    r = guilds[guilds["rank"].notna()].sort_values("rank").rating.to_list()
    at = lambda p: num(r[max(0, int(len(r) * p / 100) - 1)])
    return f"the top 1% of guilds are at {at(1)} or more, the top 10% at {at(10)} and the top quarter at {at(25)}"


def perf(p) -> str:
    return "–" if pd.isna(p) else num(p)


def pct(p) -> str:
    """A chance, never shown as certain: an estimate of 0 or 1 is only rounding."""
    return "–" if pd.isna(p) else "&lt;1%" if p < 0.005 else "&gt;99%" if p > 0.995 else f"{p:.0%}"


def dots(results: str) -> str:
    """Last wars as dots, oldest first: filled = won, hollow = lost, half = tied."""
    label = f'{results.count("W")} of last {len(results)} won'
    return (f'<span class="dots" role="img" aria-label="{label}" data-tip="{label}, newest on the right">'
            + "".join(f'<i class="{r}"></i>' for r in results) + "</span>")


def layout(title: str, desc: str, body: str, root: str = "", here: str = "", script: str = "",
           url: str = "", head: str = "") -> str:
    nav = "".join(f'<a href="{root}{f}"{" aria-current=page" if f == here else ""}>{t}</a>'
                  for f, t in (("index.html", "Home"), ("guilds.html", "Guilds")))
    link = (f'\n<link rel="canonical" href="{esc(url)}"><meta property="og:url" content="{esc(url)}">'
            f'<meta property="og:image" content="{url.split("/g/")[0].removesuffix("guilds.html").rstrip("/")}/card.png">'
            '<meta name="twitter:card" content="summary_large_image">' if url else "")
    tag = f'<script src="{root}analytics.js"></script>' if url else ""  # builds for a public address only
    note = " Google Analytics counts visits to this site." if url else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">{tag}<title>{esc(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{esc(desc)}"><meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website">{link}{head}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700&amp;display=swap">
<link rel="icon" href="{root}favicon.svg"><link rel="stylesheet" href="{root}style.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<nav aria-label="Site"><a class="brand" href="{root}index.html">{SITE}</a>{nav}</nav>
<main id="main" tabindex="-1">
{body}
</main>
<footer>By gugek, with Claude. <a href="{root}index.html#data">Download the data</a>. {CREDIT} \
Not affiliated with EA or Capital Games. Names with “?” are garbled by the game itself. “Unnamed guild” means no record has its name.{note}</footer>
<script src="{root}tips.js"></script>
{script}</body></html>
"""


def guild_rows(gs: pd.DataFrame) -> str:
    return "\n".join(
        f'<tr><td>{rank(g.rank)}</td><td class="l nm"><a href="g/{g.guild_id}.html">{esc(g.name)}</a></td>'
        f"<td>{num(g.rating)}</td><td>{perf(g.perf_plus)}</td><td>{g.median_join_m:.1f}M</td>"
        f"<td class='l'>{dots(g.last10)}</td></tr>" for g in gs.itertuples())


def upset_rows(wars: pd.DataFrame, names: dict, war: str, ranked: set, n: int = 10) -> str:
    """The latest war's wins with the lowest rating chance, between two guilds in the top 1,000."""
    w = wars[(wars.war_date == war) & (wars.winner != "tie")]
    w = w[w.guild_a.isin(ranked) & w.guild_b.isin(ranked)]
    rows = []
    for x in w.to_dict("records"):
        win, lose = ("a", "b") if x["winner"] == "a" else ("b", "a")
        p = x["win_chance_by_rating_a"] if win == "a" else 1 - x["win_chance_by_rating_a"]
        rows.append((x[f"rating_{win}_before"] - x[f"rating_{lose}_before"], x[f"guild_{win}"], x[f"guild_{lose}"],
                     x[f"rating_{win}_before"], x[f"rating_{lose}_before"], p))
    link = lambda i: f'<a href="g/{i}.html">{esc(names[i])}</a>'
    return "\n".join(f'<tr><td class="l nm">{link(a)}</td><td>{num(ea)}</td><td class="l nm2">{link(b)}</td>'
                     f"<td>{num(eb)}</td><td>{pct(p)}</td></tr>" for _, a, b, ea, eb, p in sorted(rows)[:n])


def war_files(data: pathlib.Path) -> list[pathlib.Path]:
    return sorted(data.glob("wars-[0-9][0-9][0-9][0-9].csv"))


def read_wars(data: pathlib.Path) -> pd.DataFrame:
    blank = {c: [""] for c in ("win_chance_by_gp_a", "score_a", "score_b")}
    files = war_files(data)
    return pd.concat([pd.read_csv(f, keep_default_na=False, na_values=blank) for f in files], ignore_index=True)


def score(x: dict) -> str:
    if pd.isna(x["score"]):
        return "–"
    clear = '<span class="fc" data-tip="Full Clear" tabindex="0">{}<span class="sr"> (full clear)</span></span>'
    own, opp = num(x["score"]), num(x["opp_score"])
    return f'{clear.format(own) if x["fc"] & 1 else own}–{clear.format(opp) if x["fc"] & 2 else opp}'


def per_guild(wars: pd.DataFrame) -> dict[str, list[dict]]:
    """Each guild's wars, oldest first, seen from its own side."""
    log: dict[str, list[dict]] = {}
    for w in wars.sort_values("war_date", kind="stable").to_dict("records"):
        for me, opp in (("a", "b"), ("b", "a")):
            flip = me == "b"
            log.setdefault(w[f"guild_{me}"], []).append({
                "date": w["war_date"], "opp": w[f"guild_{opp}"],
                "join": w[f"join_{me}_m"], "opp_join": w[f"join_{opp}_m"],
                "elo": w[f"rating_{me}_before"], "opp_elo": w[f"rating_{opp}_before"], "after": w[f"rating_{me}_after"],
                "chance": 1 - w["win_chance_by_rating_a"] if flip else w["win_chance_by_rating_a"],
                "roster": 1 - w["win_chance_by_gp_a"] if flip else w["win_chance_by_gp_a"],
                "score": w[f"score_{me}"], "opp_score": w[f"score_{opp}"],
                "fc": (w["full_clear"] in (me, "both")) + 2 * (w["full_clear"] in (opp, "both")),
                "res": "T" if w["winner"] == "tie" else "W" if w["winner"] == me else "L"})
    return log


def guild_page(g, log: list[dict], names: dict, peers: list, meta: dict, url: str = "") -> str:
    word = {"W": "Won", "L": "Lost", "T": "Tied"}
    rows = []
    for x in reversed(log):
        rows.append(
            f'<tr data-d="{x["date"]}" data-e="{x["after"]}" data-r="{x["res"]}"><td class="l">{day(x["date"])}</td>'
            f'<td class="l nm"><a href="{x["opp"]}.html">{esc(names[x["opp"]])}</a></td><td class="res {x["res"]}">{word[x["res"]]}</td>'
            f'<td>{score(x)}</td><td>{num(x["elo"])}</td>'
            f'<td>{num(x["opp_elo"])}</td><td>{pct(x["chance"])}</td><td>{x["join"]:.1f}M</td>'
            f'<td>{x["opp_join"]:.1f}M</td><td>{pct(x["roster"])}</td></tr>')
    peak = max(log, key=lambda x: x["after"])
    losses = sum(x["res"] == "L" for x in log)
    stats = [(rank(g.rank, "Unranked"), f'{top(g.rank, meta["ranked"])} of {num(meta["ranked"])}' if pd.notna(g.rank) else "see Home for the rule"),
             (num(g.rating), "rating now"), (num(peak["after"]), f'highest, {day(peak["date"])}'),
             (perf(g.perf_plus), "Perf+"), (f"{g.median_join_m:.1f}M", "median join"),
             (f"{g.wins}–{losses}", f'since {day(log[0]["date"])}')]
    near = "".join(f'<li><a href="{p.guild_id}.html">{esc(p.name)}</a> <span class="mute">{p.median_join_m:.1f}M, '
                   f"rating {num(p.rating)}</span></li>" for p in peers)
    full = meta.get("full_from", "")
    partial = (f"Some wars before {day(full)} are missing, because older records cover only some guilds."
               if log[0]["date"] < full else "")
    body = f"""<header><h1>{esc(g.name)}</h1>
<div class="stats">{"".join(f"<div><b>{v}</b><span>{k}</span></div>" for v, k in stats)}</div></header>
<section><h2>Rating After Each War</h2><div id="chart"><noscript>The chart needs JavaScript. Every war is in the log below.</noscript></div><p class="note">Hollow dots are losses. Point at the line to see each war.</p></section>
<section><h2>War Log</h2>
<div class="scroll"><table id="log" class="t-log"><thead><tr><th class="l">War</th><th class="l nm">Opponent</th><th>Result</th>\
<th>Score</th><th>Rating Before</th><th>Opp. Rating Before</th><th>Win Chance by Rating</th><th>Join</th><th>Opp. Join</th>\
<th>Win Chance by GP</th></tr></thead><tbody>
{chr(10).join(rows)}
</tbody></table></div>
<p class="note">A colored score is a full clear, marked only when we are sure, from Dec 16, 2026 on.<span class="wider w-log"> A wider screen shows more columns.</span> {partial}</p></section>
<section><h2>Ranked Guilds Closest in Join</h2><ul class="near">{near}</ul></section>"""
    desc = (f"{rank(g.rank, 'Unranked')}, Rating {num(g.rating)}, Perf+ {perf(g.perf_plus)}, "
            f"{g.last10_wins} of last {g.last10_wars} won. Wars to {day(meta['through'])}.")
    return layout(f"{g.name} | {SITE}", desc, body, "../", script='<script src="../guild.js"></script>\n',
                  url=url)


def years(meta: dict) -> range:
    return range(int(meta["first_war"][:4]), int(meta["through"][:4]) + 1)


def llms(base: str, meta: dict) -> str:
    """A plain guide for AI agents (llmstxt.org): what is here and how to read it."""
    wars = ", ".join(f"[wars-{y}.csv]({base}wars-{y}.csv)" for y in years(meta))
    return f"""# {SITE}

> Elo-style ratings of Star Wars: Galaxy of Heroes guilds in Territory War. {num(meta["ranked"])} ranked guilds and \
{num(meta["wars"])} wars, {day(meta["first_war"])} to {day(meta["through"])}. Not affiliated with EA or Capital Games.

For questions about many guilds, use the CSV files instead of reading guild pages one by one.

## Data

- [guilds.csv]({base}guilds.csv): one row per guild. `rank` is blank for unranked guilds, `rating` is the current rating, \
`perf_plus` compares wins with the wins expected from GP and stop-loss over up to 10 wars since Oct 2026 (above 100 = \
more than expected, shrunk toward 100), `median_join_m` is GP in millions, and \
`last10` lists results oldest first (W, L or T).
- {wars}: one file per year, one row per war between `guild_a` and `guild_b`, which are `guild_id` values in guilds.csv. \
`winner` is a, b or tie. `full_clear` is a, b, both or blank. Blank means not sure, not "no". \
`win_chance_by_rating_a` is guild A's chance to win \
from the two ratings before the war. `win_chance_by_gp_a` is an estimate from roster GP, joined GP and stop-loss, fitted \
on all wars since Oct 2026; it is blank when a roster is not known.

## Pages

- [Home]({base}index.html): top 25, the latest upsets and how the ratings work
- [Guild Browser]({base}guilds.html): needs JavaScript; `?q=name` searches by guild name
- {base}g/GUILD_ID.html: one guild's full war log as an HTML table, no JavaScript needed
- [Sitemap]({base}sitemap.xml): every page

## Read with care

- Ratings are not on the chess scale, and they drift up over time. Use rank or Top % to compare dates.
- Records are close to complete from {day(meta.get("full_from") or meta["first_war"])}. Before that they cover only some guilds.
- Ranked guilds have at least 6 wars here and fought in one of the last 4.
- Full clears are estimates, marked only when sure, from Dec 16, 2026 on. Scores do not affect ratings.
- "?" in a guild name is garbled by the game itself. Match guilds on `guild_id`, not on name. \
"Unnamed guild" means no record has its name.
"""


def dataset(base: str, meta: dict) -> str:
    """schema.org description of the data, for search engines and agents."""
    file = lambda f: {"@type": "DataDownload", "encodingFormat": "text/csv", "name": f, "contentUrl": base + f}
    d = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{SITE}: Territory War Guild Rankings", "url": base,
         "description": f"Elo-style ratings and war results for {num(meta['guilds'])} Star Wars: Galaxy of Heroes guilds in Territory War.",
         "creator": {"@type": "Person", "name": "gugek"}, "isAccessibleForFree": True, "dateModified": meta["through"],
         "temporalCoverage": f"{meta['first_war']}/{meta['through']}", "distribution": [file("guilds.csv"), *(file(f"wars-{y}.csv") for y in years(meta))]}
    return '<script type="application/ld+json">' + json.dumps(d).replace("<", "\\u003c") + "</script>"


def sitemap(base: str, guilds: pd.DataFrame, through: str) -> str:
    urls = [(base, through), (base + "guilds.html", through)]
    urls += [(f"{base}g/{i}.html", d) for i, d in zip(guilds.guild_id, guilds.last_war)]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{esc(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n")


def one_page(data: pathlib.Path, out: pathlib.Path, site: pathlib.Path, shards: int = 48) -> dict:
    """The same site as a single page with #views, for hosts that cannot take thousands of files
    (a private claude.ai artifact). `site` is a finished build(); war logs load on demand."""
    guilds = pd.read_csv(data / "guilds.csv", keep_default_na=False, na_values={"rank": [""], "perf_plus": [""]})
    meta = {**json.loads((data / "meta.json").read_text()), "shards": shards}
    at, dump = {g: i for i, g in enumerate(guilds.guild_id)}, lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    if out.exists():
        if any(out.iterdir()) and not (out / "app.js").exists():
            raise ValueError(f"{out} is not empty and was not built by this command")
        shutil.rmtree(out)
    (out / "logs").mkdir(parents=True)
    parts: list[dict] = [{} for _ in range(shards)]
    f2 = lambda p: None if pd.isna(p) else round(p, 2)
    for g, log in per_guild(read_wars(data)).items():
        parts[at[g] % shards][at[g]] = [[x["date"], at[x["opp"]], x["res"], x["elo"], x["opp_elo"], f2(x["chance"]),
                                         x["after"], x["join"], x["opp_join"], f2(x["roster"]),
                                         *([None, None] if pd.isna(x["score"]) else [int(x["score"]), int(x["opp_score"])]), x["fc"]] for x in reversed(log)]
    for i, part in enumerate(parts):
        (out / "logs" / f"{i}.json").write_text(dump(part))
    for f in ("browser.js", "guild.js", "app.js", "tips.js"):
        shutil.copy(ASSETS / f, out / f)
    shutil.copy(site / "guilds.js", out / "guilds.js")
    with (out / "guilds.js").open("a") as f:
        f.write("\nwindow.META=" + dump(meta) + ";")
    home = re.search(r"<main[^>]*>(.*)</main>", (site / "index.html").read_text(), re.S)[1]
    home = re.sub(r'href="g/([^"]+)\.html"', lambda m: f'href="#g-{view_id(m[1])}"', home)
    home = re.sub(r'<section id="data">.*?</section>', "", home, flags=re.S)  # the files are not part of this version
    home = home.replace('href="guilds.html"', 'href="#guilds"').replace('id="q"', 'id="hq"')
    (out / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{SITE}</title>
<meta name="claude:search" content="Territory War guild rankings for Star Wars: Galaxy of Heroes. Shows a top 25, a searchable guild browser, and for every guild its rating chart and war log with both guilds' ratings at the time. Also called a guild leaderboard, Elo ratings or Elo ladder.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700&amp;display=swap">
<style>
{(ASSETS / "style.css").read_text()}
.view{{display:grid;grid-template-columns:minmax(0,1fr);gap:40px}}
</style></head><body>
<nav aria-label="Site"><a class="brand" href="#home">{SITE}</a><a data-v="home" href="#home">Home</a><a data-v="guilds" href="#guilds">Guilds</a></nav>
<main>
<div class="view" id="home">{home}</div>
<div class="view" id="guilds" hidden>{(ASSETS / "guilds.html").read_text()}</div>
<div class="view" id="guild" hidden></div>
</main>
<footer>By gugek, with Claude. {CREDIT} Not affiliated with EA or Capital Games. Names with “?” are garbled by the game itself. “Unnamed guild” means no record has its name.</footer>
<script src="guilds.js"></script><script src="tips.js"></script><script src="guild.js"></script><script src="app.js"></script><script src="browser.js"></script>
</body></html>
""")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    return {"status": "done", "files": sum(f.is_file() for f in out.rglob("*")), "size_mb": round(size / 1e6, 1)}


def view_id(guild_id: str) -> str:
    """Guild id as a #name: only letters, digits and hyphens survive in an artifact's address."""
    return re.sub("[-_]", lambda m: "-0" if m[0] == "-" else "-1", guild_id)


def build(data: pathlib.Path, out: pathlib.Path, base_url: str = "") -> dict:
    base = base_url.rstrip("/") + "/" if base_url else ""
    guilds = pd.read_csv(data / "guilds.csv", keep_default_na=False, na_values={"rank": [""], "perf_plus": [""]})
    wars = read_wars(data)
    meta = json.loads((data / "meta.json").read_text())
    # Some computers treat "a.html" and "A.html" as one file; make sure no two guilds collide.
    if guilds.guild_id.str.lower().duplicated().any():
        raise ValueError("two guild ids differ only by upper/lower case")
    log, names = per_guild(wars), dict(zip(guilds.guild_id, guilds.name))

    if out.exists():  # only ever clear a folder this command made
        if any(out.iterdir()) and not (out / ".nojekyll").exists():
            raise ValueError(f"{out} is not empty and was not built by this command")
        shutil.rmtree(out)
    (out / "g").mkdir(parents=True)
    (out / ".nojekyll").touch()  # GitHub Pages would otherwise skip ids that start with "_"
    for f in ASSETS.iterdir():
        if f.suffix in (".css", ".js", ".svg", ".png") and f.name != "app.js":
            shutil.copy(f, out / f.name)
    for f in (data / "guilds.csv", *war_files(data)):
        shutil.copy(f, out / f.name)

    span = f'{day(meta["first_war"])} to {day(meta["through"])}'
    top = guilds[guilds["rank"].notna()]
    (out / "index.html").write_text(layout(
        f"{SITE}: Territory War Guild Rankings", f"SWGOH Territory War guild rankings: {num(meta['ranked'])} guilds, {span}.",
        (ASSETS / "home.html").read_text()
        .replace("{{lead}}", f"{num(meta['ranked'])} ranked guilds and {num(meta['wars'])} Territory War matches, {span}.")
        .replace("{{full_from}}", day(meta.get("full_from") or meta["first_war"])).replace("{{first_war}}", day(meta["first_war"]))
        .replace("{{top}}", guild_rows(top.head(25))).replace("{{war}}", day(meta["through"]))
        .replace("{{wars}}", ", ".join(f'<a href="{f.name}">{f.stem[5:]}</a>' for f in war_files(data)))
        .replace("{{marks}}", marks(guilds)).replace("{{upsets}}", upset_rows(wars, names, meta["through"], set(top.guild_id[:1000]))), here="index.html", url=base,
        head=base and dataset(base, meta) + '<link rel="alternate" type="text/plain" href="llms.txt" title="Guide for AI agents">'))
    (out / "guilds.html").write_text(layout(
        f"Guild Browser | {SITE}", f"Search, sort and filter {num(len(guilds))} Territory War guilds.",
        (ASSETS / "guilds.html").read_text(), here="guilds.html", url=base and base + "guilds.html",
        script='<script src="guilds.js"></script>\n<script src="browser.js"></script>\n'))
    cols = ["rank", "guild_id", "name", "rating", "perf_plus", "median_join_m", "last10_wins", "last10_wars",
            "upset_wins", "wars", "last_war", "last10"]
    rows = guilds[cols].astype(object).where(guilds[cols].notna(), None).values.tolist()
    (out / "guilds.js").write_text("window.GUILDS=" + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";")

    ranked = guilds[guilds["rank"].notna()].sort_values(["median_join_m", "guild_id"]).reset_index(drop=True)
    peers = list(ranked.itertuples())
    pos = ranked.median_join_m
    for g in guilds.itertuples():
        i = int(pos.searchsorted(g.median_join_m))
        near = [p for p in peers[max(0, i - 8):i + 8] if p.guild_id != g.guild_id]
        near = sorted(near, key=lambda p: (abs(p.median_join_m - g.median_join_m), p.guild_id))[:6]
        (out / "g" / f"{g.guild_id}.html").write_text(
            guild_page(g, log[g.guild_id], names, sorted(near, key=lambda p: -p.rating), meta,
                       base and f"{base}g/{g.guild_id}.html"))
    if base:
        (out / "sitemap.xml").write_text(sitemap(base, guilds, meta["through"]))
        (out / "llms.txt").write_text(llms(base, meta))
        (out / "404.html").write_text(layout(
            f"Page Not Found | {SITE}", "This page does not exist.", '<header><h1>Page Not Found</h1><p>The guild may have '
            'changed its address, or has no wars on record. <a href="/guilds.html">Search the guild browser</a>.</p></header>', "/"))
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}sitemap.xml\n")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    return {"status": "done", "through": meta["through"], "guild_pages": len(guilds), "size_mb": round(size / 1e6, 1)}


def export(data: pathlib.Path, repo: pathlib.Path) -> dict:
    """Refresh a checkout of the public site repo: data, this builder, its assets and the deploy
    workflow. GitHub builds the pages from these, so thousands of files never have to be committed.
    Writes files only; committing and pushing (which deploys) is a separate, deliberate step."""
    if not (repo / ".git").exists():
        raise ValueError(f"{repo} is not a git checkout")
    kit = pathlib.Path(__file__).with_name("site_repo")
    (repo / "data").mkdir(exist_ok=True)
    (repo / "site_assets").mkdir(exist_ok=True)
    (repo / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    for f in (repo / "data").glob("wars*.csv"):
        f.unlink()
    for f in (data / "guilds.csv", data / "meta.json", *war_files(data)):
        shutil.copy(f, repo / "data" / f.name)
    for f in ASSETS.iterdir():
        shutil.copy(f, repo / "site_assets" / f.name)
    shutil.copy(__file__, repo / "tw_site.py")
    shutil.copy(kit / "README.md", repo / "README.md")
    shutil.copy(kit / "deploy.yml", repo / ".github" / "workflows" / "deploy.yml")
    return {"status": "done", **{k: json.loads((data / "meta.json").read_text())[k] for k in ("through", "guilds", "wars")}}


if __name__ == "__main__":  # in the public repo: python tw_site.py <data> <out> [address]
    import sys

    print(build(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), *sys.argv[3:4]))
