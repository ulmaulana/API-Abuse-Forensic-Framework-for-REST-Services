import { DataTable } from "../components/DataTable";
import { ChartPanel } from "../components/ChartPanel";
import { EmptyState } from "../components/EmptyState";
import { histogramOption, trendOption } from "../utils/chartOptions";

const COLUMNS = [
  { key: "timestamp", label: "Timestamp" },
  { key: "sequence_index", label: "Index" },
  { key: "endpoint_template", label: "Current Endpoint" },
  { key: "request_rate_per_minute", label: "Rate/min" },
  { key: "label", label: "Label" },
  { key: "severity", label: "Severity", type: "severity" },
];

export function SequenceAnalysis({ rows }) {
  return (
    <div className="space-y-6">
      {!rows?.length ? <EmptyState description="Run Simulation first. Sequence rows come from the latest simulated event." /> : null}
      <div className="grid gap-6 xl:grid-cols-2">
        <ChartPanel title="Sequence Request Trend" option={trendOption(sequenceTrend(rows))} height={300} />
        <ChartPanel title="Request Rate Buckets" option={histogramOption(rateBuckets(rows))} height={300} />
      </div>
      <section className="panel p-5">
        <h2 className="text-lg font-bold">Request Sequence Analysis</h2>
        <p className="mt-1 text-sm text-muted">Sequence index, endpoint movement, and request-rate indicators.</p>
        <div className="mt-5">
          <DataTable columns={COLUMNS} rows={rows || []} emptyText="No simulation data yet." />
        </div>
      </section>
    </div>
  );
}

function sequenceTrend(rows = []) {
  return rows.slice(0, 120).map((row, index) => ({
    time: row.timestamp || String(index),
    total: Number(row.sequence_index || 1),
    abnormal: row.label === "normal" ? 0 : 1,
    high: row.severity === "high" || row.severity === "critical" ? 1 : 0,
  }));
}

function rateBuckets(rows = []) {
  const buckets = [
    ["0-60", 0],
    ["60-240", 0],
    ["240-1000", 0],
    ["1000+", 0],
  ];
  for (const row of rows) {
    const rate = Number(row.request_rate_per_minute || 0);
    if (rate < 60) buckets[0][1] += 1;
    else if (rate < 240) buckets[1][1] += 1;
    else if (rate < 1000) buckets[2][1] += 1;
    else buckets[3][1] += 1;
  }
  return buckets.map(([name, value]) => ({ name, value }));
}
