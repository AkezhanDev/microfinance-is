import { useTranslation } from "react-i18next";

import type { PrincipalProgress } from "../../api/types";
import { formatMoney } from "../../lib/format";

/** How much of the principal is paid. A bar (SVG) and the same numbers as text. The server sends the numbers. */
export function ProgressChart({ principal }: { principal: PrincipalProgress }) {
  const { t } = useTranslation();
  const total = Number(principal.total_kzt);
  const paid = Number(principal.paid_kzt);
  const percent = total > 0 ? Math.round((paid / total) * 100) : 0;
  const label = t("charts.progressLabel", { paid: formatMoney(principal.paid_kzt), total: formatMoney(principal.total_kzt), percent });
  return (
    <figure data-testid="progress-chart" aria-label={t("charts.progressTitle")}>
      <svg viewBox="0 0 600 28" className="h-7 w-full" role="img" aria-label={label}>
        <title>{label}</title>
        <rect x="0" y="2" width="600" height="24" rx="6" className="fill-slate-200" />
        <rect x="0" y="2" width={(600 * percent) / 100} height="24" rx="6" className="fill-teal-700" />
      </svg>
      <figcaption>
        <dl className="mt-2 grid grid-cols-[1fr_auto] gap-x-4 gap-y-1 text-sm">
          <dt className="flex items-center gap-2"><span className="size-3 rounded-sm bg-teal-700" aria-hidden="true" />{t("charts.paidPrincipal")}</dt>
          <dd className="text-right font-medium tabular-nums">{formatMoney(principal.paid_kzt)} {t("common.kzt")} · {percent}%</dd>
          <dt className="flex items-center gap-2"><span className="size-3 rounded-sm border border-slate-500 bg-slate-200" aria-hidden="true" />{t("charts.leftPrincipal")}</dt>
          <dd className="text-right font-medium tabular-nums">{formatMoney(principal.left_kzt)} {t("common.kzt")}</dd>
        </dl>
      </figcaption>
    </figure>
  );
}
