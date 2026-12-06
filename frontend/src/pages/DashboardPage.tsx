import { Plus } from "lucide-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useDashboard } from "../api/hooks";
import type { ShortLoan } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { StatusBadge } from "../components/Badge";
import { ButtonLink } from "../components/ButtonLink";
import { Card, Stat } from "../components/Card";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { formatDate, formatDateTime, formatMoney, withUnit } from "../lib/format";
import { objectTypeName } from "../lib/labels";
import { ActionLabel } from "./AuditTable";
import { ClientDashboard } from "./ClientDashboard";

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
          <Link className="font-medium text-teal-800 underline-offset-2 hover:underline" to={`/loans/${loan.id}`}>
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
                <ButtonLink to="/loans/new" icon={<Plus className="size-4" aria-hidden="true" />}>{t("dashboard.newLoan")}</ButtonLink>
              )
            }
          />
          {d.summary && (
            <div className="mb-5 grid grid-cols-2 gap-3 xl:grid-cols-4">
              <Stat value={d.summary.active_loans} label={t("dashboard.activeLoans")} />
              <Stat value={withUnit(formatMoney(d.summary.outstanding), t("common.kzt"))} label={t("dashboard.outstanding")} />
              <Stat value={withUnit(formatMoney(d.summary.overdue_amount), t("common.kzt"))} label={t("dashboard.overdue")} />
              <Stat value={`${d.summary.par30_percent}%`} label={t("dashboard.par30")} />
            </div>
          )}
          {d.my_loans && <ClientDashboard loans={d.my_loans} />}
          <div className="grid gap-4 md:grid-cols-2">
            {d.waiting && <Card title={t("dashboard.waiting")}><LoanList loans={d.waiting} empty={t("dashboard.nothingWaiting")} /></Card>}
            {d.to_disburse && <Card title={`${t("dashboard.toDisburse")}${d.awaiting_disbursement ? ` (${d.awaiting_disbursement})` : ""}`}><LoanList loans={d.to_disburse} empty={t("dashboard.nothingToDisburse")} /></Card>}
            {d.pending_changes && (
              <Card title={t("dashboard.requests")}>
                {d.pending_changes.length === 0 && <p className="text-sm text-slate-500">{t("dashboard.noRequests")}</p>}
                <ul className="divide-y divide-slate-100">
                  {d.pending_changes.map((c) => (
                    <Row key={c.id}>
                      <Link className="font-medium text-teal-800 hover:underline" to={`/loans/${c.loan_id}`}>#{c.loan_id} · {c.client_name}</Link>
                      <span className="whitespace-nowrap">{c.old_term_months} → {t("common.monthsN", { count: c.new_term_months })}</span>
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
                      <span>{r.full_name} <span className="text-slate-500">· {t("common.loanHeader")} #{r.loan_id}</span></span>
                      <span className="whitespace-nowrap"><b>{formatMoney(r.overdue_amount)}</b> {t("common.kzt")} · {t("common.daysN", { count: r.days_past_due })}</span>
                    </Row>
                  ))}
                </ul>
              </Card>
            )}
            {d.unmatched_open !== null && (
              <Card title={t("dashboard.unmatched")}>
                <p className="text-sm">{t("dashboard.unmatchedRowsN", { count: d.unmatched_open })}</p>
                <ButtonLink to="/payments/unmatched" variant="secondary" size="sm" className="mt-3">{t("dashboard.openList")}</ButtonLink>
              </Card>
            )}
            {d.my_latest && d.my_latest.length > 0 && <Card title={t("dashboard.myLatest")}><LoanList loans={d.my_latest} empty="" badge /></Card>}
            {d.audit_rows && (
              <Card title={t("dashboard.latestActions")} action={<Link className="text-sm text-teal-800 hover:underline" to="/audit">{t("common.seeAll")}</Link>}>
                <ul className="space-y-1 text-xs">
                  {d.audit_rows.map((a) => (
                    <li key={a.id}>
                      <span className="text-slate-500">{formatDateTime(a.created_at)}</span> · {a.user ?? "-"} · <ActionLabel code={a.action} /> {objectTypeName(t, a.object_type)} {a.object_id}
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
