# DS2002 Capstone — ACC Reality Check

Which ACC men's basketball teams are as good as their records, and which ones have built their records on easy opponents?

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Data

Raw downloads live in `data/raw/`. Later cleaning writes `data/processed/`.

| Path | Source |
| --- | --- |
| `data/raw/torvik/` | [Bart Torvik team ratings](https://barttorvik.com/2027_team_results.csv), one CSV per download date |
| `data/raw/scoreboard/` | ESPN ACC scoreboard, one JSON file per date (`YYYYMMDD`) |
| `data/raw/summary/` | ESPN game summary (box score), one JSON file per finished game id |

The first pull covers November 1 through the day before the download, so games still in progress are not saved. Re-running the script skips files that are already on disk.

```bash
python3 src/extract_raw.py
```

## Layout

- `data/` raw files and, later, cleaned tables
- `notebooks/` analysis notebooks; `notebooks/scratch/` is for one-off work
- `src/` scripts that pull and reshape the data
