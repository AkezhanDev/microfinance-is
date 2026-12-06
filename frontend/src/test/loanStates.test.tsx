import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import type { ClientLoanCard, LoanDetail } from "../api/types";
import { ClientDashboard } from "../pages/ClientDashboard";
import { ClientStatusCard, DisburseCard } from "../pages/loan/LoanStatusCard";
import { PayoffHowTo } from "../pages/loan/PayoffHowTo";
import { mockApi, renderWithApp } from "./helpers";
import "../i18n";

function loan(patch: Partial<LoanDetail>): LoanDetail {
  return {
    id: 109, status: "applied", review_progress: null, awaiting_disbursement: false, can_disburse: false, balance: null,
    ...patch,
  } as LoanDetail;
}

function card(patch: Partial<ClientLoanCard>): ClientLoanCard {
  return {
    id: 109, client_id: 5, client_name: "Madina", product: "Standard", amount_kzt: "300000.00", term_months: 6,
    status: "applied", balance: null, days_past_due: null, paid_percent: 0, overdue_amount: null, next_payment: null,
    review_progress: null, awaiting_disbursement: false, days_to_next_payment: null, next_payment_due_date: null, ...patch,
  };
}

describe("client status card", () => {
  it("applied: shows how many approvals there are, and no buttons", () => {
    render(<ClientStatusCard loan={loan({ status: "applied", review_progress: { have: 1, need: 2 } })} />);
    expect(screen.getByText("Under review")).toBeInTheDocument();
    expect(screen.getByText(/Approvals: 1 of 2/)).toBeInTheDocument();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("approved: says the loan waits for the disbursement and what happens next", () => {
    render(<ClientStatusCard loan={loan({ status: "approved", awaiting_disbursement: true })} />);
    expect(screen.getByText("Approved. Waiting for disbursement")).toBeInTheDocument();
    expect(screen.getByText(/You can pay after the loan officer disburses the loan/)).toBeInTheDocument();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("rejected: says only that the loan is not approved", () => {
    render(<ClientStatusCard loan={loan({ status: "rejected" })} />);
    expect(screen.getByText("Not approved")).toBeInTheDocument();
  });

  it("closed: shows a summary with the total paid", () => {
    const balance = { total_due: "340000.00", total_paid: "340000.00", balance: "0.00", overdue_amount: "0.00", days_past_due: 0, paid_percent: 100 };
    render(<ClientStatusCard loan={loan({ status: "closed", balance })} />);
    expect(screen.getByText("Loan closed")).toBeInTheDocument();
    expect(screen.getByText(/Total paid: 340 000 KZT/)).toBeInTheDocument();
  });

  it("disbursed: shows nothing here (the payment cards are shown instead)", () => {
    const { container } = render(<ClientStatusCard loan={loan({ status: "disbursed" })} />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("disburse card (staff)", () => {
  it("appears only when the server allows the disbursement, and calls the action", async () => {
    const onDisburse = vi.fn();
    const { rerender } = render(<DisburseCard loan={loan({ status: "approved", can_disburse: false })} loading={false} onDisburse={onDisburse} />);
    expect(screen.queryByRole("button")).toBeNull();
    rerender(<DisburseCard loan={loan({ status: "approved", can_disburse: true })} loading={false} onDisburse={onDisburse} />);
    expect(screen.getByText("Approved: disburse the loan")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Disburse the loan" }));
    expect(onDisburse).not.toHaveBeenCalled(); // first "Are you sure?" with the loan and the amount
    const dialog = screen.getByRole("dialog", { hidden: true });
    expect(dialog).toHaveTextContent(/Disburse .* KZT on loan #\d+\?/);
    await userEvent.click(within(dialog).getByRole("button", { name: "Disburse the loan", hidden: true }));
    expect(onDisburse).toHaveBeenCalledTimes(1);
  });
});

describe("dashboard card state line", () => {
  it("shows one line for loans that are not active yet and none for an active loan", async () => {
    mockApi(() => ({ body: null }));
    renderWithApp(
      <ClientDashboard loans={[
        card({ id: 1, status: "applied", review_progress: { have: 0, need: 1 } }),
        card({ id: 2, status: "approved", awaiting_disbursement: true }),
        card({ id: 3, status: "rejected" }),
        card({ id: 4, status: "disbursed" }),
      ]} />,
    );
    const lines = screen.getAllByTestId("loan-card-state").map((el) => el.textContent);
    expect(lines).toEqual(["Under review · approvals: 0 of 1", "Approved · waiting for disbursement", "Not approved"]);
  });
});

describe("payoff explanation", () => {
  it("has a panel with three lines", async () => {
    render(<MemoryRouter><PayoffHowTo /></MemoryRouter>);
    await userEvent.click(screen.getByText("How is it calculated"));
    expect(screen.getAllByRole("listitem")).toHaveLength(3);
  });
});
