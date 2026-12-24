from pathlib import Path
import pandas as pd
import requests


BASE_URL = (
    "https://raw.githubusercontent.com/"
    "openfootball/football.json/master"
)


def download_fixtures(season="2026-27"):
    url = f"{BASE_URL}/{season}/es.1.json"

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    matches = response.json()["matches"]

    fixtures = []

    for match in matches:

        score = match.get("score")

        if isinstance(score, dict):
            full_time = score.get("ft")
        elif isinstance(score, list):
            full_time = score
        else:
            full_time = None

        has_result = (
            isinstance(full_time, list)
            and len(full_time) == 2
            and all(isinstance(goal, int) for goal in full_time)
        )

        fixtures.append({
            "season": season,
            "round": match.get("round"),
            "date": match.get("date"),
            "time": match.get("time"),
            "home_team": match["team1"],
            "away_team": match["team2"],
            "has_result": has_result
        })

    df = pd.DataFrame(fixtures)

    df["date"] = pd.to_datetime(df["date"])

    today = pd.Timestamp.today().normalize()

    df = df[
        (~df["has_result"]) & (df["date"] >= today)
    ].copy()

    return df.sort_values("date").reset_index(drop=True)


if __name__ == "__main__":
    fixtures = download_fixtures()

    path = Path("data/upcoming_matches.csv")
    path.parent.mkdir(parents=True, exist_ok=True)

    fixtures.to_csv(path, index=False)

    print(f"Upcoming matches: {len(fixtures)}")
    print(fixtures.head(10).to_string(index=False))