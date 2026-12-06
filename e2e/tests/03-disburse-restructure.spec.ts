import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("3. disburse loan 106; restructure loan 102 (same number, debt 1 111 614)", async ({ browser }) => {
  const officer1 = await loginAs(browser, "officer1");
  await officer1.goto("/loans/106");
  await officer1.getByRole("button", { name: "Disburse the loan" }).click();
  await officer1.getByRole("dialog").getByRole("button", { name: "Disburse the loan" }).click();  // the confirm window
  await expect(officer1.getByRole("heading", { name: /Loan #106/ })).toContainText("Disbursed");
  await expect(officer1.getByRole("region", { name: "Payment plan" }).locator("tbody tr")).toHaveCount(3);

  await officer1.goto("/loans/102");
  await expect(officer1.getByText("1 111 614").first()).toBeVisible();
  await officer1.getByLabel("New term (months left)").fill("8");
  await officer1.getByLabel("Reason").fill("client lost job");
  await officer1.getByRole("button", { name: "Send request" }).click();
  await expect(officer1.getByText("Request was sent to the risk manager.")).toBeVisible();

  const risk = await loginAs(browser, "risk");
  await risk.goto("/loans/102");
  await expect(risk.getByRole("heading", { name: "Restructuring request" })).toBeVisible();
  await risk.getByRole("button", { name: "Approve" }).click();
  await risk.getByRole("dialog").getByRole("button", { name: "Approve" }).click();  // the confirm window

  await expect(risk.getByRole("heading", { name: /Loan #102/ })).toBeVisible();
  const plan = risk.getByRole("region", { name: "Payment plan" });
  await expect(plan.getByText("Pending", { exact: true })).toHaveCount(8);
  await expect(plan.getByText("Restructured", { exact: true }).first()).toBeVisible();
  await expect(risk.getByText("1 111 614").first()).toBeVisible();
  await expect(risk.getByRole("heading", { name: "Restructuring history" })).toBeVisible();
  expectNoProblems();
});
