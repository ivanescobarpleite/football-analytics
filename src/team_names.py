TEAM_ALIASES = {
    # Understat
    "Athletic Club": "Ath Bilbao",
    "Atletico Madrid": "Ath Madrid",
    "Celta Vigo": "Celta",
    "Espanyol": "Espanol",
    "Rayo Vallecano": "Vallecano",
    "Real Betis": "Betis",
    "Real Oviedo": "Oviedo",
    "Real Sociedad": "Sociedad",
    "Real Valladolid": "Valladolid",
    "SD Huesca": "Huesca",

    # OpenFootball
    "CA Osasuna": "Osasuna",
    "Club Atlético de Madrid": "Ath Madrid",
    "Deportivo Alavés": "Alaves",
    "Elche CF": "Elche",
    "FC Barcelona": "Barcelona",
    "Getafe CF": "Getafe",
    "Levante UD": "Levante",
    "Málaga CF": "Malaga",
    "RC Celta de Vigo": "Celta",
    "RC Deportivo La Coruña": "La Coruna",
    "RCD Espanyol de Barcelona": "Espanol",
    "Rayo Vallecano de Madrid": "Vallecano",
    "Real Betis Balompié": "Betis",
    "Real Madrid CF": "Real Madrid",
    "Real Racing Club de Santander": "Santander",
    "Real Sociedad de Fútbol": "Sociedad",
    "Sevilla FC": "Sevilla",
    "Valencia CF": "Valencia",
    "Villarreal CF": "Villarreal",

    # 11footy
    "Alavés": "Alaves",
    "Almería": "Almeria",
    "Atlético Madrid": "Ath Madrid",
    "Cádiz": "Cadiz",
    "Deportivo": "La Coruna",
    "Leganés": "Leganes",
    "Málaga": "Malaga",
    "Racing Santander": "Santander",

    # Historical OpenFootball teams
    "Cádiz CF": "Cadiz",
    "Granada CF": "Granada",
    "Real Valladolid CF": "Valladolid",
    "SD Eibar": "Eibar",
    "UD Almería": "Almeria",
    "UD Las Palmas": "Las Palmas",
    "CD Leganés": "Leganes",
    "RCD Mallorca": "Mallorca",
    "Girona FC": "Girona",
    "SD Huesca": "Huesca",
}


def normalize_team_name(name):
    name = name.strip()
    return TEAM_ALIASES.get(name, name)