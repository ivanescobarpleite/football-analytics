import { useSeasonTeams, pickComparisonTeams } from "./seasonTeams";
import { usePreferences } from "./preferences";
import TeamIdentity from "./TeamIdentity";
import { TeamLink } from "./NavigationLinks";
import { displayTeamName } from "./teamNames";

import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

import {
  useApi,
  SEASONS,
  percentage,
} from "./api";

import { AdvancedComparison } from "./AdvancedStats";
import HeadToHead from "./HeadToHead";

function Comparison({ teamA, teamB, season, onOpenMatch, onOpenTeam }) {
  const { t } = usePreferences();
  const first = useApi(
    `/teams/${teamA}/summary?season=${encodeURIComponent(season)}`
  );

  const second = useApi(
    `/teams/${teamB}/summary?season=${encodeURIComponent(season)}`
  );

  if (first.loading || second.loading) {
    return <p>{t("Cargando comparación...")}</p>;
  }

  if (first.error || second.error) {
    return (
      <p className="error">
        {t(first.error || second.error)}
      </p>
    );
  }

  const a = first.data;
  const b = second.data;

  if (!a.overall.played || !b.overall.played) {
    return (
      <p>{t("Alguno de los equipos no tiene partidos en esta temporada.")}</p>
    );
  }

  const metrics = [
    ["Partidos", "played"],
    ["Victorias", "wins"],
    ["Empates", "draws"],
    ["Derrotas", "losses"],
    ["Goles a favor", "goals_for"],
    ["Goles en contra", "goals_against"],
    ["Diferencia de goles", "goal_difference"],
    ["Puntos", "points"],
    ["Puntos por partido", "points_per_game"],
    ["Goles por partido", "goals_per_game"],
    ["Goles encajados por partido", "conceded_per_game"],
    ["Porcentaje de victorias", "win_rate"],
  ];

  const maxMatches = Math.max(
    a.points_evolution.length,
    b.points_evolution.length
  );

  const evolution = Array.from(
    { length: maxMatches },
    (_, index) => ({
      match: index + 1,
      teamA: a.points_evolution[index]?.points ?? null,
      teamB: b.points_evolution[index]?.points ?? null,
    })
  );

  function formatValue(key, value) {
    if (key === "win_rate") {
      return percentage(value);
    }

    return value ?? "—";
  }

  return (
    <>
      <div className="comparison-title">
        <div className="comparison-team team-a"><TeamLink teamId={teamA} name={a.team} season={season} onOpenTeam={onOpenTeam} inline /></div>
        <span>VS</span>
        <div className="comparison-team team-b"><TeamLink teamId={teamB} name={b.team} season={season} onOpenTeam={onOpenTeam} inline /></div>
      </div>

      <div className="table-container">
        <table className="comparison-table">
          <thead>
            <tr>
              <th><TeamIdentity name={a.team} inline /></th>
              <th>{t("Estadística")}</th>
              <th><TeamIdentity name={b.team} inline /></th>
            </tr>
          </thead>

          <tbody>
            {metrics.map(([label, key]) => (
              <tr key={key}>
                <td className="team-a">
                  {formatValue(key, a.overall[key])}
                </td>

                <td>{t(label)}</td>

                <td className="team-b">
                  {formatValue(key, b.overall[key])}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel comparison-chart">
        <h3>{t("Evolución de puntos")}</h3>

        <ResponsiveContainer width="100%" height={350}>
          <LineChart data={evolution}>
            <CartesianGrid
              stroke="var(--border-soft)"
              strokeDasharray="3 3"
            />

            <XAxis
              dataKey="match"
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

            <Legend />

            <Line
              type="linear"
              dataKey="teamA"
              name={displayTeamName(a.team)}
              stroke="var(--chart-home)"
              strokeWidth={3}
            />

            <Line
              type="linear"
              dataKey="teamB"
              name={displayTeamName(b.team)}
              stroke="var(--chart-away)"
              strokeWidth={3}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <HeadToHead teamA={a.team} teamB={b.team} season={season} onOpenMatch={onOpenMatch} />

      <AdvancedComparison
        teamA={teamA}
        teamB={teamB}
        season={season}
      />
    </>
  );
}

export default function ComparePage({ filters, onFiltersChange, onOpenMatch, onOpenTeam }) {
  const { t } = usePreferences();

  const { season, selectedA, selectedB } = filters;
  const { teams, loading, error } = useSeasonTeams(season);

  const [teamA, teamB] = pickComparisonTeams(teams, selectedA, selectedB);
  const ready = !loading && !error && teams.length >= 2;

  return (
    <section>
      <h2>{t("Comparador de equipos")}</h2>

      <div className="comparison-filters">
        <select
          aria-label={t("Temporada")}
          value={season}
          onChange={(event) => {
            onFiltersChange({ season: event.target.value, selectedA: ready ? teamA : selectedA, selectedB: ready ? teamB : selectedB });
          }}
        >
          {SEASONS.map((item) => (
            <option key={item} value={item}>{item}</option>
          ))}
        </select>

        <select
          aria-label={t("Primer equipo")}
          value={teamA}
          disabled={!ready}
          onChange={(event) => {
            onFiltersChange({ selectedA: event.target.value, selectedB: teamB });
          }}
        >
          {!ready && <option value="">—</option>}
          {teams.map((team) => (
            <option
              key={team.team_id}
              value={team.team_id}
              disabled={String(team.team_id) === teamB}
            >
              {displayTeamName(team.name)}
            </option>
          ))}
        </select>

        <span>VS</span>

        <select
          aria-label={t("Segundo equipo")}
          value={teamB}
          disabled={!ready}
          onChange={(event) => {
            onFiltersChange({ selectedA: teamA, selectedB: event.target.value });
          }}
        >
          {!ready && <option value="">—</option>}
          {teams.map((team) => (
            <option
              key={team.team_id}
              value={team.team_id}
              disabled={String(team.team_id) === teamA}
            >
              {displayTeamName(team.name)}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <p>{t("Cargando equipos...")}</p>
      ) : error ? (
        <p className="error">{t(error)}</p>
      ) : !ready ? (
        <p>{t("No hay suficientes equipos.")}</p>
      ) : (
        <Comparison
          key={`${teamA}-${teamB}-${season}`}
          teamA={teamA}
          teamB={teamB}
          season={season}
          onOpenMatch={onOpenMatch}
          onOpenTeam={onOpenTeam}
        />
      )}
    </section>
  );
}
