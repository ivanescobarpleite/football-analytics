import { usePreferences, formatDate } from "./preferences";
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
  const { t } = usePreferences();
  if (correct == null) {
    return <span>—</span>;
  }

  return (
    <span
      className={`outcome ${
        correct ? "outcome-correct" : "outcome-incorrect"
      }`}
    >
      {correct ? t("Acierto") : t("Fallo")}
    </span>
  );
}

function Performance({ season, onOpenMatch }) {
  const { t, locale } = usePreferences();
  const { data, loading, error } = useApi(
    `/predictions/performance?season=${encodeURIComponent(season)}`
  );

  if (loading) {
    return <p>{t("Cargando rendimiento...")}</p>;
  }

  if (error) {
    return <p className="error">{t(error)}</p>;
  }

  return (
    <>
      <div className="stats-grid">
        <StatCard
          label={t("Partidos evaluados")}
          value={data.evaluated_matches}
        />

        <StatCard
          label={t("Partidos pendientes")}
          value={data.pending_matches}
        />

        <StatCard
          label={t("Acierto 1X2")}
          value={percentage(data.accuracy)}
          description={
            `${data.correct_results}/${data.evaluated_matches} ${t("partidos")}`
          }
        />

        <StatCard
          label={t("Marcadores exactos")}
          value={percentage(data.exact_score_accuracy)}
          description={
            `${data.correct_scores}/${data.evaluated_scores} ${t("partidos")}`
          }
        />

        <StatCard
          label={t("Log Loss 1X2")}
          value={data.log_loss?.toFixed(4)}
          description={t("Cuanto menor, mejor")}
        />
      </div>

      {data.excluded_matches > 0 && (
        <p className="section-description">{t("Partidos excluidos por falta de una predicción válida anterior al día del encuentro:")}{" "}
          {data.excluded_matches}
        </p>
      )}

      <div className="panel">
        <h3>{t("Historial de predicciones")}</h3>

        {data.results.length === 0 ? (
          <div className="empty-performance">
            <h3>{t("Todavía no hay resultados evaluados")}</h3>

            <p>{t("Las estadísticas se actualizarán cuando se disputen los partidos pronosticados y registremos sus resultados.")}</p>
          </div>
        ) : (
          <div className="table-container">
            <table className="performance-table">
              <thead>
                <tr>
                  <th>{t("Fecha")}</th>
                  <th>{t("Partido")}</th>
                  <th>{t("Predicción 1X2")}</th>
                  <th>{t("Resultado 1X2")}</th>
                  <th>{t("Acierto 1X2")}</th>
                  <th>{t("Marcador previsto")}</th>
                  <th>{t("Marcador real")}</th>
                  <th>{t("Acierto exacto")}</th>
                </tr>
              </thead>

              <tbody>
                {data.results.map((match) => (
                  <tr key={match.match_id}>
                    <td>{formatDate(match.date, locale)}</td>

                    <td>
                      <button type="button" className="match-result-link performance-match-link"
                        onClick={() => onOpenMatch(match.match_id)}>
                        {displayTeamName(match.home_team)} -{" "}
                        {displayTeamName(match.away_team)}
                      </button>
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

      <p className="section-description">{t("Modelo 1X2:")}{" "}{data.model_version}{" "}{t("· Modelo de goles:")}{" "}{data.goals_model_version}
      </p>
    </>
  );
}

export default function PerformancePage({ filters, onFiltersChange, onOpenMatch }) {
  const { t } = usePreferences();
  const { season } = filters;

  return (
    <section>
      <div className="section-header">
        <h2>{t("Rendimiento del modelo")}</h2>

        <select
          aria-label={t("Temporada")}
          value={season}
          onChange={(event) => onFiltersChange({ season: event.target.value })}
        >
          {SEASONS.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </div>

      <Performance key={season} season={season} onOpenMatch={onOpenMatch} />
    </section>
  );
}