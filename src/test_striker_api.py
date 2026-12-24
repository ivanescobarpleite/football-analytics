import os
from getpass import getpass

import requests

from dotenv import load_dotenv

load_dotenv()


BASE_URL = "https://mcp.strikerapi.com/v1"


def main():
    api_key = os.getenv("STRIKERAPI_API_KEY")

    if not api_key:
        api_key = getpass("Enter your API key: ")

    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json"
    }

    response = requests.post(
        f"{BASE_URL}/list_games",
        headers=headers,
        json={
            "league": "laliga",
            "season": 2026,
            "status": "final",
            "limit": 1
        },
        timeout=30
    )

    response.raise_for_status()

    games = response.json()["data"]["games"]

    if not games:
        print("No matches found")
        return

    game = games[0]

    print("\n--- MATCH ---")
    print(game["home"]["name"], "vs", game["away"]["name"])

    response = requests.post(
        f"{BASE_URL}/get_game",
        headers=headers,
        json={
            "league": "laliga",
            "game_id": game["game_id"]
        },
        timeout=30
    )

    response.raise_for_status()

    data = response.json()["data"]

    print("\n--- TEAM STATS ---")

    for team in data["team_stats"]:
        print(team)


if __name__ == "__main__":
    main()