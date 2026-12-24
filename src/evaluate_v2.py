from pathlib import Path
import os

import pandas as pd
import joblib

from dotenv import load_dotenv
from sklearn.base import clone
from sklearn.metrics import accuracy_score, log_loss

from src.predict_upcoming import download_current_games
from src.advanced_features import build_advanced_features
from src.team_names import normalize_team_name

load_dotenv()


STATS = [
    "possession",
    "passes",
    "accurate_passes",
    "tackles",
    "interceptions",
    "saves"
]

COLUMNS = [
    f"{side}_{stat}"
    for side in ["home", "away"]
    for stat in STATS
]


def main():

    historical = pd.read_csv(
        "data/processed/ml_matches_v2.csv"
    )

    current = download_current_games(
        os.environ["STRIKERAPI_API_KEY"],
        "final"
    )

    footy = pd.read_csv(
        "data/raw/11footy/matches_advanced.csv"
    )

    footy = footy[footy["season"] == "2026-27"]

    striker = pd.read_csv(
        "data/raw/strikerapi/recent_stats.csv"
    )

    keys = ["season", "home_team", "away_team"]

    advanced = pd.concat([
        footy[keys + COLUMNS],
        striker[keys + COLUMNS]
    ], ignore_index=True)

    for df in [current, historical, advanced]:

        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    current = current.merge(
        advanced,
        on=keys,
        how="left",
        validate="one_to_one"
    )

    for side in ["home", "away"]:

        passes = current[f"{side}_passes"]
        accurate = current[f"{side}_accurate_passes"]

        valid = (
            (passes > 0) &
            (accurate >= 0) &
            (accurate <= passes)
        )

        current[f"{side}_pass_accuracy"] = (
            accurate.div(passes.where(valid)) * 100
        )

    matches = pd.concat(
        [historical, current],
        ignore_index=True
    )

    matches["match_id"] = matches.index + 1

    dataset = build_advanced_features(matches)

    train = dataset[
        dataset["season"] != "2026-27"
    ]

    test = dataset[
        dataset["season"] == "2026-27"
    ]

    print(f"Training matches: {len(train)}")
    print(f"Test matches: {len(test)}")

    results = []

    for version in ["v1_logistic", "v2_logistic"]:

        artifact = joblib.load(
            f"models/v2_candidates/{version}.joblib"
        )

        model = clone(artifact["model"])

        encoder = artifact["encoder"]
        features = artifact["features"]

        X_train = train[features]
        X_test = test[features]

        y_train = encoder.transform(train["target"])
        y_test = encoder.transform(test["target"])

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)
        probabilities = model.predict_proba(X_test)

        results.append({
            "Model": version,
            "Accuracy": accuracy_score(
                y_test, predictions
            ),
            "Log Loss": log_loss(
                y_test, probabilities
            )
        })

    comparison = pd.DataFrame(results)

    print("\n--- CURRENT SEASON EVALUATION ---")
    print(comparison.round(4).to_string(index=False))

    comparison.to_csv(
        Path("models/v2_candidates/current_season_evaluation.csv"),
        index=False
    )


if __name__ == "__main__":
    main()