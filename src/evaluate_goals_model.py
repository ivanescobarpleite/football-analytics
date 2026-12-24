from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from scipy.stats import skellam

from sklearn.metrics import accuracy_score, log_loss

from src.train_goals_model import create_model, evaluate


DATASET_PATH = Path("data/processed/goals_dataset.csv")
VALIDATION_PATH = Path("models/goals_validation_model.joblib")
OUTPUT_PATH = Path("models/goals_evaluated_model.joblib")


def result_probabilities(home_goals, away_goals):

    prob_away = skellam.cdf(
        -1, home_goals, away_goals
    )

    prob_draw = skellam.pmf(
        0, home_goals, away_goals
    )

    prob_home = skellam.sf(
        0, home_goals, away_goals
    )

    probabilities = np.column_stack([
        prob_away,
        prob_draw,
        prob_home
    ])

    probabilities = np.clip(probabilities, 0, 1)

    return probabilities / probabilities.sum(
        axis=1,
        keepdims=True
    )


def evaluate_results(target, home_goals, away_goals):

    probabilities = result_probabilities(
        home_goals,
        away_goals
    )

    classes = np.array(["A", "D", "H"])

    predictions = classes[
        probabilities.argmax(axis=1)
    ]

    return {
        "1X2 Accuracy": accuracy_score(
            target,
            predictions
        ),
        "1X2 Log Loss": log_loss(
            target,
            probabilities,
            labels=classes
        )
    }


def main():

    dataset = pd.read_csv(DATASET_PATH)

    artifact = joblib.load(VALIDATION_PATH)

    features = artifact["features"]

    train = dataset[
        dataset["season"].isin([
            "2020-21",
            "2021-22",
            "2022-23",
            "2023-24",
            "2024-25"
        ])
    ]

    test = dataset[
        dataset["season"] == "2025-26"
    ]

    if (len(train), len(test)) != (1900, 380):
        raise ValueError("Unexpected dataset split")

    X_train = train[features]
    X_test = test[features]

    home_model = create_model(
        artifact["home_alpha"]
    )

    away_model = create_model(
        artifact["away_alpha"]
    )

    home_model.fit(
        X_train,
        train["home_goals"]
    )

    away_model.fit(
        X_train,
        train["away_goals"]
    )

    pred_home = home_model.predict(X_test)
    pred_away = away_model.predict(X_test)

    baseline_home = np.full(
        len(test),
        train["home_goals"].mean()
    )

    baseline_away = np.full(
        len(test),
        train["away_goals"].mean()
    )

    model_results = evaluate(
        test["home_goals"],
        test["away_goals"],
        pred_home,
        pred_away
    )

    baseline_results = evaluate(
        test["home_goals"],
        test["away_goals"],
        baseline_home,
        baseline_away
    )

    model_results.update(
        evaluate_results(
            test["target"],
            pred_home,
            pred_away
        )
    )

    baseline_results.update(
        evaluate_results(
            test["target"],
            baseline_home,
            baseline_away
        )
    )

    print("--- DATASET SPLIT ---")
    print(f"Training matches: {len(train)}")
    print(f"Test matches: {len(test)}")

    print("\n--- FINAL TEST RESULTS ---")

    results = pd.DataFrame([
        {"Model": "Baseline", **baseline_results},
        {"Model": "Poisson Regression", **model_results}
    ])

    print(
        results.round(4).to_string(index=False)
    )

    joblib.dump({
        "home_model": home_model,
        "away_model": away_model,
        "home_alpha": artifact["home_alpha"],
        "away_alpha": artifact["away_alpha"],
        "features": features,
        "version": "goals-1.0",
        "trained_through": "2024-25"
    }, OUTPUT_PATH)

    print(f"\nModel saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()