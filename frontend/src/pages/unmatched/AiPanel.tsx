import { AlertTriangle, Check } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { ApiError } from "../../api/client";
import { useAiSuggest, useResolve } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import type { AiConfidence, AiSuggestion, UnmatchedRow } from "../../api/types";
import { Badge } from "../../components/Badge";
import { Button } from "../../components/Button";
import { showToast } from "../../lib/toast";

type Tone = "green" | "red" | "amber" | "blue" | "slate";
const actionTone: Record<AiSuggestion["action"], Tone> = { post_to_loan: "green", needs_human: "amber", likely_duplicate: "red", reject: "slate" };
const confidenceTone: Record<AiConfidence, Tone> = { high: "green", medium: "blue", low: "amber" };

/** The button of one row: ask for a suggestion (or ask again). After a 429 it counts the seconds until a new try. */
export function AiButton({ row }: { row: UnmatchedRow }) {
  const { t } = useTranslation();
  const suggest = useAiSuggest();
  const [busy, setBusy] = useState(false);
  const [wait, setWait] = useState(0);
  useEffect(() => {
    if (wait <= 0) return;
    const timer = setTimeout(() => setWait((seconds) => seconds - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);
  async function run() {
    setBusy(true);
    try {
      await suggest.mutateAsync({ id: row.id, force: row.suggestion !== null });
    } catch (error) {
      // The error text (for example of a 429) is shown as a toast; here only the seconds are counted.
      if (error instanceof ApiError && error.status === 429 && error.retryAfter) setWait(error.retryAfter);
    } finally {
      setBusy(false); // whatever happened, the spinner goes away
    }
  }
  const label = busy ? t("ai.running") : wait > 0 ? t("ai.waitSeconds", { sec: wait }) : row.suggestion ? t("ai.again") : t("ai.button");
  return (
    <Button size="sm" variant="secondary" loading={busy} disabled={wait > 0} onClick={() => void run()}>
      {label}
    </Button>
  );
}

/** What the helper proposes for a row. It only proposes: "Apply" uses the normal resolve action. */
export function SuggestionPanel({ row, suggestion }: { row: UnmatchedRow; suggestion: AiSuggestion }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const canOpenLoans = user?.role !== "collector";
  const resolve = useResolve();
  const [ignored, setIgnored] = useState<number | null>(null);
  if (ignored === suggestion.run_id) return null;

  async function apply() {
    if (suggestion.loan_id === null) return;
    try {
      await resolve.mutateAsync({ id: row.id, loan_id: suggestion.loan_id });
      showToast("success", t("ai.applied", { loan: suggestion.loan_id }));
    } catch {
      /* the error is shown as a toast */
    }
  }

  const live = suggestion.mode === "live";
  const canApply = suggestion.action === "post_to_loan" && suggestion.loan_id !== null;
  return (
    <section aria-label={t("ai.panel")} data-testid="ai-panel" className="space-y-2 rounded-md border border-slate-300 bg-slate-50 p-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={actionTone[suggestion.action]}>{t(`ai.action.${suggestion.action}`)}</Badge>
        <Badge tone={confidenceTone[suggestion.confidence]}>{t(`ai.confidence.${suggestion.confidence}`)}</Badge>
        <span title={live ? `${suggestion.provider} · ${suggestion.model}` : undefined} data-testid="ai-source">
          <Badge tone={live ? "blue" : "slate"}>{t(`ai.source.${suggestion.mode}`)}</Badge>
        </span>
        {suggestion.loan_id !== null ? (
          // A collector cannot open loan pages (403): for them the loan number is only text.
          canOpenLoans ? (
            <Link className="font-medium text-teal-800 hover:underline" to={`/loans/${suggestion.loan_id}`}>
              {t("ai.loan")} #{suggestion.loan_id}
            </Link>
          ) : (
            <span className="font-medium">{t("ai.loan")} #{suggestion.loan_id}</span>
          )
        ) : (
          <span className="text-slate-600">{t("ai.noLoan")}</span>
        )}
      </div>
      {suggestion.fallback_reason && <p className="text-xs text-slate-600" data-testid="ai-fallback">{t(`ai.fallback.${suggestion.fallback_reason}`)}</p>}
      {suggestion.reasons.length > 0 && (
        <div>
          <h3 className="font-medium text-slate-900">{t("ai.why")}</h3>
          <ul className="mt-1 space-y-1">
            {suggestion.reasons.map((text, i) => (
              <li key={i} className="flex gap-1.5"><Check className="mt-0.5 size-4 shrink-0 text-emerald-800" aria-hidden="true" />{text}</li>
            ))}
          </ul>
        </div>
      )}
      {suggestion.risks.length > 0 && (
        <div>
          <h3 className="font-medium text-slate-900">{t("ai.check")}</h3>
          <ul className="mt-1 space-y-1">
            {suggestion.risks.map((text, i) => (
              <li key={i} className="flex gap-1.5"><AlertTriangle className="mt-0.5 size-4 shrink-0 text-amber-800" aria-hidden="true" />{text}</li>
            ))}
          </ul>
        </div>
      )}
      <details>
        <summary className="cursor-pointer text-teal-800 underline-offset-2 hover:underline">{t("ai.checked")}</summary>
        {suggestion.steps.length === 0 ? (
          <p className="mt-1 text-slate-600">{t(live ? "ai.noToolsModel" : "ai.noTools")}</p>
        ) : (
          <ul className="mt-1 list-disc pl-5">
            {suggestion.steps.map((step, i) => <li key={i}>{t(`ai.tool.${step.tool}`, { defaultValue: step.tool })} · {t("ai.ms", { ms: step.ms })}</li>)}
          </ul>
        )}
      </details>
      <p className="text-xs text-slate-600">{t("ai.suggestOnly")}</p>
      <div className="flex gap-2">
        {canApply && <Button size="sm" loading={resolve.isPending} onClick={() => void apply()}>{t("ai.apply")}</Button>}
        <Button size="sm" variant="secondary" onClick={() => setIgnored(suggestion.run_id)}>{t("ai.ignore")}</Button>
      </div>
    </section>
  );
}
