import { readFileSync } from "node:fs";

import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("6. admin: backup, audit log, users, products, client form", async ({ browser }) => {
  const admin = await loginAs(browser, "admin");

  await admin.goto("/backup");
  const download = admin.waitForEvent("download");
  await admin.getByRole("button", { name: "Download JSON backup" }).click();
  const file = await download;
  const data = JSON.parse(readFileSync(await file.path(), "utf-8")) as Array<{ model: string }>;
  expect(data.some((r) => r.model === "loans.loan")).toBe(true);

  await admin.goto("/audit");
  await expect(admin.getByRole("region", { name: "Audit log" })).toContainText("Backup downloaded");

  await admin.goto("/users");
  const users = admin.getByRole("region", { name: "Users" });
  await expect(users).toContainText("officer1");
  await admin.getByRole("button", { name: "Edit officer2" }).click();
  await admin.getByLabel("Role").selectOption("collector");
  await admin.getByRole("button", { name: "Save" }).click();
  await expect(admin.getByRole("row").filter({ hasText: "officer2" })).toContainText("Collector / Operations");
  await admin.getByRole("button", { name: "Edit officer2" }).click(); // put the role back
  await admin.getByLabel("Role").selectOption("loan_officer");
  await admin.getByRole("button", { name: "Save" }).click();
  await expect(admin.getByRole("row").filter({ hasText: "officer2" })).toContainText("Loan officer");

  await admin.goto("/products");
  await expect(admin.getByRole("region", { name: "Products" })).toContainText("Express");

  await admin.goto("/clients/new");
  await admin.getByLabel("IIN").fill("123");
  await admin.getByLabel("Full name").fill("Test Person");
  await admin.getByLabel("Phone").fill("1");
  await admin.getByLabel("City").fill("Almaty");
  await admin.getByLabel("Monthly income (KZT)").fill("100000");
  await admin.getByRole("button", { name: "Save" }).click();
  await expect(admin.getByText("IIN must have exactly 12 digits.")).toBeVisible();
  await admin.getByLabel("IIN").fill("777777777777");
  await admin.getByLabel("Phone").fill("+77010001122");
  await admin.getByRole("button", { name: "Save" }).click();
  await expect(admin.getByRole("heading", { name: "Test Person" })).toBeVisible();

  await admin.getByRole("link", { name: "Edit" }).click();
  await admin.getByLabel("City").fill("Astana");
  await admin.getByLabel("IIN").fill("12");
  await admin.getByRole("button", { name: "Save" }).click();
  await expect(admin.getByText("IIN must have exactly 12 digits.")).toBeVisible();
  await admin.getByLabel("IIN").fill("777777777777");
  await admin.getByRole("button", { name: "Save" }).click();
  await expect(admin.getByRole("heading", { name: "Test Person" })).toBeVisible();
  await expect(admin.getByText("Astana")).toBeVisible();
  expectNoProblems();
});
