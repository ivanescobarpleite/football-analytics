from pathlib import Path
import pandas as pd

from src.team_names import normalize_team_name


def main():
    matches = pd.read_csv("data/extended_matches.csv")

    matches = matches[
        matches["season"] != "2026-27"
    ].copy()

    all_xg = []

    for path in sorted(
        Path("data/raw/understat").glob("matches_*.csv")
    ):
        df = pd.read_csv(path)

        df["season"] = path.stem.replace("matches_", "")

        all_xg.append(df)

    xg = pd.concat(all_xg, ignore_index=True)

    xg = xg.rename(columns={
        "home": "home_team",
        "away": "away_team"
    })

    for df in [matches, xg]:
        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    keys = ["season", "home_team", "away_team"]

    merged = matches.merge(
        xg,
        on=keys,
        how="outer",
        suffixes=("_football", "_xg"),
        indicator=True,
        validate="one_to_one"
    )

    print("\n--- MATCH VALIDATION ---")
    print(merged["_merge"].value_counts())

    valid = merged[merged["_merge"] == "both"].copy()

    print("\n--- DATE VALIDATION ---")

    football_dates = pd.to_datetime(
        valid["date_football"],
        errors="coerce"
    ).dt.date

    xg_dates = pd.to_datetime(
        valid["date_xg"],
        errors="coerce"
    ).dt.date

    different_dates = valid[
        football_dates != xg_dates
    ]

    print(f"Different dates: {len(different_dates)}")

    if not different_dates.empty:
        print(different_dates[
            keys + ["date_football", "date_xg"]
        ].head(20).to_string(index=False))

    print("\n--- SCORE VALIDATION ---")

    scores = valid["score"].astype("string").str.extract(
        r"^\s*(\d+)\s*[-–—:]\s*(\d+)\s*$"
    )

    scores = scores.apply(pd.to_numeric)

    parsed = scores.notna().all(axis=1)

    print(f"Unrecognized scores: {(~parsed).sum()}")

    if (~parsed).any():
        print(valid.loc[~parsed, "score"].head())

    different_scores = valid[
        parsed & (
            (valid["home_goals"] != scores[0]) |
            (valid["away_goals"] != scores[1])
        )
    ]

    print(f"Different scores: {len(different_scores)}")

    if not different_scores.empty:
        print(different_scores[
            keys + ["home_goals", "away_goals", "score"]
        ].to_string(index=False))

    print("\n--- MISSING XG ---")
    print(valid[["home_xg", "away_xg"]].isna().sum())

    missing_xg = valid[
        valid[["home_xg", "away_xg"]].isna().any(axis=1)
    ]

    print(missing_xg[
        keys + ["home_xg", "away_xg"]
    ].to_string(index=False))


if __name__ == "__main__":
    main()