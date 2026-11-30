import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi, afterEach } from "vitest";

import type { LoanAiReview, LoanDetail } from "../api/types";
import { AiReviewCard } from "../pages/loan/LoanAiReview";
import { ApprovalCard } from "../pages/loan/LoanApproval";
import { mockApi, renderWithApp } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

const loan = {
  id: 7, status: "applied", can_decide: true, creator_blocked: false, decisions: [],
  approval: { have: 0, need: 1, needs_risk_manager: false, missing_risk: false, has_risk: false },
} as unknown as LoanDetail;

function review(over: Partial<LoanAiReview> = {}, ai: Partial<LoanAiReview["ai"]> = {}): LoanAiReview {
  return {
    loan_id: 7, verdict: "check", base_verdict: "check", mode: "live",
    formulas: {
      affordability: { payment_kzt: "53000.00", income_kzt: "140000.00", percent: 37, limit_percent: 35, formula: "Payment 53,000 KZT / income 140,000 KZT = 37%" },
      late: { overdue_installments: 1, paid_late_before: 0 }, history: { other_loans: 2, active: 1 },
      checks: [{ code: "ratio_check", level: "check", text: "The monthly payment is 37% of the income. Above 35% needs a check." }],
    },
    ai: { status: "ok", reason_code: "", reason: "", summary: "A short loan with a tight budget.", flags: [{ field: "income", text: "Income is close to the payment." }],
          questions: ["What is your second income?"], provider: "groq", model: "m", notice: "", ...ai },
    ...over,
  };
}

describe("loan officer assistant block", () => {
  it("shows the verdict with word and icon, the formulas in one line, and the AI text apart", async () => {
    mockApi(() => ({ body: review() }));
    renderWithApp(<AiReviewCard loan={loan} />);
    const verdict = await screen.findByTestId("review-verdict");
    expect(verdict).toHaveTextContent("Check manually");
    expect(verdict).toHaveAttribute("data-verdict", "check");
    expect(screen.getByText("Payment 53,000 KZT / income 140,000 KZT = 37%")).toBeInTheDocument();
    const formulas = screen.getByRole("region", { name: "Calculated by formulas" });
    expect(within(formulas).getByText("Checked by the system")).toBeInTheDocument();
    expect(formulas).not.toHaveTextContent("A short loan with a tight budget");
    const ai = screen.getByTestId("review-ai");
    expect(within(ai).getByText("Written by AI")).toBeInTheDocument();
    expect(ai).toHaveTextContent("A short loan with a tight budget.");
    expect(ai).toHaveTextContent("Income: Income is close to the payment.");
    expect(ai).toHaveTextContent("What is your second income?");
  });

  it("says why the AI part is empty when the AI is off", async () => {
    mockApi(() => ({ body: review({ verdict: "ok", mode: "stub" }, { status: "off", reason_code: "mode_off", reason: "The AI helper is switched off on this server. Only the formulas are shown.", summary: "", flags: [], questions: [] }) }));
    renderWithApp(<AiReviewCard loan={loan} />);
    const ai = await screen.findByTestId("review-ai");
    expect(ai).toHaveAttribute("data-status", "off");
    expect(ai).toHaveTextContent("AI is off");
    expect(ai).toHaveTextContent("switched off on this server");
    expect(screen.getByTestId("review-verdict")).toHaveTextContent("Can approve");
  });

  it("names the three verdicts", async () => {
    mockApi(() => ({ body: review({ verdict: "risk" }) }));
    renderWithApp(<AiReviewCard loan={loan} />);
    expect(await screen.findByTestId("review-verdict")).toHaveTextContent("High risk");
  });

  it("a failed request still leaves the decision possible", async () => {
    mockApi(() => ({ status: 500, body: { detail: "x", code: "server_error", fields: {} } }));
    renderWithApp(<AiReviewCard loan={loan} />);
    expect(await screen.findByText("Assistant unavailable")).toBeInTheDocument();
  });

  it("is not asked for a loan that is not waiting for a decision", async () => {
    const calls = mockApi(() => ({ body: review() }));
    renderWithApp(<AiReviewCard loan={{ ...loan, status: "approved" } as LoanDetail} />);
    expect(calls.filter((c) => c.url.includes("ai-review"))).toHaveLength(0);
  });

  it("the decision buttons stay, with the line 'the decision is yours' above them", () => {
    mockApi(() => ({ body: {} }));
    renderWithApp(<ApprovalCard loan={loan} />);
    expect(screen.getByText("Recommendation, the decision is yours")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Approve" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reject" })).toBeInTheDocument();
  });
});
