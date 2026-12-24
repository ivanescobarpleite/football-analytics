from pathlib import Path

import pandas as pd
import joblib

from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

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

    # Chronological split

    train = dataset[dataset["season"].isin([
        "2020-21",
        "2021-22",
        "2022-23",
        "2023-24"
    ])]

    validation = dataset[
        dataset["season"] == "2024-25"
    ]

    test = dataset[
        dataset["season"] == "2025-26"
    ]

    # Exclude metadata and target

    excluded = [
        "match_id",
        "season",
        "date",
        "home_team",
        "away_team",
        "status",
        "target"
    ]

    feature_columns = [
        column for column in dataset.columns
        if column not in excluded
    ]

    X_train = train[feature_columns]
    y_train = train["target"]

    X_val = validation[feature_columns]
    y_val = validation["target"]

    print("--- DATASET SPLIT ---")
    print(f"Training matches: {len(train)}")
    print(f"Validation matches: {len(validation)}")
    print(f"Test matches: {len(test)}")
    print(f"Features: {len(feature_columns)}")

    # Preprocessing and model

    model = Pipeline([
        ("imputer", SimpleImputer(
            strategy="median",
            add_indicator=True
        )),
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(
            max_iter=1000
        ))
    ])

    model.fit(X_train, y_train)

    predictions = model.predict(X_val)
    probabilities = model.predict_proba(X_val)

    # Majority-class baseline

    majority_class = y_train.mode()[0]

    baseline_accuracy = (
        y_val == majority_class
    ).mean()

    # Evaluate model

    print("\n--- VALIDATION RESULTS ---")

    print(f"Baseline accuracy: {baseline_accuracy:.4f}")

    print(
        f"Model accuracy: "
        f"{accuracy_score(y_val, predictions):.4f}"
    )

    print(
        f"Log loss: "
        f"{log_loss(y_val, probabilities, labels=model.classes_):.4f}"
    )

    print("\n--- CLASSIFICATION REPORT ---")

    print(classification_report(
        y_val,
        predictions,
        labels=["H", "D", "A"],
        zero_division=0
    ))

    print("\n--- CONFUSION MATRIX ---")

    print(confusion_matrix(
        y_val,
        predictions,
        labels=["H", "D", "A"]
    ))

    # Save model

    output_dir = Path("models")
    output_dir.mkdir(exist_ok=True)

    joblib.dump({
        "model": model,
        "features": feature_columns
    }, output_dir / "logistic_regression.joblib")

    print("\nModel saved successfully.")


if __name__ == "__main__":
    main()