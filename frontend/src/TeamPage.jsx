import { useSeasonTeams, pickTeam } from "./seasonTeams";
import { usePreferences, formatDate } from "./preferences";
import { displayTeamName } from "./teamNames";
import TeamIdentity from "./TeamIdentity";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";

import {
  useApi,
  SEASONS,
  percentage,
} from "./api";

import AdvancedStats from "./AdvancedStats";

function StatCard({ label, value }) {
  return (
    <div className="stat-card">
      <span>{label}</span>
      <strong>{value ?? "—"}</strong>
    </div>
  );
}

function VenueStats({ title, stats }) {
  const { t } = usePreferences();
  return (
    <div className="panel">
      <h3>{title}</h3>

      <div className="venue-stats">
        <StatCard label={t("Partidos")} value={stats.played} />
        <StatCard label={t("Victorias")} value={stats.wins} />
        <StatCard label={t("Empates")} value={stats.draws} />
        <StatCard label={t("Derrotas")} value={stats.losses} />
        <StatCard label={t("Puntos")} value={stats.points} />
        <StatCard
          label={t("Puntos por partido")}
          value={stats.points_per_game}
        />
      </div>
    </div>
  );
}

function TeamSummary({ teamId, season, onOpenMatch }) {
  const { t, locale, language } = usePreferences();
  const { data, loading, error } = useApi(
    `/teams/${teamId}/summary?season=${encodeURIComponent(season)}`
  );

  if (loading) return <p>{t("Cargando estadísticas...")}</p>;
  if (error) return <p className="error">{t(error)}</p>;

  const stats = data.overall;

  if (stats.played === 0) {
    return (
      <p>{t("Este equipo no tiene partidos disputados en esta temporada.")}</p>
    );
  }

  return (
    <>
      <h2 className="team-page-title">
        <TeamIdentity name={data.team} inline />
      </h2>
      <div className="stats-grid">
        <StatCard label={t("Partidos")} value={stats.played} />
        <StatCard label={t("Victorias")} value={stats.wins} />
        <StatCard label={t("Empates")} value={stats.draws} />
        <StatCard label={t("Derrotas")} value={stats.losses} />
        <StatCard label={t("Goles a favor")} value={stats.goals_for} />
        <StatCard label={t("Goles en contra")} value={stats.goals_against} />
        <StatCard label={t("Puntos")} value={stats.points} />
        <StatCard label={t("Puntos por partido")} value={stats.points_per_game} />
        <StatCard label={t("Victorias (%)")} value={percentage(stats.win_rate)} />
      </div>

      <div className="panel">
        <h3>{t("Evolución de puntos")}</h3>

        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data.points_evolution}>
            <CartesianGrid
              stroke="var(--border-soft)"
              strokeDasharray="3 3"
            />

            <XAxis
              dataKey="match_number"
              stroke="var(--muted)"
            />

            <YAxis stroke="var(--muted)" />

            <Tooltip
              labelFormatter={(value) => t("Partido {number}", { number: value })}
              contentStyle={{
                background: "var(--surface)",
                border: "1px solid var(--border)",
                borderRadius: "8px",
              }}
            />

            <Line
              type="linear"
              dataKey="points"
              name={t("Puntos")}
              stroke="var(--chart-home)"
              strokeWidth={3}
              dot={{ r: 3 }}
              activeDot={{ r: 6 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="venue-grid">
        <VenueStats
          title={t("Como local")}
          stats={data.home}
        />

        <VenueStats
          title={t("Como visitante")}
          stats={data.away}
        />
      </div>

      <div className="panel">
        <h3>{t("Últimos cinco partidos")}</h3>

        <div className="recent-matches">
          {data.last_matches.map((match) => (
            <button
              type="button"
              className="recent-match match-result-link"
              key={match.match_id}
              onClick={() => onOpenMatch(match.match_id)}
            >
              <span className="date">{formatDate(match.date, locale)}</span>

              <span>{displayTeamName(match.opponent)}</span>

              <span className="venue">
                {match.venue === "home"
                  ? t("Local")
                  : t("Visitante")}
              </span>

              <strong>
                {match.goals_for} - {match.goals_against}
              </strong>

              <span className={`result result-${match.result}`}>
                {language === "en" ? match.result : (
                  match.result === "W" ? "V" :
                  match.result === "D" ? "E" : "D"
                )}
              </span>
            </button>
          ))}
        </div>
      </div>
    </>
  );
}

export default function TeamPage({ filters, onFiltersChange, onOpenMatch }) {
  const { t } = usePreferences();

  const { season, selectedTeam } = filters;
  const { teams, loading, error } = useSeasonTeams(season);
  const teamId = pickTeam(teams, selectedTeam, "Barcelona");
  const ready = !loading && !error && Boolean(teamId);

  return (
    <section>
      <div className="section-header">
        <h2>{t("Estadísticas de equipos")}</h2>

        <div className="filters">
          <select
            aria-label={t("Temporada")}
            value={season}
            onChange={(event) => {
              onFiltersChange({ season: event.target.value, selectedTeam: ready ? teamId : selectedTeam });
            }}
          >
            {SEASONS.map((item) => (
              <option key={item} value={item}>{item}</option>
            ))}
          </select>

          <select
            aria-label={t("Equipo")}
            value={teamId}
            disabled={!ready}
            onChange={(event) => onFiltersChange({ selectedTeam: event.target.value })}
          >
            {!ready && <option value="">—</option>}
            {teams.map((team) => (
              <option key={team.team_id} value={team.team_id}>
                {displayTeamName(team.name)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <p>{t("Cargando equipos...")}</p>
      ) : error ? (
        <p className="error">{t(error)}</p>
      ) : !ready ? (
        <p>{t("No hay equipos disponibles.")}</p>
      ) : (
        <>
          <TeamSummary
            key={`${teamId}-${season}`}
            teamId={teamId}
            season={season}
            onOpenMatch={onOpenMatch}
          />
          <AdvancedStats
            key={`advanced-${teamId}-${season}`}
            teamId={teamId}
            season={season}
          />
        </>
      )}
    </section>
  );
}
