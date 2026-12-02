import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs, nav } from "../helpers";

test("20a. menu group: a click always toggles it, also with the active page inside; the choice survives a reload", async ({ browser }) => {
  const admin = await loginAs(browser, "admin");
  await admin.goto("/audit");
  const header = nav(admin).getByRole("button", { name: "System", exact: true });
  await expect(header).toHaveAttribute("aria-expanded", "true"); // a deep link shows its page
  await header.click();
  await expect(header).toHaveAttribute("aria-expanded", "false"); // the active page is inside, and it still closes
  await admin.reload();
  await expect(header).toHaveAttribute("aria-expanded", "false"); // the manual choice wins after a reload
  await header.focus();
  await admin.keyboard.press("Enter");
  await expect(header).toHaveAttribute("aria-expanded", "true"); // the keyboard works
  await admin.keyboard.press("Space");
  await expect(header).toHaveAttribute("aria-expanded", "false");
  expectNoProblems();
});
