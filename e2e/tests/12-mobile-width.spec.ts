import { expect, test } from "@playwright/test";

import { expectNoProblems, loginAs } from "../helpers";

// Every page of every role at 390 px: the PAGE never scrolls sideways (wide tables scroll inside their own box).
const PAGES: Record<string, string[]> = {
  officer1: ["/", "/clients", "/clients/1", "/loans", "/loans/new", "/loans/101", "/payments", "/collections", "/search?q=Aigerim", "/account"],
  risk: ["/", "/clients", "/loans", "/loans/102", "/payments", "/collections", "/search", "/reports", "/account"],
  collector: ["/", "/payments", "/payments/import", "/payments/unmatched", "/collections", "/account"],
  admin: ["/", "/clients", "/clients/1/edit", "/loans", "/payments", "/payments/import", "/payments/unmatched", "/collections",
    "/search", "/reports", "/backup", "/audit", "/users", "/products", "/ai-runs", "/account"],
  client1: ["/", "/loans/101", "/loans/106", "/trust", "/account"],
  client2: ["/", "/trust", "/loans/107", "/account"],
};

for (const [user, paths] of Object.entries(PAGES)) {
  test(`12. ${user}: no sideways page scroll at 390 px`, async ({ browser }) => {
    const page = await loginAs(browser, user);
    await page.setViewportSize({ width: 390, height: 844 });
    for (const path of paths) {
      await page.goto(path);
      await expect(page.locator("main h1").first()).toBeVisible();
      await page.waitForLoadState("networkidle");
      const sizes = await page.evaluate(() => ({
        page: document.documentElement.scrollWidth,
        window: window.innerWidth,
        bodyOverflow: getComputedStyle(document.body).overflowX,
      }));
      expect(sizes.page, `${user} ${path}: page is ${sizes.page}px wide`).toBeLessThanOrEqual(sizes.window);
      expect(sizes.bodyOverflow, "the page must not hide its overflow").not.toBe("hidden");
    }
    // the small screen shows the round button with the initials, not the long name
    await expect(page.getByTestId("account-initials")).toBeVisible();
    await expect(page.getByTestId("whoami")).toBeHidden();
    expectNoProblems();
  });
}
