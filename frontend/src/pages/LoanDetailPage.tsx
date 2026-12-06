import { Link, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { useDisburse, useLoan } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Badge, StatusBadge } from "../components/Badge";
import { Card, Facts, Money } from "../components/Card";
import { NotFoundView } from "../components/ErrorViews";
import { PageHeader } from "../components/PageHeader";
import { QueryBoundary } from "../components/States";
import { formatDate, formatMoney2 } from "../lib/format";
import { productName } from "../lib/labels";
import { routeId } from "../lib/routeId";
import { showToast } from "../lib/toast";
import { AiReviewCard } from "./loan/LoanAiReview";
import { ApprovalCard, ScoreCard } from "./loan/LoanApproval";
import { LoanCharts } from "./loan/LoanCharts";
import { LoanClientActions } from "./loan/LoanClientActions";
import { ClientStatusCard, DisburseCard } from "./loan/LoanStatusCard";
import { LoanCloseEarly } from "./loan/LoanCloseEarly";
import { HistoryTable, PendingChangeCard, RestructureForm } from "./loan/LoanRestructure";
import { PaymentsTable, PlanTable } from "./loan/LoanTables";

export default function LoanDetailPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const id = routeId(useParams().id);
  const query = useLoan(id ?? 0);
  const disburse = useDisburse(id ?? 0);
  const isClient = user?.role === "client";
  if (id === null) return <NotFoundView />; // "/loans/abc": no request, a clear 404

  async function doDisburse() {
    try {
      await disburse.mutateAsync();
      showToast("success", t("loan.disbursedOk"));
    } catch {
      /* the error is shown as a toast */
    }
  }

  const kzt = (value: string | null | undefined) => <Money value={formatMoney2(value)} unit={t("common.kzt")} />;  // details: 2 decimals (UI_GLOSSARY)

  return (
    <QueryBoundary query={query}>
      {(loan) => (
        <>
          <PageHeader
            title={`${t("loan.number")} #${loan.id}`}
            badge={<StatusBadge status={loan.status} />}
            subtitle={
              <>
                {isClient ? loan.client.full_name : <Link className="font-medium text-teal-800 hover:underline" to={`/clients/${loan.client.id}`}>{loan.client.full_name}</Link>}
                {" · "}{productName(t, loan.product)}
              </>
            }
          />

          <DisburseCard loan={loan} loading={disburse.isPending} onDisburse={doDisburse} />

          <div className="grid gap-4 md:grid-cols-2">
            <Card title={t("loan.terms")}>
              <Facts rows={[
                [t("loan.facts.amount"), <b key="a">{kzt(loan.amount_kzt)}</b>],
                [t("loan.facts.term"), t("common.monthsN", { count: loan.term_months })],
                [t("loan.facts.rate"), `${loan.rate_percent}%`],
                [t("loan.applied"), `${formatDate(loan.applied_at)} · ${loan.officer}`],
                ...(loan.disbursed_at ? [[t("loan.disbursed"), formatDate(loan.disbursed_at)] as [string, string]] : []),
              ]} />
            </Card>
            {loan.balance && (
              <Card title={t("loan.balanceBox")}>
                <Facts rows={[
                  [t("loan.totalToPay"), kzt(loan.balance.total_due)],
                  [t("loan.paid"), kzt(loan.balance.total_paid)],
                  [t("loan.balance"), <b key="b">{kzt(loan.balance.balance)}</b>],
                  [t("loan.overdueAmount"), kzt(loan.balance.overdue_amount)],
                  [t("loan.daysLate"), loan.balance.days_past_due ? <Badge key="d" tone="red">{String(loan.balance.days_past_due)}</Badge> : "0"],
                ]} />
              </Card>
            )}
          </div>

          {!isClient && (
            <>
              <div className="mt-4"><AiReviewCard loan={loan} /></div>
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <ScoreCard loan={loan} />
                <ApprovalCard loan={loan} />
              </div>
            </>
          )}

          {isClient && <ClientStatusCard loan={loan} />}
          {isClient && <LoanClientActions loan={loan} />}
          {isClient && <LoanCharts loan={loan} />}
          <PendingChangeCard loan={loan} />
          <PlanTable loan={loan} />
          <PaymentsTable loan={loan} />
          {loan.can_ask_restructure && <RestructureForm loan={loan} />}
          {loan.can_close_early && <LoanCloseEarly loan={loan} />}
          <HistoryTable loan={loan} />
        </>
      )}
    </QueryBoundary>
  );
}
