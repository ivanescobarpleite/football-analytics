from pathlib import Path
from io import BytesIO

import pandas as pd
import requests


BASE_URL = "https://www.football-data.co.uk/mmz4281"

SEASONS = {
    "2020-21": "2021",
    "2021-22": "2122",
    "2022-23": "2223",
    "2023-24": "2324",
    "2024-25": "2425",
    "2025-26": "2526",
    "2026-27": "2627"
}


def download_season(season):
    code = SEASONS[season]
    url = f"{BASE_URL}/{code}/SP1.csv"

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    return pd.read_csv(BytesIO(response.content))


def main():
    output_dir = Path("data/raw/football_data")
    output_dir.mkdir(parents=True, exist_ok=True)

    for season in SEASONS:
        matches = download_season(season)

        path = output_dir / f"matches_{season}.csv"
        matches.to_csv(path, index=False)

        print(
            f"{season}: {len(matches)} matches, "
            f"{len(matches.columns)} columns"
        )

    print("\nDownload completed.")


if __name__ == "__main__":
    main()