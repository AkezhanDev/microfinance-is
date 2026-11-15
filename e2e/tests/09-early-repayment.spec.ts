import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("9. client1 pays the next payment, then closes loan 101 in the demo bank; officer1 sees it closed", async ({ browser }) => {
  const client = await loginAs(browser, "client1");

  // --- pay the next payment
  await client.goto("/loans/101");
  await expect(client.getByRole("heading", { name: "Pay the next payment" })).toBeVisible();
  // The amount depends on earlier specs (the bank import pays a part of loan 101): read it from the page.
  const next = (await client.locator("p", { hasText: "To pay now" }).locator("b").textContent())!.trim();
  await client.getByRole("button", { name: "Pay in the demo bank" }).click();
  await expect(client).toHaveURL(/\/mock-bank\/MB-[A-Z0-9]{12}$/);
  await expect(client.getByText("DEMO", { exact: true })).toBeVisible();
  await expect(client.getByText(next)).toBeVisible();
  await client.getByRole("button", { name: "Confirm payment" }).click();
  await expect(client.getByRole("heading", { name: "Payment confirmed" })).toBeVisible();
  await client.getByRole("link", { name: "Back to the loan" }).click();
  const plan = client.getByRole("region", { name: "Payment plan" });
  await expect(plan.getByText("Paid", { exact: true })).toHaveCount(5); // 4 in the demo data + this one

  // --- close the loan early: the amount in the quote is the amount the demo bank asks for
  await expect(client.getByRole("heading", { name: "Close the loan early" })).toBeVisible();
  const total = (await client.getByText("To pay now").locator("xpath=following-sibling::dd").textContent())!.trim();
  await client.getByRole("button", { name: "Close the loan in the demo bank" }).click();
  await expect(client).toHaveURL(/\/mock-bank\/MB-/);
  await expect(client.getByText(total).first()).toBeVisible();
  await client.getByRole("button", { name: "Confirm payment" }).click();
  await expect(client.getByRole("heading", { name: "Payment confirmed" })).toBeVisible();
  await expect(client.getByText("The loan is closed.")).toBeVisible();
  await client.getByRole("link", { name: "Back to the loan" }).click();
  await expect(client.getByRole("heading", { name: /Loan #101/ })).toContainText("Closed");

  // --- the closed loan was never late: the trust ladder moved up to level 1
  await client.goto("/trust");
  await expect(client.getByText("Level 1 of 4").first()).toBeVisible();

  // --- the officer sees the result
  const officer = await loginAs(browser, "officer1");
  await officer.goto("/loans/101");
  await expect(officer.getByRole("heading", { name: /Loan #101/ })).toContainText("Closed");
  await expect(officer.getByRole("region", { name: "Payments" }).getByText(/^MB-/)).toHaveCount(2);
  expectNoProblems();
});
