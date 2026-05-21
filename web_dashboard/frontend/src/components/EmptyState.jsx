export function EmptyState({ title = "No simulation data yet", description = "Run a simulation to generate live forensic analytics." }) {
  return (
    <div className="rounded-lg border border-dashed border-line bg-canvas p-6 text-sm text-muted">
      <div className="font-semibold text-ink">{title}</div>
      <div className="mt-1">{description}</div>
    </div>
  );
}
