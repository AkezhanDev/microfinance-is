import { execSync } from "node:child_process";
import { resolve } from "node:path";

import { expect, test } from "@playwright/test";

import { checkContrast, expectNoProblems, loginAs, loginThemed } from "../helpers";

// Client side: days to the next payment and the two charts (progress and schedule).
test.beforeAll(() => {
  // Start from known data: spec 09 closes loan 101.
  execSync("docker compose exec -T backend python manage.py seed_demo --reset", { cwd: resolve(import.meta.dirname, "../.."), stdio: "ignore" });
});

test("16a. client1: days to the next payment on the dashboard and on loan 101", async ({ browser }) => {
  const client = await loginAs(browser, "client1");
  await client.goto("/");
  const card = client.getByTestId("loan-card").filter({ hasText: "#101" });
  await expect(card.getByTestId("due-note")).toHaveText(/Next payment in \d+ days?/);
  await expect(card.getByTestId("due-note")).toHaveAttribute("data-state", "later");
  await card.click();
  await expect(client.getByRole("heading", { name: /Loan #101/ })).toBeVisible();
  await expect(client.getByTestId("due-note")).toHaveText(/Next payment in \d+ days?/);
  // loan 106 is approved, not disbursed: no payment date to show
  await client.goto("/");
  await expect(client.getByTestId("loan-card").filter({ hasText: "#106" }).getByTestId("due-note")).toHaveCount(0);
  expectNoProblems();
});

test("16b. client1: the progress chart and the schedule chart of loan 101, with the keyboard", async ({ browser }) => {
  const client = await loginAs(browser, "client1");
  await client.goto("/loans/101");
  await expect(client.getByRole("heading", { name: "Repayment progress" })).toBeVisible();
  await expect(client.getByTestId("progress-chart").getByRole("img")).toHaveAttribute("aria-label", /Principal paid: .* of 500 000 KZT \(\d+%\)/);
  await expect(client.getByTestId("progress-chart")).toContainText("Principal left");

  const bars = client.getByTestId("schedule-bar");
  await expect(bars).toHaveCount(12);
  await expect(client.locator('[data-testid="schedule-bar"][data-status="paid"]')).toHaveCount(4);
  await expect(client.locator('[data-testid="schedule-bar"][data-status="pending"]')).toHaveCount(8);
  await expect(bars.first()).toContainText("✓");
  await expect(bars.last()).toContainText("○");

  // the chart is one Tab stop; the arrow keys move between the columns
  await bars.first().focus();
  await expect(bars.first()).toBeFocused();
  await client.keyboard.press("ArrowRight");
  await expect(bars.nth(1)).toBeFocused();
  await expect(bars.first()).toHaveAttribute("tabindex", "-1");
  await expect(bars.nth(1)).toHaveAttribute("tabindex", "0");
  await client.keyboard.press("End");
  await expect(bars.last()).toBeFocused();
  await client.keyboard.press("Home");
  await client.keyboard.press("ArrowRight");
  await expect(bars.nth(1)).toBeFocused();
  // the focus is visible: the frame around the focused column is not transparent
  const frame = await bars.nth(1).evaluate((g) => getComputedStyle(g.querySelector("rect")!).stroke);
  expect(frame).not.toMatch(/transparent|rgba\(0, 0, 0, 0\)/);
  await expect(bars.nth(0)).not.toBeFocused();
  const other = await bars.nth(0).evaluate((g) => getComputedStyle(g.querySelector("rect")!).stroke);
  expect(other).toMatch(/transparent|rgba\(0, 0, 0, 0\)/);
  await expect(bars.nth(1)).toHaveAttribute("aria-label", /Payment 2: \d\d\.\d\d\.\d{4}, Principal .*, Interest .*, Paid/);
  // the same numbers are in the table (the text version of the chart)
  await expect(client.getByRole("region", { name: "Payment plan" })).toBeVisible();
  expectNoProblems();
});

test("16c. client2: a closed loan has no payment date and a full progress bar", async ({ browser }) => {
  const client = await loginAs(browser, "client2");
  await client.goto("/loans/107");
  await expect(client.getByTestId("due-note")).toHaveCount(0);
  await expect(client.getByTestId("progress-chart").getByRole("img")).toHaveAttribute("aria-label", /\(100%\)/);
  await expect(client.locator('[data-testid="schedule-bar"][data-status="paid"]')).toHaveCount(6);
  expectNoProblems();
});

for (const mode of ["light", "dark"] as const) {
  test(`16d. client1 loan 101 with the charts: good contrast in ${mode} mode, no sideways scroll at 390 px`, async ({ browser }) => {
    const { page, errors } = await loginThemed(browser, "client1", mode);
    await page.goto("/loans/101");
    await expect(page.getByTestId("schedule-chart")).toBeVisible();
    await page.waitForLoadState("networkidle");
    expect(await checkContrast(page), "text with too little contrast").toEqual([]);
    await page.setViewportSize({ width: 390, height: 844 });
    const sizes = await page.evaluate(() => ({ page: document.documentElement.scrollWidth, window: window.innerWidth }));
    expect(sizes.page).toBeLessThanOrEqual(sizes.window);
    const chart = await page.getByTestId("schedule-chart").boundingBox();
    expect(chart!.width).toBeLessThanOrEqual(390);
    expect(errors, "console errors").toEqual([]);
    await page.context().close();
  });
}
