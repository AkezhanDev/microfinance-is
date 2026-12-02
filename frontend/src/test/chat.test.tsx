import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import i18n from "i18next";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { VoiceButton } from "../components/chat/VoiceButton";
import { ChatPanel } from "../components/chat/ChatPanel";
import { clearChat } from "../lib/chatStore";
import { me, mockApi, renderWithApp } from "./helpers";

// ---- a fake SpeechRecognition: tests drive it by hand
class FakeRecognition {
  static all: FakeRecognition[] = [];
  lang = "";
  interimResults = false;
  continuous = false;
  onresult: ((e: { results: Array<Array<{ transcript: string }>> }) => void) | null = null;
  onerror: ((e: { error: string }) => void) | null = null;
  onend: (() => void) | null = null;
  started = false;
  constructor() { FakeRecognition.all.push(this); }
  start() { this.started = true; }
  stop() { this.started = false; this.onend?.(); }
  abort() { this.stop(); }
  say(text: string) { this.onresult?.({ results: [[{ transcript: text }]] }); }
  fail(error: string) { this.onerror?.({ error }); this.onend?.(); }
}
const last = () => FakeRecognition.all[FakeRecognition.all.length - 1];

beforeEach(() => { FakeRecognition.all = []; clearChat(); });
afterEach(async () => {
  vi.unstubAllGlobals();
  delete (window as unknown as Record<string, unknown>).webkitSpeechRecognition;
  delete (window as unknown as Record<string, unknown>).SpeechRecognition;
  await i18n.changeLanguage("en");
});

const reply = (over: Record<string, unknown> = {}) => ({
  answer: "Loan 101: you still owe 100,000 KZT.", sources: [{ code: "get_loan", label: "loan balances" }], refused: false, reason: "", kind: "ai",
  provider: "groq", model: "m", wait_seconds: 0, reason_text: "", ...over,
});

function api(answer: object, role: "client" | "loan_officer" | "collector" = "client") {
  return mockApi((url) => (url.includes("/assistant/chat/") ? { body: answer } : { body: me(role, ["dashboard"]) }));
}

describe("the chat in the panel", () => {
  it("greets, answers a hint with the AI label and the data used, and keeps the time", async () => {
    const calls = api(reply());
    renderWithApp(<ChatPanel />);
    expect(await screen.findByText(/I can tell you what you owe/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "How much do I owe?" }));
    expect(await screen.findByText("Loan 101: you still owe 100,000 KZT.")).toBeInTheDocument();
    const answer = screen.getByTestId("chat-assistant");
    expect(answer).toHaveTextContent("Written by AI");
    expect(screen.getByTestId("chat-sources")).toHaveTextContent("Data from: loan balances");
    expect(answer.querySelector("time")).not.toBeNull();
    const sent = JSON.parse(String(calls.find((c) => c.url.includes("/assistant/chat/"))?.init?.body));
    expect(sent).toEqual({ message: "How much do I owe?", history: [] });
  });

  it("the 'thinking' line shows only while a request is running", async () => {
    let release: (v: Response) => void = () => undefined;
    vi.stubGlobal("fetch", vi.fn((url: string) => url.includes("/assistant/chat/")
      ? new Promise<Response>((resolve) => { release = resolve; })
      : Promise.resolve(new Response(JSON.stringify(me("client", ["dashboard"])), { status: 200, headers: { "Content-Type": "application/json" } }))));
    renderWithApp(<ChatPanel />);
    await screen.findByTestId("chat-input");
    expect(screen.queryByTestId("chat-thinking")).toBeNull();
    fireEvent.change(screen.getByTestId("chat-input"), { target: { value: "How much do I owe?" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByTestId("chat-thinking")).toBeInTheDocument();
    await act(async () => release(new Response(JSON.stringify(reply()), { status: 200, headers: { "Content-Type": "application/json" } })));
    await waitFor(() => expect(screen.queryByTestId("chat-thinking")).toBeNull());
  });

  it("a fixed-rules answer says so and is not marked as AI; a refusal has no label; the history is the last 6", async () => {
    const calls = api(reply({ kind: "rules", sources: [] }));
    renderWithApp(<ChatPanel />);
    const input = await screen.findByTestId("chat-input");
    for (let i = 1; i <= 5; i += 1) {
      fireEvent.change(input, { target: { value: `question ${i} about my loan` } });
      fireEvent.click(screen.getByRole("button", { name: "Send" }));
      await waitFor(() => expect(screen.getAllByTestId("chat-assistant")).toHaveLength(i));
    }
    expect(screen.getAllByTestId("chat-assistant")[0]).toHaveTextContent("Fixed rules, not AI");
    expect(screen.queryByText("Written by AI")).toBeNull();
    const bodies = calls.filter((c) => c.url.includes("/assistant/chat/")).map((c) => JSON.parse(String(c.init?.body)));
    expect(bodies[4].history).toHaveLength(6); // 4 earlier questions and 4 answers, cut to the last 6
    expect(bodies[4].history[5].role).toBe("assistant");
  });

  it("a refusal shows the text without any AI label", async () => {
    api(reply({ kind: "refusal", refused: true, reason: "offtopic", answer: "I answer questions about loans, payments and the portfolio. Please ask about those.", sources: [] }));
    renderWithApp(<ChatPanel />);
    fireEvent.change(await screen.findByTestId("chat-input"), { target: { value: "What is the weather?" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText(/Please ask about those/)).toBeInTheDocument();
    expect(screen.queryByText("Written by AI")).toBeNull();
    expect(screen.queryByText("Fixed rules, not AI")).toBeNull();
  });

  it("a failed request says so in plain words", async () => {
    mockApi((url) => (url.includes("/assistant/chat/") ? { status: 500, body: { detail: "x", code: "server_error", fields: {} } } : { body: me("client", ["dashboard"]) }));
    renderWithApp(<ChatPanel />);
    fireEvent.change(await screen.findByTestId("chat-input"), { target: { value: "How much do I owe?" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("The assistant did not answer. Try again.")).toBeInTheDocument();
  });

  it("staff get their own hints; a collector gets a note and no requests", async () => {
    api(reply(), "loan_officer");
    const { unmount } = renderWithApp(<ChatPanel />);
    expect(await screen.findByRole("button", { name: "Which loans are overdue?" })).toBeInTheDocument();
    unmount();
    const calls = api(reply(), "collector");
    renderWithApp(<ChatPanel />);
    expect(await screen.findByTestId("chat-not-for-role")).toBeInTheDocument();
    expect(calls.filter((c) => c.url.includes("/assistant/chat/"))).toHaveLength(0);
  });
});

describe("voice input", () => {
  function installSpeech() {
    (window as unknown as Record<string, unknown>).webkitSpeechRecognition = FakeRecognition;
  }

  it("listens in the language of the page and puts the words into the field while they are spoken", async () => {
    installSpeech();
    const onText = vi.fn();
    for (const [ui, locale] of [["en", "en-US"], ["ru", "ru-RU"], ["kk", "kk-KZ"]] as const) {
      await i18n.changeLanguage(ui);
      const { unmount } = render(<VoiceButton onText={onText} />);
      fireEvent.click(screen.getByTestId("voice-button"));
      expect(last().lang).toBe(locale);
      expect(last().interimResults).toBe(true);
      act(() => last().say("сколько"));
      act(() => last().say("сколько я должен"));
      expect(onText).toHaveBeenLastCalledWith("сколько я должен");
      unmount();
    }
  });

  it("never sends by itself: the words stay in the field until Send is pressed", async () => {
    installSpeech();
    const calls = api(reply());
    renderWithApp(<ChatPanel />);
    await screen.findByTestId("chat-input");
    fireEvent.click(screen.getByTestId("voice-button"));
    act(() => last().say("how much do I owe"));
    act(() => last().stop());
    expect(screen.getByTestId("chat-input")).toHaveValue("how much do I owe");
    await new Promise((r) => setTimeout(r, 50));
    expect(calls.filter((c) => c.url.includes("/assistant/chat/"))).toHaveLength(0);
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    await screen.findByText("Loan 101: you still owe 100,000 KZT.");
  });

  it("a browser without speech recognition gets a disabled microphone with a plain hint", () => {
    render(<VoiceButton onText={() => undefined} />);
    const button = screen.getByTestId("voice-button");
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("title", "Voice works in Chrome, Edge and Safari");
  });

  it("explains a blocked microphone and a silence", () => {
    installSpeech();
    render(<VoiceButton onText={() => undefined} />);
    fireEvent.click(screen.getByTestId("voice-button"));
    act(() => last().fail("not-allowed"));
    expect(screen.getByTestId("voice-problem")).toHaveTextContent("The microphone is blocked");
    fireEvent.click(screen.getByTestId("voice-button"));
    act(() => last().fail("no-speech"));
    expect(screen.getByTestId("voice-problem")).toHaveTextContent("I heard nothing");
  });

  it("Kazakh voice that the browser refuses is said out loud, with a way to switch to Russian", async () => {
    installSpeech();
    await i18n.changeLanguage("kk");
    render(<VoiceButton onText={() => undefined} />);
    fireEvent.click(screen.getByTestId("voice-button"));
    expect(last().lang).toBe("kk-KZ");
    act(() => last().fail("language-not-supported"));
    expect(screen.getByTestId("voice-problem")).toHaveTextContent("қазақша дауыс");
    fireEvent.click(screen.getByRole("button", { name: "Орысша сөйлеу" }));
    expect(last().lang).toBe("ru-RU");
    expect(last().started).toBe(true);
  });

  it("a fixed-rules answer shows the label and the reason in small grey text, the time has 24 hours", async () => {
    api(reply({ kind: "rules", reason: "provider_failed", reason_text: "The AI service did not answer. I can still answer the simple questions below from fixed rules.", answer: "Loan 101: you still owe 100,000 KZT.", sources: [] }));
    renderWithApp(<ChatPanel />);
    fireEvent.click(await screen.findByRole("button", { name: "How much do I owe?" }));
    expect(await screen.findByTestId("chat-reason")).toHaveTextContent("The AI service did not answer");
    const answer = screen.getByTestId("chat-assistant");
    expect(answer).toHaveTextContent("Fixed rules, not AI");
    expect(answer.querySelector("time")?.textContent).toMatch(/^([01]\d|2[0-3]):[0-5]\d$/);
  });
});
