import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { AiRun, AiSuggestion, AiVerdict, UnmatchedRow } from "../api/types";
import { RequireMenu } from "../auth/guards";
import i18n from "../i18n";
import en from "../i18n/en.json";
import AiRunsPage from "../pages/AiRunsPage";
import UnmatchedPage from "../pages/UnmatchedPage";
import { me, mockApi, renderWithApp } from "./helpers";
import { cardView, summary } from "./aiFixtures";

vi.mock("../lib/sleep", () => ({ sleep: () => Promise.resolve() }));

afterEach(async () => {
  vi.unstubAllGlobals();
  await i18n.changeLanguage("en");
});

function suggestion(verdict: AiVerdict, patch: Partial<AiSuggestion> = {}): AiSuggestion {
  const posts = verdict === "ready" || verdict === "check";
  return {
    action: posts ? "post_to_loan" : "needs_human", loan_id: posts ? 101 : null, confidence: verdict === "ready" ? "high" : "medium", reasons: [], risks: [],
    mode: "stub", fallback_reason: "mode_off", provider: "", model: "", steps: [], rules: { action: "post_to_loan", confidence: "medium" },
    view: cardView(verdict), run_id: 1, created_at: "2026-11-24T10:00:00+05:00", cached: false, ...patch,
  };
}

function row(id: number, verdict: AiVerdict | null, patch: Partial<UnmatchedRow> = {}): UnmatchedRow {
  return {
    id, bank_ref: `V-${id}`, raw_loan_ref: "", raw_amount: "47279.80", raw_date: "2026-11-10", reason: "Loan number is missing", status: "open",
    note: "", description: "payment", suggestion: verdict ? suggestion(verdict) : null, posted_to_loan: null, ...patch,
  };
}

function server(rows: UnmatchedRow[], role: "collector" | "admin" = "collector") {
  return mockApi((url, init) => {
    if (url.includes("/auth/me/")) return { body: me(role, ["dashboard", "unmatched"]) };
    if (url.includes("/ai-summary/")) return { body: summary(rows) };
    if (url.includes("/payments/unmatched/") && (init?.method ?? "GET") === "GET") return { body: { count: rows.length, page: 1, pages: 1, results: rows } };
    if (/\/ai-suggest\/$/.test(url) && init?.method === "POST") return { body: { suggestion: suggestion("ready", { run_id: 9 }) } };
    return { body: {} };
  });
}

describe("the four verdicts", () => {
  const cases: Array<[AiVerdict, string, boolean]> = [
    ["ready", "Ready to post", true], ["check", "Check before posting", true], ["human", "A person decides", false], ["blocked", "Blocked by the safety check", false],
  ];
  it.each(cases)("%s: label %s, Apply %s, Ignore always", async (verdict, label, apply) => {
    server([row(1, verdict)]);
    renderWithApp(<UnmatchedPage />);
    const panel = await screen.findByTestId("ai-panel");
    const bar = within(panel).getByTestId("ai-verdict");
    expect(bar).toHaveAttribute("data-verdict", verdict);
    expect(bar).toHaveTextContent(label);
    expect(bar.querySelector("svg")).not.toBeNull(); // an icon next to the words: the meaning is not only a colour
    expect(within(panel).getByTestId("ai-headline")).toHaveTextContent(suggestion(verdict).view.headline);
    expect(within(panel).queryByRole("button", { name: "Apply" }) !== null).toBe(apply);
    expect(within(panel).getByRole("button", { name: "Ignore" })).toBeInTheDocument();
  });

  it("an old rule stays: no Apply for a ready verdict without a loan number", async () => {
    server([row(1, "ready")].map((r) => ({ ...r, suggestion: { ...r.suggestion!, loan_id: null } })));
    renderWithApp(<UnmatchedPage />);
    await screen.findByTestId("ai-panel");
    expect(screen.queryByRole("button", { name: "Apply" })).toBeNull();
  });

  it("shows the preview, the checks with icons, the steps, and the source in words (never the word Template)", async () => {
    server([row(1, "check")]);
    renderWithApp(<UnmatchedPage />);
    const panel = await screen.findByTestId("ai-panel");
    expect(within(panel).getByTestId("ai-preview")).toHaveTextContent("Apply will post 47 279.80 KZT to loan 101. Nothing is posted until you press Apply.");
    expect(within(panel).getByText("Checked by the system")).toBeInTheDocument();
    const checks = within(within(panel).getByTestId("ai-checks")).getAllByRole("listitem");
    expect(checks).toHaveLength(2);
    expect(checks[0]).toHaveTextContent("OK: Loan 101 is active.");
    expect(checks[1]).toHaveTextContent("Warning: The amount 47 279.80 KZT does not equal"); // not only a colour: icon + word for screen readers
    expect(checks[1].querySelector("svg")).not.toBeNull();
    expect(within(panel).getByText("What the agent did")).toBeInTheDocument();
    expect(within(within(panel).getByTestId("ai-steps")).getAllByRole("listitem")).toHaveLength(2);
    expect(within(panel).getByTestId("ai-source")).toHaveTextContent("Source: Rules only. AI is switched off, so only fixed rules were used");
    expect(panel.textContent).not.toMatch(/template/i);
    expect(within(panel).queryByTestId("ai-model-notes")).toBeNull();
  });

  it("model notes are collapsed and labelled as not verified", async () => {
    const live = suggestion("check", { mode: "live", provider: "groq", model: "gpt-oss", view: cardView("check", {
      model_notes: ["Remark of the model."], source: { kind: "ai", label: "Rules + AI model", reason_code: "", reason_text: "" } }) });
    server([row(1, null, { suggestion: live })]);
    renderWithApp(<UnmatchedPage />);
    const notes = await screen.findByTestId("ai-model-notes");
    expect(notes).not.toHaveAttribute("open");
    expect(within(notes).getByText("AI notes (not verified)")).toBeInTheDocument();
    expect(screen.getByTestId("ai-source")).toHaveTextContent("Source: Rules + AI model (groq · gpt-oss)");
    await userEvent.click(within(notes).getByText(/AI notes/));
    expect(within(notes).getByText("Remark of the model.")).toBeVisible();
  });
});

describe("tiles and legend", () => {
  it("four tiles with the numbers of the summary and a short tooltip", async () => {
    server([row(1, "ready"), row(2, "human"), row(3, "human"), row(4, "blocked"), row(5, null)]);
    renderWithApp(<UnmatchedPage />);
    await screen.findAllByTestId("ai-panel");
    expect(await screen.findByTestId("ai-tile-open")).toHaveTextContent("5");
    expect(screen.getByTestId("ai-tile-suggested")).toHaveTextContent("4");
    expect(screen.getByTestId("ai-tile-human")).toHaveTextContent("2");
    expect(screen.getByTestId("ai-tile-blocked")).toHaveTextContent("1");
    const group = screen.getByRole("group", { name: "A person decides" });
    expect(group).toHaveAttribute("title", "The agent found no safe match.");
    for (const name of ["Open rows", "With a suggestion", "Blocked by the safety check"]) expect(screen.getByRole("group", { name })).toBeInTheDocument();
  });

  it("the tiles are asked again after a suggestion", async () => {
    const calls = server([row(1, null)]);
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "AI suggestion" }));
    await vi.waitFor(() => expect(calls.filter((c) => c.url.includes("/ai-summary/")).length).toBeGreaterThanOrEqual(2));
  });

  it("'How to read this card' lists the four verdicts, the two sources and who posts", async () => {
    server([row(1, null)]);
    renderWithApp(<UnmatchedPage />);
    const legend = await screen.findByTestId("ai-legend");
    await userEvent.click(within(legend).getByText("How to read this card"));
    for (const label of ["Ready to post", "Check before posting", "A person decides", "Blocked by the safety check"]) expect(within(legend).getByText(`${label}:`)).toBeVisible();
    expect(legend).toHaveTextContent("Rules only");
    expect(legend).toHaveTextContent("Rules + AI model");
    expect(legend).toHaveTextContent("The agent never posts payments. A person presses Apply.");
  });

  it("while the agent works it says so with the real seconds, and the button comes back after an error", async () => {
    mockApi((url, init) => {
      if (url.includes("/auth/me/")) return { body: me("collector", ["dashboard", "unmatched"]) };
      if (url.includes("/ai-summary/")) return { body: summary([]) };
      if (url.includes("/payments/unmatched/") && (init?.method ?? "GET") === "GET") return { body: { count: 1, page: 1, pages: 1, results: [row(1, null)] } };
      return { status: 429, headers: { "Retry-After": "30" }, body: { detail: "wait", code: "throttled", fields: {} } };
    });
    renderWithApp(<UnmatchedPage />);
    await userEvent.click(await screen.findByRole("button", { name: "AI suggestion" }));
    expect(await screen.findByRole("button", { name: "Wait 30 s" })).toBeDisabled();
    expect(screen.queryByTestId("ai-working")).toBeNull(); // the spinner and the message are gone
  });
});

function run(id: number, patch: Partial<AiRun> = {}): AiRun {
  return {
    run_id: id, unmatched_id: id, bank_ref: `R-${id}`, created_at: "2026-11-24T10:00:00+05:00", user: "admin", language: "en", mode: "stub",
    fallback_reason: "mode_off", provider: "", model: "", tokens: 0, latency_ms: 3, rule_action: "post_to_loan", rule_confidence: "high", action: "post_to_loan",
    loan_id: 1, confidence: "high", steps: [], tools: [], verdict: "ready", source: "rules", error: "", ...patch,
  };
}

describe("the AI runs page", () => {
  function runsServer(results: AiRun[], fail = false) {
    return mockApi((url) => {
      if (url.includes("/auth/me/")) return { body: me("admin", ["dashboard", "airuns"]) };
      if (url.includes("/ai-runs/")) return fail ? { status: 500, body: { detail: "boom", code: "error", fields: {} } } : { body: { count: results.length, page: 1, pages: 1, results } };
      return { body: {} };
    });
  }

  it("shows a run with its verdict, source, tools, tokens and reason", async () => {
    runsServer([run(1, { verdict: "blocked", fallback_reason: "injection" }), run(2, { source: "ai", provider: "groq", model: "gpt-oss", tools: ["get_loan"], tokens: 500, fallback_reason: "" })]);
    renderWithApp(<AiRunsPage />);
    const table = await screen.findByRole("region", { name: "AI runs" });
    await userEvent.click(screen.getByRole("checkbox", { name: /Tools/ })); // the extra columns are chosen from the "Columns" menu
    expect(within(table).getByText("R-1")).toBeInTheDocument();
    expect(within(table).getByText("Blocked by the safety check")).toBeInTheDocument();
    expect(within(table).getByText("Text looks like an instruction, so only fixed rules were used.")).toBeInTheDocument();
    expect(within(table).getByText("Rules + AI model · groq · gpt-oss")).toBeInTheDocument();
    expect(within(table).getByText("Looked at the loan")).toBeInTheDocument(); // the tool in words
    expect(screen.getByTestId("ai-run-cards").querySelectorAll("li")).toHaveLength(2); // cards for a phone
  });

  it("filters go to the server", async () => {
    const calls = runsServer([run(1)]);
    renderWithApp(<AiRunsPage />);
    await screen.findByRole("region", { name: "AI runs" });
    await userEvent.selectOptions(screen.getByLabelText("Verdict"), "blocked");
    await vi.waitFor(() => expect(calls.some((c) => c.url.includes("verdict=blocked"))).toBe(true));
    await userEvent.selectOptions(screen.getByLabelText("Source"), "ai");
    await vi.waitFor(() => expect(calls.some((c) => c.url.includes("source=ai") && c.url.includes("verdict=blocked"))).toBe(true));
  });

  it("empty state and error state", async () => {
    runsServer([]);
    const first = renderWithApp(<AiRunsPage />);
    expect((await screen.findAllByText("No runs yet.")).length).toBeGreaterThan(0);
    first.unmount();
    runsServer([], true);
    renderWithApp(<AiRunsPage />);
    expect(await screen.findByText("boom")).toBeInTheDocument();
  });

  it("only a role with the menu item opens the page", async () => {
    mockApi((url) => (url.includes("/auth/me/") ? { body: me("collector", ["dashboard", "unmatched"]) } : { body: {} }));
    renderWithApp(<Routes><Route element={<RequireMenu item="airuns" />}><Route path="/" element={<AiRunsPage />} /></Route></Routes>);
    await vi.waitFor(() => expect(screen.queryByRole("region", { name: "AI runs" })).toBeNull());
    expect(screen.queryByLabelText("Verdict")).toBeNull();
  });
});

describe("texts", () => {
  /** Every key that the AI screens ask for, written in the code as a plain string or as a known family. */
  function source(dir: string): string {
    return readdirSync(dir).flatMap((name) => {
      const path = join(dir, name);
      return statSync(path).isDirectory() ? [source(path)] : /\.tsx?$/.test(name) ? [readFileSync(path, "utf8")] : [];
    }).join("\n");
  }
  const lookup = (key: string) => key.split(".").reduce<unknown>((node, part) => (node as Record<string, unknown> | undefined)?.[part], en);

  it("every ai.* key used in the code exists", () => {
    const code = [join(__dirname, "../pages/unmatched"), join(__dirname, "../pages/AiRunsPage.tsx")].map((p) => (statSync(p).isDirectory() ? source(p) : readFileSync(p, "utf8"))).join("\n");
    const keys = [...code.matchAll(/\bt\("(ai\.[A-Za-z_.]+)"/g)].map((m) => m[1]);
    expect(keys.length).toBeGreaterThan(15);
    expect(keys.filter((k) => typeof lookup(k) !== "string")).toEqual([]);
    const families = { "ai.verdict": ["ready", "check", "human", "blocked"], "ai.tile": ["open", "suggested", "human", "blocked", "openTip", "suggestedTip", "humanTip", "blockedTip"],
      "ai.legend": ["ready", "check", "human", "blocked"], "ai.fallback": ["no_key", "budget", "run_cap", "provider_failed", "bad_output", "unverified_text", "language", "mode_off", "injection"],
      "ai.tool": ["find_clients", "get_loan", "get_unpaid_installments", "get_payoff_quote", "find_similar_payments", "unknown"], "ai.runs": ["source_ai", "source_rules"] };
    for (const [family, names] of Object.entries(families)) for (const name of names) expect(typeof lookup(`${family}.${name}`), `${family}.${name}`).toBe("string");
  });

  it.each(["ru", "kk"])("%s: the card, the tiles and the run page show no raw keys", async (lang) => {
    await i18n.changeLanguage(lang);
    server([row(1, "ready"), row(2, "blocked")]);
    const page = renderWithApp(<UnmatchedPage />);
    await screen.findAllByTestId("ai-panel");
    await screen.findByTestId("ai-tile-open");
    expect(document.body.textContent).not.toMatch(/\bai\.[a-z_]+(\.[A-Za-z_]+)?\b/);
    expect(document.body.textContent).not.toMatch(/\b(unmatched|common|nav)\.[a-z]+\b/);
    expect(screen.getAllByTestId("ai-verdict")[0]).not.toHaveTextContent("Ready to post"); // really the other language
    page.unmount();
    runsServerFor();
    renderWithApp(<AiRunsPage />);
    await vi.waitFor(() => expect(screen.getByTestId("ai-run-cards").querySelectorAll("li").length).toBe(1));
    expect(document.body.textContent).not.toMatch(/\bai\.[a-z_]+(\.[A-Za-z_]+)?\b/);
  });

  function runsServerFor() {
    mockApi((url) => (url.includes("/auth/me/") ? { body: me("admin", ["dashboard", "airuns"]) } : url.includes("/ai-runs/") ? { body: { count: 1, page: 1, pages: 1, results: [run(1, { verdict: "check", fallback_reason: "budget" })] } } : { body: {} }));
  }
});
