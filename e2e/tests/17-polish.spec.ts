import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("17a. the borrower answers three questions at the top; each page has its own title", async ({ browser }) => {
  const client = await loginAs(browser, "client1");
  const summary = client.getByTestId("client-summary");
  await expect(summary).toBeVisible();
  await expect(summary.getByRole("group", { name: "How much I owe now" })).toContainText("KZT");
  await expect(summary.getByRole("group", { name: "My next payment" })).toBeVisible();
  await expect(summary.getByRole("group", { name: "Am I overdue?" })).toBeVisible();
  await expect(client).toHaveTitle("Dashboard · Microfinance IS");
  await client.goto("/trust");
  await expect(client).toHaveTitle("Trust ladder · Microfinance IS");
  await client.goto("/account");
  await expect(client).toHaveTitle("My account · Microfinance IS");
  await client.goto("/loans/101");
  await expect(client).toHaveTitle("Loan · Microfinance IS");
  await client.goto("/no-such-page");
  await expect(client).toHaveTitle("Page not found · Microfinance IS");
  await expect(client.getByRole("heading", { name: "404" })).toBeVisible();
  expectNoProblems();
});

test("17b. a lost session ends on the login page with a plain sentence", async ({ browser }) => {
  const officer = await loginAs(browser, "officer1");
  await officer.goto("/loans");
  await expect(officer.getByRole("heading", { name: "Loans" })).toBeVisible();
  await officer.context().clearCookies(); // the server no longer knows this person
  await officer.getByRole("link", { name: "Clients" }).first().click();
  await expect(officer).toHaveURL(/\/login/);
  await expect(officer.getByTestId("session-expired")).toContainText("Your session expired. Log in again to continue.");
});

test("17c. the server is slow: a calm bar appears and the page loads by itself", async ({ browser }) => {
  const officer = await loginAs(browser, "officer1");
  let release: () => void = () => {};
  const gate = new Promise<void>((resolve) => (release = resolve));
  await officer.route("**/api/loans/**", async (route) => {
    await gate; // the API "wakes up" only when the test lets it
    await route.continue();
  });
  await officer.getByRole("link", { name: "Loans" }).first().click();
  const bar = officer.getByTestId("connection-banner");
  await expect(bar).toContainText("The server is waking up. This can take up to a minute.", { timeout: 8000 });
  release();
  await expect(officer.getByRole("heading", { name: "Loans" })).toBeVisible();
  await expect(bar).toBeHidden();
});
