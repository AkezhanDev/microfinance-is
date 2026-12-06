import { Send } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { useChat } from "../../api/hooks";
import { useAuth } from "../../auth/AuthContext";
import { addMessage, lastTurns, openFor, useMessages, type ChatMessage } from "../../lib/chatStore";
import { cn } from "../../lib/cn";
import { AiLabel, SystemLabel } from "../AiMark";
import { Button } from "../Button";
import { VoiceButton } from "./VoiceButton";

const CHIPS = {
  client: ["chat.chipOwe", "chat.chipNext", "chat.chipOverdue", "chat.chipPayoff"],
  staff: ["chat.chipStaffOverdue", "chat.chipPortfolio", "chat.chipUnmatched"],
} as const;

function clock(iso: string) {
  return new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", hour12: false }); // 24 hours: 14:05
}

function Bubble({ m }: { m: ChatMessage }) {
  const { t } = useTranslation();
  const mine = m.role === "user";
  return (
    <li className={cn("flex flex-col gap-1", mine ? "items-end" : "items-start")} data-testid={mine ? "chat-user" : "chat-assistant"}>
      <div className={cn("max-w-[88%] whitespace-pre-line rounded-2xl px-3 py-2 text-sm [overflow-wrap:anywhere]", mine ? "bg-brand text-on-brand" : m.kind === "ai" ? "bg-ai-soft text-slate-900" : "bg-slate-100 text-slate-900")}>
        {!mine && m.kind === "ai" && <p className="mb-1"><AiLabel /></p>}
        {!mine && m.kind === "rules" && <p className="mb-1"><SystemLabel>{t("chat.rulesAnswer")}</SystemLabel></p>}
        {!mine && m.kind === "rules" && m.reasonText && <p className="mb-1 text-sm text-slate-600" data-testid="chat-reason">{m.reasonText}</p>}
        {m.text}
      </div>
      {!mine && m.sources && m.sources.length > 0 && <p className="max-w-[88%] text-sm text-slate-600" data-testid="chat-sources">{t("chat.sourcesFrom", { list: m.sources.join(", ") })}</p>}
      <time dateTime={m.time} className="text-sm text-slate-500">{clock(m.time)}</time>
    </li>
  );
}

/** The chat inside the assistant panel: greeting, messages with time, hints, a field with a microphone and Send. */
export function ChatPanel() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const chat = useChat();
  const messages = useMessages();
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const username = user?.username ?? "";
  useEffect(() => {
    openFor(username);
  }, [username]);
  useEffect(() => {
    end.current?.scrollIntoView?.({ block: "end" }); // an effect must return nothing (or a function): braces, not an arrow value
  }, [messages.length, chat.isPending]);

  if (!user) return null;
  if (user.role === "collector") return <p className="p-4 text-sm text-slate-600" data-testid="chat-not-for-role">{t("chat.notForRole")}</p>;
  const staff = user.role !== "client";

  async function send(message: string) {
    const question = message.trim();
    if (!question || chat.isPending) return;
    const history = lastTurns(6); // before this question: the server adds the question itself
    addMessage({ role: "user", text: question });
    setText("");
    try {
      const reply = await chat.mutateAsync({ message: question, history });
      addMessage({ role: "assistant", text: reply.answer, kind: reply.kind, sources: reply.sources.map((s) => s.label), provider: reply.provider, reasonText: reply.reason_text || undefined });
    } catch {
      addMessage({ role: "assistant", text: t("chat.error"), kind: "error" });
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void send(text);
  }

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3" role="log" aria-live="polite" aria-label={t("assistant.title")}>
        <ul className="space-y-3">
          <li className="flex flex-col items-start gap-1">
            <div className="max-w-[88%] rounded-2xl bg-slate-100 px-3 py-2 text-sm text-slate-900">{t(staff ? "chat.greetingStaff" : "chat.greetingBorrower")}</div>
          </li>
          {messages.map((m) => <Bubble key={m.id} m={m} />)}
          {chat.isPending && <li className="text-sm text-slate-600" role="status" data-testid="chat-thinking">{t("chat.thinking")}</li>}
        </ul>
        <div ref={end} />
      </div>
      <div className="border-t border-slate-200 px-4 py-3">
        <div className="mb-2 flex flex-wrap gap-2" role="group" aria-label={t("chat.hints")}>
          {CHIPS[staff ? "staff" : "client"].map((key) => (
            <button key={key} type="button" disabled={chat.isPending} onClick={() => void send(t(key))}
              className="min-h-11 rounded-full border border-slate-300 bg-white px-3 text-sm text-slate-800 enabled:hover:bg-slate-100 disabled:opacity-60">{t(key)}</button>
          ))}
        </div>
        <form onSubmit={submit} className="flex items-start gap-2">
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={500}
            aria-label={t("chat.placeholder")}
            placeholder={t("chat.placeholder")}
            data-testid="chat-input"
            className="min-h-10 min-w-0 flex-1 rounded-full border border-slate-300 bg-white px-4 text-base text-slate-900 placeholder:text-slate-500"
          />
          <VoiceButton onText={setText} />
          <Button type="submit" size="sm" className="size-10 !px-0" loading={chat.isPending} disabled={!text.trim()} aria-label={t("chat.send")} title={t("chat.send")} icon={<Send className="size-4" aria-hidden="true" />} />
        </form>
        <p className="mt-2 text-sm text-slate-600">{t("chat.disclaimer")}</p>
        <p className="text-sm text-slate-600">{t("chat.browserNote")}</p>
      </div>
    </div>
  );
}
