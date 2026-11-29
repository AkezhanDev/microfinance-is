import { AlertTriangle } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { usePayIntent } from "../../api/hooks";
import type { LoanDetail, PaymentIntent } from "../../api/types";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { DueNote } from "../../components/DueNote";
import { formatDate, formatMoney2 } from "../../lib/format";
import { PayoffHowTo } from "./PayoffHowTo";

/** What the client can do on its own loan: see the next payment, pay it, or close the loan early. */
export function LoanClientActions({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const intent = usePayIntent(loan.id);
  const next = loan.next_payment;
  const quote = loan.payoff;
  if (loan.status !== "disbursed") return null;

  async function go(kind: PaymentIntent["kind"]) {
    try {
      const made = await intent.mutateAsync(kind);
      navigate(`/mock-bank/${made.code}`);
    } catch {
      /* the error is shown as a toast */
    }
  }

  const overdue = next && Number(next.overdue_kzt) > 0;
  return (
    <>
      <Card className="mt-4" title={t("portal.nextPayment")}>
        {next ? (
          <>
            {next.next && (
              <p className="text-sm">
                {t("portal.nextPaymentLine", { number: next.next.number, date: formatDate(next.next.due_date) })}:{" "}
                <b>{formatMoney2(next.next.amount_kzt)} {t("common.kzt")}</b>
              </p>
            )}
            <DueNote days={loan.days_to_next_payment} className="mt-1" />
            {overdue && (
              <p className="mt-1 flex items-center gap-1.5 text-sm font-semibold text-red-800">
                <AlertTriangle className="size-4 shrink-0" aria-hidden="true" />
                {t("portal.overdueNotice", { amount: formatMoney2(next.overdue_kzt) })}
              </p>
            )}
          </>
        ) : (
          <p className="text-sm text-slate-600">{t("portal.nothingToPay")}</p>
        )}
      </Card>

      {(loan.can_pay_online || loan.can_close_online) && (
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {loan.can_pay_online && next && (
            <Card title={t("portal.payTitle")}>
              <p className="mb-2 text-sm text-slate-700">{t("portal.payHelp")}</p>
              <p className="mb-3 text-sm text-slate-700">{t("portal.payWhat")}</p>
              <p className="mb-3 text-sm">{t("portal.payAmount")}: <b>{formatMoney2(next.total_kzt)} {t("common.kzt")}</b></p>
              <Button loading={intent.isPending} onClick={() => void go("installment")}>{t("portal.payButton")}</Button>
            </Card>
          )}
          {loan.can_close_online && quote && (
            <Card title={t("portal.closeTitle")}>
              <p className="mb-3 text-sm text-slate-700">{t("portal.closeHelp")}</p>
              <dl className="mb-3 space-y-1 text-sm">
                <div className="flex justify-between gap-3"><dt>{t("loan.earlyDueNow")}</dt><dd>{formatMoney2(quote.due_now_kzt)}</dd></div>
                <div className="flex justify-between gap-3"><dt>{t("loan.earlyFuture")}</dt><dd>{formatMoney2(quote.future_principal_kzt)}</dd></div>
                <div className="flex justify-between gap-3"><dt>{t("loan.earlyFee")}</dt><dd>{formatMoney2(quote.fee_kzt)}</dd></div>
                <div className="flex justify-between gap-3 text-slate-600"><dt>{t("loan.earlySaved")}</dt><dd>{formatMoney2(quote.saved_interest_kzt)}</dd></div>
                <div className="flex justify-between gap-3 border-t border-slate-200 pt-1 font-semibold"><dt>{t("loan.earlyTotal")}</dt><dd>{formatMoney2(quote.total_kzt)}</dd></div>
              </dl>
              <p className="mb-3 rounded-md bg-slate-100 p-2 text-sm font-medium text-slate-800">{t("portal.quoteNote")}</p>
              <PayoffHowTo />
              <Button variant="secondary" loading={intent.isPending} onClick={() => void go("early_close")}>{t("portal.closeButton")}</Button>
            </Card>
          )}
        </div>
      )}
      {(loan.can_pay_online || loan.can_close_online) && <p className="mt-2 text-xs text-slate-600">{t("portal.demoNote")}</p>}
    </>
  );
}
