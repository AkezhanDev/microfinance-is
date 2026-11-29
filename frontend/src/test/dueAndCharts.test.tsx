import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";

import type { ClientLoanCard, Installment, LoanDetail } from "../api/types";
import { DueNote } from "../components/DueNote";
import { ProgressChart } from "../components/charts/ProgressChart";
import { ScheduleChart } from "../components/charts/ScheduleChart";
import i18n from "../i18n";
import { ClientDashboard } from "../pages/ClientDashboard";
import { LoanCharts } from "../pages/loan/LoanCharts";
import { mockApi, renderWithApp } from "./helpers";

afterEach(async () => {
  await i18n.changeLanguage("en");
});

function inst(number: number, status: Installment["status"], principal = "80000.00", interest = "20000.00"): Installment {
  return {
    number, due_date: `2026-${String(number + 8).padStart(2, "0")}-21`, principal_kzt: principal, interest_kzt: interest,
    amount_due_kzt: (Number(principal) + Number(interest)).toFixed(2), paid_kzt: status === "paid" ? "100000.00" : "0.00", status,
  };
}

function card(patch: Partial<ClientLoanCard>): ClientLoanCard {
  return {
    id: 101, client_id: 1, client_name: "A", product: "Standard", amount_kzt: "500000.00", term_months: 12, status: "disbursed", balance: "300000.00",
    days_past_due: 0, paid_percent: 33, overdue_amount: null, next_payment: null, review_progress: null, awaiting_disbursement: false,
    days_to_next_payment: 27, next_payment_due_date: "2026-12-21", ...patch,
  };
}

describe("days to the next payment", () => {
  it("says 'Due today' for 0", () => {
    render(<DueNote days={0} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Due today");
    expect(screen.getByTestId("due-note")).toHaveAttribute("data-state", "today");
  });

  it("counts the days ahead with the right plural", () => {
    const { rerender } = render(<DueNote days={1} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Next payment in 1 day");
    rerender(<DueNote days={5} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Next payment in 5 days");
    expect(screen.getByTestId("due-note")).toHaveAttribute("data-state", "later");
  });

  it("says how many days a payment is overdue", () => {
    const { rerender } = render(<DueNote days={-1} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Overdue by 1 day");
    expect(screen.getByTestId("due-note")).toHaveAttribute("data-state", "late");
    rerender(<DueNote days={-12} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Overdue by 12 days");
  });

  it("has an icon and words (not only a colour)", () => {
    render(<DueNote days={-3} />);
    const note = screen.getByTestId("due-note");
    expect(note.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
    expect(note.textContent?.trim().length).toBeGreaterThan(5);
  });

  it("shows nothing when nothing is due", () => {
    const { container } = render(<DueNote days={null} />);
    expect(container).toBeEmptyDOMElement();
  });

  it.each([[1, "день"], [2, "дня"], [4, "дня"], [5, "дней"], [11, "дней"], [21, "день"], [22, "дня"], [25, "дней"]])(
    "Russian plural for %i days: %s", async (days, word) => {
      await i18n.changeLanguage("ru");
      render(<DueNote days={days} />);
      expect(screen.getByTestId("due-note")).toHaveTextContent(`Следующий платёж через ${days} ${word}`);
    });

  it("Russian overdue and today", async () => {
    await i18n.changeLanguage("ru");
    const { rerender } = render(<DueNote days={-3} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Просрочка 3 дня");
    rerender(<DueNote days={0} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Платёж сегодня");
  });

  it("Kazakh text", async () => {
    await i18n.changeLanguage("kk");
    const { rerender } = render(<DueNote days={7} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Келесі төлемге 7 күн қалды");
    rerender(<DueNote days={-2} />);
    expect(screen.getByTestId("due-note")).toHaveTextContent("Төлем 2 күнге кешіктірілді");
  });

  it("the dashboard card shows it, and a loan that is not active shows nothing", () => {
    mockApi(() => ({ body: null }));
    renderWithApp(<ClientDashboard loans={[card({}), card({ id: 102, status: "approved", days_to_next_payment: null, next_payment_due_date: null })]} />);
    const notes = screen.getAllByTestId("due-note");
    expect(notes).toHaveLength(1);
    expect(notes[0]).toHaveTextContent("Next payment in 27 days");
  });

  it("an overdue card shows the amount once and the days once", () => {
    mockApi(() => ({ body: null }));
    renderWithApp(<ClientDashboard loans={[card({ days_to_next_payment: -12, overdue_amount: "47279.80", days_past_due: 12 })]} />);
    const link = screen.getByTestId("loan-card");
    expect(link).toHaveTextContent("Overdue: 47 280 KZT");
    expect(within(link).getAllByText(/Overdue by 12 days/)).toHaveLength(1);
    expect(link.textContent).not.toMatch(/days late/i); // the days are not written twice
  });

  it("a client without loans gets a clear empty state", () => {
    mockApi(() => ({ body: null }));
    renderWithApp(<ClientDashboard loans={[]} />);
    expect(screen.getByTestId("no-loans")).toHaveTextContent("You have no loans yet. A loan officer makes the application for you.");
  });
});

describe("progress chart", () => {
  const principal = { total_kzt: "400000.00", paid_kzt: "100000.00", left_kzt: "300000.00" };

  it("draws the paid share and says the same in words", () => {
    render(<ProgressChart principal={principal} />);
    const svg = screen.getByRole("img", { name: "Principal paid: 100 000 of 400 000 KZT (25%)" });
    const rects = svg.querySelectorAll("rect");
    expect(rects[1]).toHaveAttribute("width", "150"); // 25% of 600
    expect(screen.getByText("Principal paid")).toBeInTheDocument();
    expect(screen.getByText(/100 000 KZT · 25%/)).toBeInTheDocument();
    expect(screen.getByText(/300 000 KZT/)).toBeInTheDocument();
  });

  it("a loan with nothing paid and a closed loan", () => {
    const { rerender } = render(<ProgressChart principal={{ total_kzt: "200000.00", paid_kzt: "0.00", left_kzt: "200000.00" }} />);
    expect(screen.getByRole("img")).toHaveAttribute("aria-label", expect.stringContaining("(0%)"));
    rerender(<ProgressChart principal={{ total_kzt: "200000.00", paid_kzt: "200000.00", left_kzt: "0.00" }} />);
    expect(screen.getByRole("img").querySelectorAll("rect")[1]).toHaveAttribute("width", "600");
  });

  it("does not divide by zero", () => {
    render(<ProgressChart principal={{ total_kzt: "0.00", paid_kzt: "0.00", left_kzt: "0.00" }} />);
    expect(screen.getByRole("img")).toHaveAttribute("aria-label", expect.stringContaining("(0%)"));
  });
});

describe("schedule chart", () => {
  const rows = [inst(1, "paid"), inst(2, "late"), inst(3, "pending", "90000.00", "10000.00")];

  it("one bar per installment with its status", () => {
    render(<ScheduleChart installments={rows} />);
    const bars = screen.getAllByTestId("schedule-bar");
    expect(bars.map((b) => b.getAttribute("data-status"))).toEqual(["paid", "late", "pending"]);
  });

  it("marks paid, overdue and upcoming with a symbol, not only a colour", () => {
    render(<ScheduleChart installments={rows} />);
    const [paid, late, upcoming] = screen.getAllByTestId("schedule-bar");
    expect(paid).toHaveTextContent("✓");
    expect(late).toHaveTextContent("!");
    expect(upcoming).toHaveTextContent("○");
    expect(late.querySelector("rect[stroke-dasharray]")).not.toBeNull(); // a dashed outline too
  });

  it("every bar has a full text for a screen reader", () => {
    render(<ScheduleChart installments={rows} />);
    expect(screen.getByRole("img", { name: "Payment 2: 21.10.2026, Principal 80 000.00, Interest 20 000.00, Overdue" })).toBeInTheDocument();
  });

  it("the chart is one Tab stop and the arrow keys move between the bars", async () => {
    render(<ScheduleChart installments={rows} />);
    const bars = screen.getAllByTestId("schedule-bar");
    expect(bars.map((b) => b.getAttribute("tabindex"))).toEqual(["0", "-1", "-1"]);
    await userEvent.tab();
    expect(bars[0]).toHaveFocus();
    await userEvent.keyboard("{ArrowRight}");
    expect(bars[1]).toHaveFocus();
    expect(bars.map((b) => b.getAttribute("tabindex"))).toEqual(["-1", "0", "-1"]);
    await userEvent.keyboard("{End}");
    expect(bars[2]).toHaveFocus();
    await userEvent.keyboard("{ArrowRight}"); // nothing after the last one
    expect(bars[2]).toHaveFocus();
    await userEvent.keyboard("{Home}");
    expect(bars[0]).toHaveFocus();
    await userEvent.keyboard("{ArrowLeft}"); // nothing before the first one
    expect(bars[0]).toHaveFocus();
  });

  it("keeps one Tab stop when the list gets shorter while a late column was active", async () => {
    const many = [inst(1, "paid"), inst(2, "pending"), inst(3, "pending"), inst(4, "pending")];
    const { rerender } = render(<ScheduleChart installments={many} />);
    await userEvent.tab();
    await userEvent.keyboard("{End}"); // the last column (index 3) is the active one
    rerender(<ScheduleChart installments={many.slice(0, 2)} />); // a restructuring made the list shorter
    const stops = screen.getAllByTestId("schedule-bar").filter((b) => b.getAttribute("tabindex") === "0");
    expect(stops).toHaveLength(1);
  });

  it("tells keyboard users about the arrow keys", () => {
    render(<ScheduleChart installments={rows} />);
    expect(screen.getByText(/Use the left and right arrow keys/)).toBeInTheDocument();
  });

  it("a bigger installment is a taller bar", () => {
    render(<ScheduleChart installments={[inst(1, "pending", "50000.00", "10000.00"), inst(2, "pending", "100000.00", "20000.00")]} />);
    const [small, big] = screen.getAllByTestId("schedule-bar").map((b) => Number(b.querySelectorAll("rect")[1].getAttribute("height")));
    expect(big).toBeGreaterThan(small);
  });

  it("an empty schedule says so, and restructured installments are not drawn", () => {
    const { rerender } = render(<ScheduleChart installments={[]} />);
    expect(screen.getByText("There is no schedule yet.")).toBeInTheDocument();
    rerender(<ScheduleChart installments={[inst(1, "restructured"), inst(2, "pending")]} />);
    expect(screen.getAllByTestId("schedule-bar")).toHaveLength(1);
  });

  it("with many installments only some numbers are written", () => {
    const many = Array.from({ length: 24 }, (_, i) => inst(i + 1, "pending"));
    render(<ScheduleChart installments={many} />);
    const labels = within(screen.getByTestId("schedule-chart")).getAllByText(/^\d+$/);
    expect(labels.length).toBeLessThanOrEqual(12);
    expect(screen.getAllByTestId("schedule-bar")).toHaveLength(24);
  });

  it("points to the plan table as the text version", () => {
    render(<ScheduleChart installments={rows} />);
    expect(screen.getByText(/The same numbers are in the payment plan table below\./)).toBeInTheDocument();
  });

  it("the legend explains the colours and the symbols", () => {
    render(<ScheduleChart installments={rows} />);
    const legend = screen.getByTestId("schedule-chart").querySelector("figcaption")!;
    for (const word of ["Principal", "Interest", "Paid", "Overdue", "Upcoming"]) expect(legend).toHaveTextContent(word);
  });
});

describe("loan charts on the loan page", () => {
  const base = { installments: [inst(1, "paid"), inst(2, "pending")] } as unknown as LoanDetail;

  it("show both charts for a loan with a plan", () => {
    render(<MemoryRouter><LoanCharts loan={{ ...base, principal: { total_kzt: "200000.00", paid_kzt: "80000.00", left_kzt: "120000.00" } }} /></MemoryRouter>);
    expect(screen.getByTestId("progress-chart")).toBeInTheDocument();
    expect(screen.getByTestId("schedule-chart")).toBeInTheDocument();
  });

  it("show nothing before the loan has a plan", () => {
    const { container } = render(<MemoryRouter><LoanCharts loan={{ ...base, principal: null, installments: [] }} /></MemoryRouter>);
    expect(container).toBeEmptyDOMElement();
  });
});
