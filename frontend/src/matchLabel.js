import { displayTeamName } from "./teamNames";

export function matchLabel(t, match) {
  return t("Ver ficha: {home} - {away}", {
    home: displayTeamName(match.home_team),
    away: displayTeamName(match.away_team),
  });
}

