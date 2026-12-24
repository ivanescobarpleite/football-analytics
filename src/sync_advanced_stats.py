from pathlib import Path
from contextlib import closing

import json
import sqlite3
import time
import re

import pandas as pd
import requests

from src.database_queries import DATABASE_PATH
from src.download_recent_stats import download_game, STATS


CACHE_DIR = Path("data/raw/strikerapi/games")

ALL_STATS = {
    **STATS,
    "shots": "shots",
    "shots_on_target": "shots_on_target",
    "corners": "corners",
    "fouls": "fouls",
    "yellow_cards": "yellow_cards",
    "red_cards": "red_cards"
}

# xG is excluded from mandatory coverage because
# we already have xG from other sources.

REQUIRED_STATS = [
    column for column in ALL_STATS.values()
    if column != "xg_striker"
]


def get_missing_matches():

    missing_conditions = " OR ".join(
        f"{side}.{column} IS NULL"
        for side in ["h", "a"]
        for column in REQUIRED_STATS
    )

    with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        conn.row_factory = sqlite3.Row

        return conn.execute(f"""
            SELECT
                m.match_id,
                m.date,
                m.home_goals,
                m.away_goals,
                m.striker_game_id,

                ht.name AS home_team,
                at.name AS away_team

            FROM matches m

            JOIN teams ht
                ON m.home_team_id = ht.team_id

            JOIN teams at
                ON m.away_team_id = at.team_id

            LEFT JOIN match_team_stats h
                ON m.match_id = h.match_id
                AND h.side = 'home'

            LEFT JOIN match_team_stats a
                ON m.match_id = a.match_id
                AND a.side = 'away'

            WHERE m.season = '2026-27'
              AND m.status = 'played'
              AND ({missing_conditions})

            ORDER BY m.date
        """).fetchall()


def extract_stats(data, match, game_id):

    row = {
        "game_id": game_id,
        "season": "2026-27",
        "date": match["date"],
        "home_team": match["home_team"],
        "away_team": match["away_team"]
    }

    sides = set()

    for team in data["team_stats"]:

        side = "home" if team["home"] else "away"

        if side in sides:
            raise ValueError("Duplicated team statistics")

        sides.add(side)

        if team.get("goals") != match[f"{side}_goals"]:
            raise ValueError("Different match score")

        for api_name, column in ALL_STATS.items():

            row[f"{side}_{column}"] = team.get(api_name)

    if sides != {"home", "away"}:
        raise ValueError("Missing team statistics")

    return row


def save_stats(match, row, game_id):

    if (
        str(row["game_id"]) != game_id
        or row["home_team"] != match["home_team"]
        or row["away_team"] != match["away_team"]
        or pd.Timestamp(row["date"]).date()
        != pd.Timestamp(match["date"]).date()
    ):
        raise ValueError("Statistics do not match fixture")

    with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:

            for side in ["home", "away"]:

                columns = list(ALL_STATS.values())

                values = [
                    row.get(f"{side}_{column}")
                    for column in columns
                ]

                placeholders = ", ".join(
                    ["?"] * (len(columns) + 2)
                )

                updates = ", ".join(
                    f"{column} = COALESCE("
                    f"match_team_stats.{column}, "
                    f"excluded.{column})"
                    for column in columns
                )

                conn.execute(f"""
                    INSERT INTO match_team_stats (
                        match_id,
                        side,
                        {", ".join(columns)}
                    )
                    VALUES ({placeholders})

                    ON CONFLICT(match_id, side)
                    DO UPDATE SET {updates}
                """, (
                    match["match_id"],
                    side,
                    *values
                ))

            conn.execute("""
                UPDATE matches

                SET advanced_stats_source = COALESCE(
                    advanced_stats_source,
                    'strikerapi'
                ),

                striker_game_id = COALESCE(
                    striker_game_id,
                    ?
                )

                WHERE match_id = ?
            """, (
                game_id,
                match["match_id"]
            ))


def sync_advanced_stats(
    played,
    api_key,
    max_downloads=15
):

    CACHE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    game_ids = {
        (row.home_team, row.away_team): str(row.striker_game_id)

        for row in played.itertuples(index=False)

        if pd.notna(row.striker_game_id)
    }

    missing = get_missing_matches()

    downloaded = 0
    cached = 0
    updated = 0

    print("\n--- ADVANCED STATS SYNCHRONIZATION ---")
    print(f"Missing matches: {len(missing)}")

    for match in missing:

        key = (
            match["home_team"],
            match["away_team"]
        )

        game_id = game_ids.get(key)

        if not game_id:
            print(f"Missing StrikerAPI ID: {key}")
            continue

        if not re.fullmatch(r"[a-zA-Z0-9_-]+", game_id):
            raise ValueError("Invalid game ID")

        if (
            match["striker_game_id"] is not None
            and str(match["striker_game_id"]) != game_id
        ):
            raise ValueError(f"Different game ID: {key}")

        cache_path = CACHE_DIR / f"{game_id}.json"

        if cache_path.exists():

            row = json.loads(
                cache_path.read_text(encoding="utf-8")
            )

            cached += 1

        else:

            if downloaded >= max_downloads:
                continue

            try:
                data = download_game(game_id, api_key)

            except requests.RequestException:
                print("API download failed. Stopping stats downloads.")
                break

            row = extract_stats(data, match, game_id)

            cache_path.write_text(
                json.dumps(row, indent=2),
                encoding="utf-8"
            )

            downloaded += 1

            time.sleep(1.2)

        save_stats(match, row, game_id)

        updated += 1

    print(f"Downloaded: {downloaded}")
    print(f"Cached: {cached}")
    print(f"Matches processed: {updated}")
    print(f"Still missing: {len(get_missing_matches())}")