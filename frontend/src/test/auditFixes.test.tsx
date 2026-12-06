// Fixes of the audit of 6 December 2026: "Are you sure?" before irreversible actions, bad ids, search headers,
// translated product names and audit object types, page titles of 404/403.
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { AuditRow, LoanDetail, UnmatchedRow } from "../api/types";
import { setLanguage } from "../i18n";
import { bankAmount } from "../lib/format";
import { usePageTitle } from "../lib/pageTitle";
import { routeId } from "../lib/routeId";
import { AuditTable } from "../pages/AuditTable";
import ClientDetailPage from "../pages/ClientDetailPage";
import ClientFormPage from "../pages/ClientFormPage";
import LoanDetailPage from "../pages/LoanDetailPage";
import ProductsPage from "../pages/ProductsPage";
import SearchPage from "../pages/SearchPage";
import UsersPage from "../pages/UsersPage";
import { ApprovalCard } from "../pages/loan/LoanApproval";
import { RowActions } from "../pages/unmatched/RowActions";
import { me, mockApi, renderWithApp } from "./helpers";

afterEach(async () => {
  vi.unstubAllGlobals();
  await setLanguage("en");
});

const dialog = () => screen.getByRole("dialog", { hidden: true });

function loan(patch: Partial<LoanDetail> = {}): LoanDetail {
  return {
    id: 105, status: "applied", amount_kzt: "1500000.00", decisions: [], creator_blocked: false, can_decide: true,
    approval: { have: 0, need: 2, needs_risk_manager: true, missing_risk: true }, ...patch,
  } as unknown as LoanDetail;
}

describe("are you sure? before irreversible actions", () => {
  it("Approve asks first with the loan number and the amount, and only the confirm button sends the decision", async () => {
    const calls = mockApi((url) => (url.includes("/auth/me/") ? { body: me("risk_manager", ["dashboard"]) } : { body: {} }));
    renderWithApp(<ApprovalCard loan={loan()} />);
    await userEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(calls.some((c) => c.url.includes("/decide/"))).toBe(false);
    expect(dialog()).toHaveTextContent("Approve loan #105 for 1 500 000 KZT? A decision cannot be changed.");
    await userEvent.click(within(dialog()).getByRole("button", { name: "Approve", hidden: true }));
    const sent = calls.find((c) => c.url.includes("/loans/105/decide/"));
    expect(JSON.parse(String(sent?.init?.body))).toEqual({ decision: "approve", comment: "" });
  });

  it("Cancel in the dialog sends nothing", async () => {
    const calls = mockApi(() => ({ body: {} }));
    renderWithApp(<ApprovalCard loan={loan()} />);
    await userEvent.click(screen.getByRole("button", { name: "Reject" }));
    expect(dialog()).toHaveTextContent("Reject loan #105");
    await userEvent.click(within(dialog()).getByRole("button", { name: "Cancel", hidden: true }));
    expect(calls.some((c) => c.url.includes("/decide/"))).toBe(false);
  });

  it("Post on an unmatched row names the amount and the loan before it posts", async () => {
    const row = { id: 7, bank_ref: "BAD-001", raw_loan_ref: "", raw_amount: "45 000 tg", raw_date: "2026-12-05", reason: "", status: "open",
      note: "", description: "", suggestion: null, posted_to_loan: null } as UnmatchedRow;
    const calls = mockApi((url) => (url.includes("/auth/me/") ? { body: me("collector", ["unmatched"]) } : { body: {} }));
    renderWithApp(<RowActions row={row} />);
    await userEvent.type(screen.getByLabelText("Loan number"), "101");
    await userEvent.click(screen.getByRole("button", { name: "Post" }));
    expect(dialog()).toHaveTextContent("Post 45 000.00 KZT to loan #101? A posted payment cannot be changed.");
    expect(calls.some((c) => c.url.includes("/resolve/"))).toBe(false);
    await userEvent.click(within(dialog()).getByRole("button", { name: "Post", hidden: true }));
    expect(calls.some((c) => c.url.includes("/payments/unmatched/7/resolve/"))).toBe(true);
  });
});

describe("bad ids in the address", () => {
  it.each(["abc", "0", "-1", "1.5"])("routeId(%s) is null", (raw) => expect(routeId(raw)).toBeNull());

  it("/clients/abc shows Not found at once and asks the server nothing", async () => {
    const calls = mockApi(() => ({ body: me("loan_officer", ["clients"]) }));
    renderWithApp(<Routes><Route path="/clients/:id" element={<ClientDetailPage />} /></Routes>, "/clients/abc");
    expect(await screen.findByRole("heading", { name: "404" })).toBeInTheDocument();
    expect(calls.filter((c) => c.url.includes("/clients/"))).toHaveLength(0);
  });

  it("/clients/abc/edit is Not found, not an empty New client form", async () => {
    mockApi(() => ({ body: me("admin", ["clients", "users"]) }));
    renderWithApp(<Routes><Route path="/clients/:id/edit" element={<ClientFormPage />} /></Routes>, "/clients/abc/edit");
    expect(await screen.findByRole("heading", { name: "404" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "New client" })).toBeNull();
  });

  it("/loans/abc is Not found and the tab says so", async () => {
    mockApi(() => ({ body: me("loan_officer", ["loans"]) }));
    function Titled() {
      usePageTitle();
      return <Routes><Route path="/loans/:id" element={<LoanDetailPage />} /></Routes>;
    }
    renderWithApp(<Titled />, "/loans/abc");
    expect(await screen.findByRole("heading", { name: "404" })).toBeInTheDocument();
    await vi.waitFor(() => expect(document.title).toBe("Page not found · Microfinance IS"));
  });
});

describe("search results", () => {
  it("each table has column headers", async () => {
    mockApi((url) => (url.includes("/search/")
      ? { body: { q: "bek", clients: [{ id: 1, full_name: "Aigerim Bekova", masked_iin: "9001******01", phone: "+7", city: "Almaty" }],
        loans: [{ id: 101, client_name: "Aigerim Bekova", amount_kzt: "500000.00", status: "disbursed" }],
        payments: [{ id: 3, bank_ref: "KASPI-1", loan_id: 101, client_name: "Aigerim Bekova", paid_at: "2026-11-01", amount_kzt: "45000.00" }] } }
      : { body: me("loan_officer", ["search"]) }));
    renderWithApp(<SearchPage />, "/search?q=bek");
    const payments = await screen.findByRole("region", { name: "Payments" });
    const heads = (name: string) => within(screen.getByRole("region", { name })).getAllByRole("columnheader").map((h) => h.textContent);
    expect(heads("Clients")).toEqual(["Full name", "IIN", "Phone", "City"]);
    expect(heads("Loans")).toEqual(["Loan", "Client", "Amount (KZT)", "Status"]);
    expect(within(payments).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["Bank reference", "Loan", "Client", "Paid on", "Amount (KZT)"]);
    expect(within(payments).getByText("45 000.00")).toBeInTheDocument(); // the unit is in the header, not in the cell
  });
});

describe("names from the database are shown in the page language", () => {
  it("product names and the inactive label are translated, an unknown name stays as it is", async () => {
    await setLanguage("ru");
    const product = (id: number, name: string, is_active = true) => ({ id, name, rate_percent: "24.00", min_amount_kzt: "1", max_amount_kzt: "2",
      min_term_months: 1, max_term_months: 2, is_active, description: "", description_en: "", description_ru: "", description_kk: "", early_repayment_fee_percent: "0" });
    mockApi((url) => (url.includes("/products/") ? { body: [product(1, "Business"), product(2, "Micro", false)] } : { body: me("admin", ["products"]) }));
    renderWithApp(<ProductsPage />);
    expect(await screen.findByText("Бизнес")).toBeInTheDocument();
    expect(screen.getByText("Micro")).toBeInTheDocument();
    expect(screen.getByText("Неактивен")).toBeInTheDocument();
    expect(screen.queryByText("Заблокирован")).toBeNull();
  });

  it("the audit object type is translated, an unknown type stays as it is", async () => {
    await setLanguage("kk");
    const rows: AuditRow[] = [
      { id: 1, created_at: "2026-12-06T10:00:00+05:00", user: "admin", action: "loan.approve", object_type: "Loan", object_id: "101", detail: "" },
      { id: 2, created_at: "2026-12-06T10:01:00+05:00", user: "admin", action: "unmatched.resolve", object_type: "UnmatchedPayment", object_id: "7", detail: "" },
      { id: 3, created_at: "2026-12-06T10:02:00+05:00", user: "admin", action: "x", object_type: "Robot", object_id: "1", detail: "" },
    ];
    mockApi(() => ({ body: {} }));
    renderWithApp(<AuditTable rows={rows} />);
    const cells = screen.getAllByRole("cell").map((c) => c.textContent);
    expect(cells).toContain("Несие 101");
    expect(cells).toContain("Танылмаған төлем 7");
    expect(cells).toContain("Robot 1");
  });
});

describe("users page", () => {
  it("has no Delete button for the own account and for client logins", async () => {
    const users = [
      { id: 1, username: "admin", full_name: "Admin", role: "admin", is_active: true },
      { id: 2, username: "officer1", full_name: "Officer", role: "loan_officer", is_active: true },
      { id: 3, username: "client1", full_name: "Client", role: "client", is_active: true },
    ];
    mockApi((url) => (url.includes("/users/") ? { body: users } : { body: { ...me("admin", ["users"]), username: "admin" } }));
    renderWithApp(<UsersPage />);
    expect(await screen.findByRole("button", { name: "Delete officer1" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Delete admin" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Delete client1" })).toBeNull();
  });
});

describe("bank amounts on the unmatched page", () => {
  it("formats only a plain number; an unclear text stays as it is", () => {
    expect(bankAmount("45 000 tg")).toBe("45 000.00");
    expect(bankAmount("47279.8")).toBe("47 279.80");
    expect(bankAmount("1.000,50")).toBeNull();
    expect(bankAmount("45,000")).toBeNull();
  });
});
