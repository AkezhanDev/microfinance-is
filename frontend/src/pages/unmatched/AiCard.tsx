import { AlertTriangle, CheckCircle2, FileSearch, ShieldAlert, ShieldCheck, Sparkles, UserRound, Wrench, type LucideIcon } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { useResolve } from "../../api/hooks";
import type { AiStep, AiSuggestion, AiVerdict, UnmatchedRow } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { AiLabel } from "../../components/AiMark";
import { Button } from "../../components/Button";
import { cn } from "../../lib/cn";
import { showToast } from "../../lib/toast";

/** Icon + word + colour: the meaning never depends on colour alone. */
const VERDICT: Record<AiVerdict, { Icon: LucideIcon; box: string }> = {
  ready: { Icon: CheckCircle2, box: "border-emerald-700 bg-emerald-50 text-emerald-900" },
  check: { Icon: AlertTriangle, box: "border-amber-700 bg-amber-50 text-amber-900" },
  human: { Icon: UserRound, box: "border-slate-400 bg-slate-100 text-slate-900" },
  blocked: { Icon: ShieldAlert, box: "border-red-700 bg-red-50 text-red-900" },
};
const STEP_ICON: Record<AiStep["kind"], LucideIcon> = { rules: FileSearch, tool: Wrench, model: Sparkles, validation: ShieldCheck };

/** Two answers side by side: the fixed rules alone, and the rules with the assistant. The AI label only where a model wrote. */
export function Compare({ view }: { view: AiSuggestion["view"] }) {
  const { t } = useTranslation();
  if (view.source.kind !== "ai" || !view.rules_only) return null;
  const only = view.rules_only;
  const OnlyIcon = VERDICT[only.verdict].Icon;
  const WithIcon = VERDICT[view.verdict].Icon;
  return (
    <section aria-label={t("ai.compareTitle")} data-testid="ai-compare" className="grid gap-2 sm:grid-cols-2">
      <div className="rounded-xl border border-slate-300 bg-white p-2.5">
        <p className="text-xs font-semibold uppercase text-slate-600">{t("ai.rulesOnly")}</p>
        <p className="mt-1 flex items-center gap-1.5 font-medium" data-testid="ai-compare-rules"><OnlyIcon className="size-4" aria-hidden="true" />{t(`ai.verdict.${only.verdict}`)}{only.loan_id !== null && ` · ${only.loan_id}`}</p>
      </div>
      <div className="rounded-xl border border-ai/40 bg-ai-soft p-2.5">
        <p className="flex flex-wrap items-center justify-between gap-1"><AiLabel>{t("ai.withAssistant")}</AiLabel>
          {view.ai_effect !== "none" && <span data-testid="ai-effect" data-effect={view.ai_effect} className="rounded-full bg-ai px-2 py-0.5 text-xs font-semibold text-snow">{t(view.ai_effect === "helped" ? "ai.helped" : "ai.confirmed")}</span>}
        </p>
        <p className="mt-1 flex items-center gap-1.5 font-medium" data-testid="ai-compare-ai"><WithIcon className="size-4" aria-hidden="true" />{t(`ai.verdict.${view.verdict}`)}{view.preview.loan_id !== null && ` · ${view.preview.loan_id}`}</p>
      </div>
    </section>
  );
}

export function VerdictBar({ verdict, headline }: { verdict: AiVerdict; headline: string }) {
  const { t } = useTranslation();
  const { Icon, box } = VERDICT[verdict];
  return (
    <div className={cn("flex items-start gap-2 rounded-xl border-l-4 p-2.5", box)} data-testid="ai-verdict" data-verdict={verdict}>
      <Icon className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
      <div className="min-w-0">
        <p className="font-semibold">{t(`ai.verdict.${verdict}`)}</p>
        <p data-testid="ai-headline" className="[overflow-wrap:anywhere]">{headline}</p>
      </div>
    </div>
  );
}

function Steps({ steps }: { steps: AiStep[] }) {
  const { t } = useTranslation();
  return (
    <ol className="mt-1 space-y-1" data-testid="ai-steps">
      {steps.map((step, i) => {
        const Icon = STEP_ICON[step.kind];
        return (
          <li key={i} className="flex gap-1.5">
            <Icon className="mt-0.5 size-4 shrink-0 text-slate-600" aria-hidden="true" />
            <span className="min-w-0 [overflow-wrap:anywhere]">
              {step.label}
              {!step.ok && <span className="font-medium text-amber-900"> ({t("ai.attention")})</span>}
              {step.detail && <span className="block text-xs text-slate-600">{step.detail}</span>}
              {step.ms !== null && <span className="text-xs text-slate-600"> · {t("ai.ms", { ms: step.ms })}</span>}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

/** What the helper proposes for a row. It only proposes: "Apply" uses the normal resolve action. */
export function SuggestionPanel({ row, suggestion }: { row: UnmatchedRow; suggestion: AiSuggestion }) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const resolve = useResolve();
  const [ignored, setIgnored] = useState<number | null>(null);
  if (ignored === suggestion.run_id) return null;
  const { view } = suggestion;
  const canOpenLoans = user?.role !== "collector"; // a collector cannot open loan pages (403)
  // The server decides what is allowed; the old rule stays too: only "post to the loan" with a loan number can be applied.
  const canApply = (view.verdict === "ready" || view.verdict === "check") && suggestion.action === "post_to_loan" && suggestion.loan_id !== null;

  async function apply() {
    if (suggestion.loan_id === null) return;
    try {
      await resolve.mutateAsync({ id: row.id, loan_id: suggestion.loan_id });
      showToast("success", t("ai.applied", { loan: suggestion.loan_id }));
    } catch {
      /* the error is shown as a toast */
    }
  }

  return (
    <section aria-label={t("ai.panel")} data-testid="ai-panel" className="space-y-3 rounded-xl border border-slate-300 bg-slate-50 p-3 text-sm">
      <VerdictBar verdict={view.verdict} headline={view.headline} />
      <Compare view={view} />
      <p data-testid="ai-preview" className="font-medium text-slate-900">
        {view.preview.text}
        {view.preview.loan_id !== null && canOpenLoans && (
          <> <Link className="text-teal-800 underline-offset-2 hover:underline" to={`/loans/${view.preview.loan_id}`}>{t("ai.openLoan", { loan: view.preview.loan_id })}</Link></>
        )}
      </p>
      {view.checks.length > 0 && (
        <div>
          <h3 className="font-medium text-slate-900">{t("ai.checksTitle")}</h3>
          <ul className="mt-1 space-y-1" data-testid="ai-checks">
            {view.checks.map((check, i) => (
              <li key={i} className="flex gap-1.5">
                {check.status === "ok"
                  ? <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-800" aria-hidden="true" />
                  : <AlertTriangle className="mt-0.5 size-4 shrink-0 text-amber-800" aria-hidden="true" />}
                <span className="sr-only">{t(check.status === "ok" ? "ai.ok" : "ai.warn")}: </span>
                <span className="[overflow-wrap:anywhere]">{check.text}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <div>
        <h3 className="font-medium text-slate-900">{t("ai.stepsTitle")}</h3>
        <Steps steps={view.steps} />
        {view.model_notes.length > 0 && (
          <details className="mt-2" data-testid="ai-model-notes">
            <summary className="cursor-pointer text-teal-800 underline-offset-2 hover:underline">{t("ai.modelNotes")}</summary>
            <ul className="mt-1 list-disc space-y-1 pl-5 [overflow-wrap:anywhere]">{view.model_notes.map((note, i) => <li key={i}>{note}</li>)}</ul>
          </details>
        )}
      </div>
      <p className="text-xs text-slate-700" data-testid="ai-source">
        <span className="font-medium">{t("ai.sourceLine", { label: view.source.label })}</span>
        {view.source.reason_text && <span data-testid="ai-fallback">. {view.source.reason_text}</span>}
        {view.source.kind === "ai" && suggestion.provider && <span> ({suggestion.provider} · {suggestion.model})</span>}
      </p>
      <div className="flex flex-wrap gap-2">
        {canApply && <Button size="sm" loading={resolve.isPending} onClick={() => void apply()}>{t("ai.apply")}</Button>}
        <Button size="sm" variant="secondary" onClick={() => setIgnored(suggestion.run_id)}>{t("ai.ignore")}</Button>
      </div>
    </section>
  );
}
