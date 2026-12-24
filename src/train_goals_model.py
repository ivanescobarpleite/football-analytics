from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from scipy.stats import poisson

from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    mean_absolute_error,
    mean_poisson_deviance
)


DATASET_PATH = Path("data/processed/goals_dataset.csv")
PRODUCTION_PATH = Path("models/production_model.joblib")
OUTPUT_PATH = Path("models/goals_validation_model.joblib")

ALPHAS = [0.001, 0.01, 0.1, 1, 10, 100]


def create_model(alpha):

    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", PoissonRegressor(
            alpha=alpha,
            max_iter=5000
        ))
    ])


def train_model(X_train, y_train, X_val, y_val):

    best_model = None
    best_alpha = None
    best_loss = float("inf")

    for alpha in ALPHAS:

        model = create_model(alpha)

        model.fit(X_train, y_train)

        predictions = model.predict(X_val)

        loss = mean_poisson_deviance(
            y_val,
            predictions
        )

        print(f"Alpha: {alpha:<7} Deviance: {loss:.4f}")

        if loss < best_loss:

            best_model = model
            best_alpha = alpha
            best_loss = loss

    print(f"Best alpha: {best_alpha}")

    return best_model, best_alpha


def evaluate(y_home, y_away, pred_home, pred_away):

    home_mae = mean_absolute_error(
        y_home,
        pred_home
    )

    away_mae = mean_absolute_error(
        y_away,
        pred_away
    )

    predicted_home_score = np.floor(pred_home).astype(int)
    predicted_away_score = np.floor(pred_away).astype(int)

    exact_accuracy = np.mean(
        (predicted_home_score == np.asarray(y_home))
        &
        (predicted_away_score == np.asarray(y_away))
    )

    score_log_loss = -np.mean(
        poisson.logpmf(y_home, pred_home)
        +
        poisson.logpmf(y_away, pred_away)
    )

    return {
        "Home MAE": home_mae,
        "Away MAE": away_mae,
        "Score Log Loss": score_log_loss,
        "Exact Score Accuracy": exact_accuracy
    }


def main():

    dataset = pd.read_csv(DATASET_PATH)

    artifact = joblib.load(PRODUCTION_PATH)

    features = list(artifact["features"])

    forbidden = {
        "home_goals",
        "away_goals",
        "target",
        "result"
    }

    if forbidden.intersection(features):
        raise ValueError("Target leakage detected")

    train = dataset[
        dataset["season"].isin([
            "2020-21",
            "2021-22",
            "2022-23",
            "2023-24"
        ])
    ]

    validation = dataset[
        dataset["season"] == "2024-25"
    ]

    test = dataset[
        dataset["season"] == "2025-26"
    ]

    if (len(train), len(validation), len(test)) != (1520, 380, 380):
        raise ValueError("Unexpected dataset split")

    X_train = train[features]
    X_val = validation[features]

    print("--- DATASET SPLIT ---")
    print(f"Training matches: {len(train)}")
    print(f"Validation matches: {len(validation)}")
    print(f"Test matches: {len(test)}")
    print(f"Features: {len(features)}")

    print("\n--- TRAINING HOME GOALS MODEL ---")

    home_model, home_alpha = train_model(
        X_train,
        train["home_goals"],
        X_val,
        validation["home_goals"]
    )

    print("\n--- TRAINING AWAY GOALS MODEL ---")

    away_model, away_alpha = train_model(
        X_train,
        train["away_goals"],
        X_val,
        validation["away_goals"]
    )

    pred_home = home_model.predict(X_val)
    pred_away = away_model.predict(X_val)

    model_results = evaluate(
        validation["home_goals"],
        validation["away_goals"],
        pred_home,
        pred_away
    )

    baseline_home = np.full(
        len(validation),
        train["home_goals"].mean()
    )

    baseline_away = np.full(
        len(validation),
        train["away_goals"].mean()
    )

    baseline_results = evaluate(
        validation["home_goals"],
        validation["away_goals"],
        baseline_home,
        baseline_away
    )

    print("\n--- VALIDATION RESULTS ---")

    results = pd.DataFrame([
        {"Model": "Baseline", **baseline_results},
        {"Model": "Poisson Regression", **model_results}
    ])

    print(results.round(4).to_string(index=False))

    print("\n--- SAMPLE PREDICTIONS ---")

    sample = validation[
        [
            "home_team",
            "away_team",
            "home_goals",
            "away_goals"
        ]
    ].copy()

    sample["expected_home_goals"] = pred_home
    sample["expected_away_goals"] = pred_away

    sample["predicted_home_score"] = np.floor(
        pred_home
    ).astype(int)

    sample["predicted_away_score"] = np.floor(
        pred_away
    ).astype(int)

    print(
        sample.head(10)
        .round(2)
        .to_string(index=False)
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump({
        "home_model": home_model,
        "away_model": away_model,
        "home_alpha": home_alpha,
        "away_alpha": away_alpha,
        "features": features,
        "version": "goals-1.0"
    }, OUTPUT_PATH)

    print(f"\nModel saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()