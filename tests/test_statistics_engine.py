import pandas as pd
from src.statistics_engine import calculate_standings


def test_standings():
    matches = pd.DataFrame({
        "home_team": ["Barcelona", "Madrid", "Betis"],
        "away_team": ["Madrid", "Betis", "Barcelona"],
        "home_goals": [3, 2, 0],
        "away_goals": [1, 2, 1]
    })

    table = calculate_standings(matches)

    assert table.loc["Barcelona", "points"] == 6
    assert table.loc["Madrid", "points"] == 1
    assert table.loc["Betis", "points"] == 1

    assert table.loc["Barcelona", "wins"] == 2
    assert table.loc["Barcelona", "goal_difference"] == 3
    assert len(table) == 3