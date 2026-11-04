// Loading, error and empty states. QueryBoundary puts them around any query.
import type { UseQueryResult } from "@tanstack/react-query";
import { AlertTriangle, Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { ApiError } from "../api/client";
import { Button } from "./Button";
import { ForbiddenView, NotFoundView } from "./ErrorViews";

export function Loading() {
  const { t } = useTranslation();
  return (
    <div role="status" className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
      <Loader2 className="size-5 animate-spin" aria-hidden="true" />
      {t("common.loading")}
    </div>
  );
}

export function ErrorBox({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useTranslation();
  const text = error instanceof ApiError && error.message !== "" ? error.message : t("error.loadFailed");
  return (
    <div role="alert" className="flex flex-col items-center gap-3 rounded-lg border border-red-200 bg-red-50 p-6 text-center text-sm text-red-900">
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

export function Empty({ text }: { text: string }) {
  return <p className="rounded-lg border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">{text}</p>;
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
