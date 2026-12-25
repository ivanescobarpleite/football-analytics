import { useState } from "react";
import { useApi, SEASONS, percentage } from "./api";
import { displayTeamName } from "./teamNames";


function StatCard({ label, value, description }) {
  return (
    <div className="stat-card">
      <span>{label}</span>
      <strong>{value ?? "—"}</strong>

      {description && (
        <small className="coverage">
          {description}
        </small>
      )}
    </div>
  );
}

function Outcome({ correct }) {
  if (correct == null) {
    return <span>—</span>;
  }

  return (
    <span
      className={`outcome ${
        correct ? "outcome-correct" : "outcome-incorrect"
      }`}
    >
      {correct ? "Acierto" : "Fallo"}
    </span>
  );
}

function Performance({ season }) {
  const { data, loading, error } = useApi(
    `/predictions/performance?season=${encodeURIComponent(season)}`
  );

  if (loading) {
    return <p>Cargando rendimiento...</p>;
  }

  if (error) {
    return <p className="error">{error}</p>;
  }

  return (
    <>
      <div className="stats-grid">
        <StatCard
          label="Partidos evaluados"
          value={data.evaluated_matches}
        />

        <StatCard
          label="Partidos pendientes"
          value={data.pending_matches}
        />

        <StatCard
          label="Acierto 1X2"
          value={percentage(data.accuracy)}
          description={
            `${data.correct_results}/${data.evaluated_matches} partidos`
          }
        />

        <StatCard
          label="Marcadores exactos"
          value={percentage(data.exact_score_accuracy)}
          description={
            `${data.correct_scores}/${data.evaluated_scores} partidos`
          }
        />

        <StatCard
          label="Log Loss 1X2"
          value={data.log_loss?.toFixed(4)}
          description="Cuanto menor, mejor"
        />
      </div>

      {data.excluded_matches > 0 && (
        <p className="section-description">
          Partidos excluidos por falta de una predicción
          válida anterior al día del encuentro:{" "}
          {data.excluded_matches}
        </p>
      )}

      <div className="panel">
        <h3>Historial de predicciones</h3>

        {data.results.length === 0 ? (
          <div className="empty-performance">
            <h3>Todavía no hay resultados evaluados</h3>

            <p>
              Las estadísticas se actualizarán cuando
              se disputen los partidos pronosticados
              y registremos sus resultados.
            </p>
          </div>
        ) : (
          <div className="table-container">
            <table className="performance-table">
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Partido</th>
                  <th>Predicción 1X2</th>
                  <th>Resultado 1X2</th>
                  <th>Acierto 1X2</th>
                  <th>Marcador previsto</th>
                  <th>Marcador real</th>
                  <th>Acierto exacto</th>
                </tr>
              </thead>

              <tbody>
                {data.results.map((match) => (
                  <tr key={match.match_id}>
                    <td>{match.date}</td>

                    <td>
                    {displayTeamName(match.home_team)} -{" "}
                    {displayTeamName(match.away_team)}
                    </td>

                    <td>
                      {match.predicted_result}
                    </td>

                    <td>
                      {match.actual_result}
                    </td>

                    <td>
                      <Outcome
                        correct={match.correct_result}
                      />
                    </td>

                    <td>
                      {match.predicted_score ?? "—"}
                    </td>

                    <td>
                      {match.actual_score}
                    </td>

                    <td>
                      <Outcome
                        correct={match.correct_score}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <p className="section-description">
        Modelo 1X2: {data.model_version} ·
        Modelo de goles: {data.goals_model_version}
      </p>
    </>
  );
}

export default function PerformancePage() {
  const [season, setSeason] = useState("2026-27");

  return (
    <section>
      <div className="section-header">
        <h2>Rendimiento del modelo</h2>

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

      <Performance key={season} season={season} />
    </section>
  );
}