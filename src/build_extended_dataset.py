from pathlib import Path
import pandas as pd


COLUMNS = {
    "Date": "date",
    "Time": "time",
    "HomeTeam": "home_team",
    "AwayTeam": "away_team",
    "FTHG": "home_goals",
    "FTAG": "away_goals",
    "FTR": "result",
    "HTHG": "home_ht_goals",
    "HTAG": "away_ht_goals",
    "HTR": "ht_result",
    "HS": "home_shots",
    "AS": "away_shots",
    "HST": "home_shots_on_target",
    "AST": "away_shots_on_target",
    "HF": "home_fouls",
    "AF": "away_fouls",
    "HC": "home_corners",
    "AC": "away_corners",
    "HY": "home_yellow_cards",
    "AY": "away_yellow_cards",
    "HR": "home_red_cards",
    "AR": "away_red_cards",
}


def build_extended_dataset():
    data_dir = Path("data/raw/football_data")

    all_matches = []

    for path in sorted(data_dir.glob("matches_*.csv")):
        df = pd.read_csv(path)

        df = df[list(COLUMNS.keys())].rename(columns=COLUMNS)

        df["season"] = path.stem.replace("matches_", "")

        df["date"] = pd.to_datetime(
            df["date"],
            dayfirst=True
        )

        all_matches.append(df)

        print(f"{df['season'].iloc[0]}: {len(df)} matches")

    dataset = pd.concat(all_matches, ignore_index=True)

    dataset = dataset.sort_values(
        ["date", "time"]
    ).reset_index(drop=True)

    return dataset


if __name__ == "__main__":
    dataset = build_extended_dataset()

    path = Path("data/extended_matches.csv")
    dataset.to_csv(path, index=False)

    print(f"\nTotal matches: {len(dataset)}")
    print(f"Total columns: {len(dataset.columns)}")
    print(f"Missing values: {dataset.isna().sum().sum()}")
    print(f"Duplicates: {dataset.duplicated().sum()}")
    print(dataset.head())