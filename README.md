# TW guild ratings

Territory War ratings for Star Wars: Galaxy of Heroes guilds. This repo holds the data and the small
script that builds the website: a page per guild, with its Elo history and war log.

- `data/guilds.csv`: one row per guild, with rank, TW Elo and Perf+
- `data/wars.csv`: one row per war, with both guilds' Elo before and after
- `tw_site.py`, `site_assets/`: build the site from the data (needs only pandas)

The "Deploy site" workflow builds and deploys the site. The files are generated after each war, so changes
made here by hand are overwritten.

Records are close to complete from October 25, 2026. Before that they cover only some guilds, and there
is nothing from mid-May to mid-September 2024.

Many older war results are from [RMC](https://www.patreon.com/cw/resrcify) and
[SWGOH.GG](https://swgoh.gg/), with thanks.

By Gugek, with Claude. A fan project, not affiliated with EA or Capital Games.
