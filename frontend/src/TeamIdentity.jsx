import { useEffect, useState } from "react";
import { displayTeamName } from "./teamNames";

const IDENTITIES = {
  Barcelona: ["BAR", "#a50044"],
  "Real Madrid": ["RMA", "#94a3b8"],
  "Ath Madrid": ["ATM", "#ef4444"],
  "Ath Bilbao": ["ATH", "#ef4444"],
  Espanol: ["ESP", "#3b82f6"],
  Sociedad: ["RSO", "#2563eb"],
  Betis: ["BET", "#16a34a"],
  Sevilla: ["SEV", "#ef4444"],
  Villarreal: ["VIL", "#eab308"],
  Valencia: ["VAL", "#f97316"],
  Malaga: ["MAL", "#38bdf8"],
  Celta: ["CEL", "#38bdf8"],
  Getafe: ["GET", "#2563eb"],
  Vallecano: ["RAY", "#ef4444"],
  Osasuna: ["OSA", "#dc2626"],
  Levante: ["LEV", "#a50044"],
  Alaves: ["ALA", "#2563eb"],
  Santander: ["RAC", "#16a34a"],
  "La Coruna": ["DEP", "#3b82f6"],
  Elche: ["ELC", "#16a34a"],
};

let logosPromise;

function loadTeamLogos() {
  if (!logosPromise) {
    logosPromise = fetch(
      `${import.meta.env.BASE_URL}team-logos.json`
    )
      .then((response) =>
        response.ok ? response.json() : {}
      )
      .catch(() => ({}));
  }

  return logosPromise;
}

export default function TeamIdentity({
  name,
  inline = false,
}) {
  const [logos, setLogos] = useState({});
  const [failedLogo, setFailedLogo] = useState(null);

  useEffect(() => {
    let active = true;

    loadTeamLogos().then((data) => {
      if (active) {
        setLogos(data);
      }
    });

    return () => {
      active = false;
    };
  }, []);

  const [abbreviation, color] =
    IDENTITIES[name] ?? [
      name.slice(0, 3).toUpperCase(),
      "#64748b",
    ];

  const crest = logos[name];

  return (
    <span
      className={`team-identity ${
        inline ? "team-identity-inline" : ""
      }`}
    >
      {crest && failedLogo !== crest ? (
        <img
          className="team-crest"
          src={crest}
          alt=""
          loading="lazy"
          onError={() => setFailedLogo(crest)}
        />
      ) : (
        <span
          className="team-monogram"
          style={{ "--team-color": color }}
          aria-hidden="true"
        >
          {abbreviation}
        </span>
      )}

      <strong>{displayTeamName(name)}</strong>
    </span>
  );
}