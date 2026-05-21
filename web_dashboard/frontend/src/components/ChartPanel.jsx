import { EChart } from "./EChart";

export function ChartPanel({ title, description, option, height = 320, actions }) {
  return (
    <section className="panel p-5">
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <h2 className="text-base font-bold">{title}</h2>
          {description ? <p className="mt-1 text-sm text-muted">{description}</p> : null}
        </div>
        {actions}
      </div>
      <EChart option={option} height={height} />
    </section>
  );
}
