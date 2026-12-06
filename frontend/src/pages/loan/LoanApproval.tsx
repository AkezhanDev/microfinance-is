import { useState } from "react";
import { useTranslation } from "react-i18next";

import { useDecide } from "../../api/hooks";
import type { LoanDetail } from "../../api/types";
import { BandBadge, Badge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { Input } from "../../components/Input";
import { ConfirmModal } from "../../components/Modal";
import { formatDateTime, formatMoney } from "../../lib/format";
import { showToast } from "../../lib/toast";
import { InfoTip } from "../../components/InfoTip";

export function ScoreCard({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  return (
    <Card
      title={<>{t("loan.score")}: {t("loan.scoreOf", { score: loan.score ?? "-" })}</>}
      action={loan.band && <BandBadge band={loan.band} />}
    >
      <p className="mb-1 text-xs font-medium uppercase tracking-wide text-slate-500">{t("loan.scoreReasons")}</p>
      <ul className="space-y-1 text-sm text-slate-700">
        {loan.score_lines.map((line) => <li key={line}>{line}</li>)}
      </ul>
    </Card>
  );
}

export function ApprovalCard({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const decide = useDecide(loan.id);
  const [comment, setComment] = useState("");
  const [asking, setAsking] = useState<"approve" | "reject" | null>(null); // the decision waiting for "Are you sure?"
  const approval = loan.approval;
  if (!approval) return null;

  async function send(decision: "approve" | "reject") {
    try {
      await decide.mutateAsync({ decision, comment });
      setComment("");
      showToast("success", t("loan.decisionSaved"));
    } catch {
      /* the error is shown as a toast */
    }
    setAsking(null);
  }

  return (
    <Card title={t("loan.approval")}>
      <p className="text-sm">
        {t("loan.approvals")}: <b>{approval.have} / {approval.need}</b>
      </p>
      {approval.needs_risk_manager && (
        <InfoTip className="mt-1" text={t("loan.bigLoanRule")} />
      )}
      {approval.needs_risk_manager && approval.missing_risk && loan.status === "applied" && (
        <div className="mt-2"><Badge tone="amber">{t("loan.riskMissing")}</Badge></div>
      )}
      <ul className="mt-3 space-y-1.5 text-sm">
        {loan.decisions.map((d) => (
          <li key={d.decided_at + d.employee}>
            <Badge tone={d.decision === "approve" ? "green" : "red"}>{t(`loan.${d.decision}`)}</Badge>{" "}
            {d.employee} · {formatDateTime(d.decided_at)}
            {d.comment && <i> · {d.comment}</i>}
          </li>
        ))}
        {loan.decisions.length === 0 && <li className="text-slate-500">{t("loan.noDecisions")}</li>}
      </ul>
      {loan.creator_blocked && (
        <p className="mt-3 rounded-xl border border-sky-200 bg-sky-50 p-3 text-sm text-sky-900">{t("loan.makerChecker")}</p>
      )}
      {loan.can_decide && (
        <div className="mt-3 space-y-3">
          <p className="text-sm text-slate-600">{t("review.decisionIsYours")}</p>
          <Input label={t("common.comment")} value={comment} onChange={(e) => setComment(e.target.value)} maxLength={300} />
          <div className="flex gap-2">
            <Button disabled={decide.isPending} onClick={() => setAsking("approve")}>{t("loan.approve")}</Button>
            <Button variant="dangerOutline" disabled={decide.isPending} onClick={() => setAsking("reject")}>{t("loan.reject")}</Button>
          </div>
        </div>
      )}
      <ConfirmModal
        open={asking !== null}
        title={asking === "reject" ? t("loan.reject") : t("loan.approve")}
        text={t(asking === "reject" ? "confirm.reject" : "confirm.approve", { id: loan.id, amount: formatMoney(loan.amount_kzt) })}
        confirmLabel={asking === "reject" ? t("loan.reject") : t("loan.approve")}
        tone={asking === "reject" ? "danger" : "primary"}
        loading={decide.isPending}
        onConfirm={() => send(asking ?? "approve")}
        onCancel={() => setAsking(null)}
      />
    </Card>
  );
}
