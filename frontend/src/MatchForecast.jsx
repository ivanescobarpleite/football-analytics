import { usePreferences, formatDate } from "./preferences";
import { percentage } from "./api";
import { displayTeamName } from "./teamNames";

export default function MatchForecast({ match, prediction }) {
  const { t, locale } = usePreferences();
  const played = match.status === "played";

  if (!prediction) {
    return played ? null : (
      <div className="panel">
        <h3>{t("Predicción del partido")}</h3>
        <p>{t("Todavía no hay una predicción disponible.")}</p>
      </div>
    );
  }

  const favorite = {
    H: displayTeamName(match.home_team),
    D: t("Empate"),
    A: displayTeamName(match.away_team),
  }[prediction.predicted_result];

  const hasScore = prediction.predicted_score != null;

  return (
    <div className="panel">
      <h3>
        {played
          ? t("Pronóstico previo al partido")
          : t("Predicción del partido")}
      </h3>

      <div className="forecast-summary">
        <div>
          <span>{t("Resultado 1X2 más probable")}</span>
          <strong>{favorite}</strong>
        </div>

        {hasScore && (
          <div>
            <span>{t("Marcador más probable")}</span>
            <strong>{prediction.predicted_score}</strong>
            <small>
              {t("{probability} de probabilidad", {
                probability: percentage(prediction.exact_score_probability),
              })}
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
          <span>{t("Local")}</span>
          <strong>{percentage(prediction.prob_home)}</strong>
        </div>

        <div>
          <span>{t("Empate")}</span>
          <strong>{percentage(prediction.prob_draw)}</strong>
        </div>

        <div>
          <span>{t("Visitante")}</span>
          <strong>{percentage(prediction.prob_away)}</strong>
        </div>
      </div>

      {hasScore && (
        <>
          <div className="expected-goals">
            <span>
              {prediction.expected_home_goals.toFixed(2)}
            </span>

            <small>{t("Goles estimados")}</small>

            <span>
              {prediction.expected_away_goals.toFixed(2)}
            </span>
          </div>

          <div className="extra-predictions">
            <div>
              <span>{t("Ambos marcan")}</span>
              <strong>
                {percentage(prediction.prob_both_score)}
              </strong>
            </div>

            <div>
              <span>{t("3 o más goles")}</span>
              <strong>
                {percentage(prediction.prob_over_2_5)}
              </strong>
            </div>
          </div>

          <h4>{t("Marcadores más probables")}</h4>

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
              ? t("Predicción 1X2 correcta")
              : t("Predicción 1X2 incorrecta")}
          </span>
        </p>
      )}

      {prediction.fixture_date !== match.date && (
        <p className="section-description">{t("Fecha del encuentro según el pronóstico:")}{" "}
          {formatDate(prediction.fixture_date, locale)}{t(". Fecha almacenada en el calendario:")}{" "}{formatDate(match.date, locale)}.
        </p>
      )}

      <p className="model-information">{t("Modelo 1X2:")}{" "}{prediction.model_version}{" "}{t("· Modelo de goles:")}{" "}{prediction.goals_model_version ?? "—"}
      </p>
    </div>
  );
}