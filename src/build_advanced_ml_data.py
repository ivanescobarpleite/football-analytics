from pathlib import Path
import pandas as pd

from src.team_names import normalize_team_name


STATS = [
    "possession",
    "passes",
    "accurate_passes",
    "tackles",
    "interceptions",
    "saves"
]

ADVANCED_COLUMNS = [
    f"{side}_{stat}"
    for side in ["home", "away"]
    for stat in STATS
]


def main():

    matches = pd.read_csv(
        "data/processed/openfootball_history.csv"
    )

    advanced = pd.read_csv(
        "data/raw/11footy/matches_advanced.csv"
    )

    advanced = advanced[
        advanced["season"] != "2026-27"
    ].copy()

    for df in [matches, advanced]:

        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    keys = ["season", "home_team", "away_team"]

    advanced = advanced[keys + [
        "date", "home_goals", "away_goals"
    ] + ADVANCED_COLUMNS]

    dataset = matches.merge(
        advanced,
        on=keys,
        how="outer",
        suffixes=("", "_11footy"),
        indicator=True,
        validate="one_to_one"
    )

    print("--- MATCH VALIDATION ---")
    print(dataset["_merge"].value_counts())

    unmatched = dataset[dataset["_merge"] != "both"]

    if not unmatched.empty:
        print(unmatched[keys + ["_merge"]].head(20))
        raise ValueError("Unmatched historical matches")

    different_scores = dataset[
        (dataset["home_goals"] !=
         dataset["home_goals_11footy"]) |
        (dataset["away_goals"] !=
         dataset["away_goals_11footy"])
    ]

    print(f"\nDifferent scores: {len(different_scores)}")

    if not different_scores.empty:
        raise ValueError("Different match scores")

    dataset = dataset.drop(columns=[
        "_merge",
        "date_11footy",
        "home_goals_11footy",
        "away_goals_11footy"
    ])

    for side in ["home", "away"]:

        passes = dataset[f"{side}_passes"]
        accurate = dataset[f"{side}_accurate_passes"]

        valid = (
            (passes > 0) &
            (accurate >= 0) &
            (accurate <= passes)
        )

        dataset[f"{side}_pass_accuracy"] = (
            accurate.div(passes.where(valid)) * 100
        )

    dataset = dataset.sort_values(
        "date"
    ).reset_index(drop=True)

    path = Path("data/processed/ml_matches_v2.csv")
    dataset.to_csv(path, index=False)

    print("\n--- V2 DATASET ---")
    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")

    print("\n--- MISSING VALUES ---")
    print(dataset.isna().sum())

    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()