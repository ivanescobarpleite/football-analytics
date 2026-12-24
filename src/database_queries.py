from pathlib import Path
from contextlib import closing
import sqlite3

import pandas as pd

from src.team_names import normalize_team_name


ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT / "data" / "football_analytics.db"


STAT_COLUMNS = [
    "shots",
    "shots_on_target",
    "fouls",
    "corners",
    "yellow_cards",
    "red_cards",
    "possession",
    "passes",
    "accurate_passes",
    "tackles",
    "interceptions",
    "saves",
    "xg_understat",
    "xg_11footy",
    "xg_striker"
]


def get_matches(season=None, team=None, status=None):

    stats = []

    for side, alias in [("home", "hs"), ("away", "ast")]:
        for column in STAT_COLUMNS:
            stats.append(
                f"{alias}.{column} AS {side}_{column}"
            )

    query = f"""
        SELECT
            m.match_id,
            m.season,
            m.date,
            m.time,
            m.status,
            ht.name AS home_team,
            at.name AS away_team,
            m.home_goals,
            m.away_goals,
            m.result,
            m.home_ht_goals,
            m.away_ht_goals,
            m.ht_result,
            {", ".join(stats)}

        FROM matches m

        JOIN teams ht
            ON m.home_team_id = ht.team_id

        JOIN teams at
            ON m.away_team_id = at.team_id

        LEFT JOIN match_team_stats hs
            ON m.match_id = hs.match_id
            AND hs.side = 'home'

        LEFT JOIN match_team_stats ast
            ON m.match_id = ast.match_id
            AND ast.side = 'away'

        WHERE 1 = 1
    """

    params = []

    if season is not None:
        query += " AND m.season = ?"
        params.append(season)

    if team is not None:
        team = normalize_team_name(team)

        query += " AND (ht.name = ? OR at.name = ?)"
        params.extend([team, team])

    if status is not None:
        query += " AND m.status = ?"
        params.append(status)

    query += " ORDER BY m.date, m.time, m.match_id"

    uri = DATABASE_PATH.as_uri() + "?mode=ro"

    with closing(sqlite3.connect(uri, uri=True)) as conn:
        return pd.read_sql_query(
            query, conn, params=params
        )


def get_played_matches(season=None, team=None):
    return get_matches(
        season=season,
        team=team,
        status="played"
    )


def get_upcoming_matches(season=None, team=None):
    return get_matches(
        season=season,
        team=team,
        status="scheduled"
    )


if __name__ == "__main__":

    played = get_played_matches()
    upcoming = get_upcoming_matches()

    print(f"Played matches: {len(played)}")
    print(f"Upcoming matches: {len(upcoming)}")

    print("\n--- LAST 5 BARCELONA MATCHES ---")

    barcelona = get_played_matches(
        season="2026-27",
        team="Barcelona"
    )

    print(barcelona[[
        "date",
        "home_team",
        "away_team",
        "home_goals",
        "away_goals",
        "home_possession",
        "away_possession"
    ]].tail(5).to_string(index=False))