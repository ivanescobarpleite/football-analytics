from pathlib import Path

import numpy as np
import pandas as pd
import joblib

from sklearn.base import clone

from sklearn.metrics import (
    accuracy_score,
    log_loss,
    classification_report,
    confusion_matrix
)


def main():

    dataset = pd.read_csv(
        "data/processed/ml_dataset.csv"
    )

    artifact = joblib.load(
        "models/tuned/logistic_regression.joblib"
    )

    model = clone(artifact["model"])
    encoder = artifact["encoder"]
    features = artifact["features"]

    # Train using all seasons before the test season

    train = dataset[dataset["season"].isin([
        "2020-21",
        "2021-22",
        "2022-23",
        "2023-24",
        "2024-25"
    ])]

    test = dataset[
        dataset["season"] == "2025-26"
    ].copy()

    X_train = train[features]
    y_train = encoder.transform(train["target"])

    X_test = test[features]
    y_test = encoder.transform(test["target"])

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)

    # Baseline

    prior = np.bincount(y_train) / len(y_train)

    baseline_predictions = np.full(
        len(y_test), prior.argmax()
    )

    print("--- FINAL TEST RESULTS ---")

    print(f"Training matches: {len(train)}")
    print(f"Test matches: {len(test)}")

    print(
        f"Baseline accuracy: "
        f"{accuracy_score(y_test, baseline_predictions):.4f}"
    )

    print(
        f"Baseline log loss: "
        f"{log_loss(y_test, np.tile(prior, (len(test), 1))):.4f}"
    )

    print(
        f"Model accuracy: "
        f"{accuracy_score(y_test, predictions):.4f}"
    )

    print(
        f"Model log loss: "
        f"{log_loss(y_test, probabilities):.4f}"
    )

    predicted_labels = encoder.inverse_transform(
        predictions
    )

    print("\n--- CLASSIFICATION REPORT ---")

    print(classification_report(
        test["target"],
        predicted_labels,
        labels=["H", "D", "A"],
        zero_division=0
    ))

    print("\n--- CONFUSION MATRIX ---")

    print(confusion_matrix(
        test["target"],
        predicted_labels,
        labels=["H", "D", "A"]
    ))

    # Save predictions

    output = test[[
        "date", "home_team", "away_team", "target"
    ]].copy()

    output["prediction"] = predicted_labels

    for i, label in enumerate(encoder.classes_):
        output[f"prob_{label}"] = probabilities[:, i]

    output.to_csv(
        "data/processed/test_predictions.csv",
        index=False
    )

    # Save evaluated model

    joblib.dump({
        "model": model,
        "encoder": encoder,
        "features": features
    }, Path("models/evaluated_model.joblib"))

    print("\nEvaluated model saved successfully.")


if __name__ == "__main__":
    main()