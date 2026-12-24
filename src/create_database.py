from pathlib import Path
import sqlite3


ROOT = Path(__file__).resolve().parents[1]

DATABASE_PATH = ROOT / "data" / "football_analytics.db"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"


def create_database():
    DATABASE_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.executescript(schema)

        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()

        print("--- DATABASE TABLES ---")

        for table in tables:
            print(table[0])

    print(f"\nDatabase created at {DATABASE_PATH}")


if __name__ == "__main__":
    create_database()