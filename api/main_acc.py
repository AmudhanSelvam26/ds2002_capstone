"""ACC Reality Check API. Reads acc.db and does not call Torvik or ESPN."""

import os
import sqlite3

from fastapi import FastAPI, HTTPException

HERE = os.path.dirname(os.path.abspath(__file__))
DATABASE_CANDIDATES = [
    os.path.join(HERE, "acc.db"),
    os.path.join(HERE, "..", "acc.db"),
]
ALLOWED_STATS = {
    "points": "points",
    "rebounds": "rebounds",
    "assists": "assists",
    "steals": "steals",
    "blocks": "blocks",
}

app = FastAPI(title="ACC Reality Check")


def database_path():
    for path in DATABASE_CANDIDATES:
        if os.path.isfile(path):
            return path
    raise FileNotFoundError("acc.db not found next to main_acc.py or in the project folder")


def connect():
    connection = sqlite3.connect(database_path())
    connection.row_factory = sqlite3.Row
    return connection


def rows(connection, sql, parameters=()):
    return [dict(row) for row in connection.execute(sql, parameters).fetchall()]


def find_acc_team(connection, name):
    found = connection.execute(
        """
        SELECT espn_id, espn_name, torvik_name
        FROM teams
        WHERE is_acc = 1
          AND (LOWER(espn_name) = LOWER(?) OR LOWER(IFNULL(torvik_name, '')) = LOWER(?))
        """,
        (name.strip(), name.strip()),
    ).fetchone()
    if found is None:
        raise HTTPException(status_code=404, detail=f"unknown team: {name}")
    return found


def team_summaries(connection):
    summaries = rows(
        connection,
        """
        SELECT
            results.espn_id,
            results.espn_name,
            results.wins,
            results.losses,
            results.games,
            ROUND(results.wins * 1.0 / results.games, 3) AS win_pct,
            ROUND(ratings.adjoe - ratings.adjde, 2) AS efficiency_margin,
            ROUND(results.avg_barthag, 3) AS avg_opponent_barthag
        FROM (
            SELECT
                teams.espn_id,
                teams.espn_name,
                teams.torvik_name,
                SUM(team_games.margin > 0) AS wins,
                SUM(team_games.margin < 0) AS losses,
                COUNT(*) AS games,
                AVG(opponent_ratings.barthag) AS avg_barthag
            FROM teams
            JOIN team_games ON team_games.espn_id = teams.espn_id
            JOIN teams AS opponent ON opponent.espn_id = team_games.opponent_espn_id
            LEFT JOIN ratings AS opponent_ratings
                ON opponent_ratings.team = opponent.torvik_name
               AND opponent_ratings.snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
            WHERE teams.is_acc = 1
            GROUP BY teams.espn_id, teams.espn_name, teams.torvik_name
        ) AS results
        JOIN ratings
            ON ratings.team = results.torvik_name
           AND ratings.snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
        ORDER BY results.espn_name
        """,
    )
    def rank_by(key):
        ordered = sorted(summaries, key=key, reverse=True)
        ranks = {}
        rank = 0
        previous = None
        for index, team in enumerate(ordered):
            value = key(team)
            if value != previous:
                rank = index
                previous = value
            ranks[team["espn_id"]] = rank
        return ranks

    margin_rank = rank_by(lambda team: team["efficiency_margin"])
    win_rank = rank_by(lambda team: team["win_pct"])
    ordered = sorted(team["avg_opponent_barthag"] for team in summaries)
    middle = len(ordered) // 2
    weak_schedule_cutoff = (ordered[middle - 1] + ordered[middle]) / 2
    labeled = []
    for team in summaries:
        record_ahead = win_rank[team["espn_id"]] < margin_rank[team["espn_id"]]
        play_ahead = win_rank[team["espn_id"]] > margin_rank[team["espn_id"]]
        unbeaten = team["wins"] == team["games"]
        weak_schedule = team["avg_opponent_barthag"] <= weak_schedule_cutoff
        if unbeaten and weak_schedule:
            label = "unbeaten, weak schedule"
        elif unbeaten:
            label = "unbeaten"
        elif record_ahead and weak_schedule:
            label = "record ahead of a weak schedule"
        elif record_ahead:
            label = "record ahead of play"
        elif play_ahead:
            label = "play ahead of record"
        else:
            label = "record matches play"
        labeled.append({
            "team": team["espn_name"],
            "record": f"{team['wins']}-{team['losses']}",
            "games": team["games"],
            "efficiency_margin": team["efficiency_margin"],
            "avg_opponent_barthag": team["avg_opponent_barthag"],
            "label": label,
        })
    return labeled


@app.get("/teams")
def teams():
    connection = connect()
    try:
        return team_summaries(connection)
    finally:
        connection.close()


@app.get("/teams/{team}")
def team_detail(team: str):
    connection = connect()
    try:
        found = find_acc_team(connection, team)
        summary = next(
            item for item in team_summaries(connection) if item["team"] == found["espn_name"]
        )
        summary["games_recent"] = rows(
            connection,
            """
            SELECT
                games.date_eastern AS date,
                opponent.espn_name AS opponent,
                team_games.margin,
                team_games.points_for,
                team_games.points_against
            FROM team_games
            JOIN games ON games.game_id = team_games.game_id
            JOIN teams AS opponent ON opponent.espn_id = team_games.opponent_espn_id
            WHERE team_games.espn_id = ?
            ORDER BY games.date_eastern DESC, games.game_id DESC
            LIMIT 5
            """,
            (found["espn_id"],),
        )
        return summary
    finally:
        connection.close()


@app.get("/games")
def games(date: str):
    connection = connect()
    try:
        return rows(
            connection,
            """
            SELECT
                games.game_id,
                games.date_eastern AS date,
                home.espn_name AS home,
                games.home_score,
                away.espn_name AS away,
                games.away_score,
                games.neutral_site
            FROM games
            JOIN teams AS home ON home.espn_id = games.home_id
            JOIN teams AS away ON away.espn_id = games.away_id
            WHERE games.date_eastern = ?
            ORDER BY games.start_utc, games.game_id
            """,
            (date,),
        )
    finally:
        connection.close()


def current_rating(connection, espn_id):
    found = connection.execute(
        """
        SELECT
            teams.espn_name AS team,
            ratings.record,
            ROUND(ratings.adjoe, 2) AS adjoe,
            ROUND(ratings.adjde, 2) AS adjde,
            ROUND(ratings.adjoe - ratings.adjde, 2) AS efficiency_margin,
            ROUND(ratings.barthag, 3) AS barthag
        FROM teams
        JOIN ratings
            ON ratings.team = teams.torvik_name
           AND ratings.snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
        WHERE teams.espn_id = ?
        """,
        (espn_id,),
    ).fetchone()
    if found is None:
        raise HTTPException(status_code=404, detail="team has no current rating")
    return dict(found)


@app.get("/matchup")
def matchup(a: str, b: str):
    connection = connect()
    try:
        team_a = current_rating(connection, find_acc_team(connection, a)["espn_id"])
        team_b = current_rating(connection, find_acc_team(connection, b)["espn_id"])
        gap = round(team_a["efficiency_margin"] - team_b["efficiency_margin"], 2)
        if gap > 0:
            favorite = team_a["team"]
        elif gap < 0:
            favorite = team_b["team"]
        else:
            favorite = None
        return {
            "a": team_a,
            "b": team_b,
            "favorite": favorite,
            "efficiency_margin_gap": abs(gap),
        }
    finally:
        connection.close()


@app.get("/leaders")
def leaders(stat: str):
    column = ALLOWED_STATS.get(stat.strip().lower())
    if column is None:
        raise HTTPException(
            status_code=400,
            detail="stat must be points, rebounds, assists, steals, or blocks",
        )
    connection = connect()
    try:
        return rows(
            connection,
            f"""
            SELECT
                player_games.player_name AS player,
                teams.espn_name AS team,
                COUNT(*) AS games,
                ROUND(AVG(player_games.{column}), 2) AS per_game
            FROM player_games
            JOIN teams ON teams.espn_id = player_games.espn_team_id
            WHERE teams.is_acc = 1
            GROUP BY player_games.athlete_id, player_games.player_name, teams.espn_name
            ORDER BY per_game DESC, player_games.player_name
            """,
        )
    finally:
        connection.close()
