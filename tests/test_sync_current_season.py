from contextlib import closing
import sqlite3

import pandas as pd
import pytest

import src.sync_current_season as sync


@pytest.fixture
def season_data(tmp_path, monkeypatch):

    database = tmp_path / "test.db"

    monkeypatch.setattr(
        sync,
        "DATABASE_PATH",
        database
    )

    teams = [f"Team {i}" for i in range(20)]

    rows = []

    with closing(sqlite3.connect(database)) as conn:

        with conn:

            conn.executescript("""
                CREATE TABLE teams (
                    team_id INTEGER PRIMARY KEY,
                    name TEXT
                );

                CREATE TABLE matches (
                    match_id INTEGER PRIMARY KEY,
                    season TEXT,
                    home_team_id INTEGER,
                    away_team_id INTEGER,
                    date TEXT,
                    status TEXT,
                    home_goals INTEGER,
                    away_goals INTEGER,
                    result TEXT
                );
            """)

            for i, team in enumerate(teams):

                conn.execute(
                    "INSERT INTO teams VALUES (?, ?)",
                    (i + 1, team)
                )

            for i, home in enumerate(teams):

                for j, away in enumerate(teams):

                    if i == j:
                        continue

                    conn.execute("""
                        INSERT INTO matches (
                            season,
                            home_team_id,
                            away_team_id,
                            date,
                            status
                        )
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        "2026-27",
                        i + 1,
                        j + 1,
                        "2027-01-02",
                        "scheduled"
                    ))

                    rows.append({
                        "season": "2026-27",
                        "date": "2027-01-02",
                        "home_team": home,
                        "away_team": away,
                        "status": "scheduled",
                        "home_goals": None,
                        "away_goals": None,
                        "result": None
                    })

    return database, pd.DataFrame(rows)


def get_match(database, match_id):

    with closing(sqlite3.connect(database)) as conn:

        return conn.execute("""
            SELECT
                status,
                home_goals,
                away_goals,
                result,
                date
            FROM matches
            WHERE match_id = ?
        """, (match_id,)).fetchone()


def test_new_result(season_data):

    database, matches = season_data

    played = matches.iloc[:1].copy()
    upcoming = matches.iloc[1:].copy()

    played.loc[:, "status"] = "played"
    played.loc[:, "home_goals"] = 2
    played.loc[:, "away_goals"] = 1
    played.loc[:, "result"] = "H"

    sync.sync_current_season(played, upcoming)

    assert get_match(database, 1) == (
        "played",
        2,
        1,
        "H",
        "2027-01-02"
    )


def test_rescheduled_match(season_data):

    database, matches = season_data

    upcoming = matches.copy()
    upcoming.loc[0, "date"] = "2027-01-05"

    played = matches.iloc[:0].copy()

    sync.sync_current_season(played, upcoming)

    assert get_match(database, 1)[4] == "2027-01-05"


def test_incomplete_season(season_data):

    database, matches = season_data

    played = matches.iloc[:0].copy()
    upcoming = matches.iloc[:-1].copy()

    with pytest.raises(ValueError):
        sync.sync_current_season(played, upcoming)

    assert get_match(database, 1)[0] == "scheduled"


def test_duplicate_matches(season_data):

    _, matches = season_data

    upcoming = matches.copy()

    upcoming.iloc[-1] = upcoming.iloc[0]

    played = matches.iloc[:0].copy()

    with pytest.raises(ValueError):
        sync.sync_current_season(played, upcoming)


def test_idempotent_update(season_data):

    database, matches = season_data

    played = matches.iloc[:1].copy()
    upcoming = matches.iloc[1:].copy()

    played.loc[:, "status"] = "played"
    played.loc[:, "home_goals"] = 2
    played.loc[:, "away_goals"] = 1
    played.loc[:, "result"] = "H"

    sync.sync_current_season(played, upcoming)

    first = get_match(database, 1)

    sync.sync_current_season(played, upcoming)

    second = get_match(database, 1)

    assert first == second


def test_prevent_result_overwrite(season_data):

    database, matches = season_data

    played = matches.iloc[:1].copy()
    upcoming = matches.iloc[1:].copy()

    played.loc[:, "status"] = "played"
    played.loc[:, "home_goals"] = 2
    played.loc[:, "away_goals"] = 1
    played.loc[:, "result"] = "H"

    sync.sync_current_season(played, upcoming)

    played.loc[:, "home_goals"] = 3

    with pytest.raises(ValueError):
        sync.sync_current_season(played, upcoming)

    assert get_match(database, 1)[1] == 2


def test_prevent_status_reversion(season_data):

    database, matches = season_data

    played = matches.iloc[:1].copy()
    upcoming = matches.iloc[1:].copy()

    played.loc[:, "status"] = "played"
    played.loc[:, "home_goals"] = 2
    played.loc[:, "away_goals"] = 1
    played.loc[:, "result"] = "H"

    sync.sync_current_season(played, upcoming)

    with pytest.raises(ValueError):

        sync.sync_current_season(
            matches.iloc[:0].copy(),
            matches
        )

    assert get_match(database, 1)[0] == "played"