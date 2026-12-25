from datetime import date
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from contextlib import closing

from fastapi import HTTPException

from src import api


class HeadToHeadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        database = Path(self.temp.name) / "test.db"

        with closing(sqlite3.connect(database)) as conn, conn:
            conn.executescript("""
                CREATE TABLE teams (team_id INTEGER PRIMARY KEY, name TEXT);
                CREATE TABLE matches (
                    match_id INTEGER PRIMARY KEY,
                    season TEXT, date TEXT, status TEXT,
                    home_team_id INTEGER, away_team_id INTEGER,
                    home_goals INTEGER, away_goals INTEGER, result TEXT
                );
                INSERT INTO teams VALUES (1, 'Team A'), (2, 'Team B'), (3, 'Team C');
                INSERT INTO matches VALUES
                    (1, '2024-25', '2024-10-01', 'played', 1, 2, 2, 0, 'H'),
                    (2, '2024-25', '2025-03-01', 'played', 2, 1, 1, 2, 'A'),
                    (3, '2025-26', '2025-10-01', 'played', 2, 1, 1, 1, 'D'),
                    (4, '2025-26', '2026-03-01', 'played', 1, 2, 0, 3, 'A'),
                    (5, '2026-27', '2026-10-01', 'scheduled', 2, 1, NULL, NULL, NULL),
                    (6, '2025-26', '2026-04-01', 'played', 1, 3, 5, 0, 'H'),
                    (7, '2026-27', '2026-11-01', 'played', 1, 2, NULL, NULL, NULL),
                    (8, '2026-27', '2026-12-01', 'played', 2, 1, 2, 0, 'H');
            """)

        patcher = patch.object(api, "DATABASE_PATH", database)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_summary_both_home_and_away(self):
        data = api.get_head_to_head("Team A", "Team B", limit=10)
        self.assertEqual(data["count"], 5)
        self.assertEqual([m["match_id"] for m in data["matches"]], [8, 4, 3, 2, 1])
        self.assertEqual(data["summary"], {
            "wins_a": 2, "draws": 1, "wins_b": 2, "goals_a": 5, "goals_b": 7
        })

    def test_reverse_team_order(self):
        data = api.get_head_to_head("Team B", "Team A", season="2024-25", limit=10)
        self.assertEqual(data["summary"], {
            "wins_a": 0, "draws": 0, "wins_b": 2, "goals_a": 1, "goals_b": 4
        })

    def test_before_date_excludes_current_and_later(self):
        data = api.get_head_to_head(
            "Team A", "Team B", before_date=date(2026, 3, 1), limit=10
        )
        self.assertEqual([m["match_id"] for m in data["matches"]], [3, 2, 1])
        self.assertEqual(data["summary"]["wins_b"], 0)

    def test_selected_season_excludes_later_seasons(self):
        data = api.get_head_to_head("Team A", "Team B", season="2025-26", limit=10)
        self.assertEqual(data["count"], 4)

    def test_limit_applies_to_summary(self):
        data = api.get_head_to_head("Team A", "Team B", limit=1)
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["summary"]["wins_b"], 1)
        self.assertEqual(data["summary"]["goals_b"], 2)

    def test_no_meetings(self):
        data = api.get_head_to_head("Team B", "Team C", limit=10)
        self.assertEqual(data["count"], 0)
        self.assertEqual(data["matches"], [])
        self.assertTrue(all(value == 0 for value in data["summary"].values()))

    def test_same_team_rejected(self):
        with self.assertRaises(HTTPException) as error:
            api.get_head_to_head("Team A", "Team A", limit=10)
        self.assertEqual(error.exception.status_code, 400)

    def test_unknown_team_rejected(self):
        with self.assertRaises(HTTPException) as error:
            api.get_head_to_head("Team A", "Unknown", limit=10)
        self.assertEqual(error.exception.status_code, 404)
