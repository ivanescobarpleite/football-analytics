import json
from contextlib import closing
from datetime import date
import sqlite3
import math
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from src.database_queries import DATABASE_PATH
from typing import Literal
from fastapi import Query


app = FastAPI(
    title="Football Analytics API",
    description="Football statistics and match predictions",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["GET"],
    allow_headers=["*"]
)


def query_database(query, params=()):

    uri = DATABASE_PATH.as_uri() + "?mode=ro"

    with closing(sqlite3.connect(uri, uri=True)) as conn:

        conn.row_factory = sqlite3.Row

        rows = conn.execute(query, params).fetchall()

        return [dict(row) for row in rows]


@app.get("/")
def root():

    return {
        "name": "Football Analytics API",
        "version": "1.0.0"
    }


@app.get("/health")
def health():

    query_database("SELECT 1")

    return {"status": "ok"}


@app.get("/teams")
def get_teams(season: str | None = None):

    if season is None:
        teams = query_database("""
            SELECT team_id, name
            FROM teams
            ORDER BY name
        """)

        return {
            "count": len(teams),
            "teams": teams,
        }

    teams = query_database("""
        SELECT team_id, name
        FROM teams
        WHERE team_id IN (
            SELECT home_team_id
            FROM matches
            WHERE season = ?

            UNION

            SELECT away_team_id
            FROM matches
            WHERE season = ?
        )
        ORDER BY name
    """, (season, season))

    return {
        "season": season,
        "count": len(teams),
        "teams": teams,
    }


@app.get("/predictions")
def get_predictions(
    season: str = "2026-27",
    model_version: str = "1.0",
    goals_model_version: str = "goals-1.0"
):

    predictions = query_database("""
        WITH latest AS (
            SELECT
                p.*,
                ROW_NUMBER() OVER (
                    PARTITION BY p.match_id
                    ORDER BY
                        p.generated_at DESC,
                        p.prediction_id DESC
                ) AS rn
            FROM predictions p

            JOIN matches m
                ON p.match_id = m.match_id

            WHERE m.season = ?
              AND p.model_version = ?
              AND m.status = 'scheduled'
              AND p.fixture_date >= ?
        )

        SELECT
            p.prediction_id,
            p.match_id,
            ht.name AS home_team,
            at.name AS away_team,

            p.fixture_date AS date,
            p.model_version,
            p.generated_at,

            p.prob_home,
            p.prob_draw,
            p.prob_away,
            p.predicted_result,

            sp.model_version AS goals_model_version,
            sp.expected_home_goals,
            sp.expected_away_goals,
            sp.predicted_home_score,
            sp.predicted_away_score,
            sp.exact_score_probability,
            sp.prob_both_score,
            sp.prob_over_2_5,
            sp.top_scores

        FROM latest p

        JOIN matches m
            ON p.match_id = m.match_id

        JOIN teams ht
            ON m.home_team_id = ht.team_id

        JOIN teams at
            ON m.away_team_id = at.team_id

        LEFT JOIN score_predictions sp
            ON p.prediction_id = sp.prediction_id
            AND sp.model_version = ?

        WHERE p.rn = 1

        ORDER BY p.fixture_date, ht.name

    """, (
        season,
        model_version,
        date.today().isoformat(),
        goals_model_version
    ))

    for prediction in predictions:

        top_scores = prediction["top_scores"]

        prediction["top_scores"] = (
            json.loads(top_scores)
            if top_scores else []
        )

        home = prediction["predicted_home_score"]
        away = prediction["predicted_away_score"]

        prediction["predicted_score"] = (
            f"{home}-{away}"
            if home is not None and away is not None
            else None
        )

    return {
        "count": len(predictions),
        "predictions": predictions
    }
@app.get("/standings")
def get_standings(season: str = "2026-27"):

    standings = query_database("""
        WITH team_results AS (

            SELECT
                home_team_id AS team_id,
                home_goals AS gf,
                away_goals AS ga

            FROM matches

            WHERE season = ?
                AND status = 'played'

            UNION ALL

            SELECT
                away_team_id AS team_id,
                away_goals AS gf,
                home_goals AS ga

            FROM matches

            WHERE season = ?
                AND status = 'played'
        )

        SELECT
            t.team_id,
            t.name AS team,
            COUNT(*) AS played,

            SUM(CASE WHEN gf > ga THEN 1 ELSE 0 END) AS wins,
            SUM(CASE WHEN gf = ga THEN 1 ELSE 0 END) AS draws,
            SUM(CASE WHEN gf < ga THEN 1 ELSE 0 END) AS losses,

            SUM(gf) AS goals_for,
            SUM(ga) AS goals_against,
            SUM(gf - ga) AS goal_difference,

            SUM(
                CASE
                    WHEN gf > ga THEN 3
                    WHEN gf = ga THEN 1
                    ELSE 0
                END
            ) AS points

        FROM team_results r

        JOIN teams t
            ON r.team_id = t.team_id

        GROUP BY t.team_id, t.name

        ORDER BY
            points DESC,
            goal_difference DESC,
            goals_for DESC,
            team ASC

    """, (season, season))

    for position, team in enumerate(standings, start=1):
        team["position"] = position

    return {
        "season": season,
        "standings": standings
    }
@app.get("/teams/{team_id}/summary")
def get_team_summary(
    team_id: int,
    season: str = "2026-27"
):
    teams = query_database(
        "SELECT team_id, name FROM teams WHERE team_id = ?",
        (team_id,)
    )

    if not teams:
        raise HTTPException(
            status_code=404,
            detail="Team not found"
        )

    matches = query_database("""
        SELECT
            m.match_id,
            m.date,
            m.home_team_id,
            h.name AS home_team,
            a.name AS away_team,
            m.home_goals,
            m.away_goals
        FROM matches m
        JOIN teams h ON m.home_team_id = h.team_id
        JOIN teams a ON m.away_team_id = a.team_id
        WHERE m.season = ?
          AND m.status = 'played'
          AND (
              m.home_team_id = ?
              OR m.away_team_id = ?
          )
        ORDER BY m.date, m.match_id
    """, (season, team_id, team_id))

    games = []
    evolution = []

    cumulative_points = 0

    for match in matches:

        is_home = match["home_team_id"] == team_id

        if is_home:
            goals_for = match["home_goals"]
            goals_against = match["away_goals"]
            opponent = match["away_team"]
        else:
            goals_for = match["away_goals"]
            goals_against = match["home_goals"]
            opponent = match["home_team"]

        if goals_for > goals_against:
            result = "W"
            points = 3
        elif goals_for == goals_against:
            result = "D"
            points = 1
        else:
            result = "L"
            points = 0

        cumulative_points += points

        games.append({
            "match_id": match["match_id"],
            "date": match["date"],
            "opponent": opponent,
            "venue": "home" if is_home else "away",
            "goals_for": goals_for,
            "goals_against": goals_against,
            "result": result,
            "points": points
        })

        evolution.append({
            "match_number": len(games),
            "date": match["date"],
            "points": cumulative_points
        })

    def summarize(items):

        played = len(items)

        wins = sum(m["result"] == "W" for m in items)
        draws = sum(m["result"] == "D" for m in items)
        losses = sum(m["result"] == "L" for m in items)

        goals_for = sum(m["goals_for"] for m in items)
        goals_against = sum(m["goals_against"] for m in items)

        points = sum(m["points"] for m in items)

        return {
            "played": played,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "goals_for": goals_for,
            "goals_against": goals_against,
            "goal_difference": goals_for - goals_against,
            "points": points,
            "points_per_game": round(points / played, 2)
                if played else None,
            "win_rate": round(wins / played, 4)
                if played else None,
            "goals_per_game": round(goals_for / played, 2)
                if played else None,
            "conceded_per_game": round(goals_against / played, 2)
                if played else None
        }

    return {
        "team_id": team_id,
        "team": teams[0]["name"],
        "season": season,
        "overall": summarize(games),
        "home": summarize([
            m for m in games if m["venue"] == "home"
        ]),
        "away": summarize([
            m for m in games if m["venue"] == "away"
        ]),
        "last_matches": games[-5:][::-1],
        "points_evolution": evolution
    }
@app.get("/teams/{team_id}/advanced")
def get_team_advanced(
    team_id: int,
    season: str = "2026-27"
):
    teams = query_database(
        "SELECT team_id, name FROM teams WHERE team_id = ?",
        (team_id,)
    )

    if not teams:
        raise HTTPException(
            status_code=404,
            detail="Team not found"
        )

    matches = query_database("""
        SELECT s.*
        FROM matches m

        LEFT JOIN match_team_stats s
            ON m.match_id = s.match_id
            AND s.side = CASE
                WHEN m.home_team_id = ? THEN 'home'
                ELSE 'away'
            END

        WHERE m.season = ?
          AND m.status = 'played'
          AND (
              m.home_team_id = ?
              OR m.away_team_id = ?
          )
    """, (team_id, season, team_id, team_id))

    metrics = [
        "possession",
        "shots",
        "shots_on_target",
        "passes",
        "accurate_passes",
        "tackles",
        "interceptions",
        "saves",
        "corners",
        "fouls",
        "yellow_cards",
        "red_cards"
    ]

    def summarize_metric(metric):

        values = [
            match[metric]
            for match in matches
            if match.get(metric) is not None
        ]

        return {
            "average": round(sum(values) / len(values), 2)
                if values else None,
            "available": len(values)
        }

    statistics = {
        metric: summarize_metric(metric)
        for metric in metrics
    }

    pass_accuracies = []

    for match in matches:

        passes = match.get("passes")
        accurate = match.get("accurate_passes")

        if (
            passes is not None
            and accurate is not None
            and passes > 0
            and 0 <= accurate <= passes
        ):
            pass_accuracies.append(
                accurate / passes
            )

    statistics["pass_accuracy"] = {
        "average": round(
            sum(pass_accuracies) / len(pass_accuracies),
            4
        ) if pass_accuracies else None,

        "available": len(pass_accuracies)
    }

    xg = {
        "understat": summarize_metric("xg_understat"),
        "11footy": summarize_metric("xg_11footy"),
        "striker": summarize_metric("xg_striker")
    }

    return {
        "team_id": team_id,
        "team": teams[0]["name"],
        "season": season,
        "matches": len(matches),
        "statistics": statistics,
        "xg": xg
    }
@app.get("/predictions/performance")
def get_prediction_performance(
    season: str = "2026-27",
    model_version: str = "1.0",
    goals_model_version: str = "goals-1.0"
):

    rows = query_database("""
        SELECT
            p.prediction_id,
            p.match_id,
            p.generated_at,
            p.predicted_result,
            p.prob_home,
            p.prob_draw,
            p.prob_away,

            m.date AS match_date,
            m.status,
            m.result AS actual_result,
            m.home_goals,
            m.away_goals,

            ht.name AS home_team,
            at.name AS away_team,

            sp.predicted_home_score,
            sp.predicted_away_score

        FROM predictions p

        JOIN matches m
            ON p.match_id = m.match_id

        JOIN teams ht
            ON m.home_team_id = ht.team_id

        JOIN teams at
            ON m.away_team_id = at.team_id

        LEFT JOIN score_predictions sp
            ON p.prediction_id = sp.prediction_id
            AND sp.model_version = ?

        WHERE m.season = ?
          AND p.model_version = ?

        ORDER BY
            p.generated_at DESC,
            p.prediction_id DESC

    """, (
        goals_model_version,
        season,
        model_version
    ))

    pending = set()
    played = set()
    evaluated = {}

    for row in rows:

        match_id = row["match_id"]

        if row["status"] == "scheduled":
            pending.add(match_id)
            continue

        if row["status"] != "played":
            continue

        played.add(match_id)

        generated_date = datetime.fromisoformat(
            row["generated_at"]
        ).astimezone(
            ZoneInfo("Europe/Madrid")
        ).date()

        match_date = date.fromisoformat(
            row["match_date"][:10]
        )

        # Only evaluate predictions made before match day

        if generated_date >= match_date:
            continue

        if row["actual_result"] not in ("H", "D", "A"):
            continue

        if match_id not in evaluated:
            evaluated[match_id] = row

    results = []

    for row in evaluated.values():

        actual = row["actual_result"]

        probabilities = {
            "H": row["prob_home"],
            "D": row["prob_draw"],
            "A": row["prob_away"]
        }

        correct_result = (
            row["predicted_result"] == actual
        )

        predicted_home = row["predicted_home_score"]
        predicted_away = row["predicted_away_score"]

        has_score = (
            predicted_home is not None
            and predicted_away is not None
        )

        correct_score = (
            predicted_home == row["home_goals"]
            and predicted_away == row["away_goals"]
        ) if has_score else None

        results.append({
            "match_id": row["match_id"],
            "date": row["match_date"],
            "home_team": row["home_team"],
            "away_team": row["away_team"],
            "generated_at": row["generated_at"],

            "predicted_result": row["predicted_result"],
            "actual_result": actual,

            "predicted_score": (
                f"{predicted_home}-{predicted_away}"
                if has_score else None
            ),

            "actual_score": (
                f"{row['home_goals']}-{row['away_goals']}"
            ),

            "correct_result": correct_result,
            "correct_score": correct_score,

            "actual_probability": probabilities[actual]
        })

    total = len(results)

    correct = sum(
        row["correct_result"] for row in results
    )

    score_results = [
        row for row in results
        if row["correct_score"] is not None
    ]

    exact_correct = sum(
        row["correct_score"]
        for row in score_results
    )

    loss = (
        -sum(
            math.log(max(row["actual_probability"], 1e-15))
            for row in results
        ) / total
        if total else None
    )

    results.sort(
        key=lambda row: row["date"],
        reverse=True
    )

    return {
        "season": season,
        "model_version": model_version,
        "goals_model_version": goals_model_version,

        "evaluated_matches": total,
        "pending_matches": len(pending),

        "excluded_matches": len(played - evaluated.keys()),

        "correct_results": correct,
        "accuracy": correct / total if total else None,

        "log_loss": loss,

        "evaluated_scores": len(score_results),
        "correct_scores": exact_correct,

        "exact_score_accuracy": (
            exact_correct / len(score_results)
            if score_results else None
        ),

        "results": results
    }

@app.get("/matches")
def get_match_list(
    season: str = "2026-27",
    status: Literal["all", "played", "scheduled"] = "all",
    team_id: int | None = None,
    order: Literal["asc", "desc"] = "desc",
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0)
):

    conditions = """
        WHERE m.season = ?

          AND (? = 'all' OR m.status = ?)

          AND (
              ? IS NULL
              OR m.home_team_id = ?
              OR m.away_team_id = ?
          )
    """

    params = (
        season,
        status,
        status,
        team_id,
        team_id,
        team_id
    )

    total = query_database(f"""
        SELECT COUNT(*) AS total
        FROM matches m
        {conditions}
    """, params)[0]["total"]

    direction = "ASC" if order == "asc" else "DESC"

    matches = query_database(f"""
        SELECT
            m.match_id,
            m.season,
            m.date,
            m.time,
            m.matchday,
            m.status,

            ht.name AS home_team,
            at.name AS away_team,

            m.home_goals,
            m.away_goals,
            m.result

        FROM matches m

        JOIN teams ht
            ON m.home_team_id = ht.team_id

        JOIN teams at
            ON m.away_team_id = at.team_id

        {conditions}

        ORDER BY
            m.date {direction},
            m.match_id {direction}

        LIMIT ?
        OFFSET ?

    """, (*params, limit, offset))

    return {
        "season": season,
        "total": total,
        "count": len(matches),
        "limit": limit,
        "offset": offset,
        "matches": matches
    }
@app.get("/matches/{match_id}")
def get_match_details(match_id: int):

    matches = query_database("""
        SELECT
            m.match_id,
            m.season,
            m.date,
            m.time,
            m.matchday,
            m.status,

            m.home_team_id,
            m.away_team_id,
            ht.name AS home_team,
            at.name AS away_team,

            m.home_goals,
            m.away_goals,
            m.result,

            m.home_ht_goals,
            m.away_ht_goals,
            m.ht_result,

            m.advanced_stats_source

        FROM matches m

        JOIN teams ht
            ON m.home_team_id = ht.team_id

        JOIN teams at
            ON m.away_team_id = at.team_id

        WHERE m.match_id = ?
    """, (match_id,))

    if not matches:
        raise HTTPException(
            status_code=404,
            detail="Match not found"
        )

    rows = query_database("""
        SELECT
            side,
            shots,
            shots_on_target,
            fouls,
            corners,
            yellow_cards,
            red_cards,
            possession,
            passes,
            accurate_passes,
            tackles,
            interceptions,
            saves,
            xg_understat,
            xg_11footy,
            xg_striker

        FROM match_team_stats

        WHERE match_id = ?
    """, (match_id,))

    statistics = {
        "home": None,
        "away": None
    }

    for row in rows:

        side = row.pop("side")

        passes = row["passes"]
        accurate = row["accurate_passes"]

        row["pass_accuracy"] = (
            round(accurate / passes, 4)

            if (
                passes is not None
                and accurate is not None
                and passes > 0
                and 0 <= accurate <= passes
            )

            else None
        )

        statistics[side] = row

    return {
        "match": matches[0],
        "statistics": statistics,
        "prediction": get_saved_match_prediction(matches[0])

    }
def get_saved_match_prediction(match):

    predictions = query_database("""
        SELECT
            p.prediction_id,
            p.generated_at,
            p.fixture_date,
            p.model_version,
            p.prob_home,
            p.prob_draw,
            p.prob_away,
            p.predicted_result,

            sp.model_version AS goals_model_version,
            sp.expected_home_goals,
            sp.expected_away_goals,
            sp.predicted_home_score,
            sp.predicted_away_score,
            sp.exact_score_probability,
            sp.prob_both_score,
            sp.prob_over_2_5,
            sp.top_scores

        FROM predictions p

        LEFT JOIN score_predictions sp
            ON p.prediction_id = sp.prediction_id
            AND sp.model_version = 'goals-1.0'

        WHERE p.match_id = ?
          AND p.model_version = '1.0'

        ORDER BY
            p.generated_at DESC,
            p.prediction_id DESC

    """, (match["match_id"],))

    for prediction in predictions:

        if match["status"] == "played":

            generated_date = datetime.fromisoformat(
                prediction["generated_at"]
            ).astimezone(
                ZoneInfo("Europe/Madrid")
            ).date()

            match_date = date.fromisoformat(
                match["date"][:10]
            )

            if generated_date >= match_date:
                continue

        prediction["top_scores"] = (
            json.loads(prediction["top_scores"])
            if prediction["top_scores"]
            else []
        )

        home = prediction["predicted_home_score"]
        away = prediction["predicted_away_score"]

        prediction["predicted_score"] = (
            f"{home}-{away}"
            if home is not None and away is not None
            else None
        )

        return prediction

    return None

@app.get("/head-to-head")
def get_head_to_head(
    team_a: str,
    team_b: str,
    season: str | None = None,
    before_date: date | None = None,
    limit: int = Query(10, ge=1, le=30)
):
    """Return up to limit played league meetings, newest first."""

    if team_a == team_b:
        raise HTTPException(
            status_code=400,
            detail="Select two different teams"
        )

    teams = query_database("""
        SELECT team_id, name
        FROM teams
        WHERE name IN (?, ?)
    """, (team_a, team_b))

    ids = {team["name"]: team["team_id"] for team in teams}

    if team_a not in ids or team_b not in ids:
        raise HTTPException(status_code=404, detail="Team not found")

    cutoff = before_date.isoformat() if before_date is not None else None

    matches = query_database("""
        SELECT
            m.match_id,
            m.season,
            m.date,
            ht.name AS home_team,
            at.name AS away_team,
            m.home_goals,
            m.away_goals,
            m.result
        FROM matches m
        JOIN teams ht ON ht.team_id = m.home_team_id
        JOIN teams at ON at.team_id = m.away_team_id
        WHERE m.status = 'played'
            AND m.home_goals IS NOT NULL
            AND m.away_goals IS NOT NULL
            AND (
                (m.home_team_id = ? AND m.away_team_id = ?)
                OR (m.home_team_id = ? AND m.away_team_id = ?)
            )
            AND (? IS NULL OR m.season <= ?)
            AND (? IS NULL OR m.date < ?)
        ORDER BY m.date DESC, m.match_id DESC
        LIMIT ?
    """, (
        ids[team_a], ids[team_b],
        ids[team_b], ids[team_a],
        season, season,
        cutoff, cutoff,
        limit
    ))

    summary = {
        "wins_a": 0,
        "draws": 0,
        "wins_b": 0,
        "goals_a": 0,
        "goals_b": 0
    }

    for match in matches:
        if match["home_team"] == team_a:
            goals_a = match["home_goals"]
            goals_b = match["away_goals"]
        else:
            goals_a = match["away_goals"]
            goals_b = match["home_goals"]

        summary["goals_a"] += goals_a
        summary["goals_b"] += goals_b

        if goals_a > goals_b:
            summary["wins_a"] += 1
        elif goals_a < goals_b:
            summary["wins_b"] += 1
        else:
            summary["draws"] += 1

    return {
        "team_a": team_a,
        "team_b": team_b,
        "season": season,
        "before_date": cutoff,
        "limit": limit,
        "count": len(matches),
        "summary": summary,
        "matches": matches
    }
