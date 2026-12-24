import pandas as pd


def main():
    matches = pd.read_csv(
        "data/processed/matches_final.csv"
    )

    fixtures = pd.read_csv(
        "data/processed/upcoming_matches.csv"
    )

    keys = ["season", "home_team", "away_team"]

    checks = {}

    checks["Unique matches"] = (
        not matches.duplicated(subset=keys).any()
    )

    checks["Different home and away teams"] = (
        matches["home_team"] != matches["away_team"]
    ).all()

    checks["Valid dates"] = pd.to_datetime(
        matches["date"], errors="coerce"
    ).notna().all()

    checks["Valid goals"] = (
        (matches["home_goals"] >= 0) &
        (matches["away_goals"] >= 0)
    ).all()

    # Validate match results

    expected = pd.Series("D", index=matches.index)

    expected.loc[
        matches["home_goals"] > matches["away_goals"]
    ] = "H"

    expected.loc[
        matches["home_goals"] < matches["away_goals"]
    ] = "A"

    checks["Correct match results"] = (
        matches["result"] == expected
    ).all()

    # Validate possession

    possession = matches.dropna(
        subset=["home_possession", "away_possession"]
    )

    total = (
        possession["home_possession"] +
        possession["away_possession"]
    )

    checks["Valid possession"] = (
        possession["home_possession"].between(0, 100) &
        possession["away_possession"].between(0, 100) &
        ((total - 100).abs() <= 1)
    ).all()

    # Validate expected goals

    for suffix in ["", "_11footy", "_striker"]:
        columns = [
            f"home_xg{suffix}",
            f"away_xg{suffix}"
        ]

        checks[f"Valid xG{suffix}"] = (
            matches[columns].fillna(0) >= 0
        ).all().all()

    # Validate completed seasons

    for season in sorted(matches["season"].unique()):
        if season == "2026-27":
            continue

        count = (matches["season"] == season).sum()

        checks[f"Complete season {season}"] = (
            count == 380
        )

    # Validate current season

    current = matches[
        matches["season"] == "2026-27"
    ]

    full_season = pd.concat(
        [current[keys], fixtures[keys]],
        ignore_index=True
    )

    checks["Current season match count"] = (
        len(full_season) == 380
    )

    checks["No overlapping fixtures"] = (
        not full_season.duplicated(subset=keys).any()
    )

    checks["Current season possession coverage"] = (
        current["has_possession"].all()
    )

    print("\n--- FINAL VALIDATION ---")

    for name, result in checks.items():
        status = "PASS" if result else "FAIL"
        print(f"[{status}] {name}")

    passed = sum(checks.values())

    print(f"\nTests passed: {passed}/{len(checks)}")

    if not all(checks.values()):
        raise ValueError("Dataset validation failed")

    print("\nDataset successfully validated!")


if __name__ == "__main__":
    main()