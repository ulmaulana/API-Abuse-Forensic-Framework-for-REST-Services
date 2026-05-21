import { DataTable } from "../components/DataTable";
import { ChartPanel } from "../components/ChartPanel";
import { EmptyState } from "../components/EmptyState";
import { barOption, donutOption } from "../utils/chartOptions";

const COLUMNS = [
  { key: "timestamp", label: "Timestamp" },
  { key: "jwt_sub", label: "Subject" },
  { key: "jwt_role", label: "Role" },
  { key: "jwt_valid", label: "Valid" },
  { key: "endpoint_template", label: "Endpoint" },
  { key: "status_code", label: "Status" },
  { key: "label", label: "Label" },
];

export function JwtClaims({ rows }) {
  return (
    <div className="space-y-6">
      {!rows?.length ? <EmptyState description="Run Simulation first. JWT claim rows come from the latest simulated event." /> : null}
      <div className="grid gap-6 xl:grid-cols-2">
        <ChartPanel title="JWT Validity" option={donutOption(counts(rows, "jwt_valid"))} height={300} />
        <ChartPanel title="JWT Roles" option={barOption(counts(rows, "jwt_role"))} height={300} />
      </div>
      <section className="panel p-5">
        <h2 className="text-lg font-bold">JWT Claim Viewer</h2>
        <p className="mt-1 text-sm text-muted">Authentication state without exposing raw JWT tokens.</p>
        <div className="mt-5">
          <DataTable columns={COLUMNS} rows={rows || []} emptyText="No simulation data yet." />
        </div>
      </section>
    </div>
  );
}

function counts(rows = [], key) {
  const map = new Map();
  for (const row of rows) {
    const value = row[key] ?? "missing";
    map.set(String(value), (map.get(String(value)) || 0) + 1);
  }
  return Array.from(map, ([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);
}
