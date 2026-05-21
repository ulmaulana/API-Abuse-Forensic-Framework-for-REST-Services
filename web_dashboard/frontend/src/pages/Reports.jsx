import { FileText, Image, RefreshCw } from "lucide-react";
import { useState } from "react";
import { api } from "../api/client";

export function Reports({ reports, selectedReport, onSelectReport, onRefresh }) {
  const [filter, setFilter] = useState("");
  const filtered = (reports || []).filter((report) => report.name.toLowerCase().includes(filter.toLowerCase()));
  return (
    <div className="grid gap-6 xl:grid-cols-[360px_1fr]">
      <section className="panel p-5">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-lg font-bold">Reports</h2>
          <button className="btn-secondary h-9 px-3" type="button" onClick={onRefresh}>
            <RefreshCw size={16} />
          </button>
        </div>
        <input className="input mt-4 w-full" value={filter} onChange={(event) => setFilter(event.target.value)} placeholder="Filter reports" />
        <div className="mt-4 space-y-2">
          {filtered.map((report) => {
            const Icon = report.type === "png" ? Image : FileText;
            return (
              <button
                key={report.name}
                className={`flex w-full items-center gap-3 rounded-md border px-3 py-3 text-left text-sm transition ${
                  selectedReport?.name === report.name
                    ? "border-teal bg-teal/5 text-teal"
                    : "border-line bg-white text-ink hover:bg-canvas"
                }`}
                type="button"
                onClick={() => onSelectReport(report)}
              >
                <Icon size={17} />
                <span className="min-w-0 flex-1 truncate">{report.name}</span>
                <span className="text-xs text-muted">{report.type}</span>
              </button>
            );
          })}
        </div>
      </section>

      <section className="panel min-h-[520px] p-5">
        {selectedReport ? <ReportPreview report={selectedReport} /> : <EmptyState />}
      </section>
    </div>
  );
}

function ReportPreview({ report }) {
  if (report.type === "png") {
    return (
      <>
        <ReportHeader report={report} />
        <div className="mt-5 overflow-auto rounded-lg border border-line bg-canvas p-4">
          <img className="mx-auto max-h-[720px] max-w-full" alt={report.name} src={`${api.baseUrl}${report.image_url}`} />
        </div>
      </>
    );
  }
  return (
    <>
      <ReportHeader report={report} />
      <article className="report-body mt-5 max-h-[760px] overflow-auto rounded-lg border border-line bg-white p-5">
        {renderMarkdown(report.content || "")}
      </article>
    </>
  );
}

function ReportHeader({ report }) {
  return (
    <div className="flex flex-col gap-1 border-b border-line pb-4">
      <h2 className="text-lg font-bold">{report.name}</h2>
      <div className="text-sm text-muted">Local report artifact from the reports directory.</div>
    </div>
  );
}

function EmptyState() {
  return <div className="flex min-h-[420px] items-center justify-center text-sm text-muted">Select a report to preview its contents.</div>;
}

function renderMarkdown(content) {
  return content.split(/\n/).map((line, index) => {
    if (line.startsWith("# ")) return <h1 key={index}>{line.slice(2)}</h1>;
    if (line.startsWith("## ")) return <h2 key={index}>{line.slice(3)}</h2>;
    if (line.startsWith("### ")) return <h3 key={index}>{line.slice(4)}</h3>;
    if (line.startsWith("- ")) return <li key={index}>{line.slice(2)}</li>;
    if (line.trim() === "") return <br key={index} />;
    if (line.startsWith("```")) return null;
    return <p key={index}>{line}</p>;
  });
}
