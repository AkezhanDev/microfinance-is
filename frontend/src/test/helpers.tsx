import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import type { Me } from "../api/types";
import { AuthProvider } from "../auth/AuthContext";
import { ToastHost } from "../components/Toast";
import "../i18n";

export const menus = {
  collector: ["dashboard", "payments", "import", "unmatched", "collections"],
  officer: ["dashboard", "clients", "loans", "payments", "collections", "search"],
} as const;

export function me(role: Me["role"], menu: readonly string[]): Me {
  return {
    username: role, display_name: "Test User", role, language: "en", menu: [...menu] as Me["menu"],
    can_new_loan: role === "loan_officer", can_new_client: role === "loan_officer",
  };
}

type Handler = (url: string, init?: RequestInit) => { status?: number; body: unknown; headers?: Record<string, string> };

/** Replaces fetch. Each call is answered by `handler`; the calls are returned for checks. */
export function mockApi(handler: Handler) {
  const calls: Array<{ url: string; init?: RequestInit }> = [];
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    calls.push({ url, init });
    const { status = 200, body, headers = {} } = handler(url, init);
    return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...headers } });
  }));
  return calls;
}

export function renderWithApp(ui: ReactElement, route = "/") {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[route]}>
        <AuthProvider>{ui}</AuthProvider>
        <ToastHost />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
