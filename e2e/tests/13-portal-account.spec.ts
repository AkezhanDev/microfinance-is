import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("13a. client2 is level 2; the officer sees the trust line and the advisory limit warning on New loan", async ({ browser }) => {
  const client = await loginAs(browser, "client2");
  await client.goto("/trust");
  await expect(client.getByText("Level 2 of 4").first()).toBeVisible();
  await expect(client.getByText("Trusted").first()).toBeVisible();
  await client.getByRole("button", { name: "4", exact: true }).click();
  await expect(client.getByText(/Level 4 \(Gold\)/)).toBeVisible();

  const officer = await loginAs(browser, "officer1");
  await officer.goto("/clients");
  await officer.getByRole("link", { name: "Madina Tokova" }).click();
  await expect(officer.getByRole("heading", { name: "Trust ladder of the client" })).toBeVisible();
  await officer.getByRole("link", { name: "New loan application" }).click();
  await expect(officer.getByTestId("trust-line")).toContainText("Trust level 2 (Trusted)");
  await officer.getByLabel("Product", { exact: true }).selectOption({ label: "Standard" });
  await officer.getByLabel("Amount (KZT)").fill("1500000");
  await expect(officer.getByTestId("over-limit")).toContainText("advisory limit (1 000 000");
  await officer.getByLabel("Amount (KZT)").fill("500000");
  await expect(officer.getByTestId("over-limit")).toBeHidden();
  expectNoProblems();
});

test("13b. product texts follow the language; the audit log shows labels with the raw code in the tooltip", async ({ browser }) => {
  const officer = await loginAs(browser, "officer1");
  await officer.goto("/loans/new");
  await officer.getByLabel("Product", { exact: true }).selectOption({ label: "Standard" });
  await expect(officer.getByText("Main product for a salaried client.")).toBeVisible();
  await officer.getByRole("button", { name: "RU" }).click();
  await officer.getByLabel("Продукт", { exact: true }).selectOption({ label: "Стандарт" });  // product names are translated too
  await expect(officer.getByText("Основной продукт для клиента с зарплатой.")).toBeVisible();
  await officer.getByRole("button", { name: "KK" }).click();
  await expect(officer.getByText("Жалақысы бар клиентке арналған негізгі өнім.")).toBeVisible();
  await officer.getByRole("button", { name: "EN" }).click();

  const admin = await loginAs(browser, "admin");
  await admin.goto("/audit");
  const label = admin.getByRole("region", { name: "Audit log" }).getByText("Payment posted").first();
  await expect(label).toHaveAttribute("title", "payment.post");
  await admin.goto("/products");
  await admin.getByRole("button", { name: "Edit Express" }).click();
  await expect(admin.getByLabel("Description (Russian)")).toHaveValue(/Небольшая и быстрая/);
  await expect(admin.getByLabel("Description (English)")).toHaveValue("Small and fast. For urgent needs, short term.");
  expectNoProblems();
});

test("13c. account: theme and language switch, change password, log in with the new one", async ({ browser }) => {
  const page = await loginAs(browser, "client2");
  await page.getByTestId("whoami").click();
  await expect(page.getByRole("heading", { name: "My account" })).toBeVisible();
  const html = page.locator("html");
  const main = page.locator("#content"); // the same switches are in the top bar too
  await main.getByRole("button", { name: "Dark" }).click();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await main.getByRole("button", { name: "Light" }).click();
  await expect(html).toHaveAttribute("data-theme", "light");
  await main.getByRole("button", { name: "System" }).click();
  await main.getByRole("button", { name: "RU" }).click();
  await expect(page.getByRole("heading", { name: "Мой аккаунт" })).toBeVisible();
  await main.getByRole("button", { name: "EN" }).click();
  await expect(page.getByRole("heading", { name: "My account" })).toBeVisible();

  const change = async (current: string, next: string) => {
    await page.getByLabel("Current password", { exact: true }).fill(current);
    await page.getByLabel("New password", { exact: true }).fill(next);
    await page.getByLabel("Repeat the new password").fill(next);
    await page.getByRole("button", { name: "Change password" }).click();
  };
  // a weak password: the checklist is red and the server refuses
  await page.getByLabel("New password", { exact: true }).fill("short");
  await expect(page.getByText("At least 10 characters")).toHaveClass(/text-slate-600/);
  await change("Demo12345!", "short");
  await expect(page.getByText(/at least 10 characters/i).last()).toBeVisible();
  // a wrong current password
  await change("Wrong-pass-1", "Brand-New-Pass-77");
  await expect(page.getByText("The current password is wrong.").first()).toBeVisible(); // field error and toast
  // the right change: still logged in, the message does not contain the password
  await change("Demo12345!", "Brand-New-Pass-77");
  const toast = page.getByText("Your password was changed.");
  await expect(toast).toBeVisible();
  expect(await toast.textContent()).not.toContain("Brand-New");
  await expect(page.getByTestId("whoami")).toBeVisible();
  // log out, the old password fails, the new one works
  await page.getByRole("button", { name: "Log out" }).click();
  await page.getByLabel("Username").fill("client2");
  await page.getByLabel("Password").fill("Demo12345!");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("Wrong username or password.")).toBeVisible();
  await page.getByLabel("Password").fill("Brand-New-Pass-77");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByTestId("whoami")).toBeVisible();
  // put the demo password back
  await page.goto("/account");
  await change("Brand-New-Pass-77", "Demo12345!");
  await expect(page.getByText("Your password was changed.")).toBeVisible();
});
