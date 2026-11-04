import { Plus } from "lucide-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useDashboard } from "../api/hooks";
import type { ShortLoan } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { StatusBadge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card, Stat } from "../components/Card";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { formatDate, formatDateTime, formatMoney } from "../lib/format";

function Row({ children }: { children: ReactNode }) {
  return <li className="flex items-center justify-between gap-3 py-1.5 text-sm">{children}</li>;
}

function LoanList({ loans, empty, badge }: { loans: ShortLoan[]; empty: string; badge?: boolean }) {
  const { t } = useTranslation();
  if (loans.length === 0) return <p className="text-sm text-slate-500">{empty}</p>;
  return (
    <ul className="divide-y divide-slate-100">
      {loans.map((loan) => (
        <Row key={loan.id}>
          <Link className="text-teal-800 underline-offset-2 hover:underline" to={`/loans/${loan.id}`}>
            #{loan.id} · {loan.client_name}
          </Link>
          {badge ? <StatusBadge status={loan.status} /> : <span className="whitespace-nowrap">{formatMoney(loan.amount_kzt)} {t("common.kzt")}</span>}
        </Row>
      ))}
    </ul>
  );
}

export default function DashboardPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const query = useDashboard();
  return (
    <QueryBoundary query={query}>
      {(d) => (
        <>
          <PageHeader
            title={t("dashboard.title")}
            subtitle={`${user?.display_name} · ${t(`role.${d.role}`)} · ${formatDate(d.today)}`}
            action={
              user?.can_new_loan && (
                <Link to="/loans/new">
                  <Button icon={<Plus className="size-4" aria-hidden="true" />}>{t("dashboard.newLoan")}</Button>
                </Link>
              )
            }
          />
          {d.summary && (
            <div className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Stat value={d.summary.active_loans} label={t("dashboard.activeLoans")} />
              <Stat value={formatMoney(d.summary.outstanding)} label={t("dashboard.outstanding")} />
              <Stat value={formatMoney(d.summary.overdue_amount)} label={t("dashboard.overdue")} />
              <Stat value={`${d.summary.par30_percent}%`} label={`${t("dashboard.par30")} (${t("dashboard.par30Hint")})`} />
            </div>
          )}
          {d.my_loans && (
            <div className="mb-5">
              <h2 className="mb-2 text-lg font-semibold">{t("dashboard.myLoans")}</h2>
              {d.my_loans.length === 0 && <p className="text-sm text-slate-500">{t("dashboard.noLoans")}</p>}
              <div className="grid gap-3 md:grid-cols-2">
                {d.my_loans.map((loan) => (
                  <Card key={loan.id}>
                    <div className="flex items-center justify-between gap-2">
                      <Link className="font-semibold text-teal-800 hover:underline" to={`/loans/${loan.id}`}>
                        {t("loan.number")} #{loan.id} · {loan.product}
                      </Link>
                      <StatusBadge status={loan.status} />
                    </div>
                    <p className="mt-2 text-sm text-slate-700">
                      {formatMoney(loan.amount_kzt)} {t("common.kzt")} · {loan.term_months} {t("common.months")}
                      {loan.balance !== null && loan.status === "disbursed" && (
                        <> · {t("dashboard.balance")}: <b>{formatMoney(loan.balance)} {t("common.kzt")}</b></>
                      )}
                      {!!loan.days_past_due && <> · <b className="text-red-700">{loan.days_past_due} {t("dashboard.daysLate")}</b></>}
                    </p>
                  </Card>
                ))}
              </div>
            </div>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            {d.waiting && <Card title={t("dashboard.waiting")}><LoanList loans={d.waiting} empty={t("dashboard.nothingWaiting")} /></Card>}
            {d.to_disburse && <Card title={t("dashboard.toDisburse")}><LoanList loans={d.to_disburse} empty={t("dashboard.nothingToDisburse")} /></Card>}
            {d.pending_changes && (
              <Card title={t("dashboard.requests")}>
                {d.pending_changes.length === 0 && <p className="text-sm text-slate-500">{t("dashboard.noRequests")}</p>}
                <ul className="divide-y divide-slate-100">
                  {d.pending_changes.map((c) => (
                    <Row key={c.id}>
                      <Link className="text-teal-800 hover:underline" to={`/loans/${c.loan_id}`}>#{c.loan_id} · {c.client_name}</Link>
                      <span className="whitespace-nowrap">{c.old_term_months} → {c.new_term_months} {t("common.months")}</span>
                    </Row>
                  ))}
                </ul>
              </Card>
            )}
            {d.late_rows && (
              <Card title={t("dashboard.late")} action={<Link className="text-sm text-teal-800 hover:underline" to="/collections">{t("common.seeAll")}</Link>}>
                {d.late_rows.length === 0 && <p className="text-sm text-slate-500">{t("dashboard.noLate")}</p>}
                <ul className="divide-y divide-slate-100">
                  {d.late_rows.map((r) => (
                    <Row key={r.loan_id}>
                      <span>{r.full_name} <span className="text-slate-500">· {t("common.loan")} #{r.loan_id}</span></span>
                      <span className="whitespace-nowrap"><b>{formatMoney(r.overdue_amount)}</b> {t("common.kzt")} · {r.days_past_due} {t("common.days")}</span>
                    </Row>
                  ))}
                </ul>
              </Card>
            )}
            {d.unmatched_open !== null && (
              <Card title={t("dashboard.unmatched")}>
                <p className="text-sm"><b>{d.unmatched_open}</b> {t("dashboard.unmatchedRows")}</p>
                <Link to="/payments/unmatched" className="mt-3 inline-block"><Button variant="secondary" size="sm">{t("dashboard.openList")}</Button></Link>
              </Card>
            )}
            {d.my_latest && d.my_latest.length > 0 && <Card title={t("dashboard.myLatest")}><LoanList loans={d.my_latest} empty="" badge /></Card>}
            {d.audit_rows && (
              <Card title={t("dashboard.latestActions")} action={<Link className="text-sm text-teal-800 hover:underline" to="/audit">{t("common.seeAll")}</Link>}>
                <ul className="space-y-1 text-xs">
                  {d.audit_rows.map((a) => (
                    <li key={a.id}>
                      <span className="text-slate-500">{formatDateTime(a.created_at)}</span> · {a.user ?? "-"} · <span className="font-mono">{a.action}</span> {a.object_type} {a.object_id}
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </div>
        </>
      )}
    </QueryBoundary>
  );
}
