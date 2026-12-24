from contextlib import closing
from pathlib import Path
import math
import sqlite3

import pandas as pd

from src.database_queries import DATABASE_PATH


def create_score_table(conn):

    conn.execute("""
        CREATE TABLE IF NOT EXISTS score_predictions (
            prediction_id INTEGER NOT NULL,
            model_version TEXT NOT NULL,

            expected_home_goals REAL NOT NULL
                CHECK (expected_home_goals > 0),

            expected_away_goals REAL NOT NULL
                CHECK (expected_away_goals > 0),

            predicted_home_score INTEGER NOT NULL
                CHECK (predicted_home_score >= 0),

            predicted_away_score INTEGER NOT NULL
                CHECK (predicted_away_score >= 0),

            exact_score_probability REAL NOT NULL
                CHECK (exact_score_probability BETWEEN 0 AND 1),

            prob_both_score REAL NOT NULL
                CHECK (prob_both_score BETWEEN 0 AND 1),

            prob_over_2_5 REAL NOT NULL
                CHECK (prob_over_2_5 BETWEEN 0 AND 1),

            top_scores TEXT NOT NULL,

            PRIMARY KEY (prediction_id, model_version),

            FOREIGN KEY (prediction_id)
                REFERENCES predictions(prediction_id)
                ON DELETE CASCADE
        )
    """)


def save_score_prediction(conn, prediction_id, row):

    cursor = conn.execute("""
        INSERT INTO score_predictions (
            prediction_id,
            model_version,
            expected_home_goals,
            expected_away_goals,
            predicted_home_score,
            predicted_away_score,
            exact_score_probability,
            prob_both_score,
            prob_over_2_5,
            top_scores
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

        ON CONFLICT (prediction_id, model_version)
        DO NOTHING
    """, (
        prediction_id,
        row.goals_model_version,
        float(row.expected_home_goals),
        float(row.expected_away_goals),
        int(row.predicted_home_score),
        int(row.predicted_away_score),
        float(row.exact_score_probability),
        float(row.prob_both_score),
        float(row.prob_over_2_5),
        row.top_scores
    ))

    return cursor.rowcount


def import_existing_scores():

    predictions = pd.read_csv(
        Path("data/processed/upcoming_predictions.csv")
    )

    with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:

            create_score_table(conn)

            batch = conn.execute("""
                SELECT
                    p.prediction_id,
                    p.fixture_date,
                    p.prob_home,
                    p.prob_draw,
                    p.prob_away,
                    p.predicted_result,
                    m.season,
                    ht.name AS home_team,
                    at.name AS away_team
                FROM predictions p

                JOIN matches m
                    ON p.match_id = m.match_id

                JOIN teams ht
                    ON m.home_team_id = ht.team_id

                JOIN teams at
                    ON m.away_team_id = at.team_id

                WHERE p.model_version = '1.0'
                  AND p.generated_at = (
                      SELECT MAX(generated_at)
                      FROM predictions
                      WHERE model_version = '1.0'
                  )
            """).fetchall()

            lookup = {
                (
                    row["season"],
                    row["home_team"],
                    row["away_team"]
                ): row
                for row in batch
            }

            if len(lookup) != len(predictions):
                raise ValueError("Prediction batch mismatch")

            stored = 0

            for row in predictions.itertuples(index=False):

                key = (
                    row.season,
                    row.home_team,
                    row.away_team
                )

                saved = lookup.get(key)

                if saved is None:
                    raise ValueError(
                        f"Prediction not found: {key}"
                    )

                if saved["fixture_date"] != pd.Timestamp(
                    row.date
                ).date().isoformat():
                    raise ValueError("Fixture date mismatch")

                if saved["predicted_result"] != row.prediction:
                    raise ValueError("Predicted result mismatch")

                for database_key, csv_value in [
                    ("prob_home", row.prob_H),
                    ("prob_draw", row.prob_D),
                    ("prob_away", row.prob_A)
                ]:

                    if not math.isclose(
                        saved[database_key],
                        csv_value,
                        rel_tol=0,
                        abs_tol=1e-10
                    ):
                        raise ValueError("Probability mismatch")

                stored += save_score_prediction(
                    conn,
                    saved["prediction_id"],
                    row
                )

    print(f"Score predictions imported: {stored}")


if __name__ == "__main__":
    import_existing_scores()