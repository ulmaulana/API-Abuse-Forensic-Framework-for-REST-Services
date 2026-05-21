import { ChartPanel } from "../components/ChartPanel";
import { DataTable } from "../components/DataTable";
import { StatCard } from "../components/StatCard";
import { barOption, donutOption, heatmapOption, histogramOption, trendOption } from "../utils/chartOptions";

const RECENT_COLUMNS = [
  { key: "timestamp", label: "Time" },
  { key: "http_method", label: "Method" },
  { key: "endpoint_template", label: "Endpoint" },
  { key: "predicted_label", label: "Prediction" },
  { key: "risk_score", label: "Risk" },
  { key: "predicted_severity", label: "Severity", type: "severity" },
];

export function Dashboard({ analytics, recent }) {
  const kpis = analytics?.kpis || {};
  const hasData = Number(kpis.total_events || 0) > 0;
  return (
    <div className="space-y-6">
      {!hasData ? (
        <section className="panel p-6">
          <h2 className="text-lg font-bold">No simulation data yet</h2>
          <p className="mt-1 text-sm text-muted">
            Run a scenario from the Simulation page to populate dashboard analytics, graph, timeline, investigation, access log,
            JWT claim, sequence, and detection views.
          </p>
        </section>
      ) : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        <StatCard label="Total events" value={kpis.total_events ?? "-"} helper="Full dataset rows" />
        <StatCard label="Abnormal" value={kpis.abnormal_events ?? "-"} accent="coral" helper="Predicted or labeled abuse" />
        <StatCard label="High severity" value={kpis.high_severity_events ?? "-"} accent="amber" />
        <StatCard label="Unique actors" value={kpis.unique_actors ?? "-"} accent="blue" />
        <StatCard label="Avg risk" value={kpis.average_risk_score ?? "-"} accent="teal" />
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.85fr_1.15fr]">
        <ChartPanel
          title="Normal vs Abnormal"
          description="Binary abuse posture across the loaded forensic data."
          option={donutOption(analytics?.normal_abnormal || [])}
          height={300}
        />
        <ChartPanel
          title="Abuse Trend"
          description="Per-minute request volume, abnormal events, and high-severity detections."
          option={trendOption(analytics?.trend || [])}
          height={300}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <ChartPanel
          title="Label Distribution"
          description="Multiclass API abuse families."
          option={barOption(analytics?.label_distribution || [])}
          height={430}
        />
        <ChartPanel
          title="Risk Score Histogram"
          description="Distribution of model/rule risk scores across predictions."
          option={histogramOption(analytics?.risk_histogram || [])}
          height={430}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <ChartPanel
          title="Endpoint x Abuse Heatmap"
          description="Which REST resources concentrate each abuse class."
          option={heatmapOption(analytics?.endpoint_label_heatmap || {})}
          height={420}
        />
        <ChartPanel
          title="Status Code x Abuse Heatmap"
          description="HTTP outcomes correlated with abuse categories."
          option={heatmapOption(analytics?.status_label_heatmap || {})}
          height={420}
        />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <ChartPanel title="Top Endpoints" option={barOption(analytics?.top_endpoints || [])} height={330} />
        <ChartPanel title="Top Source IPs" option={barOption(analytics?.top_source_ips || [])} height={330} />
        <ChartPanel title="Top Actors" option={barOption(analytics?.top_actors || [])} height={330} />
      </div>

      <section className="panel p-5">
        <h2 className="text-lg font-bold">Recent Detections</h2>
        <div className="mt-4">
          <DataTable columns={RECENT_COLUMNS} rows={recent || []} />
        </div>
      </section>
    </div>
  );
}
