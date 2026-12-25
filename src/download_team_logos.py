from pathlib import Path
from contextlib import closing
import os
import json
import sqlite3

import requests

from dotenv import load_dotenv
from src.team_names import normalize_team_name
from src.database_queries import DATABASE_PATH


ROOT = Path(__file__).resolve().parents[1]

OUTPUT_PATH = ROOT / "frontend/public/team-logos.json"

BASE_URL = "https://mcp.strikerapi.com/v1"

load_dotenv(ROOT / ".env")


def main():

    api_key = os.getenv("STRIKERAPI_API_KEY")

    if not api_key:
        raise ValueError("Missing API key")

    with closing(sqlite3.connect(DATABASE_PATH)) as conn:

        known_teams = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM teams"
            ).fetchall()
        }

    logos = {}

    for season in [2026, 2025]:

        response = requests.post(
            f"{BASE_URL}/list_teams",
            headers={"x-api-key": api_key},
            json={
                "league": "laliga",
                "season": season
            },
            timeout=30
        )

        response.raise_for_status()

        teams = response.json()["data"]["teams"]

        print(f"\n--- SEASON {season} ---")

        for team in teams:

            name = normalize_team_name(
                team["name"]
            )

            logo = team.get("logo")

            if name not in known_teams:
                print(f"Unmatched team: {name}")
                continue

            if logo and logo.startswith("https://"):

                logos.setdefault(name, logo)

                print(f"{name}: OK")

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_PATH.write_text(
        json.dumps(
            logos,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print(f"\nLogos available: {len(logos)}")

    print("\n--- MISSING LOGOS ---")
    print(sorted(known_teams - set(logos)))

    print(f"\nSaved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()