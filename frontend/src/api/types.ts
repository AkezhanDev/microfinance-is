// Shapes of the API answers. Money is text ("1111613.60"), dates are ISO text.

export type Role = "loan_officer" | "risk_manager" | "collector" | "admin" | "client";
export type MenuItem =
  | "dashboard" | "clients" | "loans" | "payments" | "import" | "unmatched"
  | "collections" | "search" | "reports" | "backup" | "audit" | "users" | "products" | "trust";
export type LoanStatus = "applied" | "approved" | "rejected" | "disbursed" | "closed";

export interface Me {
  username: string;
  display_name: string;
  role: Role;
  language: string;
  menu: MenuItem[];
  can_new_loan: boolean;
  can_new_client: boolean;
}

export interface Page<T> {
  count: number;
  page: number;
  pages: number;
  results: T[];
}

export interface ClientShort {
  id: number;
  full_name: string;
  masked_iin: string;
  phone: string;
  city: string;
  monthly_income_kzt: string;
}
export interface ClientFull extends ClientShort {
  iin: string;
  created_at: string;
}
export interface ClientDetail extends ClientFull {
  loans: LoanRow[];
}
export interface ClientInput {
  iin: string;
  full_name: string;
  phone: string;
  city: string;
  monthly_income_kzt: string;
}

export interface LoanRow {
  id: number;
  client_id: number;
  client_name: string;
  product: string;
  amount_kzt: string;
  term_months: number;
  status: LoanStatus;
  balance: string | null;
  days_past_due: number | null;
}
/** A loan card on the client dashboard. */
export interface ClientLoanCard extends LoanRow {
  paid_percent: number;
  overdue_amount: string | null;
  next_payment: NextPayment | null;
  review_progress: ReviewProgress | null; // only while the loan is under review
  awaiting_disbursement: boolean; // approved, not paid out yet
  days_to_next_payment: number | null; // negative = overdue
  next_payment_due_date: string | null;
}
export interface ShortLoan {
  id: number;
  client_name: string;
  amount_kzt: string;
  status: LoanStatus;
}

export interface Balance {
  total_due: string;
  total_paid: string;
  balance: string;
  overdue_amount: string;
  days_past_due: number;
  paid_percent: number;
}
export interface NextPayment {
  total_kzt: string; // overdue + the next installment (what "Pay the next payment" costs)
  overdue_kzt: string;
  next: { number: number; due_date: string; amount_kzt: string } | null;
}
export interface Installment {
  number: number;
  due_date: string;
  principal_kzt: string;
  interest_kzt: string;
  amount_due_kzt: string;
  paid_kzt: string;
  status: "pending" | "paid" | "late" | "restructured";
}
export interface Decision {
  decision: "approve" | "reject";
  employee: string;
  decided_at: string;
  comment: string;
}
export interface LoanChange {
  id: number;
  loan_id: number;
  status: "pending" | "approved" | "rejected";
  requested_by: string;
  decided_by: string | null;
  old_term_months: number;
  new_term_months: number;
  remaining_kzt: string;
  comment: string;
  requested_at: string;
}
export interface PaymentRow {
  id: number;
  paid_at: string;
  bank_ref: string;
  loan_id: number;
  client_name: string | null;
  amount_kzt: string;
}
/** Only two numbers: the client does not see who decided. */
export interface ReviewProgress {
  have: number;
  need: number;
}
/** Paid and left principal of a loan (for the progress chart). */
export interface PrincipalProgress {
  total_kzt: string;
  paid_kzt: string;
  left_kzt: string;
}
export interface Approval {
  have: number;
  need: number;
  has_risk: boolean;
  missing_risk: boolean;
  needs_risk_manager: boolean;
}
export interface Payoff {
  due_now_kzt: string;
  future_principal_kzt: string;
  fee_kzt: string;
  saved_interest_kzt: string;
  total_kzt: string;
}
export interface LoanDetail {
  id: number;
  status: LoanStatus;
  client: { id: number; full_name: string };
  product: string;
  officer: string;
  amount_kzt: string;
  term_months: number;
  rate_percent: string;
  applied_at: string;
  disbursed_at: string | null;
  balance: Balance | null;
  installments: Installment[];
  payments: PaymentRow[];
  pending_change: LoanChange | null;
  changes: LoanChange[];
  score: number | null;
  band: "low" | "medium" | "high" | null;
  score_lines: string[];
  approval: Approval | null;
  review_progress: ReviewProgress | null;
  awaiting_disbursement: boolean;
  days_to_next_payment: number | null;
  next_payment_due_date: string | null;
  principal: PrincipalProgress | null;
  decisions: Decision[];
  can_decide: boolean;
  creator_blocked: boolean;
  can_disburse: boolean;
  can_ask_restructure: boolean;
  can_decide_change: boolean;
  can_close_early: boolean;
  payoff: Payoff | null;
  next_payment: NextPayment | null;
  can_pay_online: boolean;
  can_close_online: boolean;
}
export interface LoanInput {
  client: number;
  product: number;
  amount_kzt: string;
  term_months: number;
}

export interface LateRow {
  loan_id: number;
  full_name: string;
  phone: string;
  overdue_amount: string;
  days_past_due: number;
}
export interface AuditRow {
  id: number;
  created_at: string;
  user: string | null;
  action: string;
  object_type: string;
  object_id: string;
  detail: string;
}
export interface Summary {
  active_loans: number;
  late_loans: number;
  outstanding: string;
  overdue_amount: string;
  par30_amount: string;
  par30_percent: string;
}
export interface Dashboard {
  today: string;
  role: Role;
  summary: Summary | null;
  my_loans: ClientLoanCard[] | null;
  waiting: ShortLoan[] | null;
  to_disburse: ShortLoan[] | null;
  awaiting_disbursement: number | null;
  my_latest: ShortLoan[] | null;
  pending_changes: Array<LoanChange & { client_name: string }> | null;
  late_rows: LateRow[] | null;
  unmatched_open: number | null;
  audit_rows: AuditRow[] | null;
}

export interface ImportLine {
  line: number;
  outcome: "posted" | "duplicate" | "unmatched" | "invalid";
  message: string;
}
export interface ImportResult {
  posted: number;
  duplicates: number;
  unmatched: number;
  invalid: number;
  lines: ImportLine[];
}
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
  rules: { action: AiAction; confidence: AiConfidence };
  run_id: number;
  created_at: string;
  cached: boolean;
}
export interface AiBatch {
  suggestions: Record<string, AiSuggestion>;
  stopped: "" | "budget";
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
export interface UnmatchedRow {
  id: number;
  bank_ref: string;
  raw_loan_ref: string;
  raw_amount: string;
  raw_date: string;
  reason: string;
  status: "open" | "resolved" | "dismissed";
  note: string;
  description: string; // the bank text: untrusted, shown as plain text
  suggestion: AiSuggestion | null; // the last saved suggestion
  posted_to_loan: number | null;
}

export interface SearchResult {
  q: string;
  clients: ClientShort[];
  loans: ShortLoan[];
  payments: PaymentRow[];
}
export interface Reports {
  summary: Summary;
  by_status: Array<{ status: LoanStatus; count: number; total: string }>;
  by_officer: Array<{ officer: string; count: number; total: string }>;
  late_by_officer: Array<{ officer: string; count: number; late: string }>;
}

export interface Product {
  id: number;
  name: string;
  rate_percent: string;
  min_amount_kzt: string;
  max_amount_kzt: string;
  min_term_months: number;
  max_term_months: number;
  is_active: boolean;
  description: string; // in the language of the request (English when that text is blank)
  description_en: string;
  description_ru: string;
  description_kk: string;
  early_repayment_fee_percent: string;
}
// To save a product, `description` is the English text (description_en is only for reading).
export type ProductInput = Omit<Product, "id" | "description_en">;
export interface UserRow {
  id: number;
  username: string;
  full_name: string;
  role: Role | null;
  is_active: boolean;
}
export interface UserInput {
  username: string;
  full_name: string;
  role: string;
  password?: string;
  is_active: boolean;
}

export interface TrustStep {
  level: number;
  name: "newcomer" | "reliable" | "trusted" | "premium" | "gold";
  limit_kzt: string;
  discount_percent: number;
}
export interface Trust {
  level: number;
  name: TrustStep["name"];
  effective_level: number;
  clean_loans: number;
  extra: number;
  paused: boolean;
  limit_kzt: string;
  discount_percent: number;
  next: (TrustStep & { clean_loans_needed: number }) | null;
  ladder: TrustStep[];
  lines: string[];
}

export interface PaymentIntent {
  code: string;
  kind: "installment" | "early_close";
  status: "pending" | "paid" | "expired" | "cancelled";
  amount_kzt: string;
  expires_at: string | null;
  paid_at: string | null;
  loan: { id: number; product: string; client_name: string };
}
export interface IntentResult extends PaymentIntent {
  result: "paid" | "expired";
  reason: string;
}
