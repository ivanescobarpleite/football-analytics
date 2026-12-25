import { usePreferences } from "./preferences";
import PreferencesProvider from "./PreferencesProvider";
import { useState, lazy, Suspense } from "react";
import { useApi, SEASONS, percentage } from "./api";
import "./App.css";
import "./Responsive.css";
import "./NavigationLinks.css";
import { TeamLink } from "./NavigationLinks";
import { matchLabel } from "./matchLabel";
import { createView, pushView, backView, rootView, updateViewFilters } from "./navigation";
import TeamIdentity from "./TeamIdentity";
import { displayTeamName } from "./teamNames";

const TeamPage = lazy(() => import("./TeamPage"));
const ComparePage = lazy(() => import("./ComparePage"));
const PerformancePage = lazy(() => import("./PerformancePage"));
const CalendarPage = lazy(() => import("./CalendarPage"));
const MatchDetails = lazy(() => import("./MatchDetails"));

function formatMatchDate(date, locale) {
  return new Intl.DateTimeFormat(locale, {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  }).format(new Date(`${date}T00:00:00Z`));
}

function MatchCard({ match, onOpenMatch }) {
  const { t, locale } = usePreferences();
  const hasScore = match.predicted_score != null;

  function formatGoals(value) {
    return value == null ? "—" : value.toFixed(2);
  }

  return (
    <article className="match-card">
      <div className="match-card-header">
        <time className="date" dateTime={match.date}>
          {formatMatchDate(match.date, locale)}
        </time>
        <span className="forecast-tag">{t("Predicción")}</span>
      </div>

      <div className="scoreline">
        <TeamIdentity name={match.home_team} />
        <div className="score-number">
          {hasScore
            ? `${match.predicted_home_score} - ${match.predicted_away_score}`
            : "VS"}
        </div>

        <TeamIdentity name={match.away_team} />
      </div>

      {hasScore && (
        <div className="score-caption">{t("Marcador más probable ·")}{" "}
          {percentage(match.exact_score_probability)}
        </div>
      )}

      <p className="prediction-label">{t("Probabilidades 1X2")}</p>

      <div className="probability-bar">
        <div
          className="home"
          style={{ width: percentage(match.prob_home) }}
        />

        <div
          className="draw"
          style={{ width: percentage(match.prob_draw) }}
        />

        <div
          className="away"
          style={{ width: percentage(match.prob_away) }}
        />
      </div>

      <div className="probabilities">
        <div>
          <span>{t("Local")}</span>
          <strong>{percentage(match.prob_home)}</strong>
        </div>

        <div>
          <span>{t("Empate")}</span>
          <strong>{percentage(match.prob_draw)}</strong>
        </div>

        <div>
          <span>{t("Visitante")}</span>
          <strong>{percentage(match.prob_away)}</strong>
        </div>
      </div>

      {match.match_id != null && (
        <button
          type="button"
          className="match-page-link"
          aria-label={matchLabel(t, match)}
          onClick={() => onOpenMatch(match.match_id)}
        >
          {t("Ver ficha del partido")} →
        </button>
      )}

      {hasScore && (
        <details className="match-details">
          <summary>{t("Ver análisis del partido")}</summary>

          <div className="expected-goals">
            <span>
              {formatGoals(match.expected_home_goals)}
            </span>

            <small>{t("Goles estimados")}</small>

            <span>
              {formatGoals(match.expected_away_goals)}
            </span>
          </div>

          <div className="extra-predictions">
            <div>
              <span>{t("Ambos marcan")}</span>

              <strong>
                {percentage(match.prob_both_score)}
              </strong>
            </div>

            <div>
              <span>{t("3 o más goles")}</span>

              <strong>
                {percentage(match.prob_over_2_5)}
              </strong>
            </div>
          </div>

          <h4>{t("Marcadores más probables")}</h4>

          {(match.top_scores ?? []).map((score) => (
            <div
              className="score-option"
              key={`${score.home_goals}-${score.away_goals}`}
            >
              <strong>
                {score.home_goals}-{score.away_goals}
              </strong>

              <div className="score-option-track">
                <div
                  className="score-option-fill"
                  style={{
                    width: percentage(score.probability),
                  }}
                />
              </div>

              <span>
                {percentage(score.probability)}
              </span>
            </div>
          ))}

          <p className="model-information">{t("Resultado 1X2: regresión logística. Marcadores y goles: modelo Poisson.")}</p>
        </details>
      )}
    </article>
  );
}

function Predictions({ onOpenMatch }) {
  const { t } = usePreferences();
  const { data, loading, error } = useApi("/predictions");

  if (loading) return <p>{t("Cargando predicciones...")}</p>;
  if (error) return <p className="error">{t(error)}</p>;

  const predictions = data?.predictions ?? [];

  return (
    <section>
      <h2>{t("Próximos partidos")}</h2>

      {predictions.length === 0 && (
        <p>{t("No hay predicciones disponibles.")}</p>
      )}

      <div className="matches">
        {predictions.map((match) => (
          <MatchCard
            key={`${match.date}-${match.home_team}-${match.away_team}`}
            match={match}
            onOpenMatch={onOpenMatch}
          />
        ))}
      </div>
    </section>
  );
}

function StandingsTable({ season, onOpenTeam }) {
  const { t } = usePreferences();
  const { data, loading, error } = useApi(
    `/standings?season=${encodeURIComponent(season)}`
  );

  if (loading) return <p>{t("Cargando clasificación...")}</p>;
  if (error) return <p className="error">{t(error)}</p>;

  const standings = data?.standings ?? [];

  if (standings.length === 0) {
    return <p>{t("No hay datos para esta temporada.")}</p>;
  }

  return (
    <div className="table-container">
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>{t("Equipo")}</th>
            <th>{t("PJ")}</th>
            <th>{t("G")}</th>
            <th>{t("E")}</th>
            <th>{t("P")}</th>
            <th>{t("GF")}</th>
            <th>{t("GC")}</th>
            <th>{t("DG")}</th>
            <th>{t("Pts")}</th>
          </tr>
        </thead>

        <tbody>
          {standings.map((team) => (
            <tr
              key={team.team}
              className={
                team.position <= 4
                  ? "top-four"
                  : team.position >= 18
                  ? "relegation"
                  : ""
              } 
            >
              <td>{team.position}</td>

              <td className="team-name">
                <TeamLink teamId={team.team_id} name={team.team} season={season} onOpenTeam={onOpenTeam} inline />
              </td>

              <td>{team.played}</td>
              <td>{team.wins}</td>
              <td>{team.draws}</td>
              <td>{team.losses}</td>
              <td>{team.goals_for}</td>
              <td>{team.goals_against}</td>

              <td>
                {team.goal_difference > 0
                  ? `+${team.goal_difference}`
                  : team.goal_difference}
              </td>

              <td className="points">
                {team.points}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Standings({ filters, onFiltersChange, onOpenTeam }) {
  const { t } = usePreferences();
  const { season } = filters;

  return (
    <section>
      <div className="section-header">
        <h2>{t("Clasificación")}</h2>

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

      <StandingsTable key={season} season={season} onOpenTeam={onOpenTeam} />

      <div className="legend">
        <span>
          <i className="legend-green" />{t("Primeros cuatro")}</span>

        <span>
          <i className="legend-red" />{t("Descenso")}</span>
      </div>
    </section>
  );
}

const NAV_ITEMS = [
  { id: "home", label: "Inicio", icon: "⌂" },
  { id: "predictions", label: "Predicciones", icon: "◎" },
  { id: "calendar", label: "Calendario", icon: "▦" },
  { id: "standings", label: "Clasificación", icon: "▤" },
  { id: "teams", label: "Equipos", icon: "♟" },
  { id: "compare", label: "Comparador", icon: "⇄" },
  { id: "performance", label: "Rendimiento", icon: "↗" },
];

function Dashboard({ navigate, onOpenMatch, onOpenTeam }) {
  const { t, locale } = usePreferences();
  const season = [...SEASONS].sort().at(-1);
  const forecasts = useApi("/predictions");
  const standings = useApi(
    `/standings?season=${encodeURIComponent(season)}`
  );
  const results = useApi(
    `/matches?season=${encodeURIComponent(season)}&status=played&order=desc&limit=5&offset=0`
  );

  const predictions = forecasts.data?.predictions ?? [];
  const table = standings.data?.standings ?? [];
  const matches = results.data?.matches ?? [];
  const leader = table[0];

  return (
    <section className="dashboard">
      <div className="dashboard-intro">
        <div>
          <p className="season-label">{t("La Liga · Temporada")}{" "}{season}</p>
          <h1>{t("Panorama de la liga")}</h1>
          <p>{t("Resultados, clasificación y predicciones de los próximos partidos.")}</p>
        </div>
      </div>

      <div className="dashboard-metrics">
        <button type="button" className="metric-tile" onClick={() => navigate("calendar")}>
          <span className="metric-label">{t("Partidos disputados")}</span>
          <strong>{results.loading || results.error ? "—" : (results.data?.total ?? "—")}</strong>
          <span className="metric-link">{t("Calendario y resultados")}{" "}<span aria-hidden="true">→</span></span>
        </button>
        <button type="button" className="metric-tile" onClick={() => navigate("standings")}>
          <span className="metric-label">{t("Líder de la clasificación")}</span>
          <strong className="metric-team">{standings.loading || standings.error || !leader ? "—" : displayTeamName(leader.team)}</strong>
          <span className="metric-link">{!standings.loading && !standings.error && leader ? t("{points} puntos", { points: leader.points }) : t("Ver clasificación")} <span aria-hidden="true">→</span></span>
        </button>
        <button type="button" className="metric-tile metric-accent" onClick={() => navigate("predictions")}>
          <span className="metric-label">{t("Predicciones disponibles")}</span>
          <strong>{forecasts.loading || forecasts.error ? "—" : predictions.length}</strong>
          <span className="metric-link">{t("Ver pronósticos")}{" "}<span aria-hidden="true">→</span></span>
        </button>
      </div>

      <section className="dashboard-section">
        <div className="section-header dashboard-section-header">
          <h2>{t("Próximos partidos")}</h2>
          <button type="button" className="text-button" onClick={() => navigate("predictions")}>{t("Ver todas las predicciones")}{" "}<span aria-hidden="true">→</span>
          </button>
        </div>
        {forecasts.loading ? (
          <p className="dashboard-message" role="status">{t("Cargando predicciones...")}</p>
        ) : forecasts.error ? (
          <p className="error dashboard-message">{t(forecasts.error)}</p>
        ) : predictions.length === 0 ? (
          <p className="dashboard-message">{t("No hay predicciones disponibles.")}</p>
        ) : (
          <div className="matches dashboard-matches">
            {predictions.slice(0, 3).map((match) => (
              <MatchCard
                key={`${match.date}-${match.home_team}-${match.away_team}`}
                match={match}
                onOpenMatch={onOpenMatch}
              />
            ))}
          </div>
        )}
      </section>

      <div className="dashboard-bottom">
        <section className="panel dashboard-panel">
          <div className="section-header dashboard-section-header">
            <h2>{t("Clasificación")}</h2>
            <button type="button" className="text-button" onClick={() => navigate("standings")}>{t("Tabla completa")}{" "}<span aria-hidden="true">→</span>
            </button>
          </div>
          {standings.loading ? (
            <p className="dashboard-message" role="status">{t("Cargando clasificación...")}</p>
          ) : standings.error ? (
            <p className="error dashboard-message">{t(standings.error)}</p>
          ) : !table.length ? (
            <p className="dashboard-message">{t("No hay datos de clasificación.")}</p>
          ) : (
            <div className="mini-standings">
              <table>
                <thead>
                  <tr><th>{t("Pos.")}</th><th>{t("Equipo")}</th><th>{t("PJ")}</th><th>{t("Pts.")}</th></tr>
                </thead>
                <tbody>
                  {table.slice(0, 5).map((team) => (
                    <tr key={team.team}>
                      <td>{team.position}</td>
                      <td><TeamLink teamId={team.team_id} name={team.team} season={season} onOpenTeam={onOpenTeam} inline /></td>
                      <td>{team.played}</td>
                      <td className="points">{team.points}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="panel dashboard-panel">
          <div className="section-header dashboard-section-header">
            <h2>{t("Últimos resultados")}</h2>
            <button type="button" className="text-button" onClick={() => navigate("calendar")}>{t("Calendario")}{" "}<span aria-hidden="true">→</span>
            </button>
          </div>
          {results.loading ? (
            <p className="dashboard-message" role="status">{t("Cargando resultados...")}</p>
          ) : results.error ? (
            <p className="error dashboard-message">{t(results.error)}</p>
          ) : matches.length === 0 ? (
            <p className="dashboard-message">{t("No hay resultados disponibles.")}</p>
          ) : (
            <div className="mini-results">
              {matches.map((match) => (
                <button type="button" className="mini-result match-result-link"
                  key={match.match_id}
                  aria-label={matchLabel(t, match)}
                  onClick={() => onOpenMatch(match.match_id)}
                >
                  <time dateTime={match.date}>{formatMatchDate(match.date, locale)}</time>
                  <span className="mini-result-teams">
                    <TeamIdentity name={match.home_team} inline />
                    <strong>{match.home_goals} - {match.away_goals}</strong>
                    <TeamIdentity name={match.away_team} inline />
                  </span>
                </button>
              ))}
            </div>
          )}
        </section>
      </div>
    </section>
  );
}

function AppContent() {
  const { t, language, theme, setTheme, setLanguage } = usePreferences();
  const [views, setViews] = useState(() => [createView("home")]);
  const [menuOpen, setMenuOpen] = useState(false);
  const view = views.at(-1);
  const { page, filters } = view;
  const previous = views.at(-2);
  const activePage = views.findLast((item) => item.page !== "match")?.page ?? "home";

  function pageLabel(name) {
    return t(name === "match" ? "Partido" : NAV_ITEMS.find((item) => item.id === name)?.label);
  }

  function goToTop() {
    setMenuOpen(false);
    window.scrollTo(0, 0);
  }

  function navigate(nextPage) {
    setViews((stack) => rootView(stack, nextPage));
    goToTop();
  }

  function onOpenMatch(matchId) {
    if (matchId == null) return;
    setViews((stack) => pushView(stack, "match", { matchId }));
    goToTop();
  }

  function onOpenTeam(teamId, season) {
    if (teamId == null) return;
    setViews((stack) => pushView(stack, "teams", {
      filters: { season, selectedTeam: String(teamId) },
    }));
    goToTop();
  }

  function onBack() {
    setViews(backView);
    goToTop();
  }

  function onFiltersChange(changes) {
    setViews((stack) => updateViewFilters(stack, changes));
  }

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">{t("Saltar al contenido")}</a>
      <aside className={`sidebar${menuOpen ? " menu-open" : ""}`}>
        <button type="button" className="brand" onClick={() => navigate("home")} aria-label={t("Football Analytics, inicio")}>
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span className="brand-name">Football<span>Analytics</span></span>
        </button>

        <button
          type="button"
          className="mobile-nav-toggle"
          aria-expanded={menuOpen}
          aria-controls="main-navigation site-preferences"
          onClick={() => setMenuOpen((open) => !open)}
        >
          <span aria-hidden="true">{menuOpen ? "×" : "☰"}</span>
          {t("Menú")}
        </button>

        <nav id="main-navigation" className="navigation" aria-label={t("Navegación principal")}>
          {NAV_ITEMS.map((item) => (
            <button
              type="button"
              key={item.id}
              className={activePage === item.id ? "active" : ""}
              aria-current={activePage === item.id ? "page" : undefined}
              onClick={() => navigate(item.id)}
            >
              <span className="nav-icon" aria-hidden="true">{item.icon}</span>
              <span>{t(item.label)}</span>
            </button>
          ))}
        </nav>

        <div id="site-preferences" className="preferences" role="group" aria-label={t("Preferencias")}>
          <div className="preference-group">
            <span className="preference-label">{t("Tema")}</span>
            <div className="preference-options" role="group" aria-label={t("Tema")}>
              <button type="button" aria-pressed={theme === "light"} onClick={() => setTheme("light")}>
                <span aria-hidden="true">☀</span>{" "}{t("Claro")}</button>
              <button type="button" aria-pressed={theme === "dark"} onClick={() => setTheme("dark")}>
                <span aria-hidden="true">☾</span>{" "}{t("Oscuro")}</button>
            </div>
          </div>
          <div className="preference-group">
            <span className="preference-label">{t("Idioma")}</span>
            <div className="preference-options" role="group" aria-label={t("Idioma")}>
              <button type="button" aria-label="Español" lang="es" aria-pressed={language === "es"} onClick={() => setLanguage("es")}>ES</button>
              <button type="button" aria-label="English" lang="en" aria-pressed={language === "en"} onClick={() => setLanguage("en")}>EN</button>
            </div>
          </div>
        </div>

        <div className="sidebar-footer">
          <span className="sidebar-footer-title">La Liga</span>
          <span>{t("Estadísticas y predicciones")}</span>
        </div>
      </aside>

      <main className="workspace" id="main-content" tabIndex={-1}>
        {page !== "home" && (
          <header className="workspace-header">
            <button type="button" className="breadcrumb-home" onClick={() => navigate("home")}>{t("Inicio")}</button>
            <span aria-hidden="true">/</span>
            <span>{pageLabel(page)}</span>
          </header>
        )}
        {previous && (
          <button type="button" className="back-button" onClick={onBack}>
            {t("← Volver a {page}", { page: pageLabel(previous.page) })}
          </button>
        )}
        <Suspense fallback={<p role="status">{t("Cargando...")}</p>}>
        {page === "home" && <Dashboard navigate={navigate} onOpenMatch={onOpenMatch} onOpenTeam={onOpenTeam} />}
        {page === "calendar" && <CalendarPage filters={filters} onFiltersChange={onFiltersChange} onOpenMatch={onOpenMatch} />}
        {page === "predictions" && <Predictions onOpenMatch={onOpenMatch} />}
        {page === "standings" && <Standings filters={filters} onFiltersChange={onFiltersChange} onOpenTeam={onOpenTeam} />}
        {page === "teams" && <TeamPage filters={filters} onFiltersChange={onFiltersChange} onOpenMatch={onOpenMatch} />}
        {page === "compare" && <ComparePage filters={filters} onFiltersChange={onFiltersChange} onOpenMatch={onOpenMatch} onOpenTeam={onOpenTeam} />}
        {page === "performance" && <PerformancePage filters={filters} onFiltersChange={onFiltersChange} onOpenMatch={onOpenMatch} />}
        {page === "match" && <MatchDetails key={view.matchId} matchId={view.matchId} onOpenMatch={onOpenMatch} onOpenTeam={onOpenTeam} />}
        </Suspense>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <PreferencesProvider>
      <AppContent />
    </PreferencesProvider>
  );
}
