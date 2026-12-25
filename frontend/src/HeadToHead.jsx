import { useApi } from "./api";
import { usePreferences, formatDate } from "./preferences";
import TeamIdentity from "./TeamIdentity";
import { displayTeamName } from "./teamNames";
import "./HeadToHead.css";
import { matchLabel } from "./matchLabel";

const LIMIT = 10;

export default function HeadToHead({ teamA, teamB, season, beforeDate, onOpenMatch }) {
  const { t, locale } = usePreferences();

  const params = new URLSearchParams({
    team_a: teamA,
    team_b: teamB,
    limit: String(LIMIT),
  });

  if (season) params.set("season", season);
  if (beforeDate) params.set("before_date", beforeDate);

  const { data, loading, error } = useApi(
    `/head-to-head?${params.toString()}`
  );

  const scope = beforeDate
    ? t("Antes del {date}", { date: formatDate(beforeDate, locale) })
    : season
      ? t("Hasta la temporada {season}", { season })
      : null;

  const summary = data?.summary;

  return (
    <section className="panel h2h">
      <h3>{t("Enfrentamientos directos")}</h3>
      {scope && <p className="h2h-scope">{scope}</p>}

      {loading && <p>{t("Cargando enfrentamientos directos...")}</p>}
      {error && <p className="error">{t(error)}</p>}

      {!loading && !error && data && (
        data.count === 0 ? (
          <p>{t("No hay enfrentamientos registrados en este período.")}</p>
        ) : (
          <>
            <p className="h2h-scope">
              {t("Últimos enfrentamientos registrados: {count}", {
                count: data.count,
              })}
            </p>

            <div className="h2h-summary">
              <div className="h2h-team h2h-a">
                <TeamIdentity name={teamA} inline />
                <strong>{summary.wins_a}</strong>
                <span>{t("Victorias")}</span>
              </div>

              <div className="h2h-team h2h-draw">
                <span>{t("Empates")}</span>
                <strong>{summary.draws}</strong>
              </div>

              <div className="h2h-team h2h-b">
                <TeamIdentity name={teamB} inline />
                <strong>{summary.wins_b}</strong>
                <span>{t("Victorias")}</span>
              </div>
            </div>

            <div
              className="h2h-bar"
              role="img"
              aria-label={t("{teamA}: {winsA} victorias, {draws} empates, {teamB}: {winsB} victorias", {
                teamA: displayTeamName(teamA),
                winsA: summary.wins_a,
                draws: summary.draws,
                teamB: displayTeamName(teamB),
                winsB: summary.wins_b,
              })}
            >
              <div className="h2h-a-fill" style={{ flex: summary.wins_a }} />
              <div className="h2h-draw-fill" style={{ flex: summary.draws }} />
              <div className="h2h-b-fill" style={{ flex: summary.wins_b }} />
            </div>

            <div className="h2h-goals">
              <strong className="h2h-a">{summary.goals_a}</strong>
              <span>{t("Goles en estos partidos")}</span>
              <strong className="h2h-b">{summary.goals_b}</strong>
            </div>

            <ul className="h2h-matches">
              {data.matches.map((match) => (
                <li key={match.match_id}>
                  <button
                    type="button"
                    className="h2h-match match-result-link"
                    aria-label={matchLabel(t, match)}
                    onClick={() => onOpenMatch(match.match_id)}
                  >
                  <span className="h2h-date">
                    <time dateTime={match.date}>
                      {formatDate(match.date, locale)}
                    </time>
                    <small>{match.season}</small>
                  </span>
                  <TeamIdentity name={match.home_team} inline />
                  <strong className="h2h-score">
                    {match.home_goals} - {match.away_goals}
                  </strong>
                  <TeamIdentity name={match.away_team} inline />
                  </button>
                </li>
              ))}
            </ul>
          </>
        )
      )}
    </section>
  );
}
