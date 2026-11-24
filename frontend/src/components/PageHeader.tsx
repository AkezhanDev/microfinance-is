import type { ReactNode } from "react";

/** The title band of a page: blue gradient with a pattern, title in capitals (from the design). */
export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: ReactNode; action?: ReactNode }) {
  return (
    <div className="hero tex mb-6 flex flex-wrap items-start justify-between gap-3 rounded-2xl px-6 py-7 text-snow">
      <div className="min-w-0">
        <h1 className="font-display text-3xl font-semibold uppercase tracking-wide [overflow-wrap:anywhere]">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-snow/85">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
