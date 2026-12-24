from pathlib import Path
import pandas as pd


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
        "data/processed/matches_enriched.csv"
    )

    recent = pd.read_csv(
        "data/raw/strikerapi/recent_stats.csv",
        dtype={"game_id": str}
    )

    keys = ["season", "home_team", "away_team"]

    recent = recent.rename(columns={
        "game_id": "striker_game_id"
    })

    recent = recent[keys + ADVANCED_COLUMNS + [
        "striker_game_id",
        "home_xg_striker",
        "away_xg_striker"
    ]]

    dataset = matches.merge(
        recent,
        on=keys,
        how="left",
        suffixes=("", "_striker"),
        indicator=True,
        validate="one_to_one"
    )

    if (dataset["_merge"] == "both").sum() != len(recent):
        raise ValueError("Unmatched StrikerAPI matches")

    dataset = dataset.drop(columns="_merge")

    had_advanced = dataset[
        ADVANCED_COLUMNS
    ].notna().any(axis=1)

    filled = pd.Series(False, index=dataset.index)

    for column in ADVANCED_COLUMNS:
        incoming = f"{column}_striker"

        filled |= (
            dataset[column].isna() &
            dataset[incoming].notna()
        )

        dataset[column] = dataset[column].combine_first(
            dataset[incoming]
        )

        dataset = dataset.drop(columns=incoming)

    # Track data provenance

    dataset["advanced_stats_source"] = "missing"

    dataset.loc[
        had_advanced, "advanced_stats_source"
    ] = "11footy"

    dataset.loc[
        filled & ~had_advanced, "advanced_stats_source"
    ] = "StrikerAPI"

    dataset.loc[
        filled & had_advanced, "advanced_stats_source"
    ] = "mixed"

    # Update availability flags

    dataset["has_possession"] = dataset[
        ["home_possession", "away_possession"]
    ].notna().all(axis=1)

    dataset["has_xg_striker"] = dataset[
        ["home_xg_striker", "away_xg_striker"]
    ].notna().all(axis=1)

    # Recalculate passing accuracy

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

    if len(dataset) != len(matches):
        raise ValueError("Unexpected match count")

    path = Path("data/processed/matches_final.csv")
    dataset.to_csv(path, index=False)

    print("\n--- FINAL DATASET ---")
    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")
    print(f"Duplicates: {dataset.duplicated().sum()}")

    print("\n--- COVERAGE BY SEASON ---")

    print(dataset.groupby("season").agg(
        matches=("season", "size"),
        possession=("has_possession", "sum"),
        understat_xg=("has_xg", "sum"),
        striker_xg=("has_xg_striker", "sum")
    ))

    print("\n--- DATA SOURCES ---")
    print(dataset["advanced_stats_source"].value_counts())

    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()