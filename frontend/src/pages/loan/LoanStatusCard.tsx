import { CheckCircle2, Clock, Info, XCircle } from "lucide-react";
import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import type { LoanDetail } from "../../api/types";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { ConfirmModal } from "../../components/Modal";
import { formatMoney } from "../../lib/format";

type Kind = "applied" | "approved" | "rejected" | "closed";

const icons: Record<Kind, ReactNode> = {
  applied: <Clock className="size-5 shrink-0 text-sky-800" aria-hidden="true" />,
  approved: <CheckCircle2 className="size-5 shrink-0 text-emerald-800" aria-hidden="true" />,
  rejected: <XCircle className="size-5 shrink-0 text-red-800" aria-hidden="true" />,
  closed: <Info className="size-5 shrink-0 text-slate-700" aria-hidden="true" />,
};

/** What the client sees on its loan page while there is nothing to pay (or the loan is over). */
export function ClientStatusCard({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const kind = loan.status === "disbursed" ? null : (loan.status as Kind);
  if (!kind) return null; // a disbursed loan has the payment cards
  const review = loan.review_progress ?? { have: 0, need: 1 };
  const paid = loan.balance ? `${formatMoney(loan.balance.total_paid)} ${t("common.kzt")}` : "";
  return (
    <section role="status" data-testid={`status-card-${kind}`} className="mt-4 flex gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-card">
      {icons[kind]}
      <div>
        <h2 className="text-base font-semibold text-slate-900">{t(`portal.state.${kind}.title`)}</h2>
        <p className="mt-1 text-sm text-slate-700">{t(`portal.state.${kind}.text`, { have: review.have, need: review.need, paid })}</p>
      </div>
    </section>
  );
}

/** Staff: the loan is approved and the next step is the payout. The payout is asked once more ("Are you sure?"). */
export function DisburseCard({ loan, loading, onDisburse }: { loan: LoanDetail; loading: boolean; onDisburse: () => Promise<void> | void }) {
  const { t } = useTranslation();
  const [asking, setAsking] = useState(false);
  if (!loan.can_disburse) return null;
  async function confirm() {
    await onDisburse();
    setAsking(false);
  }
  return (
    <Card className="mb-4 border-emerald-600/40" title={t("portal.approvedStaffTitle")}>
      <p className="mb-3 text-sm text-slate-700">{t("portal.approvedStaffText")}</p>
      <Button loading={loading} onClick={() => setAsking(true)}>{t("loan.disburse")}</Button>
      <ConfirmModal
        open={asking}
        title={t("loan.disburse")}
        text={t("confirm.disburse", { id: loan.id, amount: formatMoney(loan.amount_kzt) })}
        confirmLabel={t("loan.disburse")}
        tone="primary"
        loading={loading}
        onConfirm={() => confirm()}
        onCancel={() => setAsking(false)}
      />
    </Card>
  );
}
