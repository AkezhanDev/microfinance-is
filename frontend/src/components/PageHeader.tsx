import type { ReactNode } from "react";

import { InfoTip } from "./InfoTip";

/** The top of a page: a title and at most one short line. Anything longer goes into `tip` (a "?"). */
export function PageHeader({ title, badge, subtitle, tip, action }: { title: string; badge?: ReactNode; subtitle?: ReactNode; tip?: string; action?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <h1 className="flex flex-wrap items-center gap-x-2 gap-y-1 text-2xl font-semibold text-slate-900 [overflow-wrap:anywhere]">
          {title}
          {badge}
          {tip && <InfoTip text={tip} />}
        </h1>
        {subtitle && <p className="mt-1 text-base text-slate-600">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
