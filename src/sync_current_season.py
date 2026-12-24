from contextlib import closing
import sqlite3

import pandas as pd

from src.database_queries import DATABASE_PATH


def sync_current_season(played, upcoming):

    matches = pd.concat(
        [played, upcoming],
        ignore_index=True
    )

    keys = ["season", "home_team", "away_team"]

    if len(matches) != 380:
        raise ValueError("Incomplete season")

    if matches.duplicated(subset=keys).any():
        raise ValueError("Duplicated matches")

    if not matches["season"].eq("2026-27").all():
        raise ValueError("Unexpected season")

    new_results = 0
    date_changes = 0

    with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:

            existing = conn.execute("""
                SELECT
                    m.match_id,
                    m.season,
                    m.status,
                    m.date,
                    m.home_goals,
                    m.away_goals,
                    m.result,
                    ht.name AS home_team,
                    at.name AS away_team

                FROM matches m

                JOIN teams ht
                    ON m.home_team_id = ht.team_id

                JOIN teams at
                    ON m.away_team_id = at.team_id

                WHERE m.season = '2026-27'
            """).fetchall()

            lookup = {
                (
                    row["season"],
                    row["home_team"],
                    row["away_team"]
                ): row
                for row in existing
            }

            incoming_keys = set(
                matches[keys].itertuples(
                    index=False,
                    name=None
                )
            )

            if set(lookup) != incoming_keys:
                raise ValueError("Season matches do not match")

            for row in matches.itertuples(index=False):

                key = (
                    row.season,
                    row.home_team,
                    row.away_team
                )

                old = lookup[key]

                match_date = pd.Timestamp(
                    row.date
                ).date().isoformat()

                if row.status not in ("played", "scheduled"):
                    raise ValueError("Invalid match status")

                if row.status == "played":

                    home_goals = int(row.home_goals)
                    away_goals = int(row.away_goals)
                    result = row.result

                else:

                    home_goals = None
                    away_goals = None
                    result = None

                if old["status"] == "played":

                    if row.status != "played":
                        raise ValueError(
                            "Cannot revert a played match"
                        )

                    if (
                        old["home_goals"] != home_goals
                        or old["away_goals"] != away_goals
                        or old["date"] != match_date
                        or old["result"] != result
                    ):
                        raise ValueError(
                            f"Historical result mismatch: {key}"
                        )

                    continue

                if row.status == "played":
                    new_results += 1

                if old["date"] != match_date:
                    date_changes += 1

                conn.execute("""
                    UPDATE matches

                    SET date = ?,
                        status = ?,
                        home_goals = ?,
                        away_goals = ?,
                        result = ?

                    WHERE match_id = ?
                """, (
                    match_date,
                    row.status,
                    home_goals,
                    away_goals,
                    result,
                    old["match_id"]
                ))

    print("\n--- DATABASE SYNCHRONIZATION ---")
    print(f"New results: {new_results}")
    print(f"Date changes: {date_changes}")
    print(f"Played matches: {len(played)}")
    print(f"Upcoming matches: {len(upcoming)}")