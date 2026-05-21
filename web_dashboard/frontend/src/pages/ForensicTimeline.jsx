import { useMemo, useState } from "react";
import { ChartPanel } from "../components/ChartPanel";
import { DataTable } from "../components/DataTable";
import { EmptyState } from "../components/EmptyState";
import { EventDrawer } from "../components/EventDrawer";
import { timelineOption } from "../utils/chartOptions";

const COLUMNS = [
  { key: "timestamp", label: "Timestamp" },
  { key: "jwt_sub", label: "Actor" },
  { key: "endpoint_template", label: "Endpoint" },
  { key: "sequence_index", label: "Seq" },
  { key: "request_rate_per_minute", label: "Rate/min" },
  { key: "label", label: "Label" },
  { key: "severity", label: "Severity", type: "severity" },
  { key: "risk_score", label: "Risk" },
];

export function ForensicTimeline({ events = [], caseMap, onSaveCase }) {
  const [selected, setSelected] = useState(null);
  const highRisk = useMemo(
    () => events.filter((event) => event.severity === "high" || event.severity === "critical" || Number(event.risk_score || 0) >= 0.8),
    [events],
  );
  return (
    <div className="space-y-6">
      {!events.length ? <EmptyState description="Run Simulation first. The timeline will show the latest simulated event." /> : null}
      <ChartPanel
        title="Forensic Timeline"
        description="Event sequence plotted by time, severity level, and risk score. Use the table below for precise event inspection."
        option={timelineOption(events)}
        height={420}
      />
      <section className="panel p-5">
        <div className="flex items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold">High-Risk Timeline Events</h2>
            <p className="mt-1 text-sm text-muted">Click a row to open access log, JWT claim, sequence, evidence, and case review details.</p>
          </div>
          <div className="text-sm font-semibold text-muted">{highRisk.length} events</div>
        </div>
        <div className="mt-4 max-h-[680px] overflow-y-auto">
          <DataTable
            columns={COLUMNS}
            rows={highRisk.slice(0, 600)}
            emptyText="No simulation data yet."
            onRowClick={setSelected}
          />
        </div>
      </section>
      <EventDrawer event={selected} caseRecord={caseMap?.get(caseKey(selected))} onClose={() => setSelected(null)} onSaveCase={onSaveCase} />
    </div>
  );
}

function caseKey(event = {}) {
  if (!event) return "";
  return String(event.request_id || event.event_id || event.timestamp || `${event.endpoint_template}-${event.label}`);
}
