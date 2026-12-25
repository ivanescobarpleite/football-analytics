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
  Legend,
} from "recharts";

import {
  useApi,
  SEASONS,
  percentage,
} from "./api";

import { AdvancedComparison } from "./AdvancedStats";

function Comparison({ teamA, teamB, season }) {
  const first = useApi(
    `/teams/${teamA}/summary?season=${encodeURIComponent(season)}`
  );

  const second = useApi(
    `/teams/${teamB}/summary?season=${encodeURIComponent(season)}`
  );

  if (first.loading || second.loading) {
    return <p>Cargando comparación...</p>;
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

  if (!a.overall.played || !b.overall.played) {
    return (
      <p>Alguno de los equipos no tiene partidos en esta temporada.</p>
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
        <h2 className="team-a">{displayTeamName(a.team)}</h2>
        <span>VS</span>
        <h2 className="team-b">{displayTeamName(b.team)}</h2>
      </div>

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
            {metrics.map(([label, key]) => (
              <tr key={key}>
                <td className="team-a">
                  {formatValue(key, a.overall[key])}
                </td>

                <td>{label}</td>

                <td className="team-b">
                  {formatValue(key, b.overall[key])}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel comparison-chart">
        <h3>Evolución de puntos</h3>

        <ResponsiveContainer width="100%" height={350}>
          <LineChart data={evolution}>
            <CartesianGrid
              stroke="#263244"
              strokeDasharray="3 3"
            />

            <XAxis
              dataKey="match"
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

            <Legend />

            <Line
              type="linear"
              dataKey="teamA"
              name={displayTeamName(a.team)}
              stroke="#3b82f6"
              strokeWidth={3}
            />

            <Line
              type="linear"
              dataKey="teamB"
              name={displayTeamName(b.team)}
              stroke="#f97316"
              strokeWidth={3}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <AdvancedComparison
        teamA={teamA}
        teamB={teamB}
        season={season}
      />
    </>
  );
}

export default function ComparePage() {
  const { data, loading, error } = useApi("/teams");

  const [season, setSeason] = useState("2026-27");
  const [selectedA, setSelectedA] = useState("");
  const [selectedB, setSelectedB] = useState("");

  if (loading) return <p>Cargando equipos...</p>;
  if (error) return <p className="error">{error}</p>;

  const teams = data?.teams ?? [];

  if (teams.length < 2) {
    return <p>No hay suficientes equipos.</p>;
  }

  const teamA =
    selectedA ||
    String(
      teams.find((team) => team.name === "Barcelona")?.team_id
        ?? teams[0].team_id
    );

  const teamB =
    selectedB ||
    String(
      teams.find((team) => team.name === "Real Madrid")?.team_id
        ?? teams.find((team) =>
          String(team.team_id) !== teamA
        )?.team_id
        ?? teams[1].team_id
    );

  return (
    <section>
      <h2>Comparador de equipos</h2>

      <div className="comparison-filters">
        <select
          aria-label="Primer equipo"
          value={teamA}
          onChange={(event) => setSelectedA(event.target.value)}
        >
          {teams.map((team) => (
            <option key={team.team_id} value={team.team_id}>
                {displayTeamName(team.name)}
            </option>
          ))}
        </select>

        <span>VS</span>

        <select
          aria-label="Segundo equipo"
          value={teamB}
          onChange={(event) => setSelectedB(event.target.value)}
        >
          {teams.map((team) => (
            <option key={team.team_id} value={team.team_id}>
              {team.name}
            </option>
          ))}
        </select>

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

      {teamA === teamB ? (
        <p>Selecciona dos equipos diferentes.</p>
      ) : (
        <Comparison
          key={`${teamA}-${teamB}-${season}`}
          teamA={teamA}
          teamB={teamB}
          season={season}
        />
      )}
    </section>
  );
}