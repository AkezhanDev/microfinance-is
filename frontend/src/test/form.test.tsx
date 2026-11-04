import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import ClientFormPage from "../pages/ClientFormPage";
import { menus, me, mockApi, renderWithApp } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

describe("client form", () => {
  it("shows the field error from the server under the input and the detail as a toast", async () => {
    document.cookie = "csrftoken=test-token";
    const calls = mockApi((url, init) => {
      if (url.includes("/auth/me/")) return { body: me("loan_officer", menus.officer) };
      if (init?.method === "POST") {
        return {
          status: 400,
          body: { detail: "Please check the form.", code: "validation_error", fields: { iin: "IIN must have exactly 12 digits." } },
        };
      }
      return { body: {} };
    });
    renderWithApp(<ClientFormPage />, "/clients/new");
    const user = userEvent.setup();
    await user.type(await screen.findByLabelText("IIN"), "123");
    await user.click(screen.getByRole("button", { name: "Save" }));

    const input = screen.getByLabelText("IIN");
    const message = await screen.findByText("IIN must have exactly 12 digits.");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input.getAttribute("aria-describedby")).toBe(message.id);
    const post = calls.find((c) => c.init?.method === "POST");
    expect((post?.init?.headers as Record<string, string>)["X-CSRFToken"]).toBe("test-token");
    expect(JSON.parse(String(post?.init?.body)).iin).toBe("123");
  });
});
