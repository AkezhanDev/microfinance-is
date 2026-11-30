import type { AiVerdict, AiView, UnmatchedRow } from "../api/types";

/** The card that the server builds. */
export function cardView(verdict: AiVerdict = "check", patch: Partial<AiView> = {}): AiView {
  const posts = verdict === "ready" || verdict === "check";
  return {
    verdict, can_apply: posts, headline: posts ? "I suggest posting to loan 101." : "A person must decide: possible duplicate of an earlier payment.",
    preview: posts
      ? { posts: true, amount: "47279.80", currency: "KZT", loan_id: 101, client: null, text: "Apply will post 47 279.80 KZT to loan 101. Nothing is posted until you press Apply." }
      : { posts: false, amount: null, currency: "KZT", loan_id: null, client: null, text: "Nothing will be posted. Enter a loan number and press Post, or Ignore." },
    steps: [{ kind: "rules", label: "Read the payment text and amount", detail: "47 279.80 KZT, 2026-11-10", ok: true, ms: null },
      { kind: "model", label: "No AI model was used", detail: "AI is switched off, so only fixed rules were used", ok: true, ms: null }],
    checks: [{ status: "ok", text: "Loan 101 is active." }, { status: "warn", text: "The amount 47 279.80 KZT does not equal the next installment 50 000 KZT." }],
    model_notes: [], rules_only: { verdict, loan_id: posts ? 101 : null, can_apply: posts }, ai_effect: "none", source: { kind: "rules", label: "Rules only", reason_code: "mode_off", reason_text: "AI is switched off, so only fixed rules were used" },
    ...patch,
  };
}

export function summary(rows: UnmatchedRow[]) {
  const counts = { ready: 0, check: 0, human: 0, blocked: 0 };
  for (const r of rows) if (r.suggestion) counts[r.suggestion.view.verdict] += 1;
  return { open_rows: rows.length, with_suggestion: rows.filter((r) => r.suggestion).length, verdict_counts: counts,
    source_counts: { ai: 0, rules: rows.length }, fallback_counts: {}, tokens_24h: 0, avg_ms: 0 };
}

