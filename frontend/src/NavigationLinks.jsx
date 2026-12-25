import TeamIdentity from "./TeamIdentity";
import { usePreferences } from "./preferences";
import { displayTeamName } from "./teamNames";

export function TeamLink({ teamId, name, season, onOpenTeam, inline = false }) {
  const { t } = usePreferences();

  if (teamId == null || !onOpenTeam) {
    return <TeamIdentity name={name} inline={inline} />;
  }

  return (
    <button
      type="button"
      className="team-profile-link"
      aria-label={t("Ver estadísticas de {team}", { team: displayTeamName(name) })}
      onClick={() => onOpenTeam(teamId, season)}
    >
      <TeamIdentity name={name} inline={inline} />
    </button>
  );
}

