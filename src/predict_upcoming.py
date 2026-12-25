from pathlib import Path
import os

import pandas as pd
import requests
import joblib

from dotenv import load_dotenv

from src.build_ml_dataset import download_open_matches
from src.feature_engineering import build_features
from src.team_names import normalize_team_name
from src.prediction_store import save_predictions
from src.score_predictions import predict_scores
from src.sync_current_season import sync_current_season
from src.sync_advanced_stats import sync_advanced_stats

load_dotenv()


BASE_URL = "https://mcp.strikerapi.com/v1"


def download_current_games(api_key, status):

    games = []
    offset = 0

    while True:

        response = requests.post(
            f"{BASE_URL}/list_games",
            headers={"x-api-key": api_key},
            json={
                "league": "laliga",
                "season": 2026,
                "status": status,
                "limit": 50,
                "offset": offset,
                "timezone": "Europe/Madrid"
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

    rows = []

    for game in games:

        played = status == "final"

        home_goals = game["home"]["score"] if played else None
        away_goals = game["away"]["score"] if played else None

        result = None

        if played:
            if home_goals is None or away_goals is None:
                raise ValueError("Missing final score")

            if home_goals > away_goals:
                result = "H"
            elif home_goals < away_goals:
                result = "A"
            else:
                result = "D"

        rows.append({
            "striker_game_id": game.get("game_id") or game.get("id"),
            "season": "2026-27",
            "date": game["date"],
            "home_team": normalize_team_name(
                game["home"]["name"]
            ),
            "away_team": normalize_team_name(
                game["away"]["name"]
            ),
            "home_goals": home_goals,
            "away_goals": away_goals,
            "result": result,
            "status": "played" if played else "scheduled"
        })

    return pd.DataFrame(rows)


def main():

    api_key = os.getenv("STRIKERAPI_API_KEY")

    if not api_key:
        raise ValueError("Missing API key")

    # Load historical OpenFootball results

    history_path = Path(
        "data/processed/openfootball_history.csv"
    )

    if history_path.exists():

        historical = pd.read_csv(history_path)

    else:

        historical = download_open_matches()

        historical.to_csv(history_path, index=False)

    # Download current results and fixtures
    played = download_current_games(api_key, "final")
    upcoming = download_current_games(api_key, "scheduled")
    sync_current_season(played, upcoming)
    max_downloads = int(
    os.getenv("STRIKERAPI_MAX_STATS_DOWNLOADS", "15")
    )

    sync_advanced_stats(
        played,
        api_key,
        max_downloads=max_downloads
    )
    
    print(f"Current played matches: {len(played)}")
    print(f"Upcoming matches: {len(upcoming)}")

    matches = pd.concat(
        [historical, played, upcoming],
        ignore_index=True
    )

    keys = ["season", "home_team", "away_team"]

    if matches.duplicated(subset=keys).any():
        raise ValueError("Duplicated matches")

    matches["match_id"] = matches.index + 1

    # Generate predictive features

    features = build_features(matches)

    today = pd.Timestamp.now(
        tz="Europe/Madrid"
    ).tz_localize(None).normalize()

    future = features[
        (features["status"] == "scheduled") &
        (features["date"] >= today)
    ].copy()

    if future.empty:
        print("No upcoming matches found")
        return

   # Select the next match of each team

    first_date = future["date"].min()

    team_dates = pd.concat([
        future[["home_team", "date"]].rename(
            columns={"home_team": "team"}
        ),
        future[["away_team", "date"]].rename(
            columns={"away_team": "team"}
        )
    ])

    next_dates = team_dates.groupby("team")["date"].min()

    future = future[
        (future["date"] < first_date + pd.Timedelta(days=7)) &
        (future["date"] == future["home_team"].map(next_dates)) &
        (future["date"] == future["away_team"].map(next_dates))
    ].copy()
    
    # Load production classification model

    artifact = joblib.load(
        "models/production_model.joblib"
    )

    model = artifact["model"]
    encoder = artifact["encoder"]

    X = future[artifact["features"]]

    probabilities = model.predict_proba(X)

    predictions = future[[
        "season",
        "date",
        "home_team",
        "away_team"
    ]].copy()

    for i, label in enumerate(encoder.classes_):
        predictions[f"prob_{label}"] = probabilities[:, i]

    predictions["prediction"] = encoder.inverse_transform(
        model.predict(X)
    )

    # Predict exact scores

    scores = predict_scores(future)

    combined = predictions.join(
        scores,
        validate="one_to_one"
    )

    combined["predicted_score"] = (
        combined["predicted_home_score"].astype(str)
        + "-"
        + combined["predicted_away_score"].astype(str)
    )

    # Save 1X2 predictions in SQLite

    save_predictions(
    combined,
    artifact["version"]
    )

    # Save combined predictions

    path = Path("data/processed/upcoming_predictions.csv")

    combined.to_csv(path, index=False)

    # Display predictions

    display = combined.copy()

    probability_columns = [
        "prob_H",
        "prob_D",
        "prob_A",
        "exact_score_probability",
        "prob_both_score",
        "prob_over_2_5"
    ]

    for col in probability_columns:
        display[col] = display[col].map(
            lambda x: f"{x * 100:.1f}%"
        )

    display["expected_home_goals"] = (
        display["expected_home_goals"].round(2)
    )

    display["expected_away_goals"] = (
        display["expected_away_goals"].round(2)
    )

    print("\n--- UPCOMING PREDICTIONS ---")

    print(display[[
        "date",
        "home_team",
        "away_team",
        "prob_H",
        "prob_D",
        "prob_A",
        "prediction",
        "predicted_score",
        "exact_score_probability"
    ]].to_string(index=False))

    print("\n--- GOALS PREDICTIONS ---")

    print(display[[
        "home_team",
        "away_team",
        "expected_home_goals",
        "expected_away_goals",
        "prob_both_score",
        "prob_over_2_5"
    ]].to_string(index=False))

    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()