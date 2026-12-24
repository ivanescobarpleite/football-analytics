PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS teams (
    team_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS seasons (
    season TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS matches (
    match_id INTEGER PRIMARY KEY,

    season TEXT NOT NULL,
    home_team_id INTEGER NOT NULL,
    away_team_id INTEGER NOT NULL,

    date TEXT NOT NULL,
    time TEXT,
    matchday INTEGER,

    status TEXT NOT NULL CHECK(
        status IN ('played', 'scheduled')
    ),

    home_goals INTEGER,
    away_goals INTEGER,
    result TEXT CHECK(result IN ('H', 'D', 'A')),

    home_ht_goals INTEGER,
    away_ht_goals INTEGER,
    ht_result TEXT CHECK(ht_result IN ('H', 'D', 'A')),

    advanced_stats_source TEXT,
    striker_game_id TEXT UNIQUE,

    FOREIGN KEY (season) REFERENCES seasons(season),
    FOREIGN KEY (home_team_id) REFERENCES teams(team_id),
    FOREIGN KEY (away_team_id) REFERENCES teams(team_id),

    CHECK (home_team_id != away_team_id),

    UNIQUE (season, home_team_id, away_team_id)
);

CREATE TABLE IF NOT EXISTS match_team_stats (
    match_id INTEGER NOT NULL,
    side TEXT NOT NULL CHECK(side IN ('home', 'away')),

    shots INTEGER,
    shots_on_target INTEGER,
    fouls INTEGER,
    corners INTEGER,
    yellow_cards INTEGER,
    red_cards INTEGER,

    possession REAL CHECK(possession BETWEEN 0 AND 100),
    passes INTEGER,
    accurate_passes INTEGER,
    tackles INTEGER,
    interceptions INTEGER,
    saves INTEGER,

    xg_understat REAL,
    xg_11footy REAL,
    xg_striker REAL,

    PRIMARY KEY (match_id, side),

    FOREIGN KEY (match_id)
        REFERENCES matches(match_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS predictions (
    prediction_id INTEGER PRIMARY KEY,

    match_id INTEGER NOT NULL,
    model_version TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    fixture_date TEXT NOT NULL,

    prob_home REAL NOT NULL CHECK(prob_home BETWEEN 0 AND 1),
    prob_draw REAL NOT NULL CHECK(prob_draw BETWEEN 0 AND 1),
    prob_away REAL NOT NULL CHECK(prob_away BETWEEN 0 AND 1),

    predicted_result TEXT NOT NULL
        CHECK(predicted_result IN ('H', 'D', 'A')),

    CHECK(
        ABS(prob_home + prob_draw + prob_away - 1.0) < 0.000001
    ),

    FOREIGN KEY (match_id) REFERENCES matches(match_id),

    UNIQUE (match_id, model_version, generated_at)
);

CREATE INDEX IF NOT EXISTS idx_matches_date
    ON matches(date);

CREATE INDEX IF NOT EXISTS idx_matches_home_team
    ON matches(home_team_id);

CREATE INDEX IF NOT EXISTS idx_matches_away_team
    ON matches(away_team_id);