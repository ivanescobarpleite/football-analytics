import { createContext, useContext } from "react";
import { EN } from "./translations";

export const PreferencesContext = createContext(null);

export function usePreferences() {
  const value = useContext(PreferencesContext);
  if (!value) {
    throw new Error("usePreferences must be used inside PreferencesProvider");
  }
  return value;
}

export function translate(language, text, variables = {}) {
  if (text == null) return "";
  const translated = language === "en" && Object.hasOwn(EN, text)
    ? EN[text]
    : text;

  return String(translated).replace(/\{([a-zA-Z0-9_]+)\}/g, (original, key) =>
    Object.hasOwn(variables, key) ? String(variables[key]) : original
  );
}

export function formatDate(date, locale, options = {}) {
  if (!date) return "—";
  const parsed = new Date(`${date}T00:00:00Z`);
  if (Number.isNaN(parsed.getTime())) return date;
  return new Intl.DateTimeFormat(locale, {
    day: "numeric",
    month: "short",
    year: "numeric",
    ...options,
    timeZone: "UTC",
  }).format(parsed);
}
