import { Mic, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { cn } from "../../lib/cn";
import { listen, localeOf, voiceSupported, type Listener, type VoiceProblem } from "../../lib/speech";
import { Button } from "../Button";

/** The microphone. The text goes into the field while the person speaks; nothing is sent until the Send button is pressed. */
export function VoiceButton({ onText }: { onText: (text: string) => void }) {
  const { t, i18n } = useTranslation();
  const [supported] = useState(voiceSupported); // checked once when the panel opens, in THIS browser
  const [active, setActive] = useState(false);
  const [found, setFound] = useState<{ problem: VoiceProblem; ui: string } | null>(null); // a problem belongs to the language it was found in
  const [russian, setRussian] = useState(false); // the person chose Russian voice because Kazakh did not work
  const listener = useRef<Listener | null>(null);
  const language = russian ? "ru" : i18n.language;

  useEffect(() => () => listener.current?.stop(), []);
  const problem = found && found.ui === i18n.language ? found.problem : null;

  function start(forced?: string) {
    setFound(null);
    const locale = forced ?? localeOf(language);
    listener.current = listen(locale, {
      onText,
      onProblem: (p) => setFound({ problem: p, ui: i18n.language }),
      onEnd: () => setActive(false),
    });
    setActive(listener.current !== null);
  }

  function toggle() {
    if (active) listener.current?.stop();
    else start();
  }

  const kazakhFailed = problem === "language" && language === "kk";
  return (
    <div className="flex flex-col items-end gap-1">
      <Button
        variant={active ? "primary" : "secondary"}
        size="sm"
        disabled={!supported}
        aria-pressed={active}
        aria-label={!supported ? t("chat.voiceUnsupported") : active ? t("chat.micStop") : t("chat.mic")}
        title={!supported ? t("chat.voiceUnsupported") : active ? t("chat.micStop") : t("chat.mic")}
        data-testid="voice-button"
        className={cn("size-10 !px-0", active && "animate-pulse")}
        onClick={toggle}
        icon={active ? <Square className="size-4" aria-hidden="true" /> : <Mic className="size-5" aria-hidden="true" />}
      />
      <span className="sr-only" role="status">{active ? t("chat.listening") : ""}</span>
      {!supported && <p className="sr-only">{t("chat.voiceUnsupported")}</p>}
      {problem && (
        <p role="alert" data-testid="voice-problem" className="w-full text-sm text-red-800">
          {kazakhFailed ? t("chat.voiceKk") : problem === "denied" ? t("chat.voiceDenied") : problem === "silence" ? t("chat.voiceSilence") : t("chat.voiceError")}
          {kazakhFailed && (
            <> <button type="button" className="font-semibold underline" onClick={() => { setRussian(true); start("ru-RU"); }}>{t("chat.voiceSwitch")}</button></>
          )}
        </p>
      )}
    </div>
  );
}
