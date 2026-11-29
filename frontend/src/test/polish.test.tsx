// Prompt 8: one mechanism for a sleeping server, plain errors, page titles, the borrower summary and the receipt.
import { act, render, screen } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, api, wakeUp } from "../api/client";
import type { ClientLoanCard } from "../api/types";
import { ConnectionBanner } from "../components/ConnectionBanner";
import { ErrorBoundary } from "../components/ErrorBoundary";
import { resetConnection, setOffline } from "../lib/connection";
import { sumMoney } from "../lib/format";
import { titleKey } from "../lib/pageTitle";
import { clearSessionExpired, markSessionExpired } from "../lib/session";
import { ClientDashboard } from "../pages/ClientDashboard";
import LoginPage from "../pages/LoginPage";
import BackupPage from "../pages/BackupPage";
import MockBankPage from "../pages/MockBankPage";
import { mockApi, renderWithApp } from "./helpers";

const savedWait = { ...wakeUp };
beforeEach(() => {
  wakeUp.maxWaitMs = 60_000;
  wakeUp.delaysMs = [1];
  resetConnection();
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
  Object.assign(wakeUp, savedWait);
  clearSessionExpired();
  resetConnection();
});

const html = (status: number) => new Response("<html>Bad gateway</html>", { status, headers: { "Content-Type": "text/html" } });
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

describe("a sleeping server", () => {
  it("shows the calm banner after 3 seconds and hides it when the answer comes", async () => {
    vi.useFakeTimers();
    vi.stubGlobal("fetch", vi.fn(() => new Promise((resolve) => setTimeout(() => resolve(json({ ok: 1 })), 3500))));
    render(<ConnectionBanner />);
    const pending = api.get("/slow/");
    await act(() => vi.advanceTimersByTimeAsync(2900));
    expect(screen.queryByTestId("connection-banner")).toBeNull();
    await act(() => vi.advanceTimersByTimeAsync(200));
    expect(screen.getByTestId("connection-banner")).toHaveTextContent("The server is waking up. This can take up to a minute.");
    await act(() => vi.advanceTimersByTimeAsync(500));
    await expect(pending).resolves.toEqual({ ok: 1 });
    expect(screen.queryByTestId("connection-banner")).toBeNull();
  });

  it("a GET is repeated by itself while the proxy says 503, then it works", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(html(503)).mockResolvedValueOnce(html(502)).mockResolvedValueOnce(json({ ok: 1 }));
    vi.stubGlobal("fetch", fetchMock);
    await expect(api.get("/x/")).resolves.toEqual({ ok: 1 });
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("a GET repeats after a network error too", async () => {
    const fetchMock = vi.fn().mockRejectedValueOnce(new TypeError("Failed to fetch")).mockResolvedValueOnce(json({ ok: 2 }));
    vi.stubGlobal("fetch", fetchMock);
    await expect(api.get("/x/")).resolves.toEqual({ ok: 2 });
  });

  it("a POST is never repeated by itself (no double payment): the person sees a plain message", async () => {
    const fetchMock = vi.fn((url: string) => (url.includes("csrf") ? Promise.resolve(json({ csrfToken: "t" })) : Promise.reject(new TypeError("Failed to fetch"))));
    vi.stubGlobal("fetch", fetchMock);
    await expect(api.post("/pay/", {})).rejects.toMatchObject({ code: "network", message: "The server cannot be reached. Check your connection and try again." });
    expect(fetchMock.mock.calls.filter(([url]) => String(url).includes("/pay/"))).toHaveLength(1);
  });

  it("gives up after the waiting time with a plain message, not the raw page", async () => {
    wakeUp.maxWaitMs = 5;
    vi.stubGlobal("fetch", vi.fn(async () => html(503)));
    const error = await api.get("/x/").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).message).toBe("The server is not ready yet. Please try again in a minute.");
  });

  it("a 500 without JSON says the server had a problem", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => html(500)));
    const error = await api.get("/x/").catch((e: unknown) => e);
    expect((error as ApiError).message).toBe("The server had a problem. Please try again.");
  });

  it("shows the offline banner", () => {
    render(<ConnectionBanner />);
    act(() => setOffline(true));
    expect(screen.getByTestId("connection-banner")).toHaveTextContent("You are offline");
    act(() => setOffline(false));
    expect(screen.queryByTestId("connection-banner")).toBeNull();
  });
});

describe("errors and titles", () => {
  it("a crash while drawing shows the friendly 500 page", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    function Bomb(): never {
      throw new Error("secret stack text");
    }
    render(<ErrorBoundary><Bomb /></ErrorBoundary>);
    expect(screen.getByRole("heading", { name: "500" })).toBeInTheDocument();
    expect(screen.getByText("Something broke on our side")).toBeInTheDocument();
    expect(screen.queryByText(/secret stack text/)).toBeNull();
    spy.mockRestore();
  });

  it("every route has its own title key", () => {
    expect(titleKey("/")).toBe("nav.dashboard");
    expect(titleKey("/loans")).toBe("nav.loans");
    expect(titleKey("/loans/108")).toBe("pageTitle.loan");
    expect(titleKey("/loans/new")).toBe("pageTitle.loanNew");
    expect(titleKey("/clients/5/edit")).toBe("pageTitle.clientEdit");
    expect(titleKey("/payments/unmatched")).toBe("nav.unmatched");
    expect(titleKey("/mock-bank/MB-1")).toBe("pageTitle.mockBank");
    expect(titleKey("/nope")).toBe("pageTitle.notFound");
  });

  it("the login page says why the person is here after the session ended", async () => {
    markSessionExpired();
    mockApi(() => ({ status: 403, body: { detail: "", code: "not_authenticated", fields: {} } }));
    renderWithApp(<LoginPage />, "/login");
    expect(await screen.findByTestId("session-expired")).toHaveTextContent("Your session expired. Log in again to continue.");
  });

  it("the login page shows no such message on a normal visit", async () => {
    mockApi(() => ({ status: 403, body: { detail: "", code: "not_authenticated", fields: {} } }));
    renderWithApp(<LoginPage />, "/login");
    await screen.findByRole("button", { name: "Log in" });
    expect(screen.queryByTestId("session-expired")).toBeNull();
  });
});

describe("money sum", () => {
  it("adds texts without float errors", () => {
    expect(sumMoney(["0.10", "0.20"])).toBe("0.30");
    expect(sumMoney(["1111613.60", null, undefined, "0.40"])).toBe("1111614.00");
    expect(sumMoney([])).toBe("0.00");
  });
});

function card(over: Partial<ClientLoanCard>): ClientLoanCard {
  return {
    id: 101, client_name: "A", product: "P", amount_kzt: "1000000.00", term_months: 12, status: "disbursed", balance: "500000.00",
    paid_percent: 50, overdue_amount: "0.00", next_payment: { next: { number: 7, due_date: "2026-12-10", amount_kzt: "90000.00" }, overdue_kzt: "0.00", total_kzt: "90000.00" },
    review_progress: null, awaiting_disbursement: false, days_to_next_payment: 11, next_payment_due_date: "2026-12-10", ...over,
  } as unknown as ClientLoanCard;
}

describe("borrower summary", () => {
  it("answers the three questions at the top", async () => {
    mockApi(() => ({ status: 404, body: { detail: "", code: "not_found", fields: {} } }));
    renderWithApp(<ClientDashboard loans={[card({}), card({ id: 102, balance: "250000.50", next_payment: { next: { number: 2, due_date: "2026-12-03", amount_kzt: "40000.00" }, overdue_kzt: "0.00", total_kzt: "40000.00" } as never })]} />);
    const box = await screen.findByTestId("client-summary");
    expect(box).toHaveTextContent("How much I owe now");
    expect(box).toHaveTextContent("750 000.50 KZT");
    expect(box).toHaveTextContent("40 000.00 KZT");
    expect(box).toHaveTextContent("due 03.12.2026");
    expect(box).toHaveTextContent("No. You are on time.");
  });

  it("says in words when the person is late, with an icon and the amount", async () => {
    mockApi(() => ({ status: 404, body: { detail: "", code: "not_found", fields: {} } }));
    renderWithApp(<ClientDashboard loans={[card({ overdue_amount: "45000.00" })]} />);
    expect(await screen.findByTestId("client-summary")).toHaveTextContent("Yes. Overdue: 45 000.00 KZT.");
  });

  it("is not shown when there is no active loan", async () => {
    mockApi(() => ({ status: 404, body: { detail: "", code: "not_found", fields: {} } }));
    renderWithApp(<ClientDashboard loans={[card({ status: "applied", balance: null })]} />);
    await screen.findByText("My loans");
    expect(screen.queryByTestId("client-summary")).toBeNull();
  });
});

describe("receipt", () => {
  const paid = { code: "MB-ABCDEFGHIJKL", kind: "installment", status: "paid", amount_kzt: "90000.00", expires_at: null, paid_at: "2026-11-29T22:10:00+05:00", loan: { id: 101, product: "Standard", client_name: "A" } };

  it("shows the bank reference, the date, the amount and the new balance", async () => {
    mockApi((url) => ({ body: url.includes("/loans/101/") ? { id: 101, balance: { balance: "410000.00" } } : paid }));
    renderWithApp(<Routes><Route path="/mock-bank/:code" element={<MockBankPage />} /></Routes>, "/mock-bank/MB-ABCDEFGHIJKL");
    const receipt = await screen.findByTestId("receipt");
    expect(receipt).toHaveTextContent("MB-ABCDEFGHIJKL");
    expect(receipt).toHaveTextContent("29.11.2026 22:10");
    expect(receipt).toHaveTextContent("90 000.00 KZT");
    expect(await screen.findByText("410 000.00 KZT")).toBeInTheDocument();
  });

  it("a failed payment says what to do next", async () => {
    mockApi(() => ({ body: { ...paid, status: "expired", paid_at: null } }));
    renderWithApp(<Routes><Route path="/mock-bank/:code" element={<MockBankPage />} /></Routes>, "/mock-bank/MB-ABCDEFGHIJKL");
    expect(await screen.findByText(/Next step: open the loan page/)).toBeInTheDocument();
    expect(screen.queryByTestId("receipt")).toBeNull();
  });
});

describe("backup page", () => {
  it("says when the last backup was downloaded, or that there is none", async () => {
    mockApi(() => ({ body: { audit_rows: [], last_backup: { id: 1, created_at: "2026-11-29T21:05:00+05:00", user: "admin", action: "backup.download", object_type: "", object_id: "", detail: "x" } } }));
    const first = renderWithApp(<BackupPage />);
    expect(await screen.findByText("Last backup: 29.11.2026 21:05, by admin.")).toBeInTheDocument();
    first.unmount();
    mockApi(() => ({ body: { audit_rows: [], last_backup: null } }));
    renderWithApp(<BackupPage />);
    expect(await screen.findByText("No backup has been downloaded yet. Download one now.")).toBeInTheDocument();
  });
});
