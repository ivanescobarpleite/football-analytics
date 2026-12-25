from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from scipy.optimize import minimize_scalar
from scipy.stats import poisson


MODEL_PATH = Path("models/goals_validation_model.joblib")
DATA_PATH = Path("data/processed/goals_dataset.csv")
OUTPUT_PATH = Path("models/dixon_coles_calibration.joblib")


def safe_rho(home, away, rho):

    lower = np.maximum(
        -1 / home,
        -1 / away
    )

    upper = np.minimum(
        1 / (home * away),
        1
    )

    return np.clip(
        rho,
        lower * (1 - 1e-8),
        upper * (1 - 1e-8)
    )


def tau(x, y, home, away, rho):

    rho = safe_rho(home, away, rho)

    return np.where(
        (x == 0) & (y == 0),
        1 - home * away * rho,

        np.where(
            (x == 0) & (y == 1),
            1 + home * rho,

            np.where(
                (x == 1) & (y == 0),
                1 + away * rho,

                np.where(
                    (x == 1) & (y == 1),
                    1 - rho,
                    1
                )
            )
        )
    )


def fit_rho(x, y, home, away):

    lower = max(
        -1 / home.max(),
        -1 / away.max()
    ) * (1 - 1e-8)

    upper = min(
        1 / (home * away).max(),
        1
    ) * (1 - 1e-8)

    def loss(rho):

        correction = tau(
            x, y, home, away, rho
        )

        return -np.mean(
            np.log(correction)
        )

    result = minimize_scalar(
        loss,
        bounds=(lower, upper),
        method="bounded"
    )

    if not result.success:
        raise ValueError("Calibration failed")

    return float(result.x)


def score_matrix(home, away, rho):

    max_goals = max(
        8,
        int(poisson.ppf(
            1 - 1e-9,
            max(home, away)
        ))
    )

    goals = np.arange(max_goals + 1)

    matrix = np.outer(
        poisson.pmf(goals, home),
        poisson.pmf(goals, away)
    )

    x, y = np.meshgrid(
        goals,
        goals,
        indexing="ij"
    )

    return matrix * tau(
        x, y, home, away, rho
    )


def evaluate_model(x, y, home, away, rho):

    loss = -np.mean(
        poisson.logpmf(x, home)
        + poisson.logpmf(y, away)
        + np.log(tau(x, y, home, away, rho))
    )

    predictions = []

    for home_mean, away_mean in zip(home, away):

        matrix = score_matrix(
            home_mean,
            away_mean,
            rho
        )

        predictions.append(
            np.unravel_index(
                matrix.argmax(),
                matrix.shape
            )
        )

    predictions = np.asarray(predictions)

    accuracy = np.mean(
        (predictions[:, 0] == x)
        &
        (predictions[:, 1] == y)
    )

    draw_11_rate = np.mean(
        (predictions[:, 0] == 1)
        &
        (predictions[:, 1] == 1)
    )

    return {
        "Score Log Loss": loss,
        "Exact Score Accuracy": accuracy,
        "Predicted 1-1 Rate": draw_11_rate
    }


def main():

    artifact = joblib.load(MODEL_PATH)

    dataset = pd.read_csv(DATA_PATH)

    validation = dataset[
        dataset["season"] == "2024-25"
    ]

    X = validation[artifact["features"]]

    x = validation["home_goals"].to_numpy()
    y = validation["away_goals"].to_numpy()

    home = artifact["home_model"].predict(X)
    away = artifact["away_model"].predict(X)

    rho = fit_rho(x, y, home, away)

    print("--- DIXON-COLES CALIBRATION ---")
    print(f"Validation matches: {len(validation)}")
    print(f"Estimated rho: {rho:.6f}")

    poisson_results = evaluate_model(
        x, y, home, away, 0
    )

    dc_results = evaluate_model(
        x, y, home, away, rho
    )

    results = pd.DataFrame([
        {"Model": "Poisson", **poisson_results},
        {"Model": "Dixon-Coles correction", **dc_results}
    ])

    print("\n--- VALIDATION RESULTS ---")

    print(
        results.round(4).to_string(index=False)
    )

    actual_11 = np.mean(
        (x == 1) & (y == 1)
    )

    print(f"\nActual 1-1 rate: {actual_11:.4f}")

    joblib.dump({
        "rho": rho,
        "calibration_season": "2024-25",
        "version": "goals-dc-1.0"
    }, OUTPUT_PATH)

    print(f"\nSaved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()