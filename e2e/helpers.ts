import { expect, type Browser, type Page } from "@playwright/test";
import { resolve } from "node:path";

export const DEMO = resolve(import.meta.dirname, "../backend/demo");
export const SCREENS = resolve(import.meta.dirname, "../docs/screens");

const problems: string[] = [];

/** A new browser window for one user, logged in. HTTP 5xx and console errors are collected. */
export async function loginAs(browser: Browser, username: string): Promise<Page> {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
  const page = await context.newPage();
  page.on("response", (r) => {
    if (r.status() >= 500) problems.push(`HTTP ${r.status()} ${r.url()}`);
  });
  page.on("console", (m) => {
    // expected 4xx answers (403 page, form errors) are also printed by the browser: not a problem
    if (m.type() === "error" && !/status of 4\d\d/.test(m.text())) problems.push(`console: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`pageerror: ${e.message}`));
  await page.goto("/login");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill("Demo12345!");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByTestId("whoami")).toBeVisible();
  return page;
}

export function expectNoProblems() {
  expect(problems, "HTTP 5xx or console errors").toEqual([]);
}

export const nav = (page: Page) => page.locator("aside nav"); // its name is translated, so we find it by place
export const toast = (page: Page) => page.getByRole("status").or(page.getByRole("alert"));
export const stat = (page: Page, label: string) => page.getByRole("group", { name: label, exact: true });
