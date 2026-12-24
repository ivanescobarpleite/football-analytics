import pandas as pd
from src.download_data import clean_matches


def test_clean_matches():
    matches = pd.DataFrame({
        "date": ["2025-08-15", "2025-08-16", "2025-08-17"],
        "team1": ["Barcelona", "Madrid", "Betis"],
        "team2": ["Madrid", "Betis", "Barcelona"],
        "score.ft": [[3, 1], None, None],
        "score": [None, [0, 0], None]
    })

    clean = clean_matches(matches)

    assert len(clean) == 2

    assert clean.loc[0, "home_goals"] == 3
    assert clean.loc[0, "away_goals"] == 1

    assert clean.loc[1, "home_goals"] == 0
    assert clean.loc[1, "away_goals"] == 0