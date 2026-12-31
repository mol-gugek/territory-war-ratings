"""Build the static ratings website from the public dataset (twc.rating.public).

Every guild gets its own ready-made page, so links to a guild work anywhere and show its name
and rating in a preview (Discord, for example). No server is needed. Pages:

  index.html     top guilds, latest upsets, how to read the ratings
  guilds.html    guild browser: search, sort, filter (reads guilds.js)
  g/<id>.html    one per guild: rating, Elo history, war log with both guilds' Elo at the time

With a base_url, every page also names its permanent address and sitemap.xml lists them all, so
search engines can index each guild. Pages are named by game guild id: a rename keeps the link.

All links are relative, so the site works at a domain root, under a sub-path, or from a folder.
"""
from __future__ import annotations

import html
import json
import pathlib
import re
import shutil

import pandas as pd

ASSETS = pathlib.Path(__file__).with_name("site_assets")
SITE = "TW guild ratings"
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


def perf(p) -> str:
    return "–" if pd.isna(p) else num(p)


def pct(p) -> str:
    return "–" if pd.isna(p) else f"{p:.0%}"


def layout(title: str, desc: str, body: str, root: str = "", here: str = "", script: str = "",
           url: str = "") -> str:
    nav = "".join(f'<a href="{root}{f}"{" aria-current=page" if f == here else ""}>{t}</a>'
                  for f, t in (("index.html", "Home"), ("guilds.html", "Guilds")))
    link = (f'\n<link rel="canonical" href="{esc(url)}"><meta property="og:url" content="{esc(url)}">' if url else "")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{esc(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{esc(desc)}"><meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website">{link}
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700&amp;display=swap">
<link rel="stylesheet" href="{root}style.css"></head><body>
<nav><a class="brand" href="{root}index.html">{SITE}</a>{nav}</nav>
<main>
{body}
</main>
<footer>By Gugek, with Claude. Data: <a href="{root}guilds.csv">guilds.csv</a>, <a href="{root}wars.csv">wars.csv</a>. {CREDIT} \
A fan project, not affiliated with EA or Capital Games. Names with “?” are garbled by the game itself.</footer>
{script}</body></html>
"""


def guild_rows(gs: pd.DataFrame) -> str:
    return "\n".join(
        f'<tr><td>{rank(g.rank)}</td><td class="l nm"><a href="g/{g.guild_id}.html">{esc(g.name)}</a></td>'
        f"<td>{num(g.tw_elo)}</td><td>{perf(g.perf_plus)}</td><td>{g.median_join_m:.1f}M</td>"
        f"<td>{g.last10_wins} of {g.last10_wars}</td></tr>" for g in gs.itertuples())


def upset_rows(wars: pd.DataFrame, names: dict, war: str, ranked: set, n: int = 10) -> str:
    """The latest war's wins with the lowest Elo chance, between two ranked guilds."""
    w = wars[(wars.war_date == war) & (wars.winner != "tie")]
    w = w[w.guild_a.isin(ranked) & w.guild_b.isin(ranked)]
    rows = []
    for x in w.to_dict("records"):
        win, lose = ("a", "b") if x["winner"] == "a" else ("b", "a")
        p = x["elo_chance_a"] if win == "a" else 1 - x["elo_chance_a"]
        rows.append((x[f"elo_{win}_before"] - x[f"elo_{lose}_before"], x[f"guild_{win}"], x[f"guild_{lose}"],
                     x[f"elo_{win}_before"], x[f"elo_{lose}_before"], p))
    link = lambda i: f'<a href="g/{i}.html">{esc(names[i])}</a>'
    return "\n".join(f'<tr><td class="l nm">{link(a)}</td><td>{num(ea)}</td><td class="l nm2">{link(b)}</td>'
                     f"<td>{num(eb)}</td><td>{pct(p)}</td></tr>" for _, a, b, ea, eb, p in sorted(rows)[:n])


def per_guild(wars: pd.DataFrame) -> dict[str, list[dict]]:
    """Each guild's wars, oldest first, seen from its own side."""
    log: dict[str, list[dict]] = {}
    for w in wars.sort_values("war_date", kind="stable").to_dict("records"):
        for me, opp in (("a", "b"), ("b", "a")):
            flip = me == "b"
            log.setdefault(w[f"guild_{me}"], []).append({
                "date": w["war_date"], "opp": w[f"guild_{opp}"],
                "join": w[f"join_{me}_m"], "opp_join": w[f"join_{opp}_m"],
                "elo": w[f"elo_{me}_before"], "opp_elo": w[f"elo_{opp}_before"], "after": w[f"elo_{me}_after"],
                "chance": 1 - w["elo_chance_a"] if flip else w["elo_chance_a"],
                "roster": 1 - w["roster_chance_a"] if flip else w["roster_chance_a"],
                "res": "T" if w["winner"] == "tie" else "W" if w["winner"] == me else "L"})
    return log


def guild_page(g, log: list[dict], names: dict, peers: list, meta: dict, url: str = "") -> str:
    word = {"W": "Won", "L": "Lost", "T": "Tied"}
    rows = []
    for x in reversed(log):
        d = x["after"] - x["elo"]
        rows.append(
            f'<tr data-d="{x["date"]}" data-e="{x["after"]}" data-r="{x["res"]}"><td class="l">{day(x["date"])}</td>'
            f'<td class="l nm"><a href="{x["opp"]}.html">{esc(names[x["opp"]])}</a></td><td class="res {x["res"]}">{word[x["res"]]}</td>'
            f'<td>{num(x["elo"])}</td><td>{num(x["opp_elo"])}</td><td>{pct(x["chance"])}</td>'
            f'<td>{num(x["after"])} <span class="mute">({d:+d})</span></td><td>{x["join"]:.1f}M</td>'
            f'<td>{x["opp_join"]:.1f}M</td><td>{pct(x["roster"])}</td></tr>')
    peak = max(log, key=lambda x: x["after"])
    losses = sum(x["res"] == "L" for x in log)
    stats = [(rank(g.rank, "Unranked"), "of " + num(meta["ranked"]) if pd.notna(g.rank) else "see Home for the rule"),
             (num(g.tw_elo), "TW Elo now"), (num(peak["after"]), f'highest, {day(peak["date"])}'),
             (perf(g.perf_plus), "Perf+"), (f"{g.median_join_m:.1f}M", "median join"),
             (f"{g.wins}–{losses}", f'since {day(log[0]["date"])}')]
    near = "".join(f'<li><a href="{p.guild_id}.html">{esc(p.name)}</a> <span class="mute">{p.median_join_m:.1f}M, '
                   f"Elo {num(p.tw_elo)}</span></li>" for p in peers)
    full = meta.get("full_from", "")
    partial = (f"Some wars before {day(full)} are missing, because older records cover only some guilds."
               if log[0]["date"] < full else "")
    body = f"""<header><h1>{esc(g.name)}</h1>
<div class="stats">{"".join(f"<div><b>{v}</b>{k}</div>" for v, k in stats)}</div></header>
<section><h2>Elo after each war</h2><div id="chart"></div></section>
<section><h2>War log</h2>
<div class="scroll"><table id="log"><thead><tr><th class="l">War</th><th class="l nm">Opponent</th><th>Result</th>\
<th>Elo then</th><th>Opp. Elo then</th><th>Elo chance</th><th>Elo after</th><th>Join</th><th>Opp. join</th>\
<th>Roster chance</th></tr></thead><tbody>
{chr(10).join(rows)}
</tbody></table></div>
<p class="note">“Elo then” is each guild's rating going into that war, from earlier results only. {partial}</p></section>
<section><h2>Ranked guilds closest in join</h2><ul class="near">{near}</ul></section>"""
    desc = (f"{rank(g.rank, 'Unranked')}, TW Elo {num(g.tw_elo)}, Perf+ {perf(g.perf_plus)}, "
            f"{g.last10_wins} of last {g.last10_wars} won. Wars to {day(meta['through'])}.")
    return layout(f"{g.name} | {SITE}", desc, body, "../", script='<script src="../guild.js"></script>\n',
                  url=url)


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
    for g, log in per_guild(pd.read_csv(data / "wars.csv")).items():
        parts[at[g] % shards][at[g]] = [[x["date"], at[x["opp"]], x["res"], x["elo"], x["opp_elo"], f2(x["chance"]),
                                         x["after"], x["join"], x["opp_join"], f2(x["roster"])] for x in reversed(log)]
    for i, part in enumerate(parts):
        (out / "logs" / f"{i}.json").write_text(dump(part))
    for f in ("browser.js", "guild.js", "app.js"):
        shutil.copy(ASSETS / f, out / f)
    shutil.copy(site / "guilds.js", out / "guilds.js")
    with (out / "guilds.js").open("a") as f:
        f.write("\nwindow.META=" + dump(meta) + ";")
    home = re.search(r"<main>(.*)</main>", (site / "index.html").read_text(), re.S)[1]
    home = re.sub(r'href="g/([^"]+)\.html"', lambda m: f'href="#g-{view_id(m[1])}"', home)
    home = home.replace('href="guilds.html"', 'href="#guilds"').replace('id="q"', 'id="hq"')
    (out / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{SITE}</title>
<meta name="claude:search" content="Territory War guild ratings for Star Wars: Galaxy of Heroes. Shows a top 25, a searchable guild browser, and for every guild its Elo chart and war log with both guilds' Elo at the time. Also called a guild leaderboard or Elo ladder.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700&amp;display=swap">
<style>
{(ASSETS / "style.css").read_text()}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
.view{{display:grid;grid-template-columns:minmax(0,1fr);gap:40px}}[hidden]{{display:none!important}}
</style></head><body>
<nav><a class="brand" href="#home">{SITE}</a><a data-v="home" href="#home">Home</a><a data-v="guilds" href="#guilds">Guilds</a></nav>
<main>
<div class="view" id="home">{home}</div>
<div class="view" id="guilds" hidden>{(ASSETS / "guilds.html").read_text()}</div>
<div class="view" id="guild" hidden></div>
</main>
<footer>By Gugek, with Claude. {CREDIT} A fan project, not affiliated with EA or Capital Games. Names with “?” are garbled by the game itself.</footer>
<script src="guilds.js"></script><script src="guild.js"></script><script src="app.js"></script><script src="browser.js"></script>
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
    wars = pd.read_csv(data / "wars.csv")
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
        if f.suffix in (".css", ".js") and f.name != "app.js":
            shutil.copy(f, out / f.name)
    for f in ("guilds.csv", "wars.csv"):
        shutil.copy(data / f, out / f)

    span = f'{day(meta["first_war"])} to {day(meta["through"])}'
    top = guilds[guilds["rank"].notna()]
    (out / "index.html").write_text(layout(
        SITE, f"Territory War ratings for {num(meta['ranked'])} guilds, {span}.",
        (ASSETS / "home.html").read_text()
        .replace("{{lead}}", f"{num(meta['ranked'])} ranked guilds and {num(meta['wars'])} Territory Wars, {span}.")
        .replace("{{full_from}}", day(meta.get("full_from") or meta["first_war"])).replace("{{first_war}}", day(meta["first_war"]))
        .replace("{{top}}", guild_rows(top.head(25))).replace("{{war}}", day(meta["through"]))
        .replace("{{upsets}}", upset_rows(wars, names, meta["through"], set(top.guild_id))), here="index.html", url=base))
    (out / "guilds.html").write_text(layout(
        f"Guild browser | {SITE}", f"Search, sort and filter {num(len(guilds))} Territory War guilds.",
        (ASSETS / "guilds.html").read_text(), here="guilds.html", url=base and base + "guilds.html",
        script='<script src="guilds.js"></script>\n<script src="browser.js"></script>\n'))
    cols = ["rank", "guild_id", "name", "tw_elo", "perf_plus", "median_join_m", "last10_wins", "last10_wars",
            "upset_wins", "wars", "last_war"]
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
            guild_page(g, log[g.guild_id], names, sorted(near, key=lambda p: -p.tw_elo), meta,
                       base and f"{base}g/{g.guild_id}.html"))
    if base:
        (out / "sitemap.xml").write_text(sitemap(base, guilds, meta["through"]))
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
    for f in ("guilds.csv", "wars.csv", "meta.json"):
        shutil.copy(data / f, repo / "data" / f)
    for f in ASSETS.iterdir():
        shutil.copy(f, repo / "site_assets" / f.name)
    shutil.copy(__file__, repo / "tw_site.py")
    shutil.copy(kit / "README.md", repo / "README.md")
    shutil.copy(kit / "deploy.yml", repo / ".github" / "workflows" / "deploy.yml")
    return {"status": "done", **{k: json.loads((data / "meta.json").read_text())[k] for k in ("through", "guilds", "wars")}}


if __name__ == "__main__":  # in the public repo: python tw_site.py <data> <out> [address]
    import sys

    print(build(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), *sys.argv[3:4]))
