import { useEffect, useState } from "react";

const API_URL = "http://127.0.0.1:8000";

export const SEASONS = [
  "2026-27",
  "2025-26",
  "2024-25",
  "2023-24",
  "2022-23",
  "2021-22",
  "2020-21",
];

export function percentage(value) {
  return value == null
    ? "—"
    : `${(value * 100).toFixed(1)}%`;
}

export function useApi(endpoint) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    fetch(`${API_URL}${endpoint}`, {
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error("Error al conectar con la API");
        }

        return response.json();
      })
      .then(setData)
      .catch((err) => {
        if (!controller.signal.aborted) {
          setError(err.message);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [endpoint]);

  return { data, loading, error };
}