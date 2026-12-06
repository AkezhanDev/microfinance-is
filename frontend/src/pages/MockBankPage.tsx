import { CheckCircle2, Landmark, XCircle } from "lucide-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";

import { useCancelIntent, useConfirmIntent, useLoan, useMockBank } from "../api/hooks";
import type { IntentResult, PaymentIntent } from "../api/types";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { ButtonLink } from "../components/ButtonLink";
import { Card, Facts } from "../components/Card";
import { QueryBoundary } from "../components/States";
import { formatDateTime, formatMoney2 } from "../lib/format";
import { productName } from "../lib/labels";

type Outcome = "paid" | "expired" | "cancelled";

/** The receipt of a confirmed payment: what a person keeps as proof. The balance is read from the loan after the payment. */
function Receipt({ intent }: { intent: PaymentIntent }) {
  const { t } = useTranslation();
  const loan = useLoan(intent.loan.id);
  const balance = loan.data?.balance?.balance;
  return (
    <div className="mx-auto max-w-sm rounded-2xl border border-slate-200 bg-slate-50 p-4 text-left" data-testid="receipt">
      <h3 className="mb-2 text-sm font-semibold text-slate-900">{t("bank.receiptTitle")}</h3>
      <Facts rows={[
        [t("bank.receiptRef"), <span key="r" className="font-mono">{intent.code}</span>],
        [t("bank.receiptDate"), formatDateTime(intent.paid_at)],
        [t("bank.receiptAmount"), <b key="a">{formatMoney2(intent.amount_kzt)} {t("common.kzt")}</b>],
        [t("bank.receiptBalance"), balance === undefined ? "…" : `${formatMoney2(balance)} ${t("common.kzt")}`],
      ]} />
    </div>
  );
}

function Result({ outcome, intent, reason }: { outcome: Outcome; intent: PaymentIntent; reason?: string }) {
  const { t } = useTranslation();
  const ok = outcome === "paid";
  const Icon = ok ? CheckCircle2 : XCircle;
  const title = t(`bank.${outcome}Title`);
  const text =
    outcome === "paid"
      ? t("bank.paidText", { amount: formatMoney2(intent.amount_kzt) })
      : outcome === "cancelled" ? t("bank.cancelledText") : reason || t("bank.expiredText");
  return (
    <div role="status" className="space-y-3 text-center">
      <Icon className={ok ? "mx-auto size-12 text-emerald-700" : "mx-auto size-12 text-red-700"} aria-hidden="true" />
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="text-sm text-slate-700">{text}</p>
      {ok && <Receipt intent={intent} />}
      {ok && intent.kind === "early_close" && <p className="text-sm font-medium">{t("bank.closedText")}</p>}
      {!ok && <p className="text-sm font-medium text-slate-800">{t("bank.failNext")}</p>}
      <ButtonLink to={`/loans/${intent.loan.id}`}>{t("bank.backToLoan")}</ButtonLink>
    </div>
  );
}

function Screen({ intent }: { intent: PaymentIntent }) {
  const { t } = useTranslation();
  const confirm = useConfirmIntent(intent.code);
  const cancel = useCancelIntent(intent.code);
  const [done, setDone] = useState<{ outcome: Outcome; reason?: string } | null>(null);

  // The button is disabled while sending, but a fast double click can come before the screen updates.
  // This flag makes the second click do nothing (the server is safe against it as well).
  const sending = useRef(false);

  async function onConfirm() {
    if (sending.current) return;
    sending.current = true;
    try {
      const result: IntentResult = await confirm.mutateAsync();
      setDone({ outcome: result.result, reason: result.reason });
    } catch {
      sending.current = false; // the error is shown as a toast, the person may try again
    }
  }
  async function onCancel() {
    if (sending.current) return;
    sending.current = true;
    try {
      await cancel.mutateAsync();
      setDone({ outcome: "cancelled" });
    } catch {
      sending.current = false;
    }
  }

  const outcome: Outcome | null = done?.outcome ?? (intent.status === "pending" ? null : (intent.status as Outcome));
  const busy = confirm.isPending || cancel.isPending;
  return (
    <div className="mx-auto max-w-lg">
      <p className="mb-3 flex items-center gap-2 text-sm">
        <Badge tone="amber">{t("bank.demo")}</Badge>
        {t("bank.notice")}
      </p>
      <Card title={<span className="flex items-center gap-2"><Landmark className="size-5" aria-hidden="true" />{t("bank.title")}</span>}>
        {outcome ? (
          <Result outcome={outcome} intent={intent} reason={done?.reason} />
        ) : (
          <div className="space-y-4">
            <Facts rows={[
              [t("bank.loan"), `#${intent.loan.id} · ${productName(t, intent.loan.product)}`],
              [t("bank.what"), t(`bank.kind.${intent.kind}`)],
              [t("bank.amount"), <b key="a">{formatMoney2(intent.amount_kzt)} {t("common.kzt")}</b>],
              [t("bank.code"), <span key="c" className="font-mono">{intent.code}</span>],
            ]} />
            <p className="text-xs text-slate-600">{t("bank.validUntil", { time: formatDateTime(intent.expires_at) })}</p>
            <div className="flex flex-wrap gap-2">
              <Button loading={confirm.isPending} disabled={busy} onClick={() => void onConfirm()}>{t("bank.confirm")}</Button>
              <Button variant="secondary" loading={cancel.isPending} disabled={busy} onClick={() => void onCancel()}>{t("bank.cancel")}</Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

export default function MockBankPage() {
  const code = useParams().code ?? "";
  const query = useMockBank(code);
  return <QueryBoundary query={query}>{(intent) => <Screen intent={intent} />}</QueryBoundary>;
}
