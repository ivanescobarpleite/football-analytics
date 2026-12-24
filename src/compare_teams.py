import argparse
import pandas as pd

from src.team_stats import team_results, summarize


def compare_teams(matches, team1, team2):
    if team1 == team2:
        raise ValueError("Choose two different teams.")

    games1 = team_results(matches, team1)
    games2 = team_results(matches, team2)

    comparison = {}

    for team, games in [(team1, games1), (team2, games2)]:
        stats = summarize(games)
        recent = games.tail(5)

        stats["form"] = " ".join(recent["result"])
        stats["last_5_points"] = int(recent["points"].sum())

        comparison[team] = stats

    direct_matches = games1.loc[
        games1["opponent"] == team2
    ].copy()

    return pd.DataFrame(comparison), direct_matches


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("team1")
    parser.add_argument("team2")

    args = parser.parse_args()

    matches = pd.read_csv("data/matches_2025-26.csv")

    comparison, direct_matches = compare_teams(
        matches, args.team1, args.team2
    )

    print(comparison)

    print("\nHead-to-head matches:")
    print(direct_matches.to_string(index=False))