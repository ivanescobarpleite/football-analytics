from pathlib import Path

import numpy as np
import pandas as pd
import joblib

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

from xgboost import XGBClassifier


def main():

    dataset = pd.read_csv(
        "data/processed/ml_dataset.csv"
    )

    train = dataset[dataset["season"].isin([
        "2020-21",
        "2021-22",
        "2022-23",
        "2023-24"
    ])]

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

    draw_label = encoder.transform(["D"])[0]

    models = {
        "Logistic Regression": Pipeline([
            ("imputer", SimpleImputer(
                strategy="median", add_indicator=True
            )),
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(max_iter=1000))
        ]),

        "Logistic Balanced": Pipeline([
            ("imputer", SimpleImputer(
                strategy="median", add_indicator=True
            )),
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                max_iter=1000,
                class_weight="balanced"
            ))
        ]),

        "Random Forest": Pipeline([
            ("imputer", SimpleImputer(
                strategy="median", add_indicator=True
            )),
            ("model", RandomForestClassifier(
                n_estimators=300,
                max_depth=6,
                min_samples_leaf=10,
                random_state=42,
                n_jobs=-1
            ))
        ]),

        "XGBoost": XGBClassifier(
            n_estimators=150,
            max_depth=3,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=2
        )
    }

    results = []

    output_dir = Path("models/candidates")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Baseline probabilities from training

    prior = np.bincount(y_train) / len(y_train)

    baseline_predictions = np.full(
        len(y_val), prior.argmax()
    )

    results.append({
        "Model": "Baseline",
        "Accuracy": accuracy_score(
            y_val, baseline_predictions
        ),
        "Log Loss": log_loss(
            y_val, np.tile(prior, (len(y_val), 1))
        ),
        "Macro F1": f1_score(
            y_val, baseline_predictions,
            average="macro", zero_division=0
        ),
        "Draw Recall": 0.0
    })

    for name, model in models.items():

        print(f"Training {name}...")

        model.fit(X_train, y_train)

        predictions = model.predict(X_val)
        probabilities = model.predict_proba(X_val)

        results.append({
            "Model": name,

            "Accuracy": accuracy_score(
                y_val, predictions
            ),

            "Log Loss": log_loss(
                y_val, probabilities
            ),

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

        filename = name.lower().replace(" ", "_")

        joblib.dump({
            "model": model,
            "encoder": encoder,
            "features": features
        }, output_dir / f"{filename}.joblib")

    comparison = pd.DataFrame(results)

    comparison = comparison.sort_values("Log Loss")

    print("\n--- MODEL COMPARISON ---")
    print(comparison.round(4).to_string(index=False))

    comparison.to_csv(
        "models/model_comparison.csv",
        index=False
    )


if __name__ == "__main__":
    main()