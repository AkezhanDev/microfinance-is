import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/client";
import type { AiSuggestion, UnmatchedRow } from "../api/types";
import { AuthProvider } from "../auth/AuthContext";
import { ToastHost } from "../components/Toast";
import UnmatchedPage from "../pages/UnmatchedPage";
import { showToast } from "../lib/toast";
import { cardView, summary } from "./aiFixtures";
import { me, mockApi, renderWithApp } from "./helpers";

vi.mock("../lib/sleep", () => ({ sleep: () => Promise.resolve() })); // no real pauses in tests

afterEach(() => vi.unstubAllGlobals());

function suggestion(patch: Partial<AiSuggestion> = {}): AiSuggestion {
  return {
    action: "post_to_loan", loan_id: 101, confidence: "medium", reasons: ["The bank row names loan 101."], risks: ["The amount does not equal an unpaid installment."],
    mode: "stub", fallback_reason: "mode_off", provider: "", model: "", steps: [], rules: { action: "post_to_loan", confidence: "medium" },
    view: cardView(), run_id: 1, created_at: "2026-11-24T10:00:00+05:00", cached: false, ...patch,
  };
}

function row(patch: Partial<UnmatchedRow> = {}): UnmatchedRow {
  return {
    id: 7, bank_ref: "AI-001", raw_loan_ref: "", raw_amount: "47279.80", raw_date: "2026-11-10", reason: "Loan number is missing", status: "open",
    note: "", description: "Perevod za kredit, Aigerim Bekovaa", suggestion: null, posted_to_loan: null, ...patch,
  };
}

/** The server: the collector (or admin) opens the page; `rows` are the unmatched rows. */
function server(rows: UnmatchedRow[], extra?: (url: string, init?: RequestInit) => { status?: number; body: unknown } | undefined, role: "collector" | "admin" = "collector") {
  return mockApi((url, init) => {
    const special = extra?.(url, init);
    if (special) return special;
    if (url.includes("/auth/me/")) return { body: me(role, ["dashboard", "unmatched"]) };
    if (url.includes("/ai-summary/")) return { body: summary(rows) };
    if (url.includes("/payments/unmatched/") && (init?.method ?? "GET") === "GET") return { body: { count: rows.length, page: 1, pages: 1, results: rows } };
    return { body: {} };
  });
}

describe("unmatched page with AI suggestions", () => {
  it("always says that it is only a suggestion, shows the bank text as plain text, and has no panel without a suggestion", async () => {
    server([row({ description: "<b>bold</b> & <script>alert(1)</script>" })]);
    renderWithApp(<UnmatchedPage />);
    expect(await screen.findByTestId("ai-note")).toHaveTextContent("Suggestion only. A human posts the payment.");
    const text = await screen.findByTestId("payment-text"); // the rows load after the header
    expect(text).toHaveTextContent("<b>bold</b> & <script>alert(1)</script>"); // text, not markup
    expect(text.querySelector("b")).toBeNull();
    expect(screen.queryByTestId("ai-panel")).toBeNull();
    expect(screen.getByRole("button", { name: "AI suggest" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Suggest for all (max 5)" })).toBeInTheDocument();
  });

  it("Apply posts the proposed loan with the normal resolve action", async () => {
    const calls = server([row({ suggestion: suggestion() })]);
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Apply" }));
    const post = calls.find((c) => c.url.includes("/payments/unmatched/7/resolve/"))!;
    expect(post.init?.method).toBe("POST");
    expect(JSON.parse(String(post.init?.body))).toEqual({ loan_id: 101 });
    expect(await screen.findByText("The payment was posted to loan 101.")).toBeInTheDocument();
  });

  it("Ignore hides the panel and does not call the server", async () => {
    const calls = server([row({ suggestion: suggestion() })]);
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Ignore" }));
    expect(screen.queryByTestId("ai-panel")).toBeNull();
    expect(calls.some((c) => c.init?.method === "POST")).toBe(false);
  });

  it("the button asks for a suggestion, and asks again with force when one exists", async () => {
    const calls = server([row()], undefined);
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "AI suggest" }));
    const first = calls.find((c) => c.url.endsWith("/payments/unmatched/7/ai-suggest/"))!;
    expect(JSON.parse(String(first.init?.body))).toEqual({ force: false });

    const again = server([row({ suggestion: suggestion() })]);
    renderWithApp(<UnmatchedPage />);
    await userEvent.click((await screen.findAllByRole("button", { name: "Suggest again" }))[0]);
    const second = again.find((c) => c.url.endsWith("/ai-suggest/"))!;
    expect(JSON.parse(String(second.init?.body))).toEqual({ force: true });
  });

  it("shows the translated server text on a 429 and lets the person try again", async () => {
    server([row()], (url, init) => (url.endsWith("/ai-suggest/") && init?.method === "POST"
      ? { status: 429, body: { detail: "Too many AI suggestions. Try again in a while.", code: "throttled", fields: {} } } : undefined));
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } }, mutationCache: new MutationCache({
      onError: (error) => showToast("error", error instanceof ApiError ? error.message : "x") }) });
    render(<QueryClientProvider client={client}><MemoryRouter><AuthProvider><UnmatchedPage /></AuthProvider><ToastHost /></MemoryRouter></QueryClientProvider>);
    await userEvent.click(await screen.findByRole("button", { name: "AI suggest" }));
    expect(await screen.findByText("Too many AI suggestions. Try again in a while.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "AI suggest" })).toBeEnabled();
  });

  const post = (url: string, init?: RequestInit) => init?.method === "POST" && /\/payments\/unmatched\/\d+\/ai-suggest\/$/.test(url);

  it("the batch button asks row by row (never the batch endpoint) and reports how many rows were checked", async () => {
    const calls = server([row({ id: 7 }), row({ id: 8, bank_ref: "AI-002" })], (url, init) => (post(url, init) ? { body: { suggestion: suggestion() } } : undefined));
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Suggest for all (max 5)" }));
    expect(await screen.findByText("Rows checked: 2.")).toBeInTheDocument();
    const asked = calls.filter((c) => post(c.url, c.init)).map((c) => c.url.match(/unmatched\/(\d+)\//)![1]);
    expect(asked).toEqual(["7", "8"]); // in the order of the table, one after the other
    expect(calls.some((c) => c.url.includes("ai-suggest-batch"))).toBe(false);
  });

  it("the batch takes at most 5 rows and skips rows that already have a suggestion", async () => {
    const rows = [1, 2, 3, 4, 5, 6, 7].map((id) => row({ id, bank_ref: `B-${id}`, suggestion: id === 2 ? suggestion() : null }));
    const calls = server(rows, (url, init) => (post(url, init) ? { body: { suggestion: suggestion() } } : undefined));
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Suggest for all (max 5)" }));
    expect(await screen.findByText("Rows checked: 5.")).toBeInTheDocument();
    expect(calls.filter((c) => post(c.url, c.init)).map((c) => c.url.match(/unmatched\/(\d+)\//)![1])).toEqual(["1", "3", "4", "5", "6"]);
  });

  it("a 429 with Retry-After stops the batch and shows the seconds; the spinner goes away", async () => {
    let n = 0;
    server([row({ id: 7 }), row({ id: 8, bank_ref: "AI-002" })], (url, init) => {
      if (!post(url, init)) return undefined;
      n += 1;
      return n === 1 ? { body: { suggestion: suggestion() } }
        : { status: 429, headers: { "Retry-After": "40" }, body: { detail: "Too many AI suggestions. Try again in 40 s.", code: "throttled", fields: {} } };
    });
    renderWithApp(<UnmatchedPage />);
    const button = await screen.findByRole("button", { name: "Suggest for all (max 5)" });
    await userEvent.click(button);
    expect(await screen.findByText("The hourly limit of AI calls is reached. Rows checked: 1. Try again in 40 s.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Suggest for all (max 5)" })).toBeEnabled();
  });

  it("a short 429 is waited for once and the row is tried again", async () => {
    let n = 0;
    const calls = server([row({ id: 7 })], (url, init) => {
      if (!post(url, init)) return undefined;
      n += 1;
      return n === 1 ? { status: 429, headers: { "Retry-After": "3" }, body: { detail: "wait", code: "throttled", fields: {} } } : { body: { suggestion: suggestion() } };
    });
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Suggest for all (max 5)" }));
    expect(await screen.findByText("Rows checked: 1.")).toBeInTheDocument();
    expect(calls.filter((c) => post(c.url, c.init))).toHaveLength(2);
  });

  it("two rows that fail twice stop the batch with a clear text, and the button works again", async () => {
    const calls = server([row({ id: 7 }), row({ id: 8, bank_ref: "AI-002" }), row({ id: 9, bank_ref: "AI-003" })], (url, init) =>
      post(url, init) ? { status: 500, body: { detail: "boom", code: "error", fields: {} } } : undefined);
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Suggest for all (max 5)" }));
    expect(await screen.findByText("The AI service is busy. Rows checked: 0. Press the button again later.")).toBeInTheDocument();
    expect(calls.filter((c) => post(c.url, c.init))).toHaveLength(4); // two rows, each tried twice; the third row was not asked
    expect(screen.getByRole("button", { name: "Suggest for all (max 5)" })).toBeEnabled();
  });

  it("the batch button says when the daily budget stopped it", async () => {
    server([row()], (url, init) => (post(url, init) ? { body: { suggestion: suggestion({ fallback_reason: "budget" }) } } : undefined));
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "Suggest for all (max 5)" }));
    expect(await screen.findByText("The daily AI budget is used. The rest were not checked.")).toBeInTheDocument();
  });

  it("a 429 on one row shows the seconds on the button", async () => {
    server([row()], (url, init) => (post(url, init)
      ? { status: 429, headers: { "Retry-After": "30" }, body: { detail: "Too many AI suggestions. Try again in 30 s.", code: "throttled", fields: {} } } : undefined));
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "AI suggest" }));
    const waiting = await screen.findByRole("button", { name: "Wait 30 s" });
    expect(waiting).toBeDisabled();
  });

  it("the spinner of one row goes away after a network error", async () => {
    mockApi((url, init) => {
      if (url.includes("/auth/me/")) return { body: me("collector", ["dashboard", "unmatched"]) };
      if (url.includes("/ai-summary/")) return { body: summary([]) };
      if (url.includes("/payments/unmatched/") && (init?.method ?? "GET") === "GET") return { body: { count: 1, page: 1, pages: 1, results: [row()] } };
      if (post(url, init)) throw new TypeError("offline");
      return { body: {} };
    });
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "AI suggest" }));
    expect(await screen.findByRole("button", { name: "AI suggest" })).toBeEnabled();
  });
});

describe("loan link in the AI panel", () => {
  it("a collector sees no link", async () => {
    server([row({ suggestion: suggestion() })]);
    renderWithApp(<UnmatchedPage />);
    const panel = await screen.findByTestId("ai-panel");
    expect(within(panel).queryByRole("link")).toBeNull(); // a collector cannot open loan pages (403)
  });

  it("an admin can open the loan page", async () => {
    server([row({ suggestion: suggestion() })], undefined, "admin");
    renderWithApp(<UnmatchedPage />);
    const panel = await screen.findByTestId("ai-panel");
    expect(within(panel).getByRole("link", { name: "Open loan 101" })).toHaveAttribute("href", "/loans/101");
  });
});
