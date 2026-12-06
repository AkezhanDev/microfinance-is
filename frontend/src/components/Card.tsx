import type { ReactNode } from "react";

import { cn } from "../lib/cn";

/** A white box with a border and a soft shadow. The header wraps on a small screen (long titles in RU and KK). */
export function Card({ title, action, children, className, region }: { title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string; region?: string }) {
  return (
    <section aria-label={region} className={cn("min-w-0 rounded-2xl border border-slate-200 bg-white p-5 shadow-card", className)}>
      {(title || action) && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-x-3 gap-y-2">
          {title && <h2 className="min-w-0 text-lg font-bold text-slate-900 [overflow-wrap:anywhere]">{title}</h2>}
          {action && <div className="flex min-w-0 flex-wrap items-center gap-2">{action}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

/** A big number with a caption. Give money as `withUnit(...)`, so "KZT" never goes to a line of its own. */
export function Stat({ value, label }: { value: ReactNode; label: string }) {
  return (
    <div role="group" aria-label={label} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
      <div className="whitespace-nowrap text-lg font-semibold tabular-nums text-slate-900 sm:text-xl xl:text-2xl">{value}</div>  {/* a number never breaks in the middle */}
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

/** Money in a card or a detail row: "378 238 KZT". The number and "KZT" never break apart. */
export function Money({ value, unit }: { value: string; unit: string }) {
  return <span className="whitespace-nowrap tabular-nums">{value} {unit}</span>;
}
