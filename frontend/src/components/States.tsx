// Loading, error and empty states. QueryBoundary puts them around any query.
import type { UseQueryResult } from "@tanstack/react-query";
import { AlertTriangle, Inbox } from "lucide-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { ApiError } from "../api/client";
import { cn } from "../lib/cn";
import { Button } from "./Button";
import { ForbiddenView, NotFoundView } from "./ErrorViews";

/** Grey bars where the content will be (no spinner). The words are for screen readers and for the tests. */
export function Skeleton({ lines = 3, className }: { lines?: number; className?: string }) {
  return (
    <div aria-hidden="true" className={cn("space-y-3", className)}>
      {Array.from({ length: lines }, (_, i) => (
        <div key={i} className={cn("h-4 animate-pulse rounded bg-slate-200", i === lines - 1 ? "w-2/3" : "w-full")} />
      ))}
    </div>
  );
}

export function Loading() {
  const { t } = useTranslation();
  return (
    <div role="status" className="py-8">
      <span className="sr-only">{t("common.loading")}</span>
      <Skeleton lines={4} />
    </div>
  );
}

export function ErrorBox({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useTranslation();
  const text = error instanceof ApiError && error.message !== "" ? error.message : t("error.loadFailed");
  return (
    <div role="alert" className="flex flex-col items-center gap-3 rounded-2xl border border-red-200 bg-red-50 p-6 text-center text-sm text-red-900">
      <AlertTriangle className="size-6" aria-hidden="true" />
      <p>{text}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          {t("common.retry")}
        </Button>
      )}
    </div>
  );
}

/** Nothing here yet: a title, at most one line, at most one action. */
export function Empty({ text, hint, action }: { text: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-2xl border border-dashed border-slate-300 p-8 text-center">
      <Inbox className="size-6 text-slate-400" aria-hidden="true" />
      <p className="text-base font-medium text-slate-800">{text}</p>
      {hint && <p className="text-sm text-slate-600">{hint}</p>}
      {action}
    </div>
  );
}

/** Shows loading, 403, 404 or an error with a retry button. Otherwise it shows the data. */
export function QueryBoundary<T>({ query, children }: { query: UseQueryResult<T>; children: (data: T) => ReactNode }) {
  if (query.isPending) return <Loading />;
  if (query.isError) {
    const error = query.error;
    if (error instanceof ApiError && error.status === 403) return <ForbiddenView />;
    if (error instanceof ApiError && error.status === 404) return <NotFoundView />;
    return <ErrorBox error={error} onRetry={() => void query.refetch()} />;
  }
  return <>{children(query.data)}</>;
}
