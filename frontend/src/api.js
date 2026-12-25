import { useEffect, useState } from "react";

const API_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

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
  // A response belongs to the endpoint that requested it. Never show results
  // from a previous season while the new request is pending.
  const [response, setResponse] = useState(null);

  useEffect(() => {
    const controller = new AbortController();

    fetch(`${API_URL}${endpoint}`, { signal: controller.signal })
      .then((result) => {
        if (!result.ok) {
          throw new Error("Error al conectar con la API");
        }
        return result.json();
      })
      .then((data) => {
        if (!controller.signal.aborted) {
          setResponse({ endpoint, data, error: "" });
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setResponse({ endpoint, data: null, error: err.message });
        }
      });

    return () => controller.abort();
  }, [endpoint]);

  const current = response?.endpoint === endpoint;
  return {
    data: current ? response.data : null,
    error: current ? response.error : "",
    loading: !current,
  };
}
