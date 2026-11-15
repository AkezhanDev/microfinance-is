import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import "../i18n";
import { ThemeProvider } from "../theme/ThemeProvider";
import { ThemeSwitch } from "../theme/ThemeSwitch";
import { useTheme } from "../theme/useTheme";

const html = document.documentElement;

/** A fake matchMedia. `setDark(true)` fires the "change" event like a real device does. */
function mockMedia(dark: boolean) {
  const listeners = new Set<(event: MediaQueryListEvent) => void>();
  const query = {
    matches: dark,
    addEventListener: (_type: string, fn: (event: MediaQueryListEvent) => void) => listeners.add(fn),
    removeEventListener: (_type: string, fn: (event: MediaQueryListEvent) => void) => listeners.delete(fn),
  };
  vi.stubGlobal("matchMedia", () => query);
  return (next: boolean) => {
    query.matches = next;
    listeners.forEach((fn) => fn({ matches: next } as MediaQueryListEvent));
  };
}

function Probe() {
  const { mode, resolved } = useTheme();
  return <p data-testid="probe">{mode}/{resolved}</p>;
}

function renderTheme() {
  return render(
    <ThemeProvider>
      <Probe />
      <ThemeSwitch />
    </ThemeProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
  html.removeAttribute("data-theme");
  html.removeAttribute("data-theme-mode");
  html.style.removeProperty("color-scheme");
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("theme", () => {
  it("is system by default and follows the device, live", () => {
    const setDark = mockMedia(false);
    renderTheme();
    expect(screen.getByTestId("probe")).toHaveTextContent("system/light");
    expect(html).toHaveAttribute("data-theme", "light");
    expect(html).toHaveAttribute("data-theme-mode", "system");

    act(() => setDark(true));
    expect(screen.getByTestId("probe")).toHaveTextContent("system/dark");
    expect(html).toHaveAttribute("data-theme", "dark");
    act(() => setDark(false));
    expect(html).toHaveAttribute("data-theme", "light");
  });

  it("saves the choice, sets data-theme and color-scheme, and ignores the device in a fixed mode", async () => {
    const setDark = mockMedia(false);
    renderTheme();
    const user = userEvent.setup();

    await user.click(screen.getByRole("button", { name: "Dark" }));
    expect(localStorage.getItem("mf_theme")).toBe("dark");
    expect(html).toHaveAttribute("data-theme", "dark");
    expect(html.style.getPropertyValue("color-scheme")).toBe("dark");
    expect(screen.getByRole("button", { name: "Dark" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "System" })).toHaveAttribute("aria-pressed", "false");

    await user.click(screen.getByRole("button", { name: "Light" }));
    act(() => setDark(true)); // the device says dark, but the user chose light
    expect(html).toHaveAttribute("data-theme", "light");
    expect(html.style.getPropertyValue("color-scheme")).toBe("light");
    expect(localStorage.getItem("mf_theme")).toBe("light");

    await user.click(screen.getByRole("button", { name: "System" }));
    expect(html).toHaveAttribute("data-theme", "dark");
  });

  it("starts from the saved mode", () => {
    mockMedia(false);
    localStorage.setItem("mf_theme", "dark");
    renderTheme();
    expect(screen.getByTestId("probe")).toHaveTextContent("dark/dark");
    expect(html).toHaveAttribute("data-theme", "dark");
  });

  it("works when the storage throws, and without matchMedia", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    renderTheme(); // jsdom has no matchMedia here: the theme is light
    expect(screen.getByTestId("probe")).toHaveTextContent("system/light");
    await userEvent.setup().click(screen.getByRole("button", { name: "Dark" }));
    expect(screen.getByTestId("probe")).toHaveTextContent("dark/dark");
    expect(html).toHaveAttribute("data-theme", "dark");
  });
});
