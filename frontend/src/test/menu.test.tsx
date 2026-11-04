import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Layout } from "../components/Layout";
import { menus, me, mockApi, renderWithApp } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

describe("role-based menu", () => {
  it("collector sees no Clients and no Loans", async () => {
    mockApi(() => ({ body: me("collector", menus.collector) }));
    renderWithApp(<Layout />);
    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(nav).toHaveTextContent("Bank import");
    expect(nav).not.toHaveTextContent("Clients");
    expect(nav).not.toHaveTextContent("Loans");
  });

  it("officer sees Clients and Loans but no Reports", async () => {
    mockApi(() => ({ body: me("loan_officer", menus.officer) }));
    renderWithApp(<Layout />);
    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(nav).toHaveTextContent("Clients");
    expect(nav).toHaveTextContent("Loans");
    expect(nav).not.toHaveTextContent("Reports");
  });
});
