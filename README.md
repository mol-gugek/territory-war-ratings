# Territory War Index

**Live site: [territory-war.maw-guild.org](https://territory-war.maw-guild.org)**

Territory War ratings for Star Wars: Galaxy of Heroes guilds. This repo holds the data and the small
script that builds the website: a page per guild, with its rating history and war log.

- `data/guilds.csv`: one row per guild, with rank, rating and Perf+
- `data/wars-YYYY.csv`: one file per year, one row per war, with both guilds' ratings before and after
- `tw_site.py`, `site_assets/`: build the site from the data (needs only pandas)

The "Deploy site" workflow builds and deploys the site. The files are generated after each war, so changes
made here by hand are overwritten.

Ratings are Elo-style and every guild starts at 1500. `win_chance_by_rating_a` is the win chance from both ratings before the war.

Wars go back to September 2024. Records are close to complete from October 25, 2026; before that they
cover only some guilds.

Many older war results are from [RMC](https://www.patreon.com/cw/resrcify) and
[SWGOH.GG](https://swgoh.gg/), with thanks.

By gugek, with Claude. Not affiliated with EA or Capital Games.
