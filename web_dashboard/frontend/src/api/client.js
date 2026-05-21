const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }
  return response.json();
}

export const api = {
  baseUrl: API_BASE,
  health: () => request("/health"),
  summary: () => request("/api/summary"),
  analyticsFull: () => request("/api/analytics/full"),
  analyticsDashboard: () => request("/api/analytics/dashboard"),
  analyticsCorrelation: () => request("/api/analytics/correlation"),
  analyticsTimeline: () => request("/api/analytics/timeline"),
  listCases: () => request("/api/cases"),
  saveCase: (payload) =>
    request("/api/cases", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  scenarios: () => request("/api/simulation/scenarios"),
  liveSimulation: () => request("/api/simulation/live"),
  runSimulation: (scenario, overrides = {}) =>
    request("/api/simulation/run", {
      method: "POST",
      body: JSON.stringify({ scenario, overrides }),
    }),
  resetSimulation: () =>
    request("/api/simulation/live", {
      method: "DELETE",
    }),
  detectEvent: (event) =>
    request("/api/detect/event", {
      method: "POST",
      body: JSON.stringify({ event }),
    }),
  listReports: () => request("/api/reports"),
  readReport: (name) => request(`/api/reports/${encodeURIComponent(name)}`),
};
