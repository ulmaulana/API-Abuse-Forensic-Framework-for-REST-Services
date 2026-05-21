export function DetailGrid({ title, rows }) {
  const midpoint = Math.ceil(rows.length / 2);
  const columns = [rows.slice(0, midpoint), rows.slice(midpoint)];

  return (
    <section className="panel p-5 lg:p-6">
      <h3 className="text-lg font-bold">{title}</h3>
      <div className="mt-5 grid gap-x-12 gap-y-3 md:grid-cols-2">
        {columns.map((column, index) => (
          <div key={`${title}-${index}`} className="grid min-w-0 gap-3">
            {column.map((row) => (
              <div key={row.label} className="grid min-w-0 grid-cols-[minmax(96px,170px)_minmax(0,1fr)] gap-4 text-sm sm:text-base">
                <div className="text-muted">{row.label}</div>
                <div className="min-w-0 break-words font-semibold text-ink">{formatValue(row.value)}</div>
              </div>
            ))}
          </div>
        ))}
      </div>
    </section>
  );
}

function formatValue(value) {
  if (value === null || value === undefined || value === "") return "-";
  if (typeof value === "boolean") return value ? "true" : "false";
  return String(value);
}
