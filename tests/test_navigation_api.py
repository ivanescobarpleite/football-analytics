from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from src import api


class NavigationApiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        database = Path(temp.name) / "navigation.db"
        schema = Path(__file__).resolve().parents[1] / "sql/schema.sql"
        fixture_date = (date.today() + timedelta(days=7)).isoformat()

        with closing(sqlite3.connect(database)) as conn, conn:
            conn.executescript(schema.read_text(encoding="utf-8"))
            # Score predictions are migrated separately in the main project.
            conn.execute("""
                CREATE TABLE IF NOT EXISTS score_predictions (
                    prediction_id INTEGER,
                    model_version TEXT,
                    expected_home_goals REAL,
                    expected_away_goals REAL,
                    predicted_home_score INTEGER,
                    predicted_away_score INTEGER,
                    exact_score_probability REAL,
                    prob_both_score REAL,
                    prob_over_2_5 REAL,
                    top_scores TEXT
                )
            """)
            conn.executemany("INSERT INTO teams (team_id, name) VALUES (?, ?)", [
                (10, "Team A"), (20, "Team B")
            ])
            conn.execute("INSERT INTO seasons VALUES ('2026-27')")
            conn.execute("""
                INSERT INTO matches (
                    match_id, season, home_team_id, away_team_id, date, status,
                    home_goals, away_goals, result
                ) VALUES (101, '2026-27', 10, 20, '2026-08-20', 'played', 2, 1, 'H')
            """)
            conn.execute("""
                INSERT INTO matches (
                    match_id, season, home_team_id, away_team_id, date, status
                ) VALUES (102, '2026-27', 20, 10, ?, 'scheduled')
            """, (fixture_date,))
            conn.execute("""
                INSERT INTO predictions (
                    prediction_id, match_id, model_version, generated_at, fixture_date,
                    prob_home, prob_draw, prob_away, predicted_result
                ) VALUES (999, 102, '1.0', '2026-08-19T12:00:00+00:00', ?, 0.5, 0.2, 0.3, 'H')
            """, (fixture_date,))

        patcher = patch.object(api, "DATABASE_PATH", database)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_prediction_contains_match_id_not_prediction_id(self):
        result = api.get_predictions()["predictions"][0]
        self.assertEqual(result["prediction_id"], 999)
        self.assertEqual(result["match_id"], 102)
        self.assertEqual(api.get_match_details(result["match_id"])["match"]["match_id"], 102)

    def test_standings_contains_team_ids(self):
        rows = api.get_standings()["standings"]
        self.assertEqual([(row["team_id"], row["team"]) for row in rows], [
            (10, "Team A"), (20, "Team B")
        ])

    def test_match_details_contains_team_ids(self):
        match = api.get_match_details(101)["match"]
        self.assertEqual(match["home_team_id"], 10)
        self.assertEqual(match["away_team_id"], 20)
        self.assertEqual(match["home_team"], "Team A")
        self.assertEqual(match["away_team"], "Team B")
