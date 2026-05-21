import { ChartPanel } from "../components/ChartPanel";
import { EmptyState } from "../components/EmptyState";
import { graphOption } from "../utils/chartOptions";

export function CorrelationGraph({ graph }) {
  const nodeCount = graph?.nodes?.length || 0;
  const linkCount = graph?.links?.length || 0;
  return (
    <div className="space-y-6">
      <section className="panel p-5">
        <h2 className="text-lg font-bold">Access Log + JWT + Sequence Correlation Graph</h2>
        <p className="mt-1 max-w-4xl text-sm text-muted">
          Node-link investigation view connecting actors, JWT identifiers, source IPs, user agents, endpoints, object context,
          and final abuse labels. Drag nodes, zoom, and hover links to inspect correlated evidence paths.
        </p>
        <div className="mt-4 grid gap-3 md:grid-cols-3">
          <Metric label="Nodes" value={nodeCount} />
          <Metric label="Edges" value={linkCount} />
          <Metric label="Categories" value={graph?.categories?.length || 0} />
        </div>
      </section>
      <ChartPanel
        title="Forensic Entity Graph"
        description="Actor -> token -> IP -> User-Agent -> endpoint -> object -> abuse label."
        option={graphOption(graph || {})}
        height={680}
      />
      {!nodeCount ? (
        <EmptyState
          description="Run Simulation first. The graph will be built from the latest simulated event only."
        />
      ) : null}
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="rounded-lg border border-line bg-canvas p-4">
      <div className="text-xs font-semibold uppercase text-muted">{label}</div>
      <div className="mt-2 text-2xl font-bold">{value}</div>
    </div>
  );
}
