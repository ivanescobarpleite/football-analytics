import pandas as pd


def calculate_standings(matches):
    teams = set(matches["home_team"]) | set(matches["away_team"])

    standings = {}

    for team in teams:
        standings[team] = {
            "played": 0,
            "wins": 0,
            "draws": 0,
            "losses": 0,
            "goals_for": 0,
            "goals_against": 0,
            "points": 0
        }

    for _, match in matches.iterrows():
        home = standings[match["home_team"]]
        away = standings[match["away_team"]]

        hg = match["home_goals"]
        ag = match["away_goals"]

        home["played"] += 1
        away["played"] += 1

        home["goals_for"] += hg
        home["goals_against"] += ag

        away["goals_for"] += ag
        away["goals_against"] += hg

        if hg > ag:
            home["wins"] += 1
            away["losses"] += 1
            home["points"] += 3

        elif hg < ag:
            away["wins"] += 1
            home["losses"] += 1
            away["points"] += 3

        else:
            home["draws"] += 1
            away["draws"] += 1
            home["points"] += 1
            away["points"] += 1

    table = pd.DataFrame.from_dict(standings, orient="index")

    table["goal_difference"] = (
        table["goals_for"] - table["goals_against"]
    )

    return table.sort_values(
        by=["points", "goal_difference", "goals_for"],
        ascending=False
    )


if __name__ == "__main__":
    matches = pd.read_csv("data/matches_2025-26.csv")
    print(calculate_standings(matches))