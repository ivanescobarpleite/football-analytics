from pathlib import Path
import pandas as pd

from src.team_names import normalize_team_name


def merge_datasets():
    matches = pd.read_csv("data/extended_matches.csv")

    all_xg = []

    for path in sorted(
        Path("data/raw/understat").glob("matches_*.csv")
    ):
        df = pd.read_csv(path)

        df["season"] = path.stem.replace("matches_", "")

        all_xg.append(df)

    xg = pd.concat(all_xg, ignore_index=True)

    xg = xg.rename(columns={
        "home": "home_team",
        "away": "away_team"
    })

    for df in [matches, xg]:
        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    if "totals_unreliable" in xg.columns:
        unreliable = (
            xg["totals_unreliable"]
            .astype(str)
            .str.lower()
            .eq("true")
        )

        xg.loc[
            unreliable, ["home_xg", "away_xg"]
        ] = float("nan")

    keys = ["season", "home_team", "away_team"]

    xg = xg[keys + ["home_xg", "away_xg"]]

    dataset = matches.merge(
        xg,
        on=keys,
        how="left",
        validate="one_to_one"
    )

    dataset["has_xg"] = dataset[
        ["home_xg", "away_xg"]
    ].notna().all(axis=1)

    dataset = dataset.sort_values(
        ["date", "time"]
    ).reset_index(drop=True)

    if len(dataset) != len(matches):
        raise ValueError("Unexpected number of matches")

    return dataset


if __name__ == "__main__":
    dataset = merge_datasets()

    path = Path("data/processed/matches.csv")
    path.parent.mkdir(parents=True, exist_ok=True)

    dataset.to_csv(path, index=False)

    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")
    print(f"Matches with xG: {dataset['has_xg'].sum()}")
    print(f"Matches without xG: {(~dataset['has_xg']).sum()}")
    print(f"Duplicates: {dataset.duplicated().sum()}")

    print(f"\nSaved to {path}")