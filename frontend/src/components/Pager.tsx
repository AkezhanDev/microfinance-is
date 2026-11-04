import { ChevronLeft, ChevronRight } from "lucide-react";
import { useTranslation } from "react-i18next";

import { Button } from "./Button";

export function Pager({ page, pages, count, onPage }: { page: number; pages: number; count: number; onPage: (page: number) => void }) {
  const { t } = useTranslation();
  if (pages <= 1) return count > 0 ? <p className="mt-2 text-xs text-slate-500">{t("common.total", { count })}</p> : null;
  return (
    <nav aria-label={t("common.pageOf", { page, pages })} className="mt-3 flex flex-wrap items-center justify-between gap-2">
      <p className="text-sm text-slate-600">
        {t("common.pageOf", { page, pages })} · {t("common.total", { count })}
      </p>
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)} icon={<ChevronLeft className="size-4" aria-hidden="true" />}>
          {t("common.previous")}
        </Button>
        <Button variant="secondary" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>
          {t("common.next")}
          <ChevronRight className="size-4" aria-hidden="true" />
        </Button>
      </div>
    </nav>
  );
}
