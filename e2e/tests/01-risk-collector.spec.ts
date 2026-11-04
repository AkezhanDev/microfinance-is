import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs, nav } from "../helpers";

test("1. risk sees PAR30 64.2% and the late list; collector has no Clients or Loans", async ({ browser }) => {
  const risk = await loginAs(browser, "risk");
  await expect(risk.getByText("PAR30").first()).toBeVisible();
  await expect(risk.getByRole("group", { name: /PAR30/ })).toContainText("64.2%");
  await risk.goto("/collections");
  const table = risk.getByRole("region", { name: "Late clients" });
  await expect(table).toContainText("Marat Seitkali");
  await expect(table).toContainText("Dana Omarova");

  const collector = await loginAs(browser, "collector");
  await expect(nav(collector)).toContainText("Bank import");
  await expect(nav(collector)).not.toContainText("Clients");
  await expect(nav(collector)).not.toContainText("Loans");
  await collector.goto("/clients");
  await expect(collector.getByRole("heading", { name: "403" })).toBeVisible();
  await expect(collector.getByText("Your role has no access to this page.")).toBeVisible();
  expectNoProblems();
});
