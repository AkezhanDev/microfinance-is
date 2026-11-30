import type { ReactNode } from "react";

import { cn } from "../lib/cn";

export function Card({ title, action, children, className, region }: { title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string; region?: string }) {
  return (
    <section aria-label={region} className={cn("min-w-0 rounded-2xl border border-slate-200 bg-white p-5 shadow-[var(--shadow-card)]", className)}>
      {(title || action) && (
        <div className="mb-3 flex items-center justify-between gap-3">
          {title && <h2 className="text-lg font-bold text-slate-900">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

/** A big number with a caption. */
export function Stat({ value, label }: { value: ReactNode; label: string }) {
  return (
    <div role="group" aria-label={label} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-[var(--shadow-card)]">
      <div className="text-2xl font-semibold tabular-nums text-slate-900">{value}</div>
      <div className="mt-1 text-sm text-slate-600">{label}</div>
    </div>
  );
}

/** Label + value rows. */
export function Facts({ rows }: { rows: Array<[string, ReactNode]> }) {
  return (
    <dl className="grid grid-cols-[minmax(0,40%)_1fr] gap-x-3 gap-y-2 text-sm">
      {rows.map(([label, value]) => (
        <div key={label} className="contents">
          <dt className="text-slate-500">{label}</dt>
          <dd className="font-medium text-slate-900 break-words">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
