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

from sklearn.metrics import (
    accuracy_score,
    log_loss,
    f1_score,
    recall_score
)


def logistic_pipeline():

    return Pipeline([
        ("imputer", SimpleImputer(
            strategy="median",
            add_indicator=True
        )),
        ("scaler", StandardScaler()),
        ("model", LogisticRegression(max_iter=1000))
    ])


def main():

    dataset = pd.read_csv(
        "data/processed/ml_dataset_v2.csv"
    )

    v1 = joblib.load("models/production_model.joblib")

    v1_features = v1["features"]

    excluded = [
        "match_id", "season", "date",
        "home_team", "away_team", "status", "target"
    ]

    v2_features = [
        col for col in dataset.columns
        if col not in excluded
    ]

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

    encoder = LabelEncoder()

    y_train = encoder.fit_transform(train["target"])
    y_val = encoder.transform(validation["target"])

    draw_label = encoder.transform(["D"])[0]

    folds = []

    for i in range(1, len(seasons)):

        train_indices = np.flatnonzero(
            train["season"].isin(seasons[:i])
        )

        val_indices = np.flatnonzero(
            train["season"] == seasons[i]
        )

        folds.append((train_indices, val_indices))

    # Compatibility with different Scikit-learn versions

    if "alpha" in LogisticRegression().get_params():
        logistic_grid = {
            "model__alpha": [1, 10, 100, 1000, 10000],
            "model__class_weight": [None, "balanced"]
        }
    else:
        logistic_grid = {
            "model__C": [1, 0.1, 0.01, 0.001, 0.0001],
            "model__class_weight": [None, "balanced"]
        }

    candidates = {
        "V1 Logistic": (
            logistic_pipeline(),
            logistic_grid,
            v1_features
        ),

        "V2 Logistic": (
            logistic_pipeline(),
            logistic_grid,
            v2_features
        ),

        "V2 Random Forest": (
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
            },
            v2_features
        )
    }

    output_dir = Path("models/v2_candidates")
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []

    for name, (model, params, features) in candidates.items():

        print(f"\n--- TRAINING {name} ---")

        X_train = train[features]
        X_val = validation[features]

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

        results.append({
            "Model": name,
            "Features": len(features),
            "CV Log Loss": -search.best_score_,
            "Accuracy": accuracy_score(y_val, predictions),
            "Log Loss": log_loss(y_val, probabilities),
            "Macro F1": f1_score(
                y_val, predictions,
                average="macro",
                zero_division=0
            ),
            "Draw Recall": recall_score(
                y_val, predictions,
                labels=[draw_label],
                average="macro",
                zero_division=0
            )
        })

        print(f"Best parameters: {search.best_params_}")

        filename = name.lower().replace(" ", "_")

        joblib.dump({
            "model": best_model,
            "encoder": encoder,
            "features": features
        }, output_dir / f"{filename}.joblib")

    comparison = pd.DataFrame(results)

    comparison = comparison.sort_values("Log Loss")

    print("\n--- V1 VS V2 ---")
    print(comparison.round(4).to_string(index=False))

    comparison.to_csv(
        output_dir / "comparison.csv",
        index=False
    )


if __name__ == "__main__":
    main()