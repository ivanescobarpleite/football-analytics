import { useLayoutEffect, useMemo, useState } from "react";
import { PreferencesContext, translate } from "./preferences";

const THEME_KEY = "football-analytics.theme";
const LANGUAGE_KEY = "football-analytics.language";

function readPreference(key, allowed, fallback) {
  try {
    const saved = localStorage.getItem(key);
    return allowed.includes(saved) ? saved : fallback;
  } catch {
    return fallback;
  }
}

function savePreference(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // The preference still works for the current session.
  }
}

export default function PreferencesProvider({ children }) {
  const [theme, setTheme] = useState(() =>
    readPreference(THEME_KEY, ["light", "dark"], "light")
  );
  const [language, setLanguage] = useState(() =>
    readPreference(LANGUAGE_KEY, ["es", "en"], "es")
  );

  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme;
    savePreference(THEME_KEY, theme);
  }, [theme]);

  useLayoutEffect(() => {
    document.documentElement.lang = language;
    savePreference(LANGUAGE_KEY, language);
  }, [language]);

  const value = useMemo(() => ({
    theme,
    setTheme,
    language,
    setLanguage,
    locale: language === "en" ? "en-GB" : "es-ES",
    t: (text, variables) => translate(language, text, variables),
  }), [theme, language]);

  return (
    <PreferencesContext.Provider value={value}>
      {children}
    </PreferencesContext.Provider>
  );
}
