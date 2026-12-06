import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import type { FieldErrors } from "../../api/client";
import { useDecideRestructure, useRequestRestructure } from "../../api/hooks";
import type { LoanDetail } from "../../api/types";
import { Badge, StatusBadge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { InfoTip } from "../../components/InfoTip";
import { Card } from "../../components/Card";
import { Input } from "../../components/Input";
import { ConfirmModal } from "../../components/Modal";
import { Table, Td, THead, Th, Tr } from "../../components/Table";
import { formatDate, formatMoney } from "../../lib/format";
import { runForm } from "../../lib/forms";
import { showToast } from "../../lib/toast";

export function PendingChangeCard({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const decide = useDecideRestructure();
  const [asking, setAsking] = useState<"approve" | "reject" | null>(null);
  const change = loan.pending_change;
  if (!change) return null;

  async function send(decision: "approve" | "reject") {
    try {
      await decide.mutateAsync({ id: change!.id, decision });
      showToast("success", decision === "approve" ? t("loan.restructureApproved") : t("loan.restructureRejected"));
    } catch {
      /* the error is shown as a toast */
    }
    setAsking(null);
  }
  const reject = asking === "reject";

  return (
    <Card className="mt-4" title={<>{t("loan.restructureRequest")} <Badge tone="amber">{t("status.pending")}</Badge></>}>
      <p className="text-sm">
        {change.requested_by}: {change.old_term_months} → {change.new_term_months} {t("loan.monthsLeft")}, {t("loan.debt")}{" "}
        <span className="whitespace-nowrap">{formatMoney(change.remaining_kzt)} {t("common.kzt")}</span>. <i>{change.comment}</i>
      </p>
      {loan.can_decide_change && (
        <div className="mt-3 flex flex-wrap gap-2">
          <Button disabled={decide.isPending} onClick={() => setAsking("approve")}>{t("loan.approve")}</Button>
          <Button variant="dangerOutline" disabled={decide.isPending} onClick={() => setAsking("reject")}>{t("loan.reject")}</Button>
        </div>
      )}
      <ConfirmModal
        open={asking !== null}
        title={t("loan.restructureRequest")}
        text={t(reject ? "confirm.restructureReject" : "confirm.restructureApprove", {
          id: loan.id, months: t("common.monthsN", { count: change.new_term_months }), amount: formatMoney(change.remaining_kzt),
        })}
        confirmLabel={reject ? t("loan.reject") : t("loan.approve")}
        tone={reject ? "danger" : "primary"}
        loading={decide.isPending}
        onConfirm={() => send(asking ?? "approve")}
        onCancel={() => setAsking(null)}
      />
    </Card>
  );
}

export function RestructureForm({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const request = useRequestRestructure(loan.id);
  const [term, setTerm] = useState("");
  const [comment, setComment] = useState("");
  const [fields, setFields] = useState<FieldErrors>({});

  async function submit(event: FormEvent) {
    event.preventDefault();
    const ok = await runForm(() => request.mutateAsync({ new_term_months: Number(term), comment }), setFields);
    if (ok) {
      setTerm("");
      setComment("");
      showToast("success", t("loan.requestSent"));
    }
  }

  return (
    <Card className="mt-4" title={t("loan.restructure")} action={<InfoTip text={t("loan.restructureHelp")} />}>
      <form onSubmit={(e) => void submit(e)} className="max-w-md space-y-3" noValidate>
        <Input label={t("loan.newTerm")} value={term} onChange={(e) => setTerm(e.target.value)} error={fields.new_term_months} inputMode="numeric" />
        <Input label={t("common.reason")} value={comment} onChange={(e) => setComment(e.target.value)} error={fields.comment} maxLength={300} />
        <Button type="submit" variant="secondary" loading={request.isPending}>{t("loan.sendRequest")}</Button>
      </form>
    </Card>
  );
}

export function HistoryTable({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  if (loan.changes.length === 0) return null;
  return (
    <>
      <h2 className="mt-6 mb-2 text-lg font-semibold">{t("loan.history")}</h2>
      <Table label={t("loan.history")}>
        <THead>
          <tr>
            <Th>{t("common.date")}</Th><Th>{t("loan.requestedBy")}</Th><Th>{t("loan.decidedBy")}</Th>
            <Th num>{t("loan.monthsLeftCol")}</Th><Th num>{t("loan.debtCol")}</Th><Th>{t("common.status")}</Th>
          </tr>
        </THead>
        <tbody>
          {loan.changes.map((c) => (
            <Tr key={c.id}>
              <Td>{formatDate(c.requested_at)}</Td><Td>{c.requested_by}</Td><Td>{c.decided_by ?? "-"}</Td>
              <Td num>{c.old_term_months} → {c.new_term_months}</Td><Td num>{formatMoney(c.remaining_kzt)}</Td>
              <Td><StatusBadge status={c.status} /></Td>
            </Tr>
          ))}
        </tbody>
      </Table>
    </>
  );
}
