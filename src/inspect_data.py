from pathlib import Path
import pandas as pd


def main():
    data_dir = Path("data/raw/football_data")

    common_columns = None

    for path in sorted(data_dir.glob("*.csv")):
        df = pd.read_csv(path)

        columns = set(df.columns)

        if common_columns is None:
            common_columns = columns
        else:
            common_columns &= columns

        print(f"\n--- {path.stem} ---")
        print(f"Rows: {len(df)}")
        print(f"Columns: {len(df.columns)}")
        print(f"Duplicates: {df.duplicated().sum()}")

        print("\nMissing values:")
        missing = df.isna().sum()
        print(missing[missing > 0])

    print("\n--- Common columns ---")
    print(sorted(common_columns))


if __name__ == "__main__":
    main()