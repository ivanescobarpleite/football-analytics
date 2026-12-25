import { useState } from "react";
import { useApi, SEASONS } from "./api";
import TeamIdentity from "./TeamIdentity";
import { displayTeamName } from "./teamNames";
import MatchDetails from "./MatchDetails";

const PAGE_SIZE = 30;

function formatDate(date) {
  return new Intl.DateTimeFormat("es-ES", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${date}T00:00:00Z`));
}

function MatchRow({ match, onSelect }) {
  const played = match.status === "played";

  return (
    <button
  type="button"
  className="calendar-match calendar-match-button"
  onClick={() => onSelect(match.match_id)}
        >
      <span className="calendar-time">
        {match.time ?? "Por confirmar"}
      </span>

      <TeamIdentity name={match.home_team} inline />

      <strong className="calendar-score">
        {played
          ? `${match.home_goals} - ${match.away_goals}`
          : "VS"}
      </strong>

      <TeamIdentity name={match.away_team} inline />

      <span className="calendar-status">
        {played ? "Finalizado" : "Pendiente"}
      </span>
    </button>
  );
}

function MatchList({
  season,
  status,
  teamId,
  offset,
  setOffset,
  onSelect,
}) {
  const params = new URLSearchParams({
    season,
    status,
    order: status === "scheduled" ? "asc" : "desc",
    limit: String(PAGE_SIZE),
    offset: String(offset),
  });

  if (teamId) {
    params.set("team_id", teamId);
  }

  const { data, loading, error } = useApi(
    `/matches?${params.toString()}`
  );

  if (loading) return <p>Cargando partidos...</p>;
  if (error) return <p className="error">{error}</p>;

  if (!data.matches.length) {
    return <p>No hay partidos para estos filtros.</p>;
  }

  const groups = {};

  for (const match of data.matches) {
    if (!groups[match.date]) {
      groups[match.date] = [];
    }

    groups[match.date].push(match);
  }

  return (
    <>
      <p className="section-description">
        {data.total} partidos encontrados
      </p>

      {Object.entries(groups).map(([date, matches]) => (
        <section className="calendar-day" key={date}>
          <h3>{formatDate(date)}</h3>

          <div className="calendar-list">
            {matches.map((match) => (
              <MatchRow
                key={match.match_id}
                match={match}
                onSelect={onSelect}
              />
            ))}
          </div>
        </section>
      ))}

      <div className="pagination">
        <button
          disabled={offset === 0}
          onClick={() =>
            setOffset(Math.max(0, offset - PAGE_SIZE))
          }
        >
          Anterior
        </button>

        <span>
          Página {Math.floor(offset / PAGE_SIZE) + 1}
          {" de "}
          {Math.ceil(data.total / PAGE_SIZE)}
        </span>

        <button
          disabled={offset + PAGE_SIZE >= data.total}
          onClick={() => setOffset(offset + PAGE_SIZE)}
        >
          Siguiente
        </button>
      </div>
    </>
  );
}

export default function CalendarPage() {
  const { data, loading, error } = useApi("/teams");

  const [season, setSeason] = useState("2026-27");
  const [status, setStatus] = useState("scheduled");
  const [teamId, setTeamId] = useState("");
  const [offset, setOffset] = useState(0);
  const [selectedMatch, setSelectedMatch] = useState(null);

  if (loading) return <p>Cargando calendario...</p>;
  if (error) return <p className="error">{error}</p>;

  const teams = data?.teams ?? [];
  if (selectedMatch !== null) {
  return (
    <MatchDetails
      key={selectedMatch}
      matchId={selectedMatch}
      onBack={() => setSelectedMatch(null)}
    />
  );
 }
  return (
    <section>
      <h2>Calendario y resultados</h2>

      <div className="calendar-filters">
        <select
          aria-label="Temporada"
          value={season}
          onChange={(event) => {
            setSeason(event.target.value);
            setOffset(0);
          }}
        >
          {SEASONS.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>

        <select
          aria-label="Equipo"
          value={teamId}
          onChange={(event) => {
            setTeamId(event.target.value);
            setOffset(0);
          }}
        >
          <option value="">Todos los equipos</option>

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
          aria-label="Estado del partido"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value);
            setOffset(0);
          }}
        >
          <option value="all">Todos los partidos</option>
          <option value="played">Resultados</option>
          <option value="scheduled">Próximos partidos</option>
        </select>
      </div>

      <p className="section-description">
        Las fechas de los próximos partidos están sujetas
        a cambios. Zona horaria de los horarios almacenados
        pendiente de verificar.
      </p>

      <MatchList
        key={`${season}-${status}-${teamId}-${offset}`}
        season={season}
        status={status}
        teamId={teamId}
        offset={offset}
        setOffset={setOffset}
        onSelect={setSelectedMatch}
      />
    </section>
  );
}