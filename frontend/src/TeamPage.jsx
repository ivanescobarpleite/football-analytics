import { useState } from "react";
import { displayTeamName } from "./teamNames";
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
  return (
    <div className="panel">
      <h3>{title}</h3>

      <div className="venue-stats">
        <StatCard label="Partidos" value={stats.played} />
        <StatCard label="Victorias" value={stats.wins} />
        <StatCard label="Empates" value={stats.draws} />
        <StatCard label="Derrotas" value={stats.losses} />
        <StatCard label="Puntos" value={stats.points} />
        <StatCard
          label="Puntos por partido"
          value={stats.points_per_game}
        />
      </div>
    </div>
  );
}

function TeamSummary({ teamId, season }) {
  const { data, loading, error } = useApi(
    `/teams/${teamId}/summary?season=${encodeURIComponent(season)}`
  );

  if (loading) return <p>Cargando estadísticas...</p>;
  if (error) return <p className="error">{error}</p>;

  const stats = data.overall;

  if (stats.played === 0) {
    return (
      <p>Este equipo no tiene partidos disputados en esta temporada.</p>
    );
  }

  return (
    <>
      <h2>{displayTeamName(data.team)}</h2>

      <div className="stats-grid">
        <StatCard label="Partidos" value={stats.played} />
        <StatCard label="Victorias" value={stats.wins} />
        <StatCard label="Empates" value={stats.draws} />
        <StatCard label="Derrotas" value={stats.losses} />
        <StatCard label="Goles a favor" value={stats.goals_for} />
        <StatCard label="Goles en contra" value={stats.goals_against} />
        <StatCard label="Puntos" value={stats.points} />
        <StatCard label="Puntos por partido" value={stats.points_per_game} />
        <StatCard label="Victorias (%)" value={percentage(stats.win_rate)} />
      </div>

      <div className="panel">
        <h3>Evolución de puntos</h3>

        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data.points_evolution}>
            <CartesianGrid
              stroke="#263244"
              strokeDasharray="3 3"
            />

            <XAxis
              dataKey="match_number"
              stroke="#94a3b8"
            />

            <YAxis stroke="#94a3b8" />

            <Tooltip
              labelFormatter={(value) => `Partido ${value}`}
              contentStyle={{
                background: "#111827",
                border: "1px solid #334155",
                borderRadius: "8px",
              }}
            />

            <Line
              type="linear"
              dataKey="points"
              name="Puntos"
              stroke="#3b82f6"
              strokeWidth={3}
              dot={{ r: 3 }}
              activeDot={{ r: 6 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="venue-grid">
        <VenueStats
          title="Como local"
          stats={data.home}
        />

        <VenueStats
          title="Como visitante"
          stats={data.away}
        />
      </div>

      <div className="panel">
        <h3>Últimos cinco partidos</h3>

        <div className="recent-matches">
          {data.last_matches.map((match) => (
            <div
              className="recent-match"
              key={match.match_id}
            >
              <span className="date">{match.date}</span>

              <span>{displayTeamName(match.opponent)}</span>

              <span className="venue">
                {match.venue === "home"
                  ? "Local"
                  : "Visitante"}
              </span>

              <strong>
                {match.goals_for} - {match.goals_against}
              </strong>

              <span className={`result result-${match.result}`}>
                {match.result === "W"
                  ? "V"
                  : match.result === "D"
                  ? "E"
                  : "D"}
              </span>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}

export default function TeamPage() {
  const { data, loading, error } = useApi("/teams");

  const [season, setSeason] = useState("2026-27");
  const [selectedTeam, setSelectedTeam] = useState("");

  if (loading) return <p>Cargando equipos...</p>;
  if (error) return <p className="error">{error}</p>;

  const teams = data?.teams ?? [];

  if (teams.length === 0) {
    return <p>No hay equipos disponibles.</p>;
  }

  const teamId =
    selectedTeam ||
    String(
      teams.find((team) => team.name === "Barcelona")?.team_id
        ?? teams[0].team_id
    );

  return (
    <section>
      <div className="section-header">
        <h2>Estadísticas de equipos</h2>

        <div className="filters">
          <select
            aria-label="Equipo"
            value={teamId}
            onChange={(event) =>
              setSelectedTeam(event.target.value)
            }
          >
            {teams.map((team) => (
              <option
                key={team.team_id}
                value={team.team_id}
              >
                {displayTeamName(team.name)}
              </option>
            ))}
          </select>

          <select
            aria-label="Temporada"
            value={season}
            onChange={(event) =>
              setSeason(event.target.value)
            }
          >
            {SEASONS.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>
      </div>

      <TeamSummary
        key={`${teamId}-${season}`}
        teamId={teamId}
        season={season}
      />
      <AdvancedStats
        key={`advanced-${teamId}-${season}`}
        teamId={teamId}
        season={season}
      />
    </section>
  );
}