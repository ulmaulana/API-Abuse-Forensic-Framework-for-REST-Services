export const DEFAULT_FILTERS = {
  query: "",
  label: "",
  severity: "",
  endpoint: "",
  statusCode: "",
  riskMin: "",
};

export function applyFilters(rows = [], filters = DEFAULT_FILTERS) {
  const query = filters.query.trim().toLowerCase();
  const riskMin = Number(filters.riskMin);
  return rows.filter((row) => {
    const label = row.predicted_label || row.label || "";
    const severity = row.predicted_severity || row.severity || "";
    const endpoint = row.endpoint_template || "";
    const status = String(row.status_code || "");
    const risk = Number(row.risk_score || 0);
    if (filters.label && label !== filters.label) return false;
    if (filters.severity && severity !== filters.severity) return false;
    if (filters.endpoint && endpoint !== filters.endpoint) return false;
    if (filters.statusCode && status !== filters.statusCode) return false;
    if (filters.riskMin && Number.isFinite(riskMin) && risk < riskMin) return false;
    if (!query) return true;
    const haystack = [
      row.request_id,
      row.jwt_sub,
      row.simulated_source_ip,
      row.source_ip,
      row.user_agent,
      endpoint,
      label,
      severity,
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return haystack.includes(query);
  });
}

export function caseKey(event = {}) {
  if (!event) return "";
  return String(event.request_id || event.event_id || event.timestamp || `${event.endpoint_template}-${event.predicted_label || event.label}`);
}
