from pathlib import Path
import lzma
import shutil
import sqlite3

import pandas as pd
import requests


API_URL = (
    "https://api.github.com/repos/"
    "fm-devlab/11footy-dataset/releases/latest"
)


def main():
    output_dir = Path("data/raw/11footy")
    output_dir.mkdir(parents=True, exist_ok=True)

    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()

    release = response.json()

    print(f"Release: {release['tag_name']}")

    asset = next(
        (
            item for item in release["assets"]
            if item["name"] == "spain.la-liga.db.xz"
        ),
        None
    )

    if asset is None:
        print("Available files:")

        for item in release["assets"]:
            print(item["name"])

        raise ValueError("La Liga database not found")

    compressed_path = output_dir / asset["name"]

    print("Downloading database...")

    with requests.get(
        asset["browser_download_url"],
        stream=True,
        timeout=120
    ) as response:

        response.raise_for_status()

        with compressed_path.open("wb") as file:
            for chunk in response.iter_content(1024 * 1024):
                if chunk:
                    file.write(chunk)

    database_path = output_dir / "la_liga.db"

    print("Extracting database...")

    with lzma.open(compressed_path, "rb") as source:
        with database_path.open("wb") as destination:
            shutil.copyfileobj(source, destination)

    print(f"Saved to {database_path}")

    with sqlite3.connect(database_path) as conn:

        query = """
            SELECT
                s.season,
                COUNT(*) AS matches
            FROM matches m
            JOIN seasons s
                ON m.season_id = s.season_id
            WHERE s.season BETWEEN 2020 AND 2026
                AND m.home_goals IS NOT NULL
                AND m.away_goals IS NOT NULL
            GROUP BY s.season
            ORDER BY s.season
        """

        df = pd.read_sql_query(query, conn)

        print("\n--- AVAILABLE MATCHES ---")
        print(df.to_string(index=False))


if __name__ == "__main__":
    main()