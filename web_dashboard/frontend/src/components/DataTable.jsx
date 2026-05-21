import { SeverityBadge } from "./SeverityBadge";

export function DataTable({ columns, rows, emptyText = "No rows available.", onRowClick }) {
  if (!rows?.length) {
    return <div className="rounded-md border border-dashed border-line p-6 text-sm text-muted">{emptyText}</div>;
  }

  return (
    <div className="overflow-hidden rounded-lg border border-line">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-line text-left text-sm">
          <thead className="bg-canvas text-xs uppercase text-muted">
            <tr>
              {columns.map((column) => (
                <th key={column.key} className="px-4 py-3 font-semibold">
                  {column.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-line bg-white">
            {rows.map((row, index) => (
              <tr
                key={`${row.request_id || row.timestamp || "row"}-${index}`}
                className={`hover:bg-canvas/70 ${onRowClick ? "cursor-pointer" : ""}`}
                onClick={() => onRowClick?.(row)}
              >
                {columns.map((column) => {
                  const value = row[column.key];
                  return (
                    <td key={column.key} className="max-w-[280px] px-4 py-3 align-top">
                      {column.type === "severity" ? (
                        <SeverityBadge value={value} />
                      ) : (
                        <span className="block truncate" title={stringify(value)}>
                          {stringify(value)}
                        </span>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function stringify(value) {
  if (value === null || value === undefined || value === "") return "-";
  if (typeof value === "number") return Number.isInteger(value) ? String(value) : value.toFixed(4);
  return String(value);
}
