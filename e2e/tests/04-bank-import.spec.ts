import { expect, test } from "@playwright/test";

import { DEMO, expectNoProblems, loginAs, stat } from "../helpers";

test("4. bank import is safe to repeat; payments and reports open", async ({ browser }) => {
  const collector = await loginAs(browser, "collector");
  await collector.goto("/payments/import");
  const file = collector.getByLabel("Bank file (CSV)");
  await file.setInputFiles(`${DEMO}/bank_good.csv`);
  await collector.getByRole("button", { name: "Import" }).click();
  await expect(stat(collector, "Posted")).toHaveText(/^3/);

  await file.setInputFiles(`${DEMO}/bank_good.csv`);
  await collector.getByRole("button", { name: "Import" }).click();
  await expect(stat(collector, "Posted")).toHaveText(/^0/);
  await expect(stat(collector, "Duplicates skipped")).toHaveText(/^3/);

  await collector.goto("/payments");
  await expect(collector.getByRole("region", { name: "Payments" })).toContainText("HALYK-D-002");

  const risk = await loginAs(browser, "risk");
  await risk.goto("/reports");
  await expect(risk.getByRole("heading", { name: "Reports" })).toBeVisible();
  await expect(risk.getByRole("group", { name: /PAR30/ })).toBeVisible();
  expectNoProblems();
});
