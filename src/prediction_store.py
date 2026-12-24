from datetime import datetime, timezone
from contextlib import closing
import sqlite3

import pandas as pd

from src.database_queries import DATABASE_PATH
from src.score_prediction_store import (
    create_score_table,
    save_score_prediction
)

def save_predictions(predictions, model_version):

    generated_at = datetime.now(timezone.utc).isoformat()

    with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            create_score_table(conn)
            for row in predictions.itertuples(index=False):

                match = conn.execute("""
                    SELECT m.match_id, m.status
                    FROM matches m

                    JOIN teams ht
                        ON m.home_team_id = ht.team_id

                    JOIN teams at
                        ON m.away_team_id = at.team_id

                    WHERE m.season = ?
                        AND ht.name = ?
                        AND at.name = ?
                """, (
                    row.season,
                    row.home_team,
                    row.away_team
                )).fetchone()

                if match is None:
                    raise ValueError(
                        f"Match not found: "
                        f"{row.home_team} vs {row.away_team}"
                    )

                match_id, status = match

                if status != "scheduled":
                    raise ValueError("Match already played")

                cursor = conn.execute("""
                    INSERT INTO predictions (
                        match_id,
                        model_version,
                        generated_at,
                        fixture_date,
                        prob_home,
                        prob_draw,
                        prob_away,
                        predicted_result
                    )
                    
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    match_id,
                    model_version,
                    generated_at,
                    pd.Timestamp(row.date).date().isoformat(),
                    float(row.prob_H),
                    float(row.prob_D),
                    float(row.prob_A),
                    row.prediction
                ))
                if hasattr(row, "goals_model_version"):
                    save_score_prediction(
                        conn,
                        cursor.lastrowid,
                        row
                    )

    print(f"Predictions stored: {len(predictions)}")