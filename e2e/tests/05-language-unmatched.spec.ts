import { expect, test } from "@playwright/test";

import { DEMO, expectNoProblems, loginAs, nav, stat } from "../helpers";

test("5. language switch and the unmatched list", async ({ browser }) => {
  const page = await loginAs(browser, "collector");
  const lang = (code: string) => page.getByRole("button", { name: code, exact: true });
  await lang("ru").click();
  await expect(nav(page)).toContainText("Главная");
  await lang("kk").click();
  await expect(nav(page)).toContainText("Басты бет");
  await lang("en").click();
  await expect(nav(page)).toContainText("Dashboard");

  await page.goto("/payments/import");
  await page.getByLabel("Bank file (CSV)").setInputFiles(`${DEMO}/bank_problems.csv`);
  await page.getByRole("button", { name: "Import" }).click();
  await expect(stat(page, "Sent to Unmatched")).toHaveText(/^4/);

  await page.goto("/payments/unmatched");
  const rows = page.locator("tbody tr");
  await expect(rows).toHaveCount(6);
  const row = (ref: string) => page.getByRole("row").filter({ hasText: ref });

  for (const ref of ["BAD-001", "BAD-002"]) {
    await row(ref).getByLabel("Loan number").fill("103");
    await row(ref).getByRole("button", { name: "Post" }).click();
    await row(ref).page().getByRole("dialog").getByRole("button", { name: "Post" }).click();  // the confirm window
    await expect(page.getByText("Payment was posted to the loan.").first()).toBeVisible();
    await expect(row(ref)).toHaveCount(0);
  }
  await row("BAD-003").getByLabel("Loan number").fill("103");
  await row("BAD-003").getByRole("button", { name: "Post" }).click();
  await row("BAD-003").page().getByRole("dialog").getByRole("button", { name: "Post" }).click();  // the confirm window
  await expect(page.getByText(/Dismiss this row/)).toBeVisible();

  await row("BAD-004").getByLabel("Loan number").fill("103");
  await row("BAD-004").getByRole("button", { name: "Post" }).click();
  await row("BAD-004").page().getByRole("dialog").getByRole("button", { name: "Post" }).click();  // the confirm window
  await expect(page.getByText(/in the future/).first()).toBeVisible();

  await row("BAD-003").getByLabel("Note").fill("not a number");
  await row("BAD-003").getByRole("button", { name: "Dismiss" }).click();
  await row("BAD-003").page().getByRole("dialog").getByRole("button", { name: "Dismiss" }).click();  // the confirm window
  await expect(rows).toHaveCount(3);
  expectNoProblems();
});
