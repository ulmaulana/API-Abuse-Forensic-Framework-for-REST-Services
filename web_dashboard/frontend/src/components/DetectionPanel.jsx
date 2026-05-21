import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { SeverityBadge } from "./SeverityBadge";

export function DetectionPanel({ result }) {
  if (!result) {
    return (
      <section className="panel p-6">
        <div className="text-sm text-muted">Run a simulation to see detection output.</div>
      </section>
    );
  }

  const Icon = result.is_abuse ? AlertTriangle : CheckCircle2;
  return (
    <section className="panel p-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
        <div className="flex items-start gap-3">
          <div
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-lg ${
              result.is_abuse ? "bg-coral/10 text-coral" : "bg-teal/10 text-teal"
            }`}
          >
            <Icon size={22} />
          </div>
          <div>
            <div className="text-sm font-semibold uppercase text-muted">Detection Result</div>
            <div className="mt-1 text-2xl font-bold">{result.label}</div>
          </div>
        </div>
        <SeverityBadge value={result.severity} />
      </div>

      <div className="mt-5 grid gap-4 md:grid-cols-3">
        <Metric label="Risk score" value={result.risk_score} />
        <Metric label="Confidence" value={result.model_confidence} />
        <Metric label="Class" value={result.is_abuse ? "abnormal" : "normal"} />
      </div>

      <div className="mt-5">
        <div className="text-sm font-bold">Forensic Evidence</div>
        <ul className="mt-3 space-y-2">
          {(result.evidence || []).map((item) => (
            <li key={item} className="rounded-md border border-line bg-canvas px-3 py-2 text-sm">
              {item}
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-5 rounded-md border border-teal/20 bg-teal/5 p-4 text-sm">
        <div className="font-bold text-teal">Recommended action</div>
        <div className="mt-1 text-ink">{result.recommended_action}</div>
      </div>
    </section>
  );
}

function Metric({ label, value }) {
  return (
    <div className="rounded-md border border-line bg-white p-4">
      <div className="text-xs font-semibold uppercase text-muted">{label}</div>
      <div className="mt-1 text-lg font-bold">{value}</div>
    </div>
  );
}

