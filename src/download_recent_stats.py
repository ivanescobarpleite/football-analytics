from pathlib import Path
import os
import json
import time

import pandas as pd
import requests

from dotenv import load_dotenv

load_dotenv()


BASE_URL = "https://mcp.strikerapi.com/v1"

STATS = {
    "possession_pct": "possession",
    "passes": "passes",
    "accurate_passes": "accurate_passes",
    "tackles": "tackles",
    "interceptions": "interceptions",
    "saves": "saves",
    "xg": "xg_striker"
}


def download_game(game_id, api_key):
    response = requests.post(
        f"{BASE_URL}/get_game",
        headers={"x-api-key": api_key},
        json={
            "league": "laliga",
            "game_id": game_id
        },
        timeout=30
    )

    response.raise_for_status()

    return response.json()["data"]


def main():
    api_key = os.getenv("STRIKERAPI_API_KEY")

    if not api_key:
        raise ValueError("Missing API key in .env")

    output_dir = Path("data/raw/strikerapi")
    cache_dir = output_dir / "games"
    cache_dir.mkdir(parents=True, exist_ok=True)

    matches = pd.read_csv(
        output_dir / "missing_game_ids.csv",
        dtype={"game_id": str}
    )

    rows = []

    for i, match in enumerate(
        matches.itertuples(index=False), start=1
    ):
        game_id = match.game_id
        cache_path = cache_dir / f"{game_id}.json"

        if cache_path.exists():
            row = json.loads(
                cache_path.read_text(encoding="utf-8")
            )

            print(f"[{i}/{len(matches)}] Cached")

        else:
            data = download_game(game_id, api_key)

            row = {
                "game_id": game_id,
                "season": "2026-27",
                "date": match.date,
                "home_team": match.home_team,
                "away_team": match.away_team
            }

            for team in data["team_stats"]:
                side = "home" if team["home"] else "away"

                for api_name, column in STATS.items():
                    row[f"{side}_{column}"] = team.get(
                        api_name
                    )

            cache_path.write_text(
                json.dumps(row, indent=2),
                encoding="utf-8"
            )

            print(
                f"[{i}/{len(matches)}] "
                f"{match.home_team} vs {match.away_team}"
            )

            time.sleep(1.2)

        rows.append(row)

    dataset = pd.DataFrame(rows)

    path = output_dir / "recent_stats.csv"
    dataset.to_csv(path, index=False)

    print("\n--- DOWNLOAD SUMMARY ---")
    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")

    print("\n--- MISSING VALUES ---")
    print(dataset.isna().sum())

    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()