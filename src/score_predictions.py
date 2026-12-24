from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

from scipy.stats import poisson


MODEL_PATH = Path("models/goals_production_model.joblib")


def get_score_probabilities(home_mean, away_mean):

    max_goals = max(
        8,
        int(poisson.ppf(
            1 - 1e-9,
            max(home_mean, away_mean)
        ))
    )

    goals = np.arange(max_goals + 1)

    home_probs = poisson.pmf(
        goals,
        home_mean
    )

    away_probs = poisson.pmf(
        goals,
        away_mean
    )

    matrix = np.outer(
        home_probs,
        away_probs
    )

    indices = np.argsort(
        -matrix.ravel()
    )[:5]

    top_scores = []

    for index in indices:

        home, away = np.unravel_index(
            index,
            matrix.shape
        )

        top_scores.append({
            "home_goals": int(home),
            "away_goals": int(away),
            "probability": float(matrix[home, away])
        })

    best_score = top_scores[0]

    both_score = (
        (1 - poisson.pmf(0, home_mean))
        *
        (1 - poisson.pmf(0, away_mean))
    )

    over_25 = poisson.sf(
        2,
        home_mean + away_mean
    )

    return {
        "expected_home_goals": float(home_mean),
        "expected_away_goals": float(away_mean),

        "predicted_home_score": best_score["home_goals"],
        "predicted_away_score": best_score["away_goals"],

        "exact_score_probability": best_score["probability"],

        "prob_both_score": float(both_score),
        "prob_over_2_5": float(over_25),

        "top_scores": json.dumps(top_scores)
    }


def predict_scores(matches):

    artifact = joblib.load(MODEL_PATH)

    features = artifact["features"]

    X = matches[features]

    home_means = artifact["home_model"].predict(X)
    away_means = artifact["away_model"].predict(X)

    predictions = []

    for home_mean, away_mean in zip(
        home_means,
        away_means
    ):

        row = get_score_probabilities(
            home_mean,
            away_mean
        )

        row["goals_model_version"] = artifact["version"]

        predictions.append(row)

    return pd.DataFrame(
        predictions,
        index=matches.index
    )