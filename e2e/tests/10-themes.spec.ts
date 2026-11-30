import { expect, test, type Page } from "@playwright/test";

import { checkContrast, loginThemed, openSystem, watchErrors, type ContrastFailure, type Theme } from "../helpers";

// Light, dark and system: every page of every role must be readable (WCAG contrast) in each mode.
const MODES: Array<{ label: string; theme: Theme; scheme: "light" | "dark"; resolved: "light" | "dark" }> = [
  { label: "light", theme: "light", scheme: "dark", resolved: "light" }, // the device says dark, the user chose light
  { label: "dark", theme: "dark", scheme: "light", resolved: "dark" },
  { label: "system on a dark device", theme: "system", scheme: "dark", resolved: "dark" },
  { label: "system on a light device", theme: "system", scheme: "light", resolved: "light" },
];

// Pages that are not in the menu: forms, a detail page, and the 403 page.
const EXTRA: Record<string, string[]> = {
  officer1: ["/clients/new", "/loans/new", "/loans/102"],
  risk: ["/loans/102"],
  collector: ["/clients"],
  admin: ["/loans/102", "/clients/new"],
  client1: ["/loans/101", "/loans/106"], // the loan page has the status cards and the charts
};

const html = (page: Page) => page.locator("html");

for (const mode of MODES) {
  for (const role of Object.keys(EXTRA)) {
    test(`10. ${role} sees every page with good contrast: ${mode.label}`, async ({ browser }) => {
      const { page, errors } = await loginThemed(browser, role, mode.theme, mode.scheme);
      await expect(html(page)).toHaveAttribute("data-theme", mode.resolved);
      await openSystem(page);
      const all = await page.locator("aside nav a").evaluateAll((links) => links.map((a) => a.getAttribute("href") ?? ""));
      const menu = all.filter((href) => !/^\/(api|admin)\//.test(href));
      expect(menu.length).toBeGreaterThan(0);

      const bad: Record<string, ContrastFailure[]> = {};
      for (const path of [...menu, ...EXTRA[role]]) {
        await page.goto(path);
        await expect(page.locator("main h1").first()).toBeVisible();
        await page.waitForLoadState("networkidle");
        await expect(html(page)).toHaveAttribute("data-theme", mode.resolved);
        const failures = await checkContrast(page);
        if (failures.length > 0) bad[path] = failures;
      }
      expect(bad, "text with too little contrast").toEqual({});
      expect(errors, "console errors").toEqual([]);
      await page.context().close();
    });
  }
}

test("10. login page and an error toast have good contrast in both themes", async ({ browser }) => {
  for (const theme of ["light", "dark"] as const) {
    const context = await browser.newContext({ colorScheme: theme === "light" ? "dark" : "light" });
    await context.addInitScript((value) => localStorage.setItem("mf_theme", value), theme);
    const page = await context.newPage();
    const errors = watchErrors(page);
    await page.goto("/login");
    await expect(html(page)).toHaveAttribute("data-theme", theme);
    await expect(page.getByRole("heading", { name: "Log in" })).toBeVisible();
    expect(await checkContrast(page), `${theme}: login page`).toEqual([]);

    await page.getByLabel("Username").fill("nobody");
    await page.getByLabel("Password").fill("wrong-password");
    await page.getByRole("button", { name: "Log in" }).click();
    await expect(page.getByRole("alert")).toBeVisible();
    await expect(page.getByRole("button", { name: "Log in" })).toBeEnabled();
    await page.waitForTimeout(400); // the button colour fades back (transition), measure after it
    expect(await checkContrast(page), `${theme}: login page with a toast`).toEqual([]);
    expect(errors, `${theme}: console errors`).toEqual([]);
    await context.close();
  }
});

test("10. system follows the device live, and a choice is kept after a reload", async ({ browser }) => {
  const context = await browser.newContext({ colorScheme: "light" });
  const page = await context.newPage();
  await page.goto("/login");
  await expect(html(page)).toHaveAttribute("data-theme", "light");
  await expect(html(page)).toHaveAttribute("data-theme-mode", "system");

  await page.emulateMedia({ colorScheme: "dark" });
  await expect(html(page)).toHaveAttribute("data-theme", "dark");
  expect(await html(page).evaluate((el) => getComputedStyle(el).colorScheme)).toBe("dark");
  await page.emulateMedia({ colorScheme: "light" });
  await expect(html(page)).toHaveAttribute("data-theme", "light");

  const choose = (name: string) => page.getByRole("group", { name: "Theme" }).getByRole("button", { name });
  await expect(choose("System")).toHaveAttribute("aria-pressed", "true");
  await choose("Dark").click();
  await expect(html(page)).toHaveAttribute("data-theme", "dark");
  expect(await page.evaluate(() => localStorage.getItem("mf_theme"))).toBe("dark");
  await page.emulateMedia({ colorScheme: "light" }); // a fixed choice ignores the device
  await expect(html(page)).toHaveAttribute("data-theme", "dark");

  await page.reload();
  await expect(html(page)).toHaveAttribute("data-theme", "dark");
  await expect(choose("Dark")).toHaveAttribute("aria-pressed", "true");
  await choose("System").click();
  await expect(html(page)).toHaveAttribute("data-theme", "light");
  await context.close();
});
