from pathlib import Path
from collections import defaultdict, deque
from src.elo import EloRatings

import pandas as pd

from src.database_queries import get_matches


WINDOW = 5
MAX_GAP_DAYS = 180


def get_form(history, team, date):

    games = list(history[team])

    rest_days = None

    if games:
        rest_days = (date - games[-1]["date"]).days

        if rest_days > MAX_GAP_DAYS:
            games = []

    n = len(games)

    if n == 0:
        return {
            "matches_last5": 0,
            "points_last5": None,
            "goals_for_last5": None,
            "goals_against_last5": None,
            "win_rate_last5": None,
            "rest_days": rest_days
        }

    return {
        "matches_last5": n,

        "points_last5": sum(
            game["points"] for game in games
        ) / n,

        "goals_for_last5": sum(
            game["goals_for"] for game in games
        ) / n,

        "goals_against_last5": sum(
            game["goals_against"] for game in games
        ) / n,

        "win_rate_last5": sum(
            game["points"] == 3 for game in games
        ) / n,

        "rest_days": rest_days
    }


def update_history(history, team, date, goals_for, goals_against):

    games = history[team]

    if games and (date - games[-1]["date"]).days > MAX_GAP_DAYS:
        games.clear()

    if goals_for > goals_against:
        points = 3
    elif goals_for == goals_against:
        points = 1
    else:
        points = 0

    games.append({
        "date": date,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "points": points
    })


def build_features(matches=None):

    if matches is None:
        matches = get_matches()

    matches = matches.copy()

    matches["date"] = pd.to_datetime(
        matches["date"]
    ).dt.normalize()

    history = defaultdict(
        lambda: deque(maxlen=WINDOW)
    )

    venue_history = defaultdict(
        lambda: deque(maxlen=WINDOW)
    )

    elo = EloRatings()

    features = []

    for date, daily_matches in matches.groupby(
        "date", sort=True
    ):

        # Generate pre-match features

        for match in daily_matches.itertuples(index=False):

            row = {
                "match_id": match.match_id,
                "season": match.season,
                "date": date,
                "home_team": match.home_team,
                "away_team": match.away_team,
                "status": match.status,
                "target": match.result
            }

            # General form

            home_form = get_form(
                history, match.home_team, date
            )

            away_form = get_form(
                history, match.away_team, date
            )

            for key, value in home_form.items():
                row[f"home_{key}"] = value

            for key, value in away_form.items():
                row[f"away_{key}"] = value

            # Home and away performance

            home_venue_form = get_form(
                venue_history,
                (match.home_team, "home"),
                date
            )

            away_venue_form = get_form(
                venue_history,
                (match.away_team, "away"),
                date
            )

            for key, value in home_venue_form.items():
                if key != "rest_days":
                    row[f"home_at_home_{key}"] = value

            for key, value in away_venue_form.items():
                if key != "rest_days":
                    row[f"away_at_away_{key}"] = value

            # Form differences

            difference_columns = [
                "points_last5",
                "goals_for_last5",
                "goals_against_last5",
                "win_rate_last5"
            ]

            for column in difference_columns:

                home = home_form[column]
                away = away_form[column]

                row[f"{column}_difference"] = (
                    home - away
                    if home is not None and away is not None
                    else None
                )

            # Elo features

            row.update(
                elo.get_features(
                    match.home_team,
                    match.away_team
                )
            )

            features.append(row)

        # Update historical data

        results = []

        for match in daily_matches.itertuples(index=False):

            if match.status != "played":
                continue

            for side, team, gf, ga in [
                (
                    "home",
                    match.home_team,
                    match.home_goals,
                    match.away_goals
                ),
                (
                    "away",
                    match.away_team,
                    match.away_goals,
                    match.home_goals
                )
            ]:

                update_history(
                    history, team, date, gf, ga
                )

                update_history(
                    venue_history,
                    (team, side),
                    date, gf, ga
                )

            results.append((
                match.home_team,
                match.away_team,
                match.home_goals,
                match.away_goals
            ))

        elo.update_day(results)

    return pd.DataFrame(features)


if __name__ == "__main__":

    dataset = build_features()

    path = Path("data/processed/match_features.csv")
    dataset.to_csv(path, index=False)

    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")
    print(dataset.head(10).to_string(index=False))