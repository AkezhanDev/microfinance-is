import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { ClientLoanCard, PaymentIntent, Trust } from "../api/types";
import { Layout } from "../components/Layout";
import AccountPage from "../pages/AccountPage";
import { ActionLabel } from "../pages/AuditTable";
import { ClientDashboard } from "../pages/ClientDashboard";
import MockBankPage from "../pages/MockBankPage";
import { me, mockApi, renderWithApp } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

const trust: Trust = {
  level: 1, name: "reliable", effective_level: 1, clean_loans: 1, extra: 0, paused: false, limit_kzt: "600000.00",
  discount_percent: 1, next: null, ladder: [], lines: [],
};

describe("audit labels", () => {
  it("shows a translated label and keeps the raw code in the tooltip", async () => {
    mockApi(() => ({ body: null }));
    renderWithApp(<ActionLabel code="payment.post" />);
    const label = await screen.findByText("Payment posted");
    expect(label).toHaveAttribute("title", "payment.post");
  });

  it("falls back to the raw code for an unknown action", async () => {
    mockApi(() => ({ body: null }));
    renderWithApp(<ActionLabel code="nobody.knows" />);
    expect(await screen.findByText("nobody.knows")).toBeInTheDocument();
  });
});

describe("account page", () => {
  const user = me("client", ["dashboard", "trust"]);

  it("the checklist follows what the person types", async () => {
    mockApi(() => ({ body: user }));
    renderWithApp(<AccountPage />);
    const input = await screen.findByLabelText("New password");
    const list = screen.getByText("At least 10 characters").closest("li")!;
    expect(list).toHaveClass("text-slate-600");
    await userEvent.type(input, "abcdefghij1");
    expect(list).toHaveClass("text-emerald-800");
    expect(screen.getByText("A digit").closest("li")).toHaveClass("text-emerald-800");
    expect(screen.getByText("The same text in both new password fields").closest("li")).toHaveClass("text-slate-600");
  });

  it("sends the form and never shows the password in a message", async () => {
    const calls = mockApi((url) => ({ body: url.includes("change-password") ? { detail: "ok" } : user }));
    renderWithApp(<AccountPage />);
    await userEvent.type(await screen.findByLabelText("Current password"), "Old-pass-123");
    await userEvent.type(screen.getByLabelText("New password"), "New-pass-4567");
    await userEvent.type(screen.getByLabelText("Repeat the new password"), "New-pass-4567");
    await userEvent.click(screen.getByRole("button", { name: "Change password" }));
    const toast = await screen.findByText("Your password was changed.");
    expect(toast.textContent).not.toContain("New-pass");
    const call = calls.find((c) => c.url.includes("change-password"))!;
    expect(JSON.parse(String(call.init?.body))).toEqual({
      current_password: "Old-pass-123", new_password: "New-pass-4567", repeat: "New-pass-4567",
    });
    expect(screen.getByLabelText("New password")).toHaveValue("");
  });

  it("shows the error of the server under the field", async () => {
    mockApi((url) =>
      url.includes("change-password")
        ? { status: 400, body: { detail: "x", code: "wrong_password", fields: { current_password: "The current password is wrong." } } }
        : { body: user });
    renderWithApp(<AccountPage />);
    await userEvent.type(await screen.findByLabelText("Current password"), "bad");
    await userEvent.click(screen.getByRole("button", { name: "Change password" }));
    expect(await screen.findByText("The current password is wrong.")).toBeInTheDocument();
  });
});

describe("client dashboard", () => {
  const card: ClientLoanCard = {
    id: 101, client_id: 1, client_name: "A", product: "Standard", amount_kzt: "500000.00", term_months: 12, status: "disbursed",
    balance: "300000.00", days_past_due: 12, paid_percent: 33, overdue_amount: "47279.80",
    next_payment: { total_kzt: "94559.60", overdue_kzt: "47279.80", next: { number: 5, due_date: "2026-12-01", amount_kzt: "47279.80" } },
    review_progress: null, awaiting_disbursement: false, days_to_next_payment: -12, next_payment_due_date: "2026-11-12",
  };

  it("each card is a link with progress, next payment and an overdue notice", async () => {
    mockApi(() => ({ body: trust }));
    renderWithApp(<ClientDashboard loans={[card]} />);
    const link = screen.getByTestId("loan-card");
    expect(link).toHaveAttribute("href", "/loans/101");
    expect(screen.getByRole("progressbar")).toHaveAttribute("aria-valuenow", "33");
    expect(link).toHaveTextContent("Next payment: 47 280 KZT");
    expect(link).toHaveTextContent("Overdue: 47 280 KZT");
    expect(await screen.findByText("Level 1 of 4")).toBeInTheDocument(); // the trust card
  });
});

describe("demo bank page", () => {
  const intent: PaymentIntent = {
    code: "MB-ABCDEFGHIJKL", kind: "installment", status: "pending", amount_kzt: "94559.60",
    expires_at: "2026-11-15T13:00+05:00", paid_at: null, loan: { id: 101, product: "Standard", client_name: "A" },
  };

  it("is marked as a demo and the confirm button is safe against a double click", async () => {
    let confirms = 0;
    mockApi((url) => {
      if (url.endsWith("/confirm/")) {
        confirms += 1;
        return { body: { ...intent, status: "paid", result: "paid", reason: "" } };
      }
      return { body: intent };
    });
    renderWithApp(<Routes><Route path="/mock-bank/:code" element={<MockBankPage />} /></Routes>, "/mock-bank/MB-ABCDEFGHIJKL");
    expect(await screen.findByText("DEMO")).toBeInTheDocument();
    const button = screen.getByRole("button", { name: "Confirm payment" });
    fireEvent.click(button);
    fireEvent.click(button); // the second click comes while the first call is running
    expect(await screen.findByText("Payment confirmed")).toBeInTheDocument();
    expect(confirms).toBe(1);
    expect(screen.getByRole("link", { name: /Back to the loan/ })).toHaveAttribute("href", "/loans/101");
  });

  it("shows why nothing was paid when the request expired", async () => {
    mockApi((url) =>
      url.endsWith("/confirm/")
        ? { body: { ...intent, status: "expired", result: "expired", reason: "The amount to pay has changed. Please start again." } }
        : { body: intent });
    renderWithApp(<Routes><Route path="/mock-bank/:code" element={<MockBankPage />} /></Routes>, "/mock-bank/MB-ABCDEFGHIJKL");
    await userEvent.click(await screen.findByRole("button", { name: "Confirm payment" }));
    expect(await screen.findByText("Payment not made")).toBeInTheDocument();
    expect(screen.getByText("The amount to pay has changed. Please start again.")).toBeInTheDocument();
  });
});

describe("header", () => {
  it("has a round button with the initials that opens My account", async () => {
    mockApi(() => ({ body: { ...me("client", ["dashboard", "trust"]), display_name: "Aigerim Bekova" } }));
    renderWithApp(<Layout />);
    const button = await screen.findByTestId("account-initials");
    expect(button).toHaveTextContent("AB");
    expect(button).toHaveAttribute("href", "/account");
    await waitFor(() => expect(screen.getByRole("navigation", { name: "Main" })).toHaveTextContent("Trust ladder"));
  });
});
