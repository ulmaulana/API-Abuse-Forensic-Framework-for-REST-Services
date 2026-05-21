import { Database, ShieldCheck } from "lucide-react";
import { NAV_ITEMS } from "../data/navigation";

export function Shell({ activePage, onNavigate, health, children }) {
  return (
    <div className="min-h-screen bg-canvas text-ink">
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-72 border-r border-line bg-white px-5 py-6 lg:block">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-teal text-white">
            <ShieldCheck size={22} />
          </div>
          <div>
            <div className="text-sm font-bold">API Abuse Forensics</div>
            <div className="text-xs text-muted">REST monitoring dashboard</div>
          </div>
        </div>

        <nav className="mt-8 max-h-[calc(100vh-260px)] space-y-1 overflow-y-auto pr-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                className={`flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-sm font-semibold transition ${
                  active
                    ? "bg-teal text-white"
                    : "text-muted hover:bg-canvas hover:text-ink"
                }`}
                onClick={() => onNavigate(item.id)}
                type="button"
              >
                <Icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="absolute bottom-6 left-5 right-5 rounded-lg border border-line bg-canvas p-4">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-muted">
            <Database size={15} />
            Local Engine
          </div>
          <div className="mt-2 text-sm font-semibold">
            {health === "ok" ? "Backend connected" : "Backend offline"}
          </div>
          <div className="mt-1 text-xs text-muted">
            Uses local dataset, reports, and model files.
          </div>
        </div>
      </aside>

      <main className="lg:pl-72">
        <header className="border-b border-line bg-white px-4 py-3 lg:px-8">
          <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
            <div>
              <h1 className="text-xl font-bold md:text-2xl">
                REST API Abuse Detection Dashboard
              </h1>
              <p className="text-sm text-muted">
                Access log, JWT claim, and request sequence correlation.
              </p>
            </div>
            <select
              className="input lg:hidden"
              value={activePage}
              onChange={(event) => onNavigate(event.target.value)}
            >
              {NAV_ITEMS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>
        </header>
        <div className="px-4 py-6 lg:px-8">{children}</div>
      </main>
    </div>
  );
}
