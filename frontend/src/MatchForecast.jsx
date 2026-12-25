import { percentage } from "./api";
import { displayTeamName } from "./teamNames";

export default function MatchForecast({ match, prediction }) {
  const played = match.status === "played";

  if (!prediction) {
    return played ? null : (
      <div className="panel">
        <h3>Predicción del partido</h3>
        <p>Todavía no hay una predicción disponible.</p>
      </div>
    );
  }

  const favorite = {
    H: displayTeamName(match.home_team),
    D: "Empate",
    A: displayTeamName(match.away_team),
  }[prediction.predicted_result];

  const hasScore = prediction.predicted_score != null;

  return (
    <div className="panel">
      <h3>
        {played
          ? "Pronóstico previo al partido"
          : "Predicción del partido"}
      </h3>

      <div className="forecast-summary">
        <div>
          <span>Resultado 1X2 más probable</span>
          <strong>{favorite}</strong>
        </div>

        {hasScore && (
          <div>
            <span>Marcador más probable</span>
            <strong>{prediction.predicted_score}</strong>
            <small>
              {percentage(prediction.exact_score_probability)}
              {" de probabilidad"}
            </small>
          </div>
        )}
      </div>

      <div className="probability-bar">
        <div
          className="home"
          style={{ width: percentage(prediction.prob_home) }}
        />

        <div
          className="draw"
          style={{ width: percentage(prediction.prob_draw) }}
        />

        <div
          className="away"
          style={{ width: percentage(prediction.prob_away) }}
        />
      </div>

      <div className="probabilities">
        <div>
          <span>Local</span>
          <strong>{percentage(prediction.prob_home)}</strong>
        </div>

        <div>
          <span>Empate</span>
          <strong>{percentage(prediction.prob_draw)}</strong>
        </div>

        <div>
          <span>Visitante</span>
          <strong>{percentage(prediction.prob_away)}</strong>
        </div>
      </div>

      {hasScore && (
        <>
          <div className="expected-goals">
            <span>
              {prediction.expected_home_goals.toFixed(2)}
            </span>

            <small>Goles estimados</small>

            <span>
              {prediction.expected_away_goals.toFixed(2)}
            </span>
          </div>

          <div className="extra-predictions">
            <div>
              <span>Ambos marcan</span>
              <strong>
                {percentage(prediction.prob_both_score)}
              </strong>
            </div>

            <div>
              <span>3 o más goles</span>
              <strong>
                {percentage(prediction.prob_over_2_5)}
              </strong>
            </div>
          </div>

          <h4>Marcadores más probables</h4>

          {prediction.top_scores.map((score) => (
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
        </>
      )}

      {played && (
        <p className="forecast-result">
          <span
            className={`outcome ${
              match.result === prediction.predicted_result
                ? "outcome-correct"
                : "outcome-incorrect"
            }`}
          >
            {match.result === prediction.predicted_result
              ? "Acierto 1X2"
              : "Fallo 1X2"}
          </span>
        </p>
      )}

      {prediction.fixture_date !== match.date && (
        <p className="section-description">
          Fecha del encuentro según el pronóstico:{" "}
          {prediction.fixture_date}.
          Fecha almacenada en el calendario: {match.date}.
        </p>
      )}

      <p className="model-information">
        Modelo 1X2: {prediction.model_version} ·
        Modelo de goles: {prediction.goals_model_version ?? "—"}
      </p>
    </div>
  );
}