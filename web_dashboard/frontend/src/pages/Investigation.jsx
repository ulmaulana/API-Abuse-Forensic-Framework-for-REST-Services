import { useMemo, useState } from "react";
import { DataTable } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { EventDrawer } from "../components/EventDrawer";
import { FilterBar } from "../components/FilterBar";
import { SeverityBadge } from "../components/SeverityBadge";
import { applyFilters, caseKey, DEFAULT_FILTERS } from "../utils/filters";

const COLUMNS = [
  { key: "timestamp", label: "Timestamp" },
  { key: "jwt_sub", label: "Actor" },
  { key: "simulated_source_ip", label: "Source IP" },
  { key: "endpoint_template", label: "Endpoint" },
  { key: "status_code", label: "Status" },
  { key: "predicted_label", label: "Predicted" },
  { key: "risk_score", label: "Risk" },
  { key: "predicted_severity", label: "Severity", type: "severity" },
];

export function Investigation({ rows = [], cases = [], onSaveCase }) {
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [selected, setSelected] = useState(null);
  const caseMap = useMemo(() => new Map(cases.map((item) => [item.case_id, item])), [cases]);
  const filtered = useMemo(() => applyFilters(rows, filters), [rows, filters]);
  const caseCounts = useMemo(() => {
    const counts = { open: 0, reviewed: 0, false_positive: 0, escalated: 0 };
    for (const item of cases) counts[item.status] = (counts[item.status] || 0) + 1;
    return counts;
  }, [cases]);

  return (
    <div className="space-y-6">
      <section className="panel p-5">
        <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
          <div>
            <h2 className="text-lg font-bold">Investigation Workspace</h2>
            <p className="mt-1 text-sm text-muted">
              Filter full prediction rows, inspect evidence, and persist case review decisions to the local JSON case store.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-2 text-sm md:grid-cols-4">
            {Object.entries(caseCounts).map(([status, count]) => (
              <div key={status} className="rounded-md border border-line bg-canvas px-3 py-2">
                <div className="text-xs uppercase text-muted">{status}</div>
                <div className="font-bold">{count}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {!rows.length ? (
        <EmptyState description="Run Simulation first. Investigation rows are generated from the latest simulated event." />
      ) : null}

      <FilterBar filters={filters} onChange={setFilters} rows={rows} />

      <section className="panel p-5">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold">Detection Queue</h3>
          <div className="text-sm text-muted">{filtered.length} matching events, showing first 800</div>
        </div>
        <div className="mt-4 max-h-[720px] overflow-y-auto">
          <DataTable
            columns={COLUMNS}
            rows={filtered.slice(0, 800)}
            emptyText="No simulation data yet."
            onRowClick={setSelected}
          />
        </div>
      </section>

      <section className="panel p-5">
        <h3 className="text-base font-bold">Persisted Cases</h3>
        <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {cases.length ? (
            cases.slice(-12).reverse().map((item) => (
              <button key={item.case_id} className="rounded-lg border border-line bg-canvas p-4 text-left hover:border-teal" type="button">
                <div className="flex items-center justify-between gap-3">
                  <div className="truncate text-sm font-bold">{item.label}</div>
                  <SeverityBadge value={item.severity} />
                </div>
                <div className="mt-2 text-xs text-muted">{item.status}</div>
                <div className="mt-2 max-h-10 overflow-hidden text-sm">{item.analyst_note || "No analyst note."}</div>
              </button>
            ))
          ) : (
            <div className="text-sm text-muted">No saved cases yet.</div>
          )}
        </div>
      </section>

      <EventDrawer event={selected} caseRecord={caseMap.get(caseKey(selected))} onClose={() => setSelected(null)} onSaveCase={onSaveCase} />
    </div>
  );
}
