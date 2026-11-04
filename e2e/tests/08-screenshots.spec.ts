import { expect, test } from "@playwright/test";

import { SCREENS, expectNoProblems, loginAs } from "../helpers";

// Pictures for the README: Dashboard, Loan detail, Unmatched and Reports in EN, RU and KK.
test("8. screenshots in three languages", async ({ browser }) => {
  const page = await loginAs(browser, "admin");
  const pages = [
    ["dashboard", "/", "h1"],
    ["loan", "/loans/102", "h1"],
    ["unmatched", "/payments/unmatched", "h1"],
    ["reports", "/reports", "h1"],
  ] as const;
  for (const code of ["en", "ru", "kk"]) {
    await page.getByRole("button", { name: code, exact: true }).click();
    for (const [name, path, heading] of pages) {
      await page.goto(path);
      await expect(page.locator(heading).first()).toBeVisible();
      await expect(page.getByRole("button", { name: code, exact: true })).toHaveAttribute("aria-pressed", "true");
      await page.waitForLoadState("networkidle");
      await page.screenshot({ path: `${SCREENS}/${name}-${code}.png`, fullPage: true });
    }
  }
  expectNoProblems();
});
