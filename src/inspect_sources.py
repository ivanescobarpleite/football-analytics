from pathlib import Path
import pandas as pd


def get_teams(df, home_column, away_column):
    return sorted(
        set(df[home_column].dropna()) |
        set(df[away_column].dropna())
    )


def main():
    matches = pd.read_csv("data/extended_matches.csv")
    fixtures = pd.read_csv("data/upcoming_matches.csv")

    xg_files = sorted(
        Path("data/raw/understat").glob("matches_*.csv")
    )

    xg = pd.concat(
        [pd.read_csv(path) for path in xg_files],
        ignore_index=True
    )

    print("\n--- FOOTBALL DATA TEAMS ---")
    print(get_teams(matches, "home_team", "away_team"))

    print("\n--- UNDERSTAT TEAMS ---")
    print(get_teams(xg, "home", "away"))

    print("\n--- OPENFOOTBALL TEAMS ---")
    print(get_teams(fixtures, "home_team", "away_team"))

    print("\n--- XG VALIDATION ---")
    print(f"Total matches: {len(xg)}")
    print(f"Duplicates: {xg.duplicated().sum()}")
    print(xg[["home_xg", "away_xg"]].isna().sum())

    if "totals_unreliable" in xg.columns:
        print("\nUnreliable totals:")
        print(xg["totals_unreliable"].value_counts())

    print("\n--- CURRENT SEASON ---")

    current = matches[matches["season"] == "2026-27"]

    print(f"Played matches: {len(current)}")
    print(f"Upcoming matches: {len(fixtures)}")
    print(f"Total: {len(current) + len(fixtures)}")


if __name__ == "__main__":
    main()