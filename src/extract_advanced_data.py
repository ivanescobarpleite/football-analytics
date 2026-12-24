from pathlib import Path
import sqlite3

import pandas as pd


def extract_advanced_data():

    database = Path("data/raw/11footy/la_liga.db")

    query = """
        WITH team_xg AS (
            SELECT
                match_id,
                team_id,
                CASE
                    WHEN COUNT(*) = COUNT(xg)
                    THEN SUM(xg)
                    ELSE NULL
                END AS total_xg
            FROM shots
            GROUP BY match_id, team_id
        )

        SELECT
            m.match_id,

            printf(
                '%d-%02d',
                s.season,
                (s.season + 1) % 100
            ) AS season,

            m.local_date AS date,

            ht.name AS home_team,
            at.name AS away_team,

            m.home_goals,
            m.away_goals,

            hs.possession_percent AS home_possession,
            ast.possession_percent AS away_possession,

            hs.passes AS home_passes,
            ast.passes AS away_passes,

            hs.accurate_passes AS home_accurate_passes,
            ast.accurate_passes AS away_accurate_passes,

            hs.tackles AS home_tackles,
            ast.tackles AS away_tackles,

            hs.interceptions AS home_interceptions,
            ast.interceptions AS away_interceptions,

            hs.saves AS home_saves,
            ast.saves AS away_saves,

            hx.total_xg AS home_xg_11footy,
            ax.total_xg AS away_xg_11footy

        FROM matches m

        JOIN seasons s
            ON m.season_id = s.season_id

        JOIN teams ht
            ON m.home_team_id = ht.team_id

        JOIN teams at
            ON m.away_team_id = at.team_id

        LEFT JOIN match_team_statistics hs
            ON m.match_id = hs.match_id
            AND m.home_team_id = hs.team_id
            AND hs.layer = 'feed'

        LEFT JOIN match_team_statistics ast
            ON m.match_id = ast.match_id
            AND m.away_team_id = ast.team_id
            AND ast.layer = 'feed'

        LEFT JOIN team_xg hx
            ON m.match_id = hx.match_id
            AND m.home_team_id = hx.team_id

        LEFT JOIN team_xg ax
            ON m.match_id = ax.match_id
            AND m.away_team_id = ax.team_id

        WHERE s.season BETWEEN 2020 AND 2026
            AND m.home_goals IS NOT NULL
            AND m.away_goals IS NOT NULL

        ORDER BY m.local_date
    """

    with sqlite3.connect(database) as conn:
        df = pd.read_sql_query(query, conn)

    if df["match_id"].duplicated().any():
        raise ValueError("Duplicated match IDs")

    return df


if __name__ == "__main__":
    df = extract_advanced_data()

    path = Path("data/raw/11footy/matches_advanced.csv")
    df.to_csv(path, index=False)

    print(f"Total matches: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\n--- MISSING VALUES ---")
    print(df.isna().sum())

    df["has_possession"] = df[
        ["home_possession", "away_possession"]
    ].notna().all(axis=1)

    df["has_xg"] = df[
        ["home_xg_11footy", "away_xg_11footy"]
    ].notna().all(axis=1)

    print("\n--- COVERAGE BY SEASON ---")

    print(df.groupby("season").agg(
        matches=("match_id", "size"),
        possession=("has_possession", "sum"),
        xg=("has_xg", "sum")
    ))

    print("\n--- TEAMS ---")

    print(sorted(
        set(df["home_team"]) | set(df["away_team"])
    ))

    print(f"\nSaved to {path}")