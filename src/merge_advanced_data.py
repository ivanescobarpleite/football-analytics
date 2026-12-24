from pathlib import Path
import pandas as pd

from src.team_names import normalize_team_name


ADVANCED_COLUMNS = [
    "home_possession",
    "away_possession",
    "home_passes",
    "away_passes",
    "home_accurate_passes",
    "away_accurate_passes",
    "home_tackles",
    "away_tackles",
    "home_interceptions",
    "away_interceptions",
    "home_saves",
    "away_saves",
    "home_xg_11footy",
    "away_xg_11footy"
]


def merge_advanced_data():
    matches = pd.read_csv("data/processed/matches.csv")

    advanced = pd.read_csv(
        "data/raw/11footy/matches_advanced.csv"
    )

    for df in [matches, advanced]:
        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    keys = ["season", "home_team", "away_team"]

    advanced = advanced[keys + ADVANCED_COLUMNS]

    dataset = matches.merge(
        advanced,
        on=keys,
        how="left",
        validate="one_to_one"
    )

    dataset["has_possession"] = dataset[
        ["home_possession", "away_possession"]
    ].notna().all(axis=1)

    dataset["has_xg_11footy"] = dataset[
        ["home_xg_11footy", "away_xg_11footy"]
    ].notna().all(axis=1)

    # Calculate passing accuracy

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
        ["date", "time"]
    ).reset_index(drop=True)

    if len(dataset) != len(matches):
        raise ValueError("Unexpected number of matches")

    return dataset


if __name__ == "__main__":
    dataset = merge_advanced_data()

    path = Path("data/processed/matches_enriched.csv")
    dataset.to_csv(path, index=False)

    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")
    print(f"Matches with xG: {dataset['has_xg'].sum()}")
    print(
        f"Matches with possession: "
        f"{dataset['has_possession'].sum()}"
    )
    print(
        f"Matches with 11footy xG: "
        f"{dataset['has_xg_11footy'].sum()}"
    )
    print(f"Duplicates: {dataset.duplicated().sum()}")

    print(f"\nSaved to {path}")