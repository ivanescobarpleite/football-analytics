from pathlib import Path
from io import BytesIO

import pandas as pd
import requests


BASE_URL = "https://www.xgtables.io/history/la-liga"


def download_season(year):
    url = f"{BASE_URL}/{year}/fixtures.csv"

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    return pd.read_csv(BytesIO(response.content))


def main():
    output_dir = Path("data/raw/understat")
    output_dir.mkdir(parents=True, exist_ok=True)

    for year in range(2020, 2026):
        season = f"{year}-{str(year + 1)[-2:]}"
        matches = download_season(year)

        required = {
            "date", "home", "away",
            "home_xg", "away_xg"
        }

        if not required.issubset(matches.columns):
            raise ValueError(f"Missing columns: {season}")

        path = output_dir / f"matches_{season}.csv"
        matches.to_csv(path, index=False)

        print(
            f"{season}: {len(matches)} matches, "
            f"{len(matches.columns)} columns"
        )

    print("\nDownload completed.")


if __name__ == "__main__":
    main()