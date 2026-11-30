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
/** The rare items live in the System group, closed at the start. Open it when the role has it. */
export async function openSystem(page: Page) {
  const group = nav(page).getByRole("button", { name: "System", exact: true });
  if ((await group.count()) > 0 && (await group.getAttribute("aria-expanded")) === "false") await group.click();
}
export const toast = (page: Page) => page.getByRole("status").or(page.getByRole("alert"));
export const stat = (page: Page, label: string) => page.getByRole("group", { name: label, exact: true });

export type Theme = "light" | "dark" | "system";

/** Like loginAs, but with a colour mode. light/dark are saved as mf_theme; system follows `scheme`. */
export async function loginThemed(browser: Browser, username: string, theme: Theme, scheme: "light" | "dark" = "light") {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, colorScheme: scheme });
  if (theme !== "system") await context.addInitScript((value) => localStorage.setItem("mf_theme", value), theme);
  const page = await context.newPage();
  const errors = watchErrors(page);
  await page.goto("/login");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill("Demo12345!");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByTestId("whoami")).toBeVisible();
  return { page, errors };
}

/** Collects console errors and page errors of one page (4xx answers printed by the browser are not errors). */
export function watchErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (m) => {
    if (m.type() === "error" && !/status of 4\d\d/.test(m.text())) errors.push(`console: ${m.text()}`);
  });
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  return errors;
}

export interface ContrastFailure {
  where: string;
  text: string;
  fg: string;
  bg: string;
  ratio: number;
  need: number;
}

/**
 * WCAG contrast of all visible text on the page (also input values and placeholders).
 * 4.5:1 for normal text, 3:1 for large text (24px, or 18.66px and bold). Disabled text is checked too.
 * Colours are painted into a 1x1 canvas: this reads oklch() and color-mix() values and mixes
 * transparent backgrounds the same way the browser does. Returns the failures (empty = all good).
 */
export async function checkContrast(page: Page): Promise<ContrastFailure[]> {
  return page.evaluate(() => {
    const ctx = document.createElement("canvas").getContext("2d", { willReadFrequently: true })!;
    ctx.canvas.width = ctx.canvas.height = 1;
    const dark = getComputedStyle(document.documentElement).colorScheme.includes("dark");
    const base = dark ? "#121212" : "#ffffff"; // the browser canvas, under <html>

    function paint(layers: Array<[string, number]>): [number, number, number] {
      ctx.globalAlpha = 1;
      ctx.clearRect(0, 0, 1, 1);
      for (const [colour, alpha] of [[base, 1] as [string, number], ...layers]) {
        if (!CSS.supports("color", colour)) throw new Error(`cannot read the colour: ${colour}`);
        ctx.globalAlpha = alpha;
        ctx.fillStyle = colour;
        ctx.fillRect(0, 0, 1, 1);
      }
      const d = ctx.getImageData(0, 0, 1, 1).data;
      return [d[0], d[1], d[2]];
    }
    const lum = ([r, g, b]: number[]) => {
      const c = [r, g, b].map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
      return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    };
    const hex = (c: number[]) => "#" + c.map((v) => v.toString(16).padStart(2, "0")).join("");
    const name = (el: Element) => {
      const classes = [...el.classList].slice(0, 3).map((c) => "." + c).join("");
      return `${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${classes}`;
    };

    const failures: ContrastFailure[] = [];
    // text colour and where the text is: element, colour, text
    const jobs: Array<{ el: Element; colour: string; text: string }> = [];
    for (const el of document.body.querySelectorAll("*")) {
      if (["SCRIPT", "STYLE", "NOSCRIPT", "OPTION", "SVG", "PATH"].includes(el.tagName.toUpperCase())) continue;
      const own = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.textContent ?? "").join("").trim();
      const field = el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement || el instanceof HTMLSelectElement;
      if (el instanceof HTMLSelectElement) {
        jobs.push({ el, colour: getComputedStyle(el).color, text: el.selectedOptions[0]?.text ?? "" });
      } else if (el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement) {
        const noText = ["checkbox", "radio", "hidden", "range", "color", "file", "image"].includes(el.type);
        if (!noText && el.value) jobs.push({ el, colour: getComputedStyle(el).color, text: el.type === "password" ? "(password)" : el.value });
        if (!noText && !el.value && el.placeholder) jobs.push({ el, colour: getComputedStyle(el, "::placeholder").color, text: el.placeholder });
      }
      if (own && !field) jobs.push({ el, colour: getComputedStyle(el).color, text: own });
    }

    for (const { el, colour, text } of jobs) {
      const rect = el.getBoundingClientRect();
      if (rect.width <= 1 || rect.height <= 1) continue; // hidden, or the screen-reader-only text
      const style = getComputedStyle(el);
      if (style.visibility === "hidden" || style.display === "none") continue;
      // background: every ancestor from <html> down to the element
      const chain: Element[] = [];
      let opacity = 1;
      for (let node: Element | null = el; node; node = node.parentElement) {
        chain.unshift(node);
        opacity *= parseFloat(getComputedStyle(node).opacity);
      }
      const bgLayers = chain.map((n): [string, number] => [getComputedStyle(n).backgroundColor, 1]);
      const bg = paint(bgLayers);
      const fg = paint([...bgLayers, [colour, opacity]]);
      const [hi, lo] = [lum(fg), lum(bg)].sort((a, b) => b - a);
      const ratio = (hi + 0.05) / (lo + 0.05);
      const size = parseFloat(style.fontSize);
      const large = size >= 24 || (size >= 18.66 && parseInt(style.fontWeight, 10) >= 700);
      const need = large ? 3 : 4.5;
      if (ratio < need) {
        failures.push({ where: name(el), text: text.slice(0, 40), fg: hex(fg), bg: hex(bg), ratio: Math.round(ratio * 100) / 100, need });
      }
    }
    return failures;
  });
}
