// Voice input with the browser's Web Speech API (SpeechRecognition / webkitSpeechRecognition). Free, no key, no server.
// The browser does the recognising (in Chrome the sound goes to a Google server). Support is partial:
// Chrome and Edge yes, Safari partly, Firefox no. The text goes into the field; sending is always a click.

export type VoiceProblem = "denied" | "silence" | "language" | "other";

interface Recognition {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}
type Factory = new () => Recognition;

const LOCALES: Record<string, string> = { ru: "ru-RU", en: "en-US", kk: "kk-KZ" };

function factory(): Factory | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: Factory; webkitSpeechRecognition?: Factory };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/** Checked when the panel opens (not at build time): the browser may differ from the one the page was tested in. */
export function voiceSupported(): boolean {
  return factory() !== null;
}

export function localeOf(language: string): string {
  return LOCALES[language] ?? "en-US";
}

export function problemOf(error: string): VoiceProblem {
  if (error === "not-allowed" || error === "service-not-allowed") return "denied";
  if (error === "no-speech") return "silence";
  if (error === "language-not-supported") return "language";
  return "other";
}

export interface Listener {
  stop(): void;
}

/** Starts listening. `onText` gets the whole text so far (also while the person is still speaking). */
export function listen(locale: string, handlers: { onText: (text: string) => void; onProblem: (problem: VoiceProblem) => void; onEnd: () => void }): Listener | null {
  const Recognizer = factory();
  if (!Recognizer) return null;
  const recognition = new Recognizer();
  recognition.lang = locale;
  recognition.interimResults = true;
  recognition.continuous = false;
  recognition.onresult = (event) => {
    let text = "";
    for (let i = 0; i < event.results.length; i += 1) text += event.results[i][0].transcript;
    handlers.onText(text.trim());
  };
  recognition.onerror = (event) => handlers.onProblem(problemOf(event.error));
  recognition.onend = () => handlers.onEnd();
  try {
    recognition.start();
  } catch {
    handlers.onProblem("other");
    return null;
  }
  return { stop: () => recognition.stop() };
}
