from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from scipy.stats import poisson

from src.calibrate_dixon_coles import (
    evaluate_model,
    safe_rho
)


DATA_PATH = Path("data/processed/goals_dataset.csv")

MODEL_PATH = Path(
    "models/goals_evaluated_model.joblib"
)

CALIBRATION_PATH = Path(
    "models/dixon_coles_calibration.joblib"
)


def evaluate_11(x, y, home, away, rho):

    effective_rho = safe_rho(
        home,
        away,
        rho
    )

    probability = (
        poisson.pmf(1, home)
        * poisson.pmf(1, away)
        * (1 - effective_rho)
    )

    actual = (
        (x == 1) & (y == 1)
    ).astype(int)

    return {
        "Mean 1-1 Probability": probability.mean(),

        "1-1 Brier Score": np.mean(
            (probability - actual) ** 2
        )
    }


def main():

    artifact = joblib.load(MODEL_PATH)
    calibration = joblib.load(CALIBRATION_PATH)

    dataset = pd.read_csv(DATA_PATH)

    test = dataset[
        dataset["season"] == "2025-26"
    ]

    if len(test) != 380:
        raise ValueError("Unexpected test size")

    X = test[artifact["features"]]

    x = test["home_goals"].to_numpy()
    y = test["away_goals"].to_numpy()

    home = artifact["home_model"].predict(X)
    away = artifact["away_model"].predict(X)

    rho = calibration["rho"]

    results = []

    for name, value in [
        ("Poisson", 0),
        ("Dixon-Coles", rho)
    ]:

        metrics = evaluate_model(
            x, y, home, away, value
        )

        metrics.update(
            evaluate_11(
                x, y, home, away, value
            )
        )

        results.append({
            "Model": name,
            **metrics
        })

    print("--- FINAL TEST RESULTS ---")
    print(f"Test matches: {len(test)}")
    print(f"Rho: {rho:.6f}")

    print(
        pd.DataFrame(results)
        .round(4)
        .to_string(index=False)
    )

    print(
        f"\nActual 1-1 rate: "
        f"{np.mean((x == 1) & (y == 1)):.4f}"
    )


if __name__ == "__main__":
    main()