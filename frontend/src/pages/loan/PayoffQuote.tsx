import { useTranslation } from "react-i18next";

import type { Payoff } from "../../api/types";
import { cn } from "../../lib/cn";
import { formatMoney2 } from "../../lib/format";

/** The early payoff quote: already due + future principal + fee = to pay now. Same order on every page (UI_GLOSSARY). */
export function PayoffQuote({ quote, className }: { quote: Payoff; className?: string }) {
  const { t } = useTranslation();
  const kzt = (value: string) => <span className="whitespace-nowrap tabular-nums">{formatMoney2(value)} {t("common.kzt")}</span>;
  const rows: Array<[string, string]> = [
    [t("loan.earlyDueNow"), quote.due_now_kzt],
    [t("loan.earlyFuture"), quote.future_principal_kzt],
    [t("loan.earlyFee"), quote.fee_kzt],
  ];
  return (
    <dl className={cn("mb-3 space-y-1 text-sm", className)} data-testid="payoff-quote">
      {rows.map(([label, value]) => (
        <div key={label} className="flex justify-between gap-3"><dt>{label}</dt><dd>{kzt(value)}</dd></div>
      ))}
      <div className="flex justify-between gap-3 text-slate-600"><dt>{t("loan.earlySaved")}</dt><dd>{kzt(quote.saved_interest_kzt)}</dd></div>
      <div className="flex justify-between gap-3 border-t border-slate-200 pt-1 font-semibold"><dt>{t("loan.earlyTotal")}</dt><dd>{kzt(quote.total_kzt)}</dd></div>
    </dl>
  );
}
