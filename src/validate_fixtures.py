import pandas as pd

from src.team_names import normalize_team_name


def main():
    matches = pd.read_csv("data/extended_matches.csv")
    fixtures = pd.read_csv("data/upcoming_matches.csv")

    current = matches[
        matches["season"] == "2026-27"
    ].copy()

    for df in [current, fixtures]:
        df["home_team"] = df["home_team"].map(
            normalize_team_name
        )

        df["away_team"] = df["away_team"].map(
            normalize_team_name
        )

    keys = ["season", "home_team", "away_team"]

    overlap = fixtures.merge(
        current,
        on=keys,
        how="inner",
        suffixes=("_fixture", "_played"),
        validate="one_to_one"
    )

    print(f"Played matches: {len(current)}")
    print(f"Upcoming matches: {len(fixtures)}")
    print(f"Overlapping matches: {len(overlap)}")

    if not overlap.empty:
        print("\n--- OVERLAPPING MATCHES ---")

        print(overlap[
            [
                "home_team",
                "away_team",
                "date_fixture",
                "date_played"
            ]
        ].to_string(index=False))

    print(
        f"\nUnique matches: "
        f"{len(current) + len(fixtures) - len(overlap)}"
    )


if __name__ == "__main__":
    main()