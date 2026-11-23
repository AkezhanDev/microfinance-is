import type { UseQueryResult } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/client";
import type { LoanDetail } from "../api/types";
import { StatusBadge } from "../components/Badge";
import { ProgressChart } from "../components/charts/ProgressChart";
import { QueryBoundary } from "../components/States";
import i18n from "../i18n";
import { ClientDashboard } from "../pages/ClientDashboard";
import { ClientStatusCard } from "../pages/loan/LoanStatusCard";
import { mockApi, renderWithApp } from "./helpers";

afterEach(async () => {
  await i18n.changeLanguage("en");
});

/** A query in a given state (only the fields QueryBoundary reads). */
function query(state: Partial<UseQueryResult<string>>) {
  return { isPending: false, isError: false, data: "ok", refetch: vi.fn(), ...state } as unknown as UseQueryResult<string>;
}

function show(result: UseQueryResult<string>) {
  return render(<MemoryRouter><QueryBoundary query={result}>{(data) => <p>data: {data}</p>}</QueryBoundary></MemoryRouter>);
}

describe("states of a client page", () => {
  it("shows a loading message while the data comes", () => {
    show(query({ isPending: true }));
    expect(screen.getByRole("status")).toHaveTextContent("Loading");
  });

  it("shows the server text on an error and lets the person try again", async () => {
    const refetch = vi.fn();
    show(query({ isError: true, error: new ApiError(500, "The server had a problem.", "error"), refetch }));
    expect(screen.getByRole("alert")).toHaveTextContent("The server had a problem.");
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });

  it("shows a plain message when the network is down", () => {
    show(query({ isError: true, error: new ApiError(0, "The server cannot be reached. Check your connection and try again.", "network") }));
    expect(screen.getByRole("alert")).toHaveTextContent("The server cannot be reached");
  });

  it("a 403 and a 404 have their own pages, not a raw error", () => {
    const { unmount } = show(query({ isError: true, error: new ApiError(403, "x", "permission_denied") }));
    expect(screen.getByText("Your role has no access to this page.")).toBeInTheDocument();
    unmount();
    show(query({ isError: true, error: new ApiError(404, "x", "not_found") }));
    expect(screen.getByText("This page does not exist.")).toBeInTheDocument();
  });

  it("shows the data when it is there", () => {
    show(query({}));
    expect(screen.getByText("data: ok")).toBeInTheDocument();
  });
});

describe("no raw codes on client screens", () => {
  it.each(["en", "ru", "kk"])("every loan status has a translated badge in %s", async (language) => {
    await i18n.changeLanguage(language);
    for (const status of ["applied", "approved", "rejected", "disbursed", "closed", "pending", "paid", "late"]) {
      const { unmount } = render(<StatusBadge status={status} />);
      expect(screen.getByText(/\S/).textContent).not.toBe(status);
      unmount();
    }
  });

  it("the status cards are a live region for a screen reader", () => {
    render(<ClientStatusCard loan={{ id: 1, status: "approved", review_progress: null, awaiting_disbursement: true, balance: null } as unknown as LoanDetail} />);
    expect(screen.getByRole("status")).toHaveTextContent("Waiting for disbursement");
  });
});

describe("the plural-free texts of the batch button", () => {
  it.each(["en", "ru", "kk"])("%s: one row and many rows read well (no '1 rows')", async (language) => {
    await i18n.changeLanguage(language);
    expect(i18n.t("ai.batchDone", { count: 1 })).toMatch(/1\./);
    expect(i18n.t("ai.batchDone", { count: 5 })).toMatch(/5\./);
    expect(i18n.t("ai.batchDone", { count: 1 })).not.toMatch(/rows were/);
  });
});

describe("keyboard and screen reader on client screens", () => {
  it("a dashboard card is one link that the Tab key reaches", async () => {
    mockApi(() => ({ body: null }));
    renderWithApp(<ClientDashboard loans={[{
      id: 101, client_id: 1, client_name: "A", product: "Standard", amount_kzt: "500000.00", term_months: 12, status: "disbursed", balance: "300000.00",
      days_past_due: 0, paid_percent: 33, overdue_amount: null, next_payment: null, review_progress: null, awaiting_disbursement: false,
      days_to_next_payment: 5, next_payment_due_date: "2026-12-01",
    }]} />);
    await userEvent.tab();
    expect(screen.getByTestId("loan-card")).toHaveFocus();
  });

  it("the progress chart has a text version for a screen reader", () => {
    render(<ProgressChart principal={{ total_kzt: "100000.00", paid_kzt: "25000.00", left_kzt: "75000.00" }} />);
    expect(screen.getByTestId("progress-chart")).toHaveAttribute("aria-label", "Repayment progress");
    expect(screen.getByRole("img").querySelector("title")).toHaveTextContent("Principal paid: 25 000 of 100 000 KZT (25%)");
  });
});
