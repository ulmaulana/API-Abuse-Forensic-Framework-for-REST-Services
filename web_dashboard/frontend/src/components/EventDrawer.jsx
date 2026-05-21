import { X } from "lucide-react";
import { DetailGrid } from "./DetailGrid";
import { SeverityBadge } from "./SeverityBadge";

export function EventDrawer({ event, caseRecord, onClose, onSaveCase }) {
  if (!event) return null;
  const label = event.predicted_label || event.label;
  const severity = event.predicted_severity || event.severity;
  const evidence = parseEvidence(event.evidence);

  return (
    <div className="fixed inset-0 z-40 bg-ink/30">
      <aside className="absolute right-0 top-0 h-full w-full max-w-3xl overflow-y-auto border-l border-line bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="text-xs font-semibold uppercase text-muted">Investigation Event</div>
            <h2 className="mt-1 text-xl font-bold">{label || "unknown"}</h2>
            <div className="mt-2 flex items-center gap-3 text-sm text-muted">
              <SeverityBadge value={severity} />
              <span>Risk {format(event.risk_score)}</span>
              <span>Confidence {format(event.model_confidence)}</span>
            </div>
          </div>
          <button className="btn-secondary h-9 px-3" type="button" onClick={onClose}>
            <X size={16} />
          </button>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <DetailGrid
            title="Access Log"
            rows={[
              { label: "Timestamp", value: event.timestamp },
              { label: "Source IP", value: event.simulated_source_ip || event.source_ip },
              { label: "User-Agent", value: event.user_agent },
              { label: "Method", value: event.http_method },
              { label: "Endpoint", value: event.endpoint_template },
              { label: "Status", value: event.status_code },
            ]}
          />
          <DetailGrid
            title="JWT Claim"
            rows={[
              { label: "Subject", value: event.jwt_sub },
              { label: "Role", value: event.jwt_role || event.actual_role },
              { label: "JTI", value: event.jwt_jti ? "present" : "missing" },
              { label: "Valid", value: event.jwt_valid },
              { label: "Error", value: event.jwt_error_reason },
              { label: "Expected Role", value: event.expected_role },
            ]}
          />
          <DetailGrid
            title="Request Sequence"
            rows={[
              { label: "Index", value: event.sequence_index },
              { label: "Previous", value: event.previous_endpoint },
              { label: "Current", value: event.endpoint_template },
              { label: "Next", value: event.next_endpoint },
              { label: "Rate/min", value: event.request_rate_per_minute },
              { label: "Pattern", value: event.sequence_pattern },
            ]}
          />
          <section className="rounded-lg border border-line bg-canvas p-4">
            <h3 className="text-sm font-bold">Evidence</h3>
            <ul className="mt-3 space-y-2 text-sm text-ink">
              {(evidence.length ? evidence : ["No evidence text recorded for this event."]).map((item) => (
                <li key={item} className="rounded-md bg-white px-3 py-2">
                  {item}
                </li>
              ))}
            </ul>
            <div className="mt-4 text-sm text-muted">{event.predicted_recommended_action || event.recommended_action}</div>
          </section>
        </div>

        <CaseForm event={event} caseRecord={caseRecord} onSaveCase={onSaveCase} />
      </aside>
    </div>
  );
}

function CaseForm({ event, caseRecord, onSaveCase }) {
  const status = caseRecord?.status || "open";
  const note = caseRecord?.analyst_note || "";
  return (
    <form
      className="mt-6 rounded-lg border border-line bg-white p-4"
      onSubmit={(submitEvent) => {
        submitEvent.preventDefault();
        const data = new FormData(submitEvent.currentTarget);
        onSaveCase({
          event,
          status: data.get("status"),
          analyst_note: data.get("analyst_note"),
          label: event.predicted_label || event.label,
          severity: event.predicted_severity || event.severity,
          risk_score: event.risk_score,
        });
      }}
    >
      <h3 className="text-sm font-bold">Case Review</h3>
      <div className="mt-3 grid gap-3 md:grid-cols-[220px_1fr_auto] md:items-end">
        <label>
          <span className="field-label">Status</span>
          <select className="input mt-1 w-full" name="status" defaultValue={status}>
            <option value="open">open</option>
            <option value="reviewed">reviewed</option>
            <option value="false_positive">false_positive</option>
            <option value="escalated">escalated</option>
          </select>
        </label>
        <label>
          <span className="field-label">Analyst note</span>
          <input className="input mt-1 w-full" name="analyst_note" defaultValue={note} placeholder="Short local review note" />
        </label>
        <button className="btn-primary" type="submit">
          Save Case
        </button>
      </div>
    </form>
  );
}

function parseEvidence(value) {
  if (!value) return [];
  if (Array.isArray(value)) return value.map(String);
  const text = String(value);
  try {
    const parsed = JSON.parse(text.replaceAll("'", '"'));
    return Array.isArray(parsed) ? parsed.map(String) : [text];
  } catch {
    return text
      .replace(/^\[|\]$/g, "")
      .split(/',\s*'|;\s*/)
      .map((item) => item.replace(/^'|'$/g, "").trim())
      .filter(Boolean);
  }
}

function format(value) {
  if (value === null || value === undefined || value === "") return "-";
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(4) : String(value);
}
