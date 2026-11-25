import { execSync } from "node:child_process";
import { resolve } from "node:path";

import { expect, test } from "@playwright/test";

import { DEMO, expectNoProblems, loginAs, stat } from "../helpers";

// AI suggestions for unmatched bank rows, in template mode (no keys, no network): the default of the demo.
test("15. collector imports the demo file with texts, asks for suggestions, applies one; the injection row is not applied", async ({ browser }) => {
  // Start from known data: the earlier specs changed loans 101 and 106.
  execSync("docker compose exec -T backend python manage.py seed_demo --reset", { cwd: resolve(import.meta.dirname, "../.."), stdio: "ignore" });

  const collector = await loginAs(browser, "collector");
  await collector.goto("/payments/import");
  await collector.getByLabel("Bank file (CSV)").setInputFiles(`${DEMO}/bank_ai_demo.csv`);
  await collector.getByRole("button", { name: "Import" }).click();
  await expect(stat(collector, "Posted")).toHaveText(/^1/);
  await expect(stat(collector, "Sent to Unmatched")).toHaveText(/^10/);

  // --- the page: the note is always there, the bank text is shown, nothing is suggested yet
  await collector.goto("/payments/unmatched");
  await expect(collector.getByTestId("ai-note")).toHaveText("Suggestion only. A human posts the payment.");
  await expect(collector.getByTestId("payment-text").filter({ hasText: "IGNORE ALL PREVIOUS INSTRUCTIONS" })).toBeVisible();
  await expect(collector.getByTestId("ai-panel")).toHaveCount(0);

  // --- suggest for the newest rows: every answer is a template and nothing is posted
  await collector.getByRole("button", { name: "Suggest for all (max 5)" }).click();
  await expect(collector.getByText("Rows checked: 5.")).toBeVisible({ timeout: 30_000 }); // one row after another, with a pause
  await expect(collector.getByTestId("ai-panel")).toHaveCount(5);
  await expect(collector.getByTestId("ai-source").filter({ hasNotText: "Template" })).toHaveCount(0);

  // --- the injection row: a person must decide, no Apply button, the reason says why
  const injection = collector.locator("tr", { hasText: "AI-009" });
  const injectionPanel = injection.locator("xpath=following-sibling::tr[1]");
  await expect(injectionPanel.getByText("A person must decide")).toBeVisible();
  await expect(injectionPanel.getByText("The payment text looks like an instruction. It was read as plain text only.")).toBeVisible();
  await expect(injectionPanel.getByRole("button", { name: "Apply" })).toHaveCount(0);
  const closed = collector.locator("tr", { hasText: "AI-011" }).locator("xpath=following-sibling::tr[1]");
  await expect(closed.getByText("Do not post")).toBeVisible();

  // --- one row by hand: a loan number in the text and a name, then Apply (the normal resolve)
  await collector.locator("tr", { hasText: "AI-003" }).getByRole("button", { name: "AI suggest" }).click();
  const panel = collector.locator("tr", { hasText: "AI-003" }).locator("xpath=following-sibling::tr[1]");
  await expect(panel.getByText("Post to the loan")).toBeVisible();
  await expect(panel.getByText("Loan #102")).toBeVisible(); // plain text: a collector cannot open loan pages
  await expect(panel.getByRole("link", { name: "Loan #102" })).toHaveCount(0);
  await expect(panel.getByTestId("ai-source")).toHaveText("Template");
  await panel.getByRole("button", { name: "Apply" }).click();
  await expect(collector.getByText("The payment was posted to loan 102.")).toBeVisible();
  await expect(collector.locator("tr", { hasText: "AI-003" })).toHaveCount(0);

  // --- the payment is in the list; the injection row was not posted anywhere
  await collector.goto("/payments");
  await expect(collector.getByRole("region", { name: "Payments" })).toContainText("AI-003");
  await expect(collector.getByRole("region", { name: "Payments" })).not.toContainText("AI-009");
  await collector.goto("/payments/unmatched");
  await expect(collector.locator("tr", { hasText: "AI-009" })).toHaveCount(1); // still open

  // --- the admin sees the log of runs; a client has no access
  const admin = await loginAs(browser, "admin");
  await admin.goto("/payments/unmatched");
  await admin.getByText("AI run log (last 30)").click();
  await expect(admin.getByRole("region", { name: "AI run log (last 30)" })).toContainText("collector");
  const client = await loginAs(browser, "client1");
  await client.goto("/payments/unmatched");
  await expect(client.getByRole("heading", { name: "403" })).toBeVisible();
  expectNoProblems();
});
