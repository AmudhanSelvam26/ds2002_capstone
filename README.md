# DS2002 Capstone — ACC Reality Check

Which ACC men's basketball teams are as good as their records, and which ones have built their records on easy opponents?

## Team

- Amudhan Selvam
- Dylan Wang
- Shaddai Yorker

## Sources

Both sources were pulled on December 14, 2026. The script saves each download and skips a file that is already on disk.

| Source | URL | What was pulled |
| --- | --- | --- |
| Bart Torvik team ratings | https://barttorvik.com/2027_team_results.csv | One CSV per download date in `data/raw/torvik/`. Snapshots in `acc.db`: 2026-11-30, 2026-12-01, 2026-12-02, 2026-12-03, 2026-12-05, 2026-12-09, 2026-12-12, and 2026-12-14. The URL always returns the current ratings, so older files are kept and not overwritten. |
| ESPN men's college basketball | Scoreboard: `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?groups=2&dates={YYYYMMDD}&limit=200`. Box score: `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event={event_id}` | ACC scoreboards (`groups=2`) from November 1, 2026 through December 13, 2026, one JSON file per date in `data/raw/scoreboard/`. A summary JSON is saved for each finished game in `data/raw/summary/`. |

The December 14 database has 204 games (November 1 through December 13), ratings for every Division I team on each snapshot, and the 18 ACC teams.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Refresh the raw files, then rebuild `acc.db` by running the team notebook from the top:

```bash
jupyter notebook notebooks/team_notebook.ipynb
```

Restart the kernel and run every cell once before the final commit. The first cell runs `src/extract_raw.py`. Later cells clean new games into `data/processed/`, print the decision log, and load the six tables into `acc.db` at the repo root. The same extract can be run on its own with `python3 src/extract_raw.py`.

`notebooks/scratch/` holds the earlier one-question notebooks. The team notebook is the one to run.

## Tables

`acc.db` has six tables. The primary key is the grain of each table.

| Table | One row per | Columns |
| --- | --- | --- |
| `teams` | ESPN team (`espn_id`) | `espn_name`, `torvik_name`, `is_acc` |
| `team_crosswalk` | source and name (`source`, `name`) | `espn_id`. `source` is `espn` or `torvik` |
| `ratings` | snapshot and Torvik team (`snapshot_date`, `team`) | `conf`, `record`, `adjoe`, `adjde`, `barthag`, `barthag_rank`, `adjt`, `sos`, `con_record`, `wab` |
| `games` | game (`game_id`) | `date_eastern`, `start_utc`, `home_id`, `away_id`, `home_score`, `away_score`, `neutral_site` |
| `team_games` | team in a game (`game_id`, `espn_id`) | opponent, `site`, points, margin, shooting, rebounds, turnovers, assists, steals, blocks, possessions. The date stays on `games`. |
| `player_games` | player in a game (`game_id`, `athlete_id`) | `espn_team_id`, `player_name`, `minutes`, `points`, `rebounds`, `assists`, `steals`, `blocks`, `turnovers` |

On the December 14 load: `teams` 166, `team_crosswalk` 331, `ratings` 2920, `games` 204, `team_games` 408, `player_games` 4436.

## API

Live site: https://amudhan0526.pythonanywhere.com

Interactive docs: https://amudhan0526.pythonanywhere.com/docs

The app is `api/main.py`. It only reads `acc.db`. It does not call Torvik or ESPN. Free PythonAnywhere cannot reach ESPN, so a new morning pull is run on a laptop, `acc.db` is uploaded again, and the site is reloaded.

Run it locally:

```bash
uvicorn api.main:app --reload
```

Docs are then at http://127.0.0.1:8000/docs. There is no route at `/`.

| Route | What it returns |
| --- | --- |
| `GET /teams` | All 18 ACC teams: record, games, efficiency margin, average opponent Barthag, and a label |
| `GET /teams/{team}` | That summary plus the last five games. Unknown team returns 404. `Duke` and a Torvik name both resolve. |
| `GET /games?date=YYYY-MM-DD` | Games on that Eastern date. A date with no games returns `[]`. Example: `/games?date=2026-12-04` |
| `GET /matchup?a={team}&b={team}` | Newest-snapshot ratings for both teams, the favorite by efficiency margin, and the gap. Unknown team returns 404. |
| `GET /leaders?stat={stat}` | ACC players ordered by per-game average. `stat` must be `points`, `rebounds`, `assists`, `steals`, or `blocks`. Anything else returns 400. |

## Questions and reflection

The written answers for Questions 1–6 are in `notebooks/team_notebook.ipynb`, next to the queries and Charts 1–4. Those answers describe one full run of that notebook: every finished game saved so far, and the newest Torvik snapshot, except Question 6, which uses the newest snapshot dated strictly before each game. Chart 4 calls `GET /leaders?stat=points` on https://amudhan0526.pythonanywhere.com.


The written answers match the December 14 ratings snapshot and games through December 13. The reflection is the last section of that notebook.

## Presentation

Video link: https://drive.google.com/file/d/1FNlWNvgFpEZ5L_cbQBbHDMEvByd4j6n9/view?usp=sharing

Slideshow link: https://docs.google.com/presentation/d/1vayhDSTAJQ7ornX1PEK5koINzscclGqyVpDCx3YfR6g/edit?usp=sharing