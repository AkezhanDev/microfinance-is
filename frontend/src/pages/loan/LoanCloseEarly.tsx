import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import type { FieldErrors } from "../../api/client";
import { useCloseEarly } from "../../api/hooks";
import type { LoanDetail } from "../../api/types";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { Input } from "../../components/Input";
import { formatMoney2 } from "../../lib/format";
import { runForm } from "../../lib/forms";
import { showToast } from "../../lib/toast";

export function LoanCloseEarly({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const close = useCloseEarly(loan.id);
  const [bankRef, setBankRef] = useState("");
  const [fields, setFields] = useState<FieldErrors>({});
  const quote = loan.payoff;
  if (!quote) return null;

  async function submit(event: FormEvent) {
    event.preventDefault();
    const ok = await runForm(() => close.mutateAsync({ amount_kzt: quote!.total_kzt, bank_ref: bankRef }), setFields);
    if (ok) showToast("success", t("loan.earlyDone"));
  }

  const rows: [string, string][] = [
    [t("loan.earlyDueNow"), quote.due_now_kzt],
    [t("loan.earlyFuture"), quote.future_principal_kzt],
    [t("loan.earlyFee"), quote.fee_kzt],
  ];
  return (
    <Card className="mt-4" title={t("loan.earlyTitle")}>
      <p className="mb-3 text-sm text-slate-600">{t("loan.earlyHelp")}</p>
      <p className="mb-3 max-w-md rounded-md bg-slate-100 p-2 text-sm font-medium text-slate-800">{t("portal.quoteNote")}</p>
      <dl className="mb-3 max-w-md space-y-1 text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between"><dt>{label}</dt><dd>{formatMoney2(value)}</dd></div>
        ))}
        <div className="flex justify-between text-slate-500"><dt>{t("loan.earlySaved")}</dt><dd>{formatMoney2(quote.saved_interest_kzt)}</dd></div>
        <div className="flex justify-between border-t pt-1 font-semibold"><dt>{t("loan.earlyTotal")}</dt><dd>{formatMoney2(quote.total_kzt)}</dd></div>
      </dl>
      <form onSubmit={(e) => void submit(e)} className="max-w-md space-y-3" noValidate>
        <Input label={t("loan.bankRef")} value={bankRef} onChange={(e) => setBankRef(e.target.value)} error={fields.bank_ref ?? fields.amount_kzt} maxLength={60} />
        <Button type="submit" variant="secondary" loading={close.isPending}>{t("loan.earlyButton")}</Button>
      </form>
    </Card>
  );
}
