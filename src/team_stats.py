"""Team statistics from the cleaned Football Analytics CSV."""

import argparse
from pathlib import Path

import pandas as pd


def team_results(matches, team):
    """Return completed games in chronological order from one team's perspective."""
    games = matches.dropna(subset=["home_goals", "away_goals"])
    games = games.loc[(games["home_team"] == team) | (games["away_team"] == team)].copy()
    if games.empty:
        raise ValueError(f"No completed matches found for {team!r}. Check the CSV team name.")

    games["date"] = pd.to_datetime(games["date"], errors="raise")
    games = games.sort_values("date", kind="stable").reset_index(drop=True)
    home = games["home_team"] == team
    games["venue"] = home.map({True: "home", False: "away"})
    games["opponent"] = games["away_team"].where(home, games["home_team"])

    # When away, the second number in the score is the team's own goal count.
    games["goals_for"] = games["home_goals"].where(home, games["away_goals"])
    games["goals_against"] = games["away_goals"].where(home, games["home_goals"])
    margin = games["goals_for"] - games["goals_against"]
    games["result"] = "D"
    games.loc[margin > 0, "result"] = "W"
    games.loc[margin < 0, "result"] = "L"
    games["points"] = games["result"].map({"W": 3, "D": 1, "L": 0})
    return games[["date", "venue", "opponent", "goals_for", "goals_against", "result", "points"]]


def summarize(games):
    """Calculate totals and per-match averages for any set of team results."""
    return {
        "played": len(games),
        "wins": int((games["result"] == "W").sum()),
        "draws": int((games["result"] == "D").sum()),
        "losses": int((games["result"] == "L").sum()),
        "goals_for": int(games["goals_for"].sum()),
        "goals_against": int(games["goals_against"].sum()),
        "points": int(games["points"].sum()),
        "avg_for": round(float(games["goals_for"].mean()), 2) if len(games) else None,
        "avg_against": round(float(games["goals_against"].mean()), 2) if len(games) else None,
    }


def current_streak(games):
    """Count consecutive identical results ending with the latest game."""
    results = games["result"].tolist()
    if not results:
        return None, 0
    count = 0
    for result in reversed(results):
        if result != results[-1]:
            break
        count += 1
    return results[-1], count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("team", nargs="?", default="FC Barcelona")
    default_csv = Path(__file__).resolve().parents[1] / "data" / "matches_2025-26.csv"
    parser.add_argument("--csv", type=Path, default=default_csv)
    args = parser.parse_args()
    try:
        games = team_results(pd.read_csv(args.csv), args.team)
    except (ValueError, FileNotFoundError) as error:
        parser.error(str(error))

    summaries = {
        "Total": summarize(games),
        "Home": summarize(games[games["venue"] == "home"]),
        "Away": summarize(games[games["venue"] == "away"]),
    }
    print(args.team)
    print(pd.DataFrame.from_dict(summaries, orient="index").to_string())
    recent = games.tail(5)
    print(f"\nLast {len(recent)} (oldest first):", " ".join(recent["result"]))
    print(recent.to_string(index=False))
    result, count = current_streak(games)
    print(f"Current streak: {count} x {result}")


if __name__ == "__main__":
    main()
