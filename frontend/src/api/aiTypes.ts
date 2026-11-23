// Types of the AI suggestions for unmatched bank rows (the API is described in docs/AI_RECONCILIATION.md).

export type AiAction = "post_to_loan" | "needs_human" | "likely_duplicate" | "reject";
export type AiConfidence = "low" | "medium" | "high";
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
  run_id: number;
  created_at: string;
  cached: boolean;
}
export interface AiBatch {
  suggestions: Record<string, AiSuggestion>;
  stopped: "" | "budget" | "time" | "limit";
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
  error: string;
}
