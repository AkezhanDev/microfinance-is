import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { setLanguage } from "../i18n";
import LoginPage from "../pages/LoginPage";
import { mockApi, renderWithApp } from "./helpers";

afterEach(async () => {
  vi.unstubAllGlobals();
  await setLanguage("en");
});

describe("language switch", () => {
  it("EN -> RU -> KK -> EN changes the texts, is saved and is sent to the API", async () => {
    const calls = mockApi((url) => (url.includes("/auth/me/") ? { status: 403, body: { detail: "", code: "not_authenticated", fields: {} } } : { body: {} }));
    renderWithApp(<LoginPage />, "/login");
    const user = userEvent.setup();
    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "ru" }));
    expect(await screen.findByRole("heading", { name: "Войти" })).toBeInTheDocument();
    expect(localStorage.getItem("mf_language")).toBe("ru");

    await user.click(screen.getByRole("button", { name: "kk" }));
    expect(await screen.findByRole("heading", { name: "Кіру" })).toBeInTheDocument();
    // after the switch the page asks the server again with the new language
    await vi.waitFor(() => {
      const last = calls[calls.length - 1];
      expect((last.init?.headers as Record<string, string>)["Accept-Language"]).toBe("kk");
    });

    await user.click(screen.getByRole("button", { name: "en" }));
    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
  });
});
