import { Link, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { useDisburse, useLoan } from "../api/hooks";
import { useAuth } from "../auth/AuthContext";
import { Badge, StatusBadge } from "../components/Badge";
import { Card, Facts } from "../components/Card";
import { QueryBoundary } from "../components/States";
import { formatDate, formatMoney } from "../lib/format";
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
  const id = Number(useParams().id);
  const query = useLoan(id);
  const disburse = useDisburse(id);
  const isClient = user?.role === "client";

  async function doDisburse() {
    try {
      await disburse.mutateAsync();
      showToast("success", t("loan.disbursedOk"));
    } catch {
      /* the error is shown as a toast */
    }
  }

  return (
    <QueryBoundary query={query}>
      {(loan) => (
        <>
          <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
            <div>
              <h1 className="flex flex-wrap items-center gap-3 text-2xl font-semibold tracking-tight text-slate-900">
                {t("loan.number")} #{loan.id} <StatusBadge status={loan.status} />
              </h1>
              <p className="mt-1 text-sm text-slate-600">
                {isClient ? loan.client.full_name : <Link className="text-teal-800 hover:underline" to={`/clients/${loan.client.id}`}>{loan.client.full_name}</Link>}
                {" · "}{loan.product}
              </p>
            </div>
          </div>

          <DisburseCard loan={loan} loading={disburse.isPending} onDisburse={() => void doDisburse()} />

          <div className="grid gap-4 md:grid-cols-2">
            <Card title={t("loan.terms")}>
              <Facts rows={[
                [t("loan.amount"), <b key="a">{formatMoney(loan.amount_kzt)}</b>],
                [t("loan.term"), loan.term_months],
                [t("loan.rate"), loan.rate_percent],
                [t("loan.applied"), `${formatDate(loan.applied_at)} · ${loan.officer}`],
                ...(loan.disbursed_at ? [[t("loan.disbursed"), formatDate(loan.disbursed_at)] as [string, string]] : []),
              ]} />
            </Card>
            {loan.balance && (
              <Card title={t("loan.balanceBox")}>
                <Facts rows={[
                  [t("loan.totalToPay"), `${formatMoney(loan.balance.total_due)} ${t("common.kzt")}`],
                  [t("loan.paid"), `${formatMoney(loan.balance.total_paid)} ${t("common.kzt")}`],
                  [t("loan.balance"), <b key="b">{formatMoney(loan.balance.balance)} {t("common.kzt")}</b>],
                  [t("loan.overdueAmount"), formatMoney(loan.balance.overdue_amount)],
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
