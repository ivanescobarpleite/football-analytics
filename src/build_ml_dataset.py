from pathlib import Path

import pandas as pd
import requests

from src.feature_engineering import build_features
from src.team_names import normalize_team_name


BASE_URL = (
    "https://raw.githubusercontent.com/"
    "openfootball/football.json/master"
)


def download_open_matches():

    rows = []

    for year in range(2020, 2026):

        season = f"{year}-{str(year + 1)[-2:]}"
        url = f"{BASE_URL}/{season}/es.1.json"

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        season_matches = []

        for match in response.json()["matches"]:

            score = match.get("score")

            if isinstance(score, dict):
                score = score.get("ft")

            if not (
                isinstance(score, list)
                and len(score) == 2
                and all(isinstance(goal, int) for goal in score)
            ):
                continue

            home_goals, away_goals = score

            if home_goals > away_goals:
                result = "H"
            elif home_goals < away_goals:
                result = "A"
            else:
                result = "D"

            season_matches.append({
                "season": season,
                "date": match["date"],
                "home_team": normalize_team_name(match["team1"]),
                "away_team": normalize_team_name(match["team2"]),
                "home_goals": home_goals,
                "away_goals": away_goals,
                "result": result,
                "status": "played"
            })

        if len(season_matches) != 380:
            raise ValueError(f"Incomplete season: {season}")

        rows.extend(season_matches)

        print(f"{season}: {len(season_matches)} matches")

    matches = pd.DataFrame(rows)

    matches = matches.sort_values(
        "date"
    ).reset_index(drop=True)

    matches["match_id"] = matches.index + 1

    if matches.duplicated(
        subset=["season", "home_team", "away_team"]
    ).any():
        raise ValueError("Duplicated matches")

    return matches


if __name__ == "__main__":

    matches = download_open_matches()

    dataset = build_features(matches)

    path = Path("data/processed/ml_dataset.csv")
    history_path = Path("data/processed/openfootball_history.csv")

    path.parent.mkdir(parents=True, exist_ok=True)

    matches.to_csv(history_path, index=False)
    dataset.to_csv(path, index=False)

    print("\n--- ML DATASET ---")
    print(f"Total matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")

    print("\n--- TARGET DISTRIBUTION ---")
    print(dataset["target"].value_counts())

    print("\n--- TEAMS ---")

    print(sorted(
        set(dataset["home_team"]) |
        set(dataset["away_team"])
    ))

    print(f"\nSaved to {path}")
    print(f"History saved to {history_path}")