"""Small offline examples for team statistics. Run with python -m pytest -v."""

import pandas as pd

from src.team_stats import current_streak, summarize, team_results


def sample_matches():
    return pd.DataFrame([
        ("2025-02-01", "B", "A", 0, 3),
        ("2025-01-01", "A", "B", 0, 0),
        ("2025-01-02", "B", "C", 4, 0),
        ("2025-01-03", "C", "A", 2, 1),
        ("2025-01-04", "A", "C", 2, 0),
        ("2025-02-02", "A", "B", None, None),
    ], columns=["date", "home_team", "away_team", "home_goals", "away_goals"])


def test_perspective_and_totals():
    games = team_results(sample_matches(), "A")
    away = games[games["venue"] == "away"]
    assert away["goals_for"].tolist() == [1, 3]
    assert away["goals_against"].tolist() == [2, 0]
    assert summarize(games) == {
        "played": 4, "wins": 2, "draws": 1, "losses": 1,
        "goals_for": 6, "goals_against": 2, "points": 7,
        "avg_for": 1.5, "avg_against": 0.5,
    }


def test_form_is_chronological_and_excludes_unplayed_games():
    games = team_results(sample_matches(), "A")
    assert games["result"].tolist() == ["D", "L", "W", "W"]
    assert current_streak(games) == ("W", 2)
