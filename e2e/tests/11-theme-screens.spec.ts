import { expect, test } from "@playwright/test";

import { SCREENS, loginThemed } from "../helpers";

// Pictures of the dashboard, a loan and the login page in both themes (for the README).
for (const theme of ["light", "dark"] as const) {
  test(`11. theme screenshots: ${theme}`, async ({ browser }) => {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    await context.addInitScript((value) => localStorage.setItem("mf_theme", value), theme);
    const login = await context.newPage();
    await login.goto("/login");
    await expect(login.getByRole("heading", { name: "Log in" })).toBeVisible();
    await login.screenshot({ path: `${SCREENS}/theme-login-${theme}.png`, fullPage: true });
    await context.close();

    const { page } = await loginThemed(browser, "admin", theme);
    for (const [name, path] of [["dashboard", "/"], ["loan", "/loans/102"]] as const) {
      await page.goto(path);
      await expect(page.locator("main h1").first()).toBeVisible();
      await page.waitForLoadState("networkidle");
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      await page.screenshot({ path: `${SCREENS}/theme-${name}-${theme}.png`, fullPage: true });
    }
    await page.context().close();
  });
}
