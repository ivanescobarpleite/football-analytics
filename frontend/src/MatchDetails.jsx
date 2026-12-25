import { usePreferences, formatDate } from "./preferences";
import { useApi, percentage } from "./api";
import TeamIdentity from "./TeamIdentity";
import MatchForecast from "./MatchForecast";
import HeadToHead from "./HeadToHead";

const METRICS = [
  ["Posesión", "possession"],
  ["Tiros", "shots"],
  ["Tiros a puerta", "shots_on_target"],
  ["xG · Understat", "xg_understat"],
  ["xG · 11footy", "xg_11footy"],
  ["xG · StrikerAPI", "xg_striker"],
  ["Pases", "passes"],
  ["Pases precisos", "accurate_passes"],
  ["Precisión de pase", "pass_accuracy"],
  ["Córneres", "corners"],
  ["Faltas", "fouls"],
  ["Entradas", "tackles"],
  ["Intercepciones", "interceptions"],
  ["Paradas", "saves"],
  ["Tarjetas amarillas", "yellow_cards"],
  ["Tarjetas rojas", "red_cards"],
];

function formatValue(metric, value) {
  if (value == null) return "—";

  if (metric === "possession") {
    return `${value}%`;
  }

  if (metric === "pass_accuracy") {
    return percentage(value);
  }

  return value;
}

function StatComparison({ label, metric, home, away }) {
  const { t } = usePreferences();
  if (home == null && away == null) {
    return null;
  }

  const comparable = home != null && away != null;
  const total = comparable ? home + away : 0;

  const homeWidth =
    total > 0 ? (home / total) * 100 : 0;

  const awayWidth =
    total > 0 ? (away / total) * 100 : 0;

  return (
    <div className="match-stat">
      <div className="match-stat-labels">
        <strong className="team-a">
          {formatValue(metric, home)}
        </strong>

        <span>{t(label)}</span>

        <strong className="team-b">
          {formatValue(metric, away)}
        </strong>
      </div>

      {comparable && (
        <div className="match-stat-bar">
          <div
            className="home"
            style={{ width: `${homeWidth}%` }}
          />

          <div
            className="away"
            style={{ width: `${awayWidth}%` }}
          />
        </div>
      )}
    </div>
  );
}

export default function MatchDetails({ matchId, onBack }) {
  const { t } = usePreferences();
  const { data, loading, error } = useApi(
    `/matches/${matchId}`
  );

  return (
    <section>
      <button
        className="back-button"
        onClick={onBack}
      >{t("← Volver al calendario")}</button>

      {loading && <p>{t("Cargando partido...")}</p>}

      {error && <p className="error">{t(error)}</p>}

      {!loading && !error && data && (
        <MatchAnalysis data={data} />
      )}
    </section>
  );
}

function MatchAnalysis({ data }) {
  const { t, locale } = usePreferences();
  const { match, statistics, prediction } = data;

  const played = match.status === "played";

  const hasStats = METRICS.some(([, key]) =>
    statistics.home?.[key] != null ||
    statistics.away?.[key] != null
  );

  return (
    <>
      <div className="panel match-detail-header">
        <p className="date">{formatDate(match.date, locale)}</p>

        <div className="match-detail-scoreline">
          <TeamIdentity name={match.home_team} />

          <div>
            <div className="match-detail-score">
              {played
                ? `${match.home_goals} - ${match.away_goals}`
                : "VS"}
            </div>

            <span className="date">
              {played ? t("Finalizado") : t("Pendiente")}
            </span>
          </div>

          <TeamIdentity name={match.away_team} />
        </div>

        {played &&
          match.home_ht_goals != null &&
          match.away_ht_goals != null && (
            <p className="date">{t("Descanso:")}{" "}{match.home_ht_goals} -{" "}
              {match.away_ht_goals}
            </p>
          )}
      </div>
        <MatchForecast
          match={match}
          prediction={prediction}
        />
      <HeadToHead
        teamA={match.home_team}
        teamB={match.away_team}
        season={match.season}
        beforeDate={match.date}
      />
      <div className="panel">
        <h3>{t("Estadísticas del partido")}</h3>

        {!hasStats ? (
          <p>{t("No hay estadísticas disponibles para este partido.")}</p>
        ) : (
          <>
            {METRICS.map(([label, key]) => (
              <StatComparison
                key={key}
                label={label}
                metric={key}
                home={statistics.home?.[key]}
                away={statistics.away?.[key]}
              />
            ))}

            <p className="section-description">{t("Fuente de estadísticas avanzadas:")}{" "}
              {match.advanced_stats_source ?? t("No disponible")}
            </p>
          </>
        )}
      </div>
    </>
  );
}