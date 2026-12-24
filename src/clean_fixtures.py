from pathlib import Path
import pandas as pd

from src.team_names import normalize_team_name


def clean_fixtures(season="2026-27"):
    matches = pd.read_csv("data/extended_matches.csv")
    fixtures = pd.read_csv("data/upcoming_matches.csv")

    current = matches[matches["season"] == season].copy()
    fixtures = fixtures[fixtures["season"] == season].copy()

    for df in [current, fixtures]:
        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    keys = ["season", "home_team", "away_team"]

    merged = fixtures.merge(
        current[keys],
        on=keys,
        how="left",
        indicator=True,
        validate="one_to_one"
    )

    cleaned = merged[
        merged["_merge"] == "left_only"
    ].drop(columns="_merge").copy()

    cleaned = cleaned.sort_values(
        "date"
    ).reset_index(drop=True)

    print(f"Original fixtures: {len(fixtures)}")
    print(f"Removed matches: {len(fixtures) - len(cleaned)}")
    print(f"Clean fixtures: {len(cleaned)}")

    total = len(current) + len(cleaned)

    if total != 380:
        raise ValueError(f"Unexpected match count: {total}")

    print(f"Total season matches: {total}")

    return cleaned


if __name__ == "__main__":
    fixtures = clean_fixtures()

    path = Path("data/processed/upcoming_matches.csv")
    path.parent.mkdir(parents=True, exist_ok=True)

    fixtures.to_csv(path, index=False)

    print(f"\nSaved to {path}")