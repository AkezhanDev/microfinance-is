import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import "../i18n";
import { Compare } from "../pages/unmatched/AiCard";
import { cardView } from "./aiFixtures";

const live = { source: { kind: "ai" as const, label: "Rules + AI model", reason_code: "", reason_text: "" } };

describe("rules only against rules with the assistant", () => {
  it("says 'AI helped' only when the checked answer differs from rules only", () => {
    render(<Compare view={cardView("check", { ...live, ai_effect: "helped", rules_only: { verdict: "human", loan_id: null, can_apply: false } })} />);
    expect(screen.getByTestId("ai-effect")).toHaveTextContent("AI helped");
    expect(screen.getByTestId("ai-compare-rules")).toHaveTextContent("A person decides");
    expect(screen.getByTestId("ai-compare-ai")).toHaveTextContent("101");
  });

  it("says 'AI confirmed' when the answer is the same", () => {
    render(<Compare view={cardView("check", { ...live, ai_effect: "confirmed" })} />);
    expect(screen.getByTestId("ai-effect")).toHaveTextContent("AI confirmed");
    expect(screen.getByText("Rules only")).toBeInTheDocument();
    expect(screen.getByText("With assistant")).toBeInTheDocument();
  });

  it("shows nothing for a template run (no model wrote anything) or an old run", () => {
    const { container, rerender } = render(<Compare view={cardView("check")} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<Compare view={cardView("check", { ...live, rules_only: null })} />);
    expect(container).toBeEmptyDOMElement();
  });
});
