import { useState } from "react";
import { useApi, SEASONS, percentage } from "./api";
import TeamPage from "./TeamPage";
import "./App.css";
import ComparePage from "./ComparePage";
import PerformancePage from "./PerformancePage";
import TeamIdentity from "./TeamIdentity";
import CalendarPage from "./CalendarPage";

function MatchCard({ match }) {
  const hasScore = match.predicted_score != null;

  function formatGoals(value) {
    return value == null ? "—" : value.toFixed(2);
  }

  return (
    <article className="match-card">
      <p className="date">{match.date}</p>

      <div className="scoreline">
        <TeamIdentity name={match.home_team} />
        <div className="score-number">
          {hasScore
            ? `${match.predicted_home_score} - ${match.predicted_away_score}`
            : "VS"}
        </div>

      <TeamIdentity name={match.away_team} />
      </div>

      {hasScore && (
        <div className="score-caption">
          Marcador más probable ·{" "}
          {percentage(match.exact_score_probability)}
        </div>
      )}

      <p className="prediction-label">
        Probabilidades 1X2
      </p>

      <div className="probability-bar">
        <div
          className="home"
          style={{ width: percentage(match.prob_home) }}
        />

        <div
          className="draw"
          style={{ width: percentage(match.prob_draw) }}
        />

        <div
          className="away"
          style={{ width: percentage(match.prob_away) }}
        />
      </div>

      <div className="probabilities">
        <div>
          <span>Local</span>
          <strong>{percentage(match.prob_home)}</strong>
        </div>

        <div>
          <span>Empate</span>
          <strong>{percentage(match.prob_draw)}</strong>
        </div>

        <div>
          <span>Visitante</span>
          <strong>{percentage(match.prob_away)}</strong>
        </div>
      </div>

      {hasScore && (
        <details className="match-details">
          <summary>Ver análisis del partido</summary>

          <div className="expected-goals">
            <span>
              {formatGoals(match.expected_home_goals)}
            </span>

            <small>Goles estimados</small>

            <span>
              {formatGoals(match.expected_away_goals)}
            </span>
          </div>

          <div className="extra-predictions">
            <div>
              <span>Ambos marcan</span>

              <strong>
                {percentage(match.prob_both_score)}
              </strong>
            </div>

            <div>
              <span>3 o más goles</span>

              <strong>
                {percentage(match.prob_over_2_5)}
              </strong>
            </div>
          </div>

          <h4>Marcadores más probables</h4>

          {(match.top_scores ?? []).map((score) => (
            <div
              className="score-option"
              key={`${score.home_goals}-${score.away_goals}`}
            >
              <strong>
                {score.home_goals}-{score.away_goals}
              </strong>

              <div className="score-option-track">
                <div
                  className="score-option-fill"
                  style={{
                    width: percentage(score.probability),
                  }}
                />
              </div>

              <span>
                {percentage(score.probability)}
              </span>
            </div>
          ))}

          <p className="model-information">
            Resultado 1X2: regresión logística.
            Marcadores y goles: modelo Poisson.
          </p>
        </details>
      )}
    </article>
  );
}

function Predictions() {
  const { data, loading, error } = useApi("/predictions");

  if (loading) return <p>Cargando predicciones...</p>;
  if (error) return <p className="error">{error}</p>;

  const predictions = data?.predictions ?? [];

  return (
    <section>
      <h2>Próximos partidos</h2>

      {predictions.length === 0 && (
        <p>No hay predicciones disponibles.</p>
      )}

      <div className="matches">
        {predictions.map((match) => (
          <MatchCard
            key={`${match.date}-${match.home_team}-${match.away_team}`}
            match={match}
          />
        ))}
      </div>
    </section>
  );
}

function StandingsTable({ season }) {
  const { data, loading, error } = useApi(
    `/standings?season=${encodeURIComponent(season)}`
  );

  if (loading) return <p>Cargando clasificación...</p>;
  if (error) return <p className="error">{error}</p>;

  const standings = data?.standings ?? [];

  if (standings.length === 0) {
    return <p>No hay datos para esta temporada.</p>;
  }

  return (
    <div className="table-container">
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Equipo</th>
            <th>PJ</th>
            <th>G</th>
            <th>E</th>
            <th>P</th>
            <th>GF</th>
            <th>GC</th>
            <th>DG</th>
            <th>Pts</th>
          </tr>
        </thead>

        <tbody>
          {standings.map((team) => (
            <tr
              key={team.team}
              className={
                team.position <= 4
                  ? "top-four"
                  : team.position >= 18
                  ? "relegation"
                  : ""
              } 
            >
              <td>{team.position}</td>

              <td className="team-name">
                <TeamIdentity name={team.team} inline />
              </td>

              <td>{team.played}</td>
              <td>{team.wins}</td>
              <td>{team.draws}</td>
              <td>{team.losses}</td>
              <td>{team.goals_for}</td>
              <td>{team.goals_against}</td>

              <td>
                {team.goal_difference > 0
                  ? `+${team.goal_difference}`
                  : team.goal_difference}
              </td>

              <td className="points">
                {team.points}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Standings() {
  const [season, setSeason] = useState("2026-27");

  return (
    <section>
      <div className="section-header">
        <h2>Clasificación</h2>

        <select
          aria-label="Temporada"
          value={season}
          onChange={(event) => setSeason(event.target.value)}
        >
          {SEASONS.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </div>

      <StandingsTable key={season} season={season} />

      <div className="legend">
        <span>
          <i className="legend-green" />
          Primeros cuatro
        </span>

        <span>
          <i className="legend-red" />
          Descenso
        </span>
      </div>
    </section>
  );
}

function App() {
  const [page, setPage] = useState("predictions");

  return (
    <main>
      <header>
        <h1>Football Analytics</h1>
        <p>Estadísticas y predicciones de La Liga</p>
      </header>

    <nav className="navigation">
      <button
        className={page === "predictions" ? "active" : ""}
        aria-pressed={page === "predictions"}
        onClick={() => setPage("predictions")}
      >
        Predicciones
      </button>

      <button
        className={page === "standings" ? "active" : ""}
        aria-pressed={page === "standings"}
        onClick={() => setPage("standings")}
      >
        Clasificación
      </button>

      <button
        className={page === "teams" ? "active" : ""}
        aria-pressed={page === "teams"}
        onClick={() => setPage("teams")}
      >
        Equipos
      </button>

      <button
        className={page === "compare" ? "active" : ""}
        aria-pressed={page === "compare"}
        onClick={() => setPage("compare")}
      >
        Comparador
      </button>
      <button
      className={page === "performance" ? "active" : ""}
      aria-pressed={page === "performance"}
      onClick={() => setPage("performance")}
        >
          Rendimiento
    </button>
    <button
  className={page === "calendar" ? "active" : ""}
  aria-pressed={page === "calendar"}
  onClick={() => setPage("calendar")}
    >
      Calendario
    </button>
    </nav>
      {page === "calendar" && <CalendarPage />}
      {page === "predictions" && <Predictions />}
      {page === "standings" && <Standings />}
      {page === "teams" && <TeamPage />}
      {page === "compare" && <ComparePage />}
      {page === "performance" && <PerformancePage />}
    </main>
  );
}

export default App;