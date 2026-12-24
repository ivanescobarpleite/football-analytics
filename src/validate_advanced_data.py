import pandas as pd

from src.team_names import normalize_team_name


def main():
    matches = pd.read_csv("data/processed/matches.csv")

    advanced = pd.read_csv(
        "data/raw/11footy/matches_advanced.csv"
    )

    for df in [matches, advanced]:
        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    keys = ["season", "home_team", "away_team"]

    merged = matches.merge(
        advanced,
        on=keys,
        how="outer",
        suffixes=("_original", "_advanced"),
        indicator=True,
        validate="one_to_one"
    )

    print("\n--- MATCH VALIDATION ---")
    print(merged["_merge"].value_counts())

    valid = merged[merged["_merge"] == "both"].copy()

    print("\n--- DATE VALIDATION ---")

    different_dates = valid[
        valid["date_original"] != valid["date_advanced"]
    ]

    print(f"Different dates: {len(different_dates)}")

    if not different_dates.empty:
        print(different_dates[
            keys + ["date_original", "date_advanced"]
        ].to_string(index=False))

    print("\n--- SCORE VALIDATION ---")

    different_scores = valid[
        (valid["home_goals_original"] !=
         valid["home_goals_advanced"]) |
        (valid["away_goals_original"] !=
         valid["away_goals_advanced"])
    ]

    print(f"Different scores: {len(different_scores)}")

    if not different_scores.empty:
        print(different_scores[
            keys + [
                "home_goals_original",
                "away_goals_original",
                "home_goals_advanced",
                "away_goals_advanced"
            ]
        ].to_string(index=False))

    print("\n--- POSSESSION VALIDATION ---")

    complete = valid.dropna(
        subset=["home_possession", "away_possession"]
    )

    total = (
        complete["home_possession"] +
        complete["away_possession"]
    )

    invalid = complete[
        (~complete["home_possession"].between(0, 100)) |
        (~complete["away_possession"].between(0, 100)) |
        ((total - 100).abs() > 1)
    ]

    print(f"Matches with possession: {len(complete)}")
    print(f"Invalid possession values: {len(invalid)}")

    if not invalid.empty:
        print(invalid[
            keys + ["home_possession", "away_possession"]
        ].to_string(index=False))


if __name__ == "__main__":
    main()