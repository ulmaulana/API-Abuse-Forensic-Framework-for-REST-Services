const STYLES = {
  critical: "bg-red-100 text-red-800 border-red-200",
  high: "bg-coral/10 text-coral border-coral/20",
  medium: "bg-amber/10 text-amber border-amber/20",
  low: "bg-blue/10 text-blue border-blue/20",
  informational: "bg-slate-100 text-slate-700 border-slate-200",
};

export function SeverityBadge({ value }) {
  const normalized = String(value || "informational").toLowerCase();
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-1 text-xs font-semibold ${
        STYLES[normalized] || STYLES.informational
      }`}
    >
      {normalized}
    </span>
  );
}

