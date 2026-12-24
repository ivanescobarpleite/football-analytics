from pathlib import Path
import pandas as pd

from src.download_data import download_matches, clean_matches


def build_dataset():
    seasons = [
        "2020-21",
        "2021-22",
        "2022-23",
        "2023-24",
        "2024-25",
        "2025-26"
    ]

    all_matches = []

    for season in seasons:
        matches = download_matches(season)
        matches = clean_matches(matches)

        matches["season"] = season

        if len(matches) != 380:
            raise ValueError(f"Incomplete season: {season}")

        all_matches.append(matches)

        print(f"{season}: {len(matches)} matches")

    dataset = pd.concat(all_matches, ignore_index=True)
    dataset = dataset.sort_values("date").reset_index(drop=True)

    return dataset


if __name__ == "__main__":
    dataset = build_dataset()

    path = Path("data/historical_matches.csv")
    dataset.to_csv(path, index=False)

    print(f"\nTotal matches: {len(dataset)}")
    print(dataset.head())