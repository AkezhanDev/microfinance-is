import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

// Bug B1: an approved loan has no payment buttons because it is not paid out yet. The page must say so.
test("14. officer1 creates, officer2 approves, the client waits, the officer disburses, the client pays", async ({ browser }) => {
  const officer1 = await loginAs(browser, "officer1");
  await officer1.goto("/loans/new");
  await officer1.getByLabel("Client").selectOption({ label: "Madina Tokova" });
  await officer1.getByLabel("Product", { exact: true }).selectOption({ label: "Standard" });
  await officer1.getByLabel("Amount (KZT)").fill("300000");
  await officer1.getByLabel("Term (months)").fill("6");
  await officer1.getByRole("button", { name: "Save" }).click();
  await expect(officer1.getByRole("heading", { name: /Loan #\d+/ })).toBeVisible();
  const loanPath = new URL(officer1.url()).pathname;

  // --- under review: the client sees the number of approvals and no buttons
  const client = await loginAs(browser, "client2");
  await client.goto("/");
  await expect(client.getByTestId("loan-card-state").first()).toHaveText("Under review · approvals: 0 of 1");
  await client.goto(loanPath);
  const review = client.getByTestId("status-card-applied");
  await expect(review).toContainText("Under review");
  await expect(review).toContainText("Approvals: 0 of 1");
  await expect(client.getByRole("button", { name: /demo bank/ })).toHaveCount(0);

  // --- approved, not disbursed yet: an explicit card, still no payment buttons, no staff details
  const officer2 = await loginAs(browser, "officer2");
  await officer2.goto(loanPath);
  await officer2.getByRole("button", { name: "Approve" }).click();
  await officer2.getByRole("dialog").getByRole("button", { name: "Approve" }).click();  // the confirm window
  await expect(officer2.getByText("1 / 1")).toBeVisible();
  await client.goto(loanPath);
  const waiting = client.getByTestId("status-card-approved");
  await expect(waiting).toContainText("Approved. Waiting for disbursement");
  await expect(waiting).toContainText("You can pay after the loan officer disburses the loan");
  await expect(client.getByRole("button", { name: /demo bank/ })).toHaveCount(0);
  await expect(client.getByText(/score/i)).toHaveCount(0);
  await client.goto("/");
  await expect(client.getByTestId("loan-card-state").first()).toHaveText("Approved · waiting for disbursement");

  // --- the officer sees the loan in the list and the Disburse card
  await officer1.goto("/");
  const list = officer1.locator("section").filter({ has: officer1.getByRole("heading", { name: /Approved, waiting for disbursement/ }) });
  await expect(list.getByRole("link", { name: new RegExp(`#${loanPath.split("/").pop()} `) })).toBeVisible();
  await officer1.goto(loanPath);
  await expect(officer1.getByText("Approved: disburse the loan")).toBeVisible();
  await officer1.getByRole("button", { name: "Disburse the loan" }).click();
  await officer1.getByRole("dialog").getByRole("button", { name: "Disburse the loan" }).click();  // the confirm window
  await expect(officer1.getByRole("heading", { name: /Loan #\d+/ })).toContainText("Disbursed");

  // --- disbursed: the client can pay the next payment in the demo bank
  await client.goto(loanPath);
  await expect(client.getByTestId("status-card-approved")).toHaveCount(0);
  await expect(client.getByRole("button", { name: "Close the loan", exact: true })).toBeVisible();
  await expect(client.getByTestId("payoff-how")).toContainText("Their interest is not charged");
  await client.getByRole("button", { name: "Pay in the demo bank" }).click();
  await expect(client).toHaveURL(/\/mock-bank\/MB-[A-Z0-9]{12}$/);
  await client.getByRole("button", { name: "Confirm payment" }).click();
  await expect(client.getByRole("heading", { name: "Payment confirmed" })).toBeVisible();
  await client.getByRole("link", { name: "Back to the loan" }).click();
  await expect(client.getByRole("region", { name: "Payment plan" }).getByText("Paid", { exact: true })).toHaveCount(1);
  expectNoProblems();
});
