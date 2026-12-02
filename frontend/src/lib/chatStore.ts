// The conversation of the chat panel. It lives in the browser only (nothing is saved on the server) and is dropped when
// another person logs in. Only the last 6 messages go to the server with a question.
import { useSyncExternalStore } from "react";

import type { ChatTurn } from "../api/types";

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  text: string;
  time: string; // ISO
  kind?: "ai" | "rules" | "refusal" | "error";
  sources?: string[]; // labels of the data used
  provider?: string;
  reasonText?: string;
}

let owner = "";
let messages: ChatMessage[] = [];
let counter = 0;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

export function openFor(username: string) {
  if (owner !== username) {
    owner = username;
    messages = [];
    emit();
  }
}

export function addMessage(message: Omit<ChatMessage, "id" | "time">): ChatMessage {
  counter += 1;
  const full = { ...message, id: counter, time: new Date().toISOString() };
  messages = [...messages, full];
  emit();
  return full;
}

export function clearChat() {
  owner = "";
  messages = [];
  emit();
}

export function lastTurns(limit = 6): ChatTurn[] {
  return messages.filter((m) => m.kind !== "error").slice(-limit).map((m) => ({ role: m.role, content: m.text }));
}

export function useMessages(): ChatMessage[] {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => messages,
  );
}
