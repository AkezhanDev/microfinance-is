import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useMyTrust } from "../api/hooks";
import type { ClientLoanCard } from "../api/types";
import { StatusBadge } from "../components/Badge";
import { DueNote } from "../components/DueNote";
import { TrustCard } from "../components/TrustCard";
import { formatDate, formatMoney, formatMoney2, sumMoney } from "../lib/format";
import { productName } from "../lib/labels";
import { stateShortKey } from "../lib/loanState";


/** The progress bar: how much of the loan is paid. The number comes from the server. */
function Progress({ percent }: { percent: number }) {
  const { t } = useTranslation();
  return (
    <div className="mt-3">
      <div
        role="progressbar" aria-label={t("portal.progressLabel")} aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent}
        className="h-2 overflow-hidden rounded-full bg-slate-200"
      >
        <div className="h-full bg-teal-700" style={{ width: `${percent}%` }} />
      </div>
      <p className="mt-1 text-xs text-slate-600">{t("portal.paidShare", { percent })}</p>
    </div>
  );
}

/** The whole card is one link to the loan page (keyboard focus and a visible focus ring come with the link). */
function LoanCard({ loan }: { loan: ClientLoanCard }) {
  const { t } = useTranslation();
  const next = loan.next_payment?.next;
  const overdue = loan.overdue_amount !== null && Number(loan.overdue_amount) > 0;
  return (
    <Link
      to={`/loans/${loan.id}`}
      data-testid="loan-card"
      className="block rounded-2xl border border-slate-200 bg-white p-4 shadow-card hover:border-slate-400"
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold text-teal-800">{t("loan.number")} #{loan.id} · {productName(t, loan.product)}</span>
        <StatusBadge status={loan.status} />
      </div>
      <p className="mt-2 text-sm text-slate-700">
        <span className="whitespace-nowrap">{formatMoney(loan.amount_kzt)} {t("common.kzt")}</span> · {t("common.monthsN", { count: loan.term_months })}
        {loan.balance !== null && <> · {t("dashboard.balance")}: <b className="whitespace-nowrap">{formatMoney(loan.balance)} {t("common.kzt")}</b></>}
      </p>
      {stateShortKey(loan.status) && (
        <p className="mt-2 text-sm font-medium text-slate-800" data-testid="loan-card-state">
          {t(stateShortKey(loan.status) as string, { have: loan.review_progress?.have ?? 0, need: loan.review_progress?.need ?? 1 })}
        </p>
      )}
      {(loan.status === "disbursed" || loan.status === "closed") && <Progress percent={loan.paid_percent} />}
      {next && (
        <p className="mt-2 text-sm">
          {t("portal.nextPayment")}: <b className="whitespace-nowrap">{formatMoney(next.amount_kzt)} {t("common.kzt")}</b> · {t("portal.dueOn", { date: formatDate(next.due_date) })}
        </p>
      )}
      <DueNote days={loan.days_to_next_payment} className="mt-2" />
      {overdue && (
        <p className="mt-2 flex items-center gap-1.5 text-sm font-semibold text-red-800">
          <AlertTriangle className="size-4 shrink-0" aria-hidden="true" />
          {t("portal.overdueNotice", { amount: formatMoney(loan.overdue_amount) })}
        </p>
      )}
    </Link>
  );
}

/** The three questions of a borrower, answered in plain words before anything else. */
function Summary({ loans }: { loans: ClientLoanCard[] }) {
  const { t } = useTranslation();
  const active = loans.filter((l) => l.status === "disbursed");
  if (active.length === 0) return null;
  const owed = sumMoney(active.map((l) => l.balance));
  const late = sumMoney(active.map((l) => l.overdue_amount));
  const isLate = Number(late) > 0;
  const dated = active.filter((l) => l.next_payment?.next);
  const first = dated.sort((a, b) => (a.next_payment?.next?.due_date ?? "").localeCompare(b.next_payment?.next?.due_date ?? ""))[0];
  const next = first?.next_payment?.next;
  return (
    <section aria-label={t("portal.summaryTitle")} data-testid="client-summary" className="mb-4 grid gap-3 md:grid-cols-3">
      <div role="group" aria-label={t("portal.owedTitle")} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
        <h2 className="text-sm font-medium text-slate-700">{t("portal.owedTitle")}</h2>
        <p className="mt-1 text-xl font-semibold whitespace-nowrap tabular-nums text-slate-900 xl:text-2xl">{formatMoney2(owed)} {t("common.kzt")}</p>
      </div>
      <div role="group" aria-label={t("portal.nextTitle")} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
        <h2 className="text-sm font-medium text-slate-700">{t("portal.nextTitle")}</h2>
        {next ? (
          <>
            <p className="mt-1 text-xl font-semibold whitespace-nowrap tabular-nums text-slate-900 xl:text-2xl">{formatMoney2(next.amount_kzt)} {t("common.kzt")}</p>
            <p className="mt-1 text-xs text-slate-600">{t("portal.dueOn", { date: formatDate(next.due_date) })}</p>
            <DueNote days={first.days_to_next_payment} className="mt-1" />
          </>
        ) : (
          <p className="mt-1 text-sm text-slate-700">{t("portal.nextNone")}</p>
        )}
      </div>
      <div role="group" aria-label={t("portal.lateTitle")} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
        <h2 className="text-sm font-medium text-slate-700">{t("portal.lateTitle")}</h2>
        {isLate ? (
          <p className="mt-1 flex items-start gap-1.5 text-sm font-semibold text-red-800">
            <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            {t("portal.lateYes", { amount: formatMoney2(late) })}
          </p>
        ) : (
          <p className="mt-1 flex items-start gap-1.5 text-sm font-medium text-emerald-800">
            <CheckCircle2 className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            {t("portal.lateNo")}
          </p>
        )}
      </div>
    </section>
  );
}

export function ClientDashboard({ loans }: { loans: ClientLoanCard[] }) {
  const { t } = useTranslation();
  const trust = useMyTrust(0);
  return (
    <>
    <Summary loans={loans} />
    <div className="mb-5 grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <div>
        <h2 className="mb-2 text-lg font-semibold">{t("dashboard.myLoans")}</h2>
        {loans.length === 0 && (
          <div className="rounded-2xl border border-dashed border-slate-300 p-4 text-sm text-slate-700" data-testid="no-loans">
            <p className="font-medium">{t("dashboard.noLoans")}</p>
            <p className="mt-1 text-slate-600">{t("portal.noLoansHelp")}</p>
          </div>
        )}
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
          {loans.map((loan) => <LoanCard key={loan.id} loan={loan} />)}
        </div>
      </div>
      {trust.data && <TrustCard trust={trust.data} title={t("trust.title")} link="/trust" />}
    </div>
    </>
  );
}
