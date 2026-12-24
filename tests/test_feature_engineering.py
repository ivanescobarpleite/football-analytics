import pandas as pd

from src.feature_engineering import build_features


def make_match(match_id, date, home, away, score=None):

    played = score is not None

    result = None

    if played:
        if score[0] > score[1]:
            result = "H"
        elif score[0] < score[1]:
            result = "A"
        else:
            result = "D"

    return {
        "match_id": match_id,
        "season": "2020-21",
        "date": date,
        "home_team": home,
        "away_team": away,
        "status": "played" if played else "scheduled",
        "home_goals": score[0] if played else None,
        "away_goals": score[1] if played else None,
        "result": result
    }


def test_first_match_has_no_history():

    matches = pd.DataFrame([
        make_match(1, "2020-09-01", "A", "B", (2, 0))
    ])

    result = build_features(matches)

    assert result.iloc[0]["home_matches_last5"] == 0
    assert pd.isna(result.iloc[0]["home_points_last5"])


def test_previous_match_used():

    matches = pd.DataFrame([
        make_match(1, "2020-09-01", "A", "B", (2, 0)),
        make_match(2, "2020-09-08", "A", "C", (1, 1))
    ])

    result = build_features(matches)

    second = result.iloc[1]

    assert second["home_points_last5"] == 3
    assert second["home_goals_for_last5"] == 2
    assert second["home_goals_against_last5"] == 0
    assert second["home_rest_days"] == 7


def test_scheduled_matches_do_not_update_history():

    matches = pd.DataFrame([
        make_match(1, "2020-09-01", "A", "B", (2, 0)),
        make_match(2, "2020-09-08", "A", "C"),
        make_match(3, "2020-09-15", "A", "D")
    ])

    result = build_features(matches)

    assert result.iloc[2]["home_matches_last5"] == 1
    assert result.iloc[2]["home_points_last5"] == 3


def test_same_day_no_leakage():

    matches = pd.DataFrame([
        make_match(1, "2020-09-01", "A", "B", (2, 0)),
        make_match(2, "2020-09-01", "A", "C", (3, 0))
    ])

    result = build_features(matches)

    assert result.iloc[1]["home_matches_last5"] == 0


def test_last_five_matches():

    matches = [
        make_match(1, "2020-09-01", "A", "B", (0, 1))
    ]

    for i in range(2, 7):
        matches.append(
            make_match(
                i,
                f"2020-09-{i:02d}",
                "A",
                f"Team{i}",
                (2, 0)
            )
        )

    matches.append(
        make_match(7, "2020-09-07", "A", "C")
    )

    result = build_features(pd.DataFrame(matches))

    assert result.iloc[-1]["home_matches_last5"] == 5
    assert result.iloc[-1]["home_points_last5"] == 3
    assert result.iloc[-1]["home_win_rate_last5"] == 1


def test_history_resets_after_long_gap():

    matches = pd.DataFrame([
        make_match(1, "2020-08-01", "A", "B", (2, 0)),
        make_match(2, "2021-03-01", "A", "C")
    ])

    result = build_features(matches)

    assert result.iloc[1]["home_matches_last5"] == 0
def test_elo_no_leakage():

    matches = pd.DataFrame([
        make_match(1, "2020-09-01", "A", "B", (2, 0)),
        make_match(2, "2020-09-08", "A", "C")
    ])

    result = build_features(matches)

    assert result.iloc[0]["home_elo"] == 1500
    assert result.iloc[0]["away_elo"] == 1500

    assert result.iloc[1]["home_elo"] > 1500
    assert result.iloc[1]["away_elo"] == 1500
    
def test_venue_form():

    matches = pd.DataFrame([
        make_match(1, "2020-09-01", "A", "B", (2, 0)),
        make_match(2, "2020-09-08", "C", "A", (1, 0)),
        make_match(3, "2020-09-15", "A", "D"),
        make_match(4, "2020-09-22", "D", "A")
    ])

    result = build_features(matches)

    assert result.iloc[2]["home_at_home_points_last5"] == 3
    assert result.iloc[2]["home_points_last5"] == 1.5

    assert result.iloc[3]["away_at_away_points_last5"] == 0
    assert result.iloc[3]["away_points_last5"] == 1.5


def test_form_difference():

    matches = pd.DataFrame([
        make_match(1, "2020-09-01", "A", "B", (2, 0)),
        make_match(2, "2020-09-08", "A", "B")
    ])

    result = build_features(matches)

    assert result.iloc[1]["points_last5_difference"] == 3
    assert result.iloc[1]["goals_for_last5_difference"] == 2