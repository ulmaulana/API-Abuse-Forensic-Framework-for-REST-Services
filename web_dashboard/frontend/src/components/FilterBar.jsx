const STATUS_OPTIONS = ["", "200", "201", "400", "401", "403", "404", "409", "429", "500"];
const SEVERITY_OPTIONS = ["", "informational", "low", "medium", "high", "critical"];

export function FilterBar({ filters, onChange, rows = [] }) {
  const labels = unique(rows, "predicted_label", "label").slice(0, 20);
  const endpoints = unique(rows, "endpoint_template").slice(0, 40);

  const set = (key, value) => onChange({ ...filters, [key]: value });

  return (
    <section className="panel p-4">
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-7">
        <label className="block xl:col-span-2">
          <span className="field-label">Search</span>
          <input
            className="input mt-1 w-full"
            value={filters.query}
            onChange={(event) => set("query", event.target.value)}
            placeholder="actor, endpoint, IP, label"
          />
        </label>
        <Select label="Label" value={filters.label} onChange={(value) => set("label", value)} options={["", ...labels]} />
        <Select label="Severity" value={filters.severity} onChange={(value) => set("severity", value)} options={SEVERITY_OPTIONS} />
        <Select label="Status" value={filters.statusCode} onChange={(value) => set("statusCode", value)} options={STATUS_OPTIONS} />
        <Select label="Endpoint" value={filters.endpoint} onChange={(value) => set("endpoint", value)} options={["", ...endpoints]} />
        <label className="block">
          <span className="field-label">Risk min</span>
          <input
            className="input mt-1 w-full"
            value={filters.riskMin}
            onChange={(event) => set("riskMin", event.target.value)}
            placeholder="0.0"
          />
        </label>
      </div>
    </section>
  );
}

function Select({ label, value, onChange, options }) {
  return (
    <label className="block min-w-0">
      <span className="field-label">{label}</span>
      <select className="input mt-1 w-full" value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={option || "all"} value={option}>
            {option || "All"}
          </option>
        ))}
      </select>
    </label>
  );
}

function unique(rows, primary, fallback) {
  const values = new Set();
  for (const row of rows || []) {
    const value = row[primary] ?? (fallback ? row[fallback] : undefined);
    if (value !== null && value !== undefined && value !== "") values.add(String(value));
  }
  return Array.from(values).sort();
}
