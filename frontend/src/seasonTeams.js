import { useApi } from "./api";
import { displayTeamName } from "./teamNames";

export function useSeasonTeams(season) {
  const { data, loading, error } = useApi(
    `/teams?season=${encodeURIComponent(season)}`
  );

  const teams = [...(data?.teams ?? [])].sort((a, b) =>
    displayTeamName(a.name).localeCompare(displayTeamName(b.name), "es", {
      sensitivity: "base",
    })
  );

  return { teams, loading, error };
}

export function hasTeam(teams, teamId) {
  return teams.some((team) => String(team.team_id) === String(teamId));
}

export function pickTeam(teams, selectedId, preferredName, excludedId = "") {
  const available = teams.filter(
    (team) => String(team.team_id) !== String(excludedId)
  );

  if (hasTeam(available, selectedId)) {
    return String(selectedId);
  }

  const team = available.find((item) => item.name === preferredName)
    ?? available[0];

  return team ? String(team.team_id) : "";
}

export function pickComparisonTeams(teams, selectedA, selectedB) {
  // Keep the user's valid choices, including when only one team is missing
  // from the new season, and guarantee that the two displayed IDs differ.
  const validB = hasTeam(teams, selectedB) ? String(selectedB) : "";
  const teamA = pickTeam(teams, selectedA, "Barcelona", validB);
  const teamB = pickTeam(teams, selectedB, "Real Madrid", teamA);
  return [teamA, teamB];
}
