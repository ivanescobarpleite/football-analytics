const TEAM_NAMES = {
  "Sociedad": "Real Sociedad",
  "Espanol": "Espanyol",
  "Ath Madrid": "Atlético de Madrid",
  "Ath Bilbao": "Athletic Club",
  "Vallecano": "Rayo Vallecano",
  "Santander": "Racing de Santander",
  "La Coruna": "Deportivo de La Coruña",
  "Malaga": "Málaga",
  "Alaves": "Alavés",
  "Leganes": "Leganés",
  "Cadiz": "Cádiz",
  "Almeria": "Almería",
  "Oviedo": "Real Oviedo",
  "Betis": "Real Betis",
};

export function displayTeamName(name) {
  return TEAM_NAMES[name] ?? name;
}