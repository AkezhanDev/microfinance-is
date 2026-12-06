import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import type { FieldErrors } from "../../api/client";
import { useCloseEarly } from "../../api/hooks";
import type { LoanDetail } from "../../api/types";
import { Button } from "../../components/Button";
import { InfoTip } from "../../components/InfoTip";
import { Card } from "../../components/Card";
import { Input } from "../../components/Input";
import { ConfirmModal } from "../../components/Modal";
import { formatMoney2 } from "../../lib/format";
import { runForm } from "../../lib/forms";
import { showToast } from "../../lib/toast";
import { PayoffQuote } from "./PayoffQuote";

export function LoanCloseEarly({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const close = useCloseEarly(loan.id);
  const [bankRef, setBankRef] = useState("");
  const [fields, setFields] = useState<FieldErrors>({});
  const [asking, setAsking] = useState(false);
  const quote = loan.payoff;
  if (!quote) return null;

  // The form only opens "Are you sure?". The loan is closed after the second press.
  function submit(event: FormEvent) {
    event.preventDefault();
    if (!bankRef.trim()) {
      setFields({ bank_ref: t("common.required") });
      return;
    }
    setFields({});
    setAsking(true);
  }

  async function confirm() {
    const ok = await runForm(() => close.mutateAsync({ amount_kzt: quote!.total_kzt, bank_ref: bankRef }), setFields);
    setAsking(false);
    if (ok) showToast("success", t("loan.earlyDone"));
  }

  return (
    <Card className="mt-4" title={t("loan.earlyTitle")} action={<InfoTip text={`${t("portal.quoteNote")}. ${t("loan.earlyHelp")}`} />}>
      <PayoffQuote quote={quote} className="max-w-md" />
      <form onSubmit={submit} className="max-w-md space-y-3" noValidate>
        <Input label={t("loan.bankRef")} value={bankRef} onChange={(e) => setBankRef(e.target.value)} error={fields.bank_ref ?? fields.amount_kzt} maxLength={60} />
        <Button type="submit" variant="secondary" loading={close.isPending}>{t("loan.earlyButton")}</Button>
      </form>
      <ConfirmModal
        open={asking}
        title={t("loan.earlyTitle")}
        text={t("confirm.closeEarly", { id: loan.id, amount: formatMoney2(quote.total_kzt), ref: bankRef.trim() })}
        confirmLabel={t("loan.earlyButton")}
        tone="primary"
        loading={close.isPending}
        onConfirm={() => confirm()}
        onCancel={() => setAsking(false)}
      />
    </Card>
  );
}
