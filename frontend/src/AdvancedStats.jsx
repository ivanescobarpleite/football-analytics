import { useApi, percentage } from "./api";
import { displayTeamName } from "./teamNames";

const METRICS = [
  ["Posesión", "possession"],
  ["Tiros", "shots"],
  ["Tiros a puerta", "shots_on_target"],
  ["Pases", "passes"],
  ["Pases precisos", "accurate_passes"],
  ["Precisión de pase", "pass_accuracy"],
  ["Entradas", "tackles"],
  ["Intercepciones", "interceptions"],
  ["Paradas", "saves"],
  ["Córneres", "corners"],
  ["Faltas", "fouls"],
  ["Tarjetas amarillas", "yellow_cards"],
  ["Tarjetas rojas", "red_cards"],
];

const XG_SOURCES = [
  ["Understat", "understat"],
  ["11footy", "11footy"],
  ["StrikerAPI", "striker"],
];

function formatMetric(key, value) {
  if (value == null) return "—";

  if (key === "possession") {
    return `${value.toFixed(2)}%`;
  }

  if (key === "pass_accuracy") {
    return percentage(value);
  }

  return Number(value).toFixed(2);
}

function MetricCard({ label, metricKey, metric, total }) {
  return (
    <div className="stat-card">
      <span>{label}</span>

      <strong>
        {formatMetric(metricKey, metric.average)}
      </strong>

      <small className="coverage">
        {metric.available}/{total} partidos
      </small>
    </div>
  );
}

export default function AdvancedStats({ teamId, season }) {
  const { data, loading, error } = useApi(
    `/teams/${teamId}/advanced?season=${encodeURIComponent(season)}`
  );

  if (loading) {
    return <p>Cargando estadísticas avanzadas...</p>;
  }

  if (error) {
    return <p className="error">{error}</p>;
  }

  if (!data.matches) {
    return null;
  }

  return (
    <>
      <h2>Estadísticas avanzadas</h2>

      <p className="section-description">
        Medias por partido y cobertura de los datos.
      </p>

      <div className="stats-grid">
        {METRICS.map(([label, key]) => (
          <MetricCard
            key={key}
            label={label}
            metricKey={key}
            metric={data.statistics[key]}
            total={data.matches}
          />
        ))}
      </div>

      <h3>Goles esperados (xG)</h3>

      <div className="stats-grid">
        {XG_SOURCES.map(([label, key]) => (
          <MetricCard
            key={key}
            label={`xG · ${label}`}
            metricKey={key}
            metric={data.xg[key]}
            total={data.matches}
          />
        ))}
      </div>

      <p className="section-description">
        Los xG de distintas fuentes se muestran por separado.
      </p>
    </>
  );
}

export function AdvancedComparison({ teamA, teamB, season }) {
  const first = useApi(
    `/teams/${teamA}/advanced?season=${encodeURIComponent(season)}`
  );

  const second = useApi(
    `/teams/${teamB}/advanced?season=${encodeURIComponent(season)}`
  );

  if (first.loading || second.loading) {
    return <p>Cargando estadísticas avanzadas...</p>;
  }

  if (first.error || second.error) {
    return (
      <p className="error">
        {first.error || second.error}
      </p>
    );
  }

  const a = first.data;
  const b = second.data;

  if (!a.matches || !b.matches) {
    return null;
  }

  return (
    <section>
      <h2>Comparación avanzada</h2>

      <div className="table-container">
        <table className="comparison-table">
          <thead>
            <tr>
              <th>{displayTeamName(a.team)}</th>
                <th>Estadística</th>
                <th>{displayTeamName(b.team)}</th>
            </tr>
          </thead>

          <tbody>
            {METRICS.map(([label, key]) => (
              <tr key={key}>
                <td className="team-a">
                  {formatMetric(
                    key,
                    a.statistics[key].average
                  )}

                  <small className="coverage">
                    {a.statistics[key].available}/{a.matches}
                  </small>
                </td>

                <td>{label}</td>

                <td className="team-b">
                  {formatMetric(
                    key,
                    b.statistics[key].average
                  )}

                  <small className="coverage">
                    {b.statistics[key].available}/{b.matches}
                  </small>
                </td>
              </tr>
            ))}

            {XG_SOURCES.map(([label, key]) => (
              <tr key={key}>
                <td className="team-a">
                  {formatMetric(key, a.xg[key].average)}

                  <small className="coverage">
                    {a.xg[key].available}/{a.matches}
                  </small>
                </td>

                <td>xG · {label}</td>

                <td className="team-b">
                  {formatMetric(key, b.xg[key].average)}

                  <small className="coverage">
                    {b.xg[key].available}/{b.matches}
                  </small>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="section-description">
        Las cifras inferiores indican cuántos partidos
        tienen datos disponibles.
      </p>
    </section>
  );
}