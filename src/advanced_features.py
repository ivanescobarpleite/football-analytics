from pathlib import Path
from collections import defaultdict, deque

import pandas as pd

from src.feature_engineering import (
    build_features,
    WINDOW,
    MAX_GAP_DAYS
)


STATS = [
    "possession",
    "passes",
    "pass_accuracy",
    "tackles",
    "interceptions",
    "saves"
]


def get_advanced_form(history, team, date):

    games = list(history[team])

    if games:
        gap = (date - games[-1]["date"]).days

        if gap > MAX_GAP_DAYS:
            games = []

    features = {
        "advanced_matches_last5": sum(
            all(pd.notna(game[stat]) for stat in STATS)
            for game in games
        )
    }

    for stat in STATS:

        values = [
            game[stat] for game in games
            if pd.notna(game[stat])
        ]

        features[f"{stat}_last5"] = (
            sum(values) / len(values)
            if values else None
        )

    return features


def build_advanced_features(matches):

    matches = matches.copy()

    matches["date"] = pd.to_datetime(
        matches["date"]
    ).dt.normalize()

    base = build_features(matches)

    history = defaultdict(
        lambda: deque(maxlen=WINDOW)
    )

    advanced_rows = []

    for date, daily_matches in matches.groupby(
        "date", sort=True
    ):

        # Generate features before updating history

        for match in daily_matches.itertuples(index=False):

            row = {"match_id": match.match_id}

            home = get_advanced_form(
                history, match.home_team, date
            )

            away = get_advanced_form(
                history, match.away_team, date
            )

            for key, value in home.items():
                row[f"home_{key}"] = value

            for key, value in away.items():
                row[f"away_{key}"] = value

            # Differences between both teams

            for stat in STATS:

                key = f"{stat}_last5"

                h = home[key]
                a = away[key]

                row[f"{key}_difference"] = (
                    h - a
                    if h is not None and a is not None
                    else None
                )

            advanced_rows.append(row)

        # Update history using completed matches

        for match in daily_matches.itertuples(index=False):

            if match.status != "played":
                continue

            for side, team in [
                ("home", match.home_team),
                ("away", match.away_team)
            ]:

                games = history[team]

                if games:
                    gap = (date - games[-1]["date"]).days

                    if gap > MAX_GAP_DAYS:
                        games.clear()

                game = {"date": date}

                for stat in STATS:

                    game[stat] = getattr(
                        match,
                        f"{side}_{stat}",
                        None
                    )

                games.append(game)

    advanced = pd.DataFrame(advanced_rows)

    return base.merge(
        advanced,
        on="match_id",
        how="left",
        validate="one_to_one"
    )


if __name__ == "__main__":

    matches = pd.read_csv(
        "data/processed/ml_matches_v2.csv"
    )

    dataset = build_advanced_features(matches)

    path = Path("data/processed/ml_dataset_v2.csv")
    dataset.to_csv(path, index=False)

    print("--- V2 FEATURES ---")
    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")
    print(f"Predictive features: {len(dataset.columns) - 7}")

    print("\n--- NEW FEATURES ---")
    print(dataset.columns[37:].tolist())

    print(f"\nSaved to {path}")