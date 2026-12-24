import requests
import pandas as pd


def download_matches(season):
    url = f"https://raw.githubusercontent.com/openfootball/football.json/master/{season}/es.1.json"

    response = requests.get(url, timeout=30) # Downloads data using HTTP
    response.raise_for_status() # Detects errors in petition

    data = response.json() # Converts answer to dictionary
    matches = pd.json_normalize(data["matches"]) # Transforms matches into a table

    return matches

def clean_matches(matches):
    matches = matches.copy()

    if "score" in matches.columns:
        matches["score.ft"] = matches["score.ft"].fillna(
            matches["score"]
        )

    matches = matches.dropna(subset=["score.ft"])

    clean = pd.DataFrame({
        "date": pd.to_datetime(matches["date"]),
        "home_team": matches["team1"],
        "away_team": matches["team2"],
        "home_goals": matches["score.ft"].str[0],
        "away_goals": matches["score.ft"].str[1]
    })

    return clean.reset_index(drop=True)

if __name__ == "__main__":
    matches = download_matches("2025-26")
    matches = clean_matches(matches)

    matches.to_csv("data/matches_2025-26.csv", index=False)

    print(matches.head())
    print(f"Total completed matches: {len(matches)}")