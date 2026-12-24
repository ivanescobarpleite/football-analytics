from pathlib import Path

import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import GridSearchCV
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, log_loss


def main():

    dataset = pd.read_csv(
        "data/processed/ml_dataset.csv"
    )

    seasons = [
        "2020-21",
        "2021-22",
        "2022-23",
        "2023-24"
    ]

    train = dataset[
        dataset["season"].isin(seasons)
    ].reset_index(drop=True)

    validation = dataset[
        dataset["season"] == "2024-25"
    ]

    excluded = [
        "match_id", "season", "date",
        "home_team", "away_team", "status", "target"
    ]

    features = [
        col for col in dataset.columns
        if col not in excluded
    ]

    X_train = train[features]
    X_val = validation[features]

    encoder = LabelEncoder()

    y_train = encoder.fit_transform(train["target"])
    y_val = encoder.transform(validation["target"])

    # Expanding-window cross-validation

    folds = []

    for i in range(1, len(seasons)):

        train_indices = np.flatnonzero(
            train["season"].isin(seasons[:i])
        )

        val_indices = np.flatnonzero(
            train["season"] == seasons[i]
        )

        folds.append((train_indices, val_indices))

    # Models and hyperparameter grids

    candidates = {
        "logistic_regression": (
            Pipeline([
                ("imputer", SimpleImputer(
                    strategy="median",
                    add_indicator=True
                )),
                ("scaler", StandardScaler()),
                ("model", LogisticRegression(max_iter=1000))
            ]),
            {
                "model__alpha": [0.001, 0.01, 0.1, 1, 10],
                "model__class_weight": [None, "balanced"]
            }
        ),

        "random_forest": (
            Pipeline([
                ("imputer", SimpleImputer(
                    strategy="median",
                    add_indicator=True
                )),
                ("model", RandomForestClassifier(
                    n_estimators=300,
                    random_state=42,
                    n_jobs=1
                ))
            ]),
            {
                "model__max_depth": [3, 6, 9],
                "model__min_samples_leaf": [5, 10, 20]
            }
        )
    }

    output_dir = Path("models/tuned")
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []

    for name, (model, params) in candidates.items():

        print(f"\n--- TUNING {name} ---")

        search = GridSearchCV(
            estimator=model,
            param_grid=params,
            scoring="neg_log_loss",
            cv=folds,
            n_jobs=-1,
            refit=True
        )

        search.fit(X_train, y_train)

        best_model = search.best_estimator_

        predictions = best_model.predict(X_val)
        probabilities = best_model.predict_proba(X_val)

        result = {
            "Model": name,
            "CV Log Loss": -search.best_score_,
            "Validation Accuracy": accuracy_score(
                y_val, predictions
            ),
            "Validation Log Loss": log_loss(
                y_val, probabilities
            )
        }

        results.append(result)

        print(f"Best parameters: {search.best_params_}")

        joblib.dump({
            "model": best_model,
            "encoder": encoder,
            "features": features
        }, output_dir / f"{name}.joblib")

    comparison = pd.DataFrame(results)

    print("\n--- TUNED MODEL COMPARISON ---")

    print(comparison.round(4).to_string(index=False))


if __name__ == "__main__":
    main()