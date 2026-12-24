from pathlib import Path

import pandas as pd
import joblib

from sklearn.base import clone


def main():

    dataset = pd.read_csv(
        "data/processed/ml_dataset.csv"
    )

    artifact = joblib.load(
        "models/evaluated_model.joblib"
    )

    model = clone(artifact["model"])

    encoder = artifact["encoder"]
    features = artifact["features"]

    X = dataset[features]
    y = encoder.transform(dataset["target"])

    model.fit(X, y)

    path = Path("models/production_model.joblib")

    joblib.dump({
        "model": model,
        "encoder": encoder,
        "features": features,
        "version": "1.0",
        "trained_through": "2025-26"
    }, path)

    print("--- PRODUCTION MODEL ---")
    print(f"Training matches: {len(X)}")
    print(f"Features: {len(features)}")
    print(f"Classes: {encoder.classes_}")
    print(f"Saved to {path}")


if __name__ == "__main__":
    main()