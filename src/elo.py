from collections import defaultdict


class EloRatings:

    def __init__(
        self,
        initial_rating=1500,
        k=20,
        home_advantage=75
    ):
        self.ratings = {}
        self.initial_rating = initial_rating
        self.k = k
        self.home_advantage = home_advantage

    def get_rating(self, team):
        return self.ratings.get(
            team, self.initial_rating
        )

    def expected_home_score(self, home, away):

        difference = (
            self.get_rating(away)
            - self.get_rating(home)
            - self.home_advantage
        )

        return 1 / (1 + 10 ** (difference / 400))

    def get_features(self, home, away):

        home_elo = self.get_rating(home)
        away_elo = self.get_rating(away)

        return {
            "home_elo": home_elo,
            "away_elo": away_elo,
            "elo_difference": home_elo - away_elo,
            "elo_expected_home": self.expected_home_score(
                home, away
            )
        }

    def update_day(self, results):

        changes = defaultdict(float)

        for home, away, home_goals, away_goals in results:

            expected = self.expected_home_score(home, away)

            if home_goals > away_goals:
                actual = 1
            elif home_goals == away_goals:
                actual = 0.5
            else:
                actual = 0

            change = self.k * (actual - expected)

            changes[home] += change
            changes[away] -= change

        for team, change in changes.items():
            self.ratings[team] = (
                self.get_rating(team) + change
            )