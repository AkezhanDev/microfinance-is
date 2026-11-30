import { AlertTriangle, Check, OctagonAlert, RefreshCw, type LucideIcon } from "lucide-react";
import { useTranslation } from "react-i18next";

import { useAiReview } from "../../api/hooks";
import type { LoanDetail, ReviewVerdict } from "../../api/types";
import { AiLabel, SystemLabel } from "../../components/AiMark";
import { Badge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { Card } from "../../components/Card";
import { formatMoney } from "../../lib/format";

const VERDICT: Record<ReviewVerdict, { tone: "green" | "amber" | "red"; icon: LucideIcon }> = {
  ok: { tone: "green", icon: Check },
  check: { tone: "amber", icon: AlertTriangle },
  risk: { tone: "red", icon: OctagonAlert },
};

const LEVEL_ICON: Record<ReviewVerdict, string> = { ok: "text-emerald-700", check: "text-amber-700", risk: "text-red-700" };

/** The block above the decision buttons: a verdict, what the formulas found, and what the AI wrote (or why it did not). */
export function AiReviewCard({ loan }: { loan: LoanDetail }) {
  const { t } = useTranslation();
  const show = loan.status === "applied" && !!loan.approval;
  const review = useAiReview(loan.id, show);
  if (!show) return null;
  const data = review.data;
  const verdict = data && VERDICT[data.verdict];
  return (
    <Card
      region={t("review.title")}
      title={t("review.title")}
      action={
        <div className="flex items-center gap-2">
          {verdict && data && <span data-testid="review-verdict" data-verdict={data.verdict}><Badge tone={verdict.tone} icon={verdict.icon}>{t(`review.verdict${data.verdict[0].toUpperCase()}${data.verdict.slice(1)}`)}</Badge></span>}
          <Button variant="ghost" size="sm" aria-label={t("review.again")} title={t("review.again")} loading={review.isFetching} onClick={() => void review.refetch()} icon={<RefreshCw className="size-4" aria-hidden="true" />} />
        </div>
      }
    >
      {review.isLoading && <p className="text-sm text-slate-600" role="status">{t("review.loading")}</p>}
      {review.isError && <p className="text-sm text-slate-600" role="status">{t("review.failed")}</p>}
      {data && (
        <div className="grid gap-4 md:grid-cols-2">
          <section aria-label={t("review.formulas")} className="min-w-0 space-y-3">
            <div><SystemLabel /><p className="text-sm text-slate-500">{t("review.formulas")}</p></div>
            <dl className="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1 text-sm">
              <dt className="text-slate-500">{t("review.payment")}</dt><dd className="text-right tabular-nums">{formatMoney(data.formulas.affordability.payment_kzt)}</dd>
              <dt className="text-slate-500">{t("review.income")}</dt><dd className="text-right tabular-nums">{formatMoney(data.formulas.affordability.income_kzt)}</dd>
              <dt className="text-slate-500">{t("review.ratio")}</dt><dd className="text-right font-semibold tabular-nums">{data.formulas.affordability.percent === null ? "-" : `${data.formulas.affordability.percent}%`}</dd>
              <dt className="text-slate-500">{t("review.overdue")}</dt><dd className="text-right tabular-nums">{data.formulas.late.overdue_installments}</dd>
              <dt className="text-slate-500">{t("review.otherLoans")}</dt><dd className="text-right tabular-nums">{data.formulas.history.other_loans}</dd>
            </dl>
            <p className="rounded-md bg-slate-50 px-3 py-2 text-sm tabular-nums text-slate-700">{data.formulas.affordability.formula}</p>
            <ul className="space-y-1.5 text-sm">
              {data.formulas.checks.map((c) => {
                const Icon = VERDICT[c.level].icon;
                return (
                  <li key={c.code} className="flex gap-2">
                    <Icon className={`mt-0.5 size-4 shrink-0 ${LEVEL_ICON[c.level]}`} aria-hidden="true" />
                    <span>{c.text}</span>
                  </li>
                );
              })}
            </ul>
          </section>
          <section aria-label={t("review.ai")} data-testid="review-ai" data-status={data.ai.status} className="min-w-0 space-y-3 rounded-xl bg-ai-soft p-4">
            <AiLabel />
            {data.ai.status !== "ok" && (
              <div>
                <p className="text-sm font-semibold text-slate-900">{t(`review.status${data.ai.status[0].toUpperCase()}${data.ai.status.slice(1)}`)}</p>
                <p className="mt-1 text-sm text-slate-700">{data.ai.reason}</p>
              </div>
            )}
            {data.ai.status === "ok" && (
              <>
                {data.ai.summary && (
                  <div><p className="text-sm font-semibold text-slate-900">{t("review.summary")}</p><p className="mt-1 text-sm text-slate-800">{data.ai.summary}</p></div>
                )}
                <div>
                  <p className="text-sm font-semibold text-slate-900">{t("review.flags")}</p>
                  {data.ai.flags.length === 0 ? <p className="mt-1 text-sm text-slate-600">{t("review.noFlags")}</p> : (
                    <ul className="mt-1 space-y-1 text-sm text-slate-800">
                      {data.ai.flags.map((f, i) => <li key={i}><b>{t(`review.field_${f.field}`)}:</b> {f.text}</li>)}
                    </ul>
                  )}
                </div>
                {data.ai.questions.length > 0 && (
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{t("review.questions")}</p>
                    <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-slate-800">{data.ai.questions.map((q, i) => <li key={i}>{q}</li>)}</ul>
                  </div>
                )}
                {data.ai.notice && <p className="text-sm text-slate-600">{data.ai.notice}</p>}
              </>
            )}
          </section>
        </div>
      )}
    </Card>
  );
}
