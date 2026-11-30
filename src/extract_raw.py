"""Download Torvik ratings and ESPN scoreboards and box scores into data/raw.

Scoreboards run from the season opener (November 1) through yesterday.
A file that is already on disk is not requested again.
"""

import json
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TORVIK_DIR = RAW / "torvik"
SCOREBOARD_DIR = RAW / "scoreboard"
SUMMARY_DIR = RAW / "summary"

SEASON_START = date(2026, 11, 1)

TORVIK_URL = "https://barttorvik.com/2027_team_results.csv"
SCOREBOARD_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/"
    "mens-college-basketball/scoreboard?groups=2&dates={dates}&limit=200"
)
SUMMARY_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/"
    "mens-college-basketball/summary?event={event_id}"
)

HEADERS = {"User-Agent": "DS2002-ACC-Reality-Check/1.0 (course project)"}
TIMEOUT = 30
PAUSE_SECONDS = 0.35
RETRIES = 3


def fetch(url):
    last_error = None
    for attempt in range(1, RETRIES + 1):
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError) as error:
            last_error = error
            time.sleep(PAUSE_SECONDS * attempt)
    raise last_error


def save_if_missing(path, url):
    """Download url to path. Return True when a new file was written."""
    if path.exists() and path.stat().st_size > 0:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fetch(url))
    time.sleep(PAUSE_SECONDS)
    return True


def each_day(start, end):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def finished_event_ids(scoreboard):
    ids = []
    for event in scoreboard.get("events") or []:
        competitions = event.get("competitions") or []
        if not competitions:
            continue
        status = (competitions[0].get("status") or {}).get("type") or {}
        if status.get("completed") is True and event.get("id"):
            ids.append(str(event["id"]))
    return ids


def main():
    through = date.today() - timedelta(days=1)
    snapshot = date.today().isoformat()
    torvik_path = TORVIK_DIR / f"{snapshot}_team_results.csv"
    print(f"Torvik -> {torvik_path.relative_to(ROOT)}")
    print("  downloaded" if save_if_missing(torvik_path, TORVIK_URL) else "  already on disk")

    event_ids = []
    for day in each_day(SEASON_START, through):
        stamp = day.strftime("%Y%m%d")
        path = SCOREBOARD_DIR / f"{stamp}.json"
        fresh = save_if_missing(path, SCOREBOARD_URL.format(dates=stamp))
        payload = json.loads(path.read_text())
        ids = finished_event_ids(payload)
        event_ids.extend(ids)
        print(
            f"scoreboard {stamp}: {len(ids)} finished"
            f" ({'new' if fresh else 'cached'})"
        )

    unique_ids = list(dict.fromkeys(event_ids))
    new_summaries = 0
    for event_id in unique_ids:
        path = SUMMARY_DIR / f"{event_id}.json"
        if save_if_missing(path, SUMMARY_URL.format(event_id=event_id)):
            new_summaries += 1
            print(f"summary {event_id}")

    print(
        f"done: {len(unique_ids)} finished games, "
        f"{new_summaries} new summaries, through {through.isoformat()}"
    )


if __name__ == "__main__":
    main()
