import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useDismiss, useResolve } from "../../api/hooks";
import type { UnmatchedRow } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Button } from "../../components/Button";
import { ConfirmModal } from "../../components/Modal";
import { bankAmount } from "../../lib/format";
import { showToast } from "../../lib/toast";
import { AiButton } from "./AiButton";

const small = "min-h-10 rounded-xl border-[1.5px] border-slate-500 bg-white px-3 text-sm text-slate-900 placeholder:text-slate-500";

/** Post to a loan or dismiss. Both cannot be undone, so each asks "Are you sure?" with the amount and the loan. */
export function RowActions({ row }: { row: UnmatchedRow }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const resolve = useResolve();
  const dismiss = useDismiss();
  const [loanId, setLoanId] = useState("");
  const [note, setNote] = useState("");
  const [asking, setAsking] = useState<"post" | "dismiss" | null>(null);
  const parsed = bankAmount(row.raw_amount);
  const amount = parsed ? `${parsed} ${t("common.kzt")}` : row.raw_amount || "-";

  function askPost() {
    if (!loanId) {
      showToast("error", t("unmatched.enterLoan"));
      return;
    }
    setAsking("post");
  }
  async function post() {
    try {
      await resolve.mutateAsync({ id: row.id, loan_id: Number(loanId) });
      showToast("success", t("unmatched.posted"));
    } catch {
      /* the error is shown as a toast */
    }
    setAsking(null);
  }
  async function close() {
    try {
      await dismiss.mutateAsync({ id: row.id, note });
      showToast("success", t("unmatched.dismissed"));
    } catch {
      /* the error is shown as a toast */
    }
    setAsking(null);
  }

  if (row.status !== "open") {
    if (!row.posted_to_loan) return <>{row.note}</>;
    // A collector cannot open loan pages (403): the number is only text for them.
    return user?.role === "collector" ? <>#{row.posted_to_loan}</> : <Link className="font-medium text-teal-800 hover:underline" to={`/loans/${row.posted_to_loan}`}>#{row.posted_to_loan}</Link>;
  }
  const posting = asking === "post";
  return (
    <div className="grid w-48 gap-2">  {/* narrow enough for a 1024-1280 px screen with the menu open */}
      <AiButton row={row} />
      <div className="flex items-center gap-2">
        <input className={`${small} w-20 min-w-0 flex-1`} type="number" min={1} inputMode="numeric" placeholder={t("unmatched.loanPlaceholder")}
          aria-label={t("unmatched.loanNumber")} value={loanId} onChange={(e) => setLoanId(e.target.value)} />
        <Button size="sm" variant="secondary" disabled={resolve.isPending} onClick={askPost}>{t("unmatched.post")}</Button>
      </div>
      <div className="flex items-center gap-2">
        <input className={`${small} w-20 min-w-0 flex-1`} type="text" placeholder={t("common.note")} aria-label={t("common.note")}
          value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} />
        <Button size="sm" variant="dangerOutline" disabled={dismiss.isPending} onClick={() => setAsking("dismiss")}>{t("unmatched.dismiss")}</Button>
      </div>
      <ConfirmModal
        open={asking !== null}
        title={posting ? t("unmatched.post") : t("unmatched.dismiss")}
        text={posting ? t("confirm.post", { amount, loan: loanId }) : t("confirm.dismiss", { ref: row.bank_ref, amount })}
        confirmLabel={posting ? t("unmatched.post") : t("unmatched.dismiss")}
        tone={posting ? "primary" : "danger"}
        loading={posting ? resolve.isPending : dismiss.isPending}
        onConfirm={() => (posting ? post() : close())}
        onCancel={() => setAsking(null)}
      />
    </div>
  );
}
