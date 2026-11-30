import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { Layout } from "../components/Layout";
import { resetShell } from "../lib/shell";
import { me, mockApi, renderWithApp } from "./helpers";

const adminMenu = ["dashboard", "clients", "loans", "payments", "import", "unmatched", "collections", "search", "reports", "backup", "audit", "users", "products", "airuns"];

function screenIs(wide: boolean) {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: wide, media: query, addEventListener: () => undefined, removeEventListener: () => undefined,
  }));
}

beforeEach(() => {
  localStorage.clear();
  resetShell();
});
afterEach(() => vi.unstubAllGlobals());

describe("page frame", () => {
  it("admin: rare items sit in a closed System group, one click opens it and the choice is remembered", async () => {
    mockApi(() => ({ body: me("admin", adminMenu) }));
    renderWithApp(<Layout />);
    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(nav).toHaveTextContent("Clients");
    expect(nav).not.toHaveTextContent("Audit log");
    fireEvent.click(within(nav).getByRole("button", { name: "System" }));
    expect(nav).toHaveTextContent("Audit log");
    expect(nav).toHaveTextContent("AI runs");
    expect(JSON.parse(localStorage.getItem("mf_nav_groups") ?? "{}")).toEqual({ system: false });
  });

  it("the assistant panel opens and closes with the button, the close button and the hotkey", async () => {
    mockApi(() => ({ body: me("loan_officer", ["dashboard", "clients"]) }));
    renderWithApp(<Layout />);
    const toggle = await screen.findByTestId("assistant-toggle");
    expect(screen.queryByTestId("assistant-panel")).toBeNull();
    fireEvent.click(toggle);
    expect(screen.getByTestId("assistant-panel")).toBeInTheDocument();
    expect(localStorage.getItem("mf_panel_open")).toBe("1");
    fireEvent.click(within(screen.getByTestId("assistant-panel")).getByRole("button", { name: "Close assistant" }));
    expect(screen.queryByTestId("assistant-panel")).toBeNull();
    fireEvent.keyDown(window, { key: "/", ctrlKey: true });
    expect(screen.getByTestId("assistant-panel")).toBeInTheDocument();
    fireEvent.keyDown(screen.getByTestId("assistant-panel"), { key: "Escape" });
    expect(screen.queryByTestId("assistant-panel")).toBeNull();
  });

  it("on a wide screen an open panel folds the menu into a rail, and the menu returns when it closes", async () => {
    screenIs(true);
    mockApi(() => ({ body: me("loan_officer", ["dashboard", "clients"]) }));
    renderWithApp(<Layout />);
    const toggle = await screen.findByTestId("assistant-toggle");
    const side = screen.getByRole("navigation", { name: "Main" }).closest("aside")!;
    expect(side).toHaveAttribute("data-rail", "false");
    fireEvent.click(toggle);
    expect(side).toHaveAttribute("data-rail", "true");
    fireEvent.click(toggle);
    expect(side).toHaveAttribute("data-rail", "false");
  });

  it("on a narrow screen the panel does not fold the menu", async () => {
    screenIs(false);
    mockApi(() => ({ body: me("loan_officer", ["dashboard", "clients"]) }));
    renderWithApp(<Layout />);
    fireEvent.click(await screen.findByTestId("assistant-toggle"));
    expect(screen.getByRole("navigation", { name: "Main" }).closest("aside")).toHaveAttribute("data-rail", "false");
  });

  it("the person can fold the menu by hand and the choice is saved", async () => {
    screenIs(true);
    mockApi(() => ({ body: me("loan_officer", ["dashboard", "clients"]) }));
    renderWithApp(<Layout />);
    await screen.findByTestId("assistant-toggle");
    fireEvent.click(screen.getByRole("button", { name: "Collapse menu" }));
    expect(screen.getByRole("navigation", { name: "Main" }).closest("aside")).toHaveAttribute("data-rail", "true");
    expect(localStorage.getItem("mf_nav_rail")).toBe("1");
    expect(screen.getByRole("button", { name: "Expand menu" })).toBeInTheDocument();
  });
});
