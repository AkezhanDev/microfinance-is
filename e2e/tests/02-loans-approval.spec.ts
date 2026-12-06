import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("2. new loans, score reasons, maker-checker and two approvals", async ({ browser }) => {
  const officer1 = await loginAs(browser, "officer1");
  await officer1.goto("/loans/new");
  await officer1.getByLabel("Client").selectOption("1");
  await officer1.getByLabel("Product", { exact: true }).selectOption({ label: "Express" });
  await officer1.getByLabel("Amount (KZT)").fill("900000");
  await officer1.getByLabel("Term (months)").fill("3");
  await officer1.getByRole("button", { name: "Save" }).click();
  await expect(officer1.getByRole("alert").filter({ hasText: "must be from 50 000 to 500 000" })).toBeVisible();

  await officer1.getByLabel("Product", { exact: true }).selectOption({ label: "Standard" });
  await officer1.getByLabel("Amount (KZT)").fill("400000");
  await officer1.getByLabel("Term (months)").fill("6");
  await officer1.getByRole("button", { name: "Save" }).click();
  await expect(officer1.getByRole("heading", { name: /Loan #\d+/ })).toBeVisible();
  await expect(officer1.getByText(/of income/)).toBeVisible();
  const newLoanUrl = officer1.url();

  await officer1.goto("/loans/105");
  await expect(officer1.getByText(/Another employee decides/)).toBeVisible();
  await expect(officer1.getByRole("button", { name: "Approve" })).toHaveCount(0);

  const officer2 = await loginAs(browser, "officer2");
  await officer2.goto("/loans/105");
  await officer2.getByRole("button", { name: "Approve" }).click();
  await officer2.getByRole("dialog").getByRole("button", { name: "Approve" }).click();  // the confirm window
  await expect(officer2.getByText("1 / 2")).toBeVisible();
  await expect(officer2.getByText("Risk approval missing")).toBeVisible();

  const risk = await loginAs(browser, "risk");
  await risk.goto("/loans/105");
  await risk.getByRole("button", { name: "Approve" }).click();
  await risk.getByRole("dialog").getByRole("button", { name: "Approve" }).click();  // the confirm window
  await expect(risk.getByRole("heading", { name: /Loan #105/ })).toContainText("Approved");

  // the small loan needs only one approval
  await officer2.goto(newLoanUrl);
  await officer2.getByRole("button", { name: "Approve" }).click();
  await officer2.getByRole("dialog").getByRole("button", { name: "Approve" }).click();  // the confirm window
  await expect(officer2.getByRole("heading", { name: /Loan #/ })).toContainText("Approved");
  expectNoProblems();
});
