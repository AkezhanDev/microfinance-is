import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("18a. the approval screen shows a verdict, the formulas and an honest AI block; the buttons are unchanged", async ({ browser }) => {
  const officer2 = await loginAs(browser, "officer2");
  await officer2.goto("/loans/105"); // an application made by officer1, waiting for a decision
  const block = officer2.getByRole("region", { name: "Loan officer assistant" });
  await expect(block).toBeVisible();
  await expect(block.getByTestId("review-verdict")).toContainText(/Can approve|Check manually|High risk/);
  await expect(block.getByRole("region", { name: "Calculated by formulas" })).toContainText("Checked by the system");
  await expect(block.getByRole("region", { name: "Calculated by formulas" })).toContainText(/Payment .* KZT \/ income/);
  const ai = block.getByTestId("review-ai");
  await expect(ai).toContainText("Written by AI");
  await expect(ai).toContainText("AI is off"); // the stack runs without a key: a reason, not an empty box
  await expect(officer2.getByText("Recommendation, the decision is yours")).toBeVisible();
  await expect(officer2.getByRole("button", { name: "Approve" })).toBeVisible();
  await expect(officer2.getByRole("button", { name: "Reject" })).toBeVisible();
  await expect(officer2.getByTestId("assistant-toggle")).toBeVisible();
  expectNoProblems();
});

test("18b. the creator sees the block too, in Russian; a borrower never gets it", async ({ browser }) => {
  const officer1 = await loginAs(browser, "officer1");
  await officer1.goto("/loans/105");
  await officer1.getByRole("group", { name: "Language" }).getByRole("button", { name: "RU" }).click();
  await expect(officer1.getByTestId("review-verdict")).toContainText(/Можно одобрить|Проверить вручную|Высокий риск/);
  await expect(officer1.getByRole("region", { name: "Рассчитано по формулам" })).toContainText("Проверила система");
  const client = await loginAs(browser, "client1");
  await client.goto("/loans/106");
  await expect(client.getByRole("region", { name: "Loan officer assistant" })).toHaveCount(0);
  const status = await client.evaluate(async () => (await fetch("/api/loans/106/ai-review/")).status);
  expect(status).toBe(403);
});
