from pathlib import Path
from getpass import getpass
import os

import pandas as pd
import requests

from src.team_names import normalize_team_name

from dotenv import load_dotenv

load_dotenv()


BASE_URL = "https://mcp.strikerapi.com/v1"


def main():
    api_key = os.getenv("STRIKERAPI_API_KEY")

    if not api_key:
        api_key = getpass("Enter your API key: ")

    headers = {"x-api-key": api_key}

    matches = pd.read_csv(
        "data/processed/matches_enriched.csv"
    )

    missing = matches[
        (matches["season"] == "2026-27") &
        (matches["home_possession"].isna() |
         matches["away_possession"].isna())
    ].copy()

    print(f"Matches to complete: {len(missing)}")

    games = []
    offset = 0

    while True:
        response = requests.post(
            f"{BASE_URL}/list_games",
            headers=headers,
            json={
                "league": "laliga",
                "season": 2026,
                "status": "final",
                "limit": 50,
                "offset": offset
            },
            timeout=30
        )

        response.raise_for_status()

        data = response.json()["data"]

        games.extend(data["games"])

        next_offset = data.get("next_offset")

        if next_offset is None or not data["games"]:
            break

        if next_offset <= offset:
            raise ValueError("Invalid pagination offset")

        offset = next_offset

    print(f"API matches: {len(games)}")

    rows = []

    for game in games:
        rows.append({
            "game_id": game["game_id"],
            "home_team": normalize_team_name(
                game["home"]["name"]
            ),
            "away_team": normalize_team_name(
                game["away"]["name"]
            ),
            "api_home_goals": game["home"]["score"],
            "api_away_goals": game["away"]["score"]
        })

    api_matches = pd.DataFrame(rows)

    merged = missing.merge(
        api_matches,
        on=["home_team", "away_team"],
        how="left",
        validate="one_to_one"
    )

    unresolved = merged[merged["game_id"].isna()]

    print(f"Identified: {merged['game_id'].notna().sum()}")
    print(f"Unresolved: {len(unresolved)}")

    if not unresolved.empty:
        print(unresolved[
            ["home_team", "away_team"]
        ].to_string(index=False))

        print("\n--- API TEAM NAMES ---")
        print(sorted(
            set(api_matches["home_team"]) |
            set(api_matches["away_team"])
        ))

        return

    different_scores = merged[
        (merged["home_goals"] != merged["api_home_goals"]) |
        (merged["away_goals"] != merged["api_away_goals"])
    ]

    print(f"Different scores: {len(different_scores)}")

    if not different_scores.empty:
        print(different_scores[
            ["home_team", "away_team"]
        ].to_string(index=False))
        return

    path = Path("data/raw/strikerapi/missing_game_ids.csv")
    path.parent.mkdir(parents=True, exist_ok=True)

    merged[
        ["game_id", "date", "home_team", "away_team"]
    ].to_csv(path, index=False)

    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()