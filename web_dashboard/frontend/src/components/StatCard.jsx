export function StatCard({ label, value, helper }) {
  return (
    <div className="panel p-5">
      <div className="text-xs font-semibold uppercase text-muted">{label}</div>
      <div className="mt-2 text-3xl font-bold tracking-normal">{value}</div>
      {helper ? <div className="mt-1 text-sm text-muted">{helper}</div> : null}
    </div>
  );
}
