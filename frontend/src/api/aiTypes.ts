// Types of the AI suggestions for unmatched bank rows (the API is described in docs/AI_RECONCILIATION.md).

export type AiAction = "post_to_loan" | "needs_human" | "likely_duplicate" | "reject";
export type AiConfidence = "low" | "medium" | "high";
export type AiVerdict = "ready" | "check" | "human" | "blocked";
export interface AiStep {
  kind: "rules" | "tool" | "model" | "validation";
  label: string;
  detail: string;
  ok: boolean;
  ms: number | null;
}
/** The card of a suggestion. Every text is written by the server (by code, not by the model), in the language of the request. */
export interface AiView {
  verdict: AiVerdict;
  can_apply: boolean;
  headline: string;
  preview: { posts: boolean; amount: string | null; currency: string; loan_id: number | null; client: string | null; text: string };
  steps: AiStep[];
  checks: Array<{ status: "ok" | "warn"; text: string }>;
  model_notes: string[]; // written by the model, not verified
  /** What the fixed rules alone said (null: an old run that did not save it). */
  rules_only: { verdict: AiVerdict; loan_id: number | null; can_apply: boolean } | null;
  /** "helped": the checked answer of the model differs from rules only. "confirmed": the same. "none": no model text. */
  ai_effect: "none" | "helped" | "confirmed";
  source: { kind: "ai" | "rules"; label: string; reason_code: string; reason_text: string; wait_seconds?: number };
}
/** A suggestion for one unmatched bank row. It only suggests: a person applies it with "resolve". */
export interface AiSuggestion {
  action: AiAction;
  loan_id: number | null;
  confidence: AiConfidence;
  reasons: string[];
  risks: string[];
  mode: "live" | "stub"; // live = a model helped, stub = fixed templates
  fallback_reason: string; // why the model was not used or not fully used ("" = no reason)
  provider: string;
  model: string;
  steps: Array<{ tool: string; ms: number }>;
  codes?: string[]; // reason codes of a template run (the server writes the texts again in the language of the request)
  rules: { action: AiAction; confidence: AiConfidence };
  view: AiView;
  run_id: number;
  created_at: string;
  cached: boolean;
}
export interface AiRun {
  run_id: number;
  unmatched_id: number;
  bank_ref: string;
  created_at: string;
  user: string | null;
  language: string;
  mode: "live" | "stub";
  fallback_reason: string;
  provider: string;
  model: string;
  tokens: number;
  latency_ms: number;
  rule_action: AiAction;
  rule_confidence: AiConfidence;
  action: AiAction;
  loan_id: number | null;
  confidence: AiConfidence;
  steps: Array<{ tool: string; ms: number }>;
  tools: string[];
  verdict: AiVerdict;
  source: "ai" | "rules";
  error: string;
}
export interface AiRunPage {
  count: number;
  page: number;
  pages: number;
  results: AiRun[];
}
/** Numbers for the tiles above the Unmatched list. No bank text. */
export interface AiSummary {
  open_rows: number;
  with_suggestion: number;
  verdict_counts: Record<AiVerdict, number>;
  source_counts: { ai: number; rules: number };
  fallback_counts: Record<string, number>;
  tokens_24h: number;
  avg_ms: number;
}
