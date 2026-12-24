from pathlib import Path

import joblib
import pandas as pd

from src.train_goals_model import create_model


DATASET_PATH = Path("data/processed/goals_dataset.csv")
EVALUATED_PATH = Path("models/goals_evaluated_model.joblib")
OUTPUT_PATH = Path("models/goals_production_model.joblib")


def main():

    dataset = pd.read_csv(DATASET_PATH)

    artifact = joblib.load(EVALUATED_PATH)

    features = artifact["features"]

    if len(dataset) != 2280:
        raise ValueError("Unexpected dataset size")

    X = dataset[features]

    home_model = create_model(
        artifact["home_alpha"]
    )

    away_model = create_model(
        artifact["away_alpha"]
    )

    home_model.fit(
        X,
        dataset["home_goals"]
    )

    away_model.fit(
        X,
        dataset["away_goals"]
    )

    joblib.dump({
        "home_model": home_model,
        "away_model": away_model,
        "home_alpha": artifact["home_alpha"],
        "away_alpha": artifact["away_alpha"],
        "features": features,
        "version": "goals-1.0",
        "trained_through": "2025-26"
    }, OUTPUT_PATH)

    print("--- PRODUCTION GOALS MODEL ---")
    print(f"Training matches: {len(dataset)}")
    print(f"Features: {len(features)}")
    print(f"Home alpha: {artifact['home_alpha']}")
    print(f"Away alpha: {artifact['away_alpha']}")

    print(f"\nModel saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()