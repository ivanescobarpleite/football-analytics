from pathlib import Path
import sqlite3

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT / "data" / "football_analytics.db"


STAT_COLUMNS = {
    "shots": "shots",
    "shots_on_target": "shots_on_target",
    "fouls": "fouls",
    "corners": "corners",
    "yellow_cards": "yellow_cards",
    "red_cards": "red_cards",
    "possession": "possession",
    "passes": "passes",
    "accurate_passes": "accurate_passes",
    "tackles": "tackles",
    "interceptions": "interceptions",
    "saves": "saves",
    "xg_understat": "xg",
    "xg_11footy": "xg_11footy",
    "xg_striker": "xg_striker"
}


def clean_value(value):
    return None if pd.isna(value) else value


def import_data():
    matches = pd.read_csv(
        ROOT / "data/processed/matches_final.csv",
        dtype={"striker_game_id": str}
    )

    fixtures = pd.read_csv(
        ROOT / "data/processed/upcoming_matches.csv"
    )

    matches["status"] = "played"
    fixtures["status"] = "scheduled"

    dataset = pd.concat(
        [matches, fixtures],
        ignore_index=True
    )

    keys = ["season", "home_team", "away_team"]

    if dataset.duplicated(subset=keys).any():
        raise ValueError("Duplicated matches")

    teams = sorted(
        set(dataset["home_team"]) |
        set(dataset["away_team"])
    )

    seasons = sorted(dataset["season"].unique())

    if not DATABASE_PATH.exists():
        raise FileNotFoundError(DATABASE_PATH)

    with sqlite3.connect(DATABASE_PATH) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        # Import teams

        conn.executemany(
            "INSERT OR IGNORE INTO teams(name) VALUES (?)",
            [(team,) for team in teams]
        )

        team_ids = dict(conn.execute(
            "SELECT name, team_id FROM teams"
        ).fetchall())

        # Import seasons

        conn.executemany(
            "INSERT OR IGNORE INTO seasons(season) VALUES (?)",
            [(season,) for season in seasons]
        )

        # Import matches

        for row in dataset.to_dict("records"):

            home_id = team_ids[row["home_team"]]
            away_id = team_ids[row["away_team"]]

            matchday = None

            if pd.notna(row.get("round")):
                matchday = int(row["round"].split()[-1])

            values = (
                row["season"],
                home_id,
                away_id,
                row["date"],
                row.get("time"),
                matchday,
                row["status"],
                row.get("home_goals"),
                row.get("away_goals"),
                row.get("result"),
                row.get("home_ht_goals"),
                row.get("away_ht_goals"),
                row.get("ht_result"),
                row.get("advanced_stats_source"),
                row.get("striker_game_id")
            )

            conn.execute("""
                INSERT INTO matches (
                    season, home_team_id, away_team_id,
                    date, time, matchday, status,
                    home_goals, away_goals, result,
                    home_ht_goals, away_ht_goals,
                    ht_result, advanced_stats_source,
                    striker_game_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(
                    season, home_team_id, away_team_id
                ) DO UPDATE SET
                    date = excluded.date,
                    time = excluded.time,
                    matchday = COALESCE(
                        excluded.matchday, matches.matchday
                    ),
                    status = excluded.status,
                    home_goals = excluded.home_goals,
                    away_goals = excluded.away_goals,
                    result = excluded.result,
                    home_ht_goals = excluded.home_ht_goals,
                    away_ht_goals = excluded.away_ht_goals,
                    ht_result = excluded.ht_result,
                    advanced_stats_source =
                        excluded.advanced_stats_source,
                    striker_game_id = excluded.striker_game_id

                WHERE matches.status != 'played'
                    OR excluded.status = 'played'
            """, tuple(map(clean_value, values)))

            match_id = conn.execute("""
                SELECT match_id
                FROM matches
                WHERE season = ?
                    AND home_team_id = ?
                    AND away_team_id = ?
            """, (
                row["season"],
                home_id,
                away_id
            )).fetchone()[0]

            # Upcoming matches have no statistics yet

            if row["status"] != "played":
                continue

            for side in ["home", "away"]:

                columns = ["match_id", "side"]
                columns += list(STAT_COLUMNS.keys())

                stats = [match_id, side]

                for csv_column in STAT_COLUMNS.values():
                    stats.append(clean_value(
                        row.get(f"{side}_{csv_column}")
                    ))

                placeholders = ", ".join(
                    ["?"] * len(columns)
                )

                updates = ", ".join(
                    f"{col} = excluded.{col}"
                    for col in STAT_COLUMNS
                )

                query = f"""
                    INSERT INTO match_team_stats (
                        {", ".join(columns)}
                    )
                    VALUES ({placeholders})

                    ON CONFLICT(match_id, side)
                    DO UPDATE SET {updates}
                """

                conn.execute(query, stats)

        # Verify database contents

        print("\n--- DATABASE SUMMARY ---")

        for table in [
            "teams",
            "seasons",
            "matches",
            "match_team_stats"
        ]:
            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count}")

        print("\n--- MATCH STATUS ---")

        for status, count in conn.execute("""
            SELECT status, COUNT(*)
            FROM matches
            GROUP BY status
        """):
            print(f"{status}: {count}")

        violations = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if violations:
            raise ValueError("Foreign key violations")

        print("\nForeign key validation: PASS")


if __name__ == "__main__":
    import_data()