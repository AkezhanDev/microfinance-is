import { AlertTriangle } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";

import { usePayIntent } from "../../api/hooks";
import type { LoanDetail, PaymentIntent } from "../../api/types";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { DueNote } from "../../components/DueNote";
import { formatDate, formatMoney2 } from "../../lib/format";
import { InfoTip } from "../../components/InfoTip";
import { PayoffHowTo } from "./PayoffHowTo";
import { PayoffQuote } from "./PayoffQuote";

/** What the client can do on its own loan: see the next payment, pay it, or close the loan early. */
export function LoanClientActions({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const intent = usePayIntent(loan.id);
  const [clicked, setClicked] = useState<PaymentIntent["kind"] | null>(null); // only the pressed button spins
  const next = loan.next_payment;
  const quote = loan.payoff;
  if (loan.status !== "disbursed") return null;

  async function go(kind: PaymentIntent["kind"]) {
    setClicked(kind);
    try {
      const made = await intent.mutateAsync(kind);
      navigate(`/mock-bank/${made.code}`);
    } catch {
      setClicked(null); // the error is shown as a toast
    }
  }
  const spin = (kind: PaymentIntent["kind"]) => intent.isPending && clicked === kind;

  const overdue = next && Number(next.overdue_kzt) > 0;
  return (
    <>
      <Card className="mt-4" title={t("portal.nextPayment")}>
        {next ? (
          <>
            {next.next && (
              <p className="text-sm">
                {t("portal.nextPaymentLine", { number: next.next.number, date: formatDate(next.next.due_date) })}:{" "}
                <b className="whitespace-nowrap">{formatMoney2(next.next.amount_kzt)} {t("common.kzt")}</b>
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
            <Card title={t("portal.payTitle")} action={<InfoTip text={`${t("portal.payHelp")} ${t("portal.payWhat")}`} />}>
              <p className="mb-3 text-sm">{t("portal.payAmount")}: <b className="whitespace-nowrap">{formatMoney2(next.total_kzt)} {t("common.kzt")}</b></p>
              <Button loading={spin("installment")} disabled={intent.isPending} onClick={() => void go("installment")}>{t("portal.payButton")}</Button>
            </Card>
          )}
          {loan.can_close_online && quote && (
            <Card title={t("portal.closeTitle")} action={<InfoTip text={`${t("portal.quoteNote")}. ${t("portal.closeHelp")}`} />}>
              <PayoffQuote quote={quote} />
              <PayoffHowTo />
              <Button variant="secondary" loading={spin("early_close")} disabled={intent.isPending} onClick={() => void go("early_close")}>{t("portal.closeButton")}</Button>
            </Card>
          )}
        </div>
      )}
    </>
  );
}
