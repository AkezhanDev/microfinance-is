import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import LoginPage from "../pages/LoginPage";
import { mockApi, renderWithApp } from "./helpers";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

function notLoggedIn() {
  mockApi(() => ({ status: 403, body: { detail: "", code: "not_authenticated", fields: {} } }));
}

describe("demo password hint on the login page", () => {
  it("is shown by default (local Docker)", async () => {
    notLoggedIn();
    renderWithApp(<LoginPage />, "/login");
    expect(await screen.findByText(/Demo password for all users/)).toBeInTheDocument();
  });

  it("is hidden when the build has VITE_HIDE_DEMO_HINT=1 (public server)", async () => {
    vi.stubEnv("VITE_HIDE_DEMO_HINT", "1");
    notLoggedIn();
    renderWithApp(<LoginPage />, "/login");
    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
    expect(screen.queryByText(/Demo password/)).not.toBeInTheDocument();
  });
});
