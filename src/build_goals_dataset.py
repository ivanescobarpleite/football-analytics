from pathlib import Path

import pandas as pd


FEATURES_PATH = Path("data/processed/ml_dataset.csv")
HISTORY_PATH = Path("data/processed/openfootball_history.csv")
OUTPUT_PATH = Path("data/processed/goals_dataset.csv")

KEYS = [
    "season",
    "home_team",
    "away_team",
    "date"
]


def build_goals_dataset():

    features = pd.read_csv(FEATURES_PATH)
    history = pd.read_csv(HISTORY_PATH)

    features["date"] = pd.to_datetime(
        features["date"]
    ).dt.normalize()

    history["date"] = pd.to_datetime(
        history["date"]
    ).dt.normalize()

    history = history[
        KEYS + ["home_goals", "away_goals"]
    ].copy()

    dataset = features.merge(
        history,
        on=KEYS,
        how="left",
        validate="one_to_one",
        indicator=True
    )

    print("--- MATCH VALIDATION ---")
    print(dataset["_merge"].value_counts())

    if not dataset["_merge"].eq("both").all():
        raise ValueError("Unmatched historical matches")

    dataset = dataset.drop(columns="_merge")

    goal_columns = ["home_goals", "away_goals"]

    if dataset[goal_columns].isna().any().any():
        raise ValueError("Missing goals")

    for column in goal_columns:

        values = pd.to_numeric(
            dataset[column],
            errors="raise"
        )

        if ((values < 0) | (values % 1 != 0)).any():
            raise ValueError(f"Invalid values in {column}")

        dataset[column] = values.astype(int)

    calculated_result = pd.Series(
        "D",
        index=dataset.index
    )

    calculated_result[
        dataset["home_goals"] > dataset["away_goals"]
    ] = "H"

    calculated_result[
        dataset["home_goals"] < dataset["away_goals"]
    ] = "A"

    differences = (
        calculated_result != dataset["target"]
    ).sum()

    print("\n--- RESULT VALIDATION ---")
    print(f"Different results: {differences}")

    if differences:
        raise ValueError("Inconsistent match results")

    dataset = dataset.sort_values(
        "date"
    ).reset_index(drop=True)

    return dataset


if __name__ == "__main__":

    dataset = build_goals_dataset()

    print("\n--- DATASET SUMMARY ---")
    print(f"Matches: {len(dataset)}")
    print(f"Columns: {len(dataset.columns)}")

    print("\n--- MATCHES BY SEASON ---")
    print(dataset.groupby("season").size())

    print("\n--- AVERAGE GOALS ---")
    print(dataset[["home_goals", "away_goals"]].mean())

    print("\n--- SAMPLE ---")
    print(
        dataset[
            [
                "date",
                "home_team",
                "away_team",
                "home_goals",
                "away_goals",
                "target"
            ]
        ].head(10).to_string(index=False)
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    dataset.to_csv(OUTPUT_PATH, index=False)

    print(f"\nSaved to {OUTPUT_PATH}")