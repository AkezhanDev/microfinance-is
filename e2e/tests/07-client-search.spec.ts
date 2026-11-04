import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

test("7. client sees only own loans; search finds client, payment and loan", async ({ browser }) => {
  const client = await loginAs(browser, "client1");
  await expect(client.getByRole("link", { name: /#101/ })).toBeVisible();
  await expect(client.getByRole("link", { name: /#106/ })).toBeVisible();
  await expect(client.getByRole("link", { name: /#102/ })).toHaveCount(0);
  await client.goto("/loans/102");
  await expect(client.getByRole("heading", { name: "403" })).toBeVisible();

  const officer = await loginAs(browser, "officer1");
  await officer.goto("/search?q=Marat");
  await expect(officer.getByText("Marat Seitkali").first()).toBeVisible();
  await officer.goto("/search?q=HALYK");
  await expect(officer.getByText("HALYK-D-002")).toBeVisible();
  await officer.goto("/search?q=102");
  await expect(officer.getByRole("link", { name: "#102" }).first()).toBeVisible();
  expectNoProblems();
});
